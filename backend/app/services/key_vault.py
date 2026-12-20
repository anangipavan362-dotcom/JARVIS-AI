import base64
import datetime
import hashlib
import logging
import re
from typing import Optional, Tuple, List, Dict, Any

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy.orm import Session

from app.config import settings
from app.models import UserAPIKey
from app.services.audit_service import audit_service

logger = logging.getLogger("jarvis.key_vault")

# Regex patterns for redacting secrets from logs, error messages, and DB audit records
_SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
    re.compile(r"([?&]key=)[^&\s\"']+"),
    re.compile(r"(Bearer\s+)[A-Za-z0-9\-_\.]+"),
    re.compile(r"(x-goog-api-key[\"']?\s*[:=]\s*[\"']?)[^\"'\s,;]+", re.IGNORECASE),
]


def redact_secrets(text: Optional[str]) -> str:
    """Scrub API keys and auth tokens from any string before logging or persisting."""
    if not text:
        return ""
    sanitized = str(text)
    for idx, pat in enumerate(_SECRET_PATTERNS):
        if idx == 0:
            sanitized = pat.sub("[REDACTED_API_KEY]", sanitized)
        else:
            sanitized = pat.sub(r"\1[REDACTED]", sanitized)
    return sanitized


def _get_fernet() -> Fernet:
    """
    Build a deterministic Fernet cipher from GEMINI_ENCRYPTION_KEY (preferred)
    or derived via SHA-256 from SECRET_KEY so keys remain decryptable across restarts.
    """
    raw_secret = (settings.GEMINI_ENCRYPTION_KEY or "").strip()
    if raw_secret:
        try:
            # Accept a valid 32-byte urlsafe base64 Fernet key directly
            return Fernet(raw_secret.encode("utf-8"))
        except Exception:
            digest = hashlib.sha256(raw_secret.encode("utf-8")).digest()
            return Fernet(base64.urlsafe_b64encode(digest))

    derived_source = f"jarvis-api-vault-v1:{settings.SECRET_KEY}"
    digest = hashlib.sha256(derived_source.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_api_key(plaintext_key: str) -> str:
    cleaned = plaintext_key.strip()
    if not cleaned:
        raise ValueError("API key cannot be empty.")
    token = _get_fernet().encrypt(cleaned.encode("utf-8"))
    return token.decode("utf-8")


def decrypt_api_key(encrypted_key: str) -> Optional[str]:
    if not encrypted_key:
        return None
    try:
        raw = _get_fernet().decrypt(encrypted_key.encode("utf-8"))
        return raw.decode("utf-8")
    except (InvalidToken, Exception):
        logger.warning("Failed to decrypt stored API key (encryption key may have changed).")
        return None


def mask_api_key(plaintext_key: str) -> str:
    """Display-safe representation like 'AIza••••9xQ2'."""
    cleaned = (plaintext_key or "").strip()
    if len(cleaned) <= 8:
        return "••••••••"
    return f"{cleaned[:4]}••••{cleaned[-4:]}"


def fingerprint_api_key(plaintext_key: str) -> str:
    """One-way SHA-256 hash for duplicate detection without storing plaintext."""
    cleaned = (plaintext_key or "").strip()
    return hashlib.sha256(f"jarvis-fp:{cleaned}".encode("utf-8")).hexdigest()


def _validate_key_format(api_key: str) -> Tuple[bool, str]:
    cleaned = (api_key or "").strip()
    if not cleaned:
        return False, "API key is empty."
    if any(ch.isspace() for ch in cleaned):
        return False, "API key must not contain whitespace."
    if len(cleaned) < 20:
        return False, "API key appears too short to be a valid Google Gemini API key."
    return True, ""


def serialize_key(row: UserAPIKey) -> Dict[str, Any]:
    """Return strictly non-sensitive metadata for API responses. NEVER includes secret material."""
    today = datetime.datetime.utcnow().strftime("%Y-%m-%d")
    requests_today = row.requests_today if row.quota_reset_date == today else 0
    return {
        "id": row.id,
        "provider": row.provider,
        "label": row.label,
        "masked_key": row.masked_key,
        "is_active": bool(row.is_active and not row.is_revoked),
        "is_revoked": bool(row.is_revoked),
        "status": row.status,
        "last_error": redact_secrets(row.last_error) if row.last_error else None,
        "last_validated_at": row.last_validated_at.isoformat() if row.last_validated_at else None,
        "requests_today": requests_today,
        "requests_total": row.requests_total or 0,
        "tokens_total": row.tokens_total or 0,
        "errors_count": row.errors_count or 0,
        "quota_reset_date": today,
        "last_used_at": row.last_used_at.isoformat() if row.last_used_at else None,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


class KeyVaultService:
    PROVIDER = "gemini"

    def list_keys(self, db: Session, user_id: int) -> List[UserAPIKey]:
        return (
            db.query(UserAPIKey)
            .filter(UserAPIKey.user_id == user_id, UserAPIKey.provider == self.PROVIDER)
            .order_by(UserAPIKey.is_revoked.asc(), UserAPIKey.is_active.desc(), UserAPIKey.created_at.desc())
            .all()
        )

    def get_key_by_id(self, db: Session, user_id: int, key_id: int) -> Optional[UserAPIKey]:
        return (
            db.query(UserAPIKey)
            .filter(
                UserAPIKey.id == key_id,
                UserAPIKey.user_id == user_id,
                UserAPIKey.provider == self.PROVIDER,
            )
            .first()
        )

    def get_active_key(self, db: Optional[Session], user_id: Optional[int]) -> Tuple[Optional[str], Optional[UserAPIKey], str]:
        """
        Resolve the active authorized Gemini API key.
        Returns: (decrypted_key, key_row_or_None, source) where source in {"user_vault", "server_env", "none"}.
        Does NOT automatically cycle to other keys to bypass provider quota/rate limits.
        """
        if db is not None and user_id is not None:
            active_row = (
                db.query(UserAPIKey)
                .filter(
                    UserAPIKey.user_id == user_id,
                    UserAPIKey.provider == self.PROVIDER,
                    UserAPIKey.is_active == True,
                    UserAPIKey.is_revoked == False,
                )
                .order_by(UserAPIKey.updated_at.desc())
                .first()
            )
            if active_row:
                decrypted = decrypt_api_key(active_row.encrypted_key)
                if decrypted:
                    return decrypted, active_row, "user_vault"
                return None, active_row, "user_vault_corrupted"

        env_key = (settings.GEMINI_API_KEY or "").strip()
        if env_key:
            return env_key, None, "server_env"

        return None, None, "none"

    def add_key(
        self,
        db: Session,
        user_id: int,
        api_key: str,
        label: str = "Primary Gemini Key",
        make_active: bool = True,
        validation_status: str = "UNCHECKED",
        validation_error: Optional[str] = None,
        actor_username: Optional[str] = None,
    ) -> UserAPIKey:
        ok, err = _validate_key_format(api_key)
        if not ok:
            raise ValueError(err)

        cleaned = api_key.strip()
        fp = fingerprint_api_key(cleaned)
        existing = (
            db.query(UserAPIKey)
            .filter(
                UserAPIKey.user_id == user_id,
                UserAPIKey.provider == self.PROVIDER,
                UserAPIKey.key_fingerprint == fp,
                UserAPIKey.is_revoked == False,
            )
            .first()
        )
        if existing:
            raise ValueError("This API key is already stored in your vault.")

        if make_active:
            db.query(UserAPIKey).filter(
                UserAPIKey.user_id == user_id,
                UserAPIKey.provider == self.PROVIDER,
                UserAPIKey.is_active == True,
            ).update({"is_active": False})

        now = datetime.datetime.utcnow()
        row = UserAPIKey(
            user_id=user_id,
            provider=self.PROVIDER,
            label=(label or "Gemini Key").strip()[:100],
            encrypted_key=encrypt_api_key(cleaned),
            key_fingerprint=fp,
            masked_key=mask_api_key(cleaned),
            is_active=make_active,
            is_revoked=False,
            status=validation_status,
            last_error=redact_secrets(validation_error) if validation_error else None,
            last_validated_at=now if validation_status != "UNCHECKED" else None,
            quota_reset_date=now.strftime("%Y-%m-%d"),
            requests_today=0,
            requests_total=0,
            tokens_total=0,
            errors_count=0,
        )
        db.add(row)
        db.commit()
        db.refresh(row)

        audit_service.log_audit(
            db=db,
            action="API_KEY_ADDED",
            actor_id=user_id,
            actor_username=actor_username,
            target_type="user_api_key",
            target_id=str(row.id),
            details=f"Added encrypted Gemini key '{row.label}' ({row.masked_key}), status={row.status}",
        )
        return row

    def activate_key(
        self,
        db: Session,
        user_id: int,
        key_id: int,
        actor_username: Optional[str] = None,
    ) -> UserAPIKey:
        target = self.get_key_by_id(db, user_id, key_id)
        if not target:
            raise ValueError("API key not found.")
        if target.is_revoked:
            raise ValueError("Cannot activate a revoked API key. Add or rotate to a new authorized key.")

        db.query(UserAPIKey).filter(
            UserAPIKey.user_id == user_id,
            UserAPIKey.provider == self.PROVIDER,
            UserAPIKey.id != key_id,
        ).update({"is_active": False})

        target.is_active = True
        target.updated_at = datetime.datetime.utcnow()
        db.commit()
        db.refresh(target)

        audit_service.log_audit(
            db=db,
            action="API_KEY_ACTIVATED",
            actor_id=user_id,
            actor_username=actor_username,
            target_type="user_api_key",
            target_id=str(target.id),
            details=f"Activated Gemini key '{target.label}' ({target.masked_key}).",
        )
        return target

    def rotate_key(
        self,
        db: Session,
        user_id: int,
        old_key_id: int,
        new_api_key: str,
        new_label: Optional[str] = None,
        validation_status: str = "UNCHECKED",
        validation_error: Optional[str] = None,
        actor_username: Optional[str] = None,
    ) -> UserAPIKey:
        """
        Authorized key rotation: explicitly revokes the old key record and
        installs the user's new authorized replacement key as active.
        Does NOT bypass provider quotas — intended for credential lifecycle & security.
        """
        old_row = self.get_key_by_id(db, user_id, old_key_id)
        if not old_row:
            raise ValueError("Original API key not found.")

        ok, err = _validate_key_format(new_api_key)
        if not ok:
            raise ValueError(err)

        old_row.is_revoked = True
        old_row.is_active = False
        old_row.status = "REVOKED"
        old_row.updated_at = datetime.datetime.utcnow()
        db.commit()

        new_row = self.add_key(
            db=db,
            user_id=user_id,
            api_key=new_api_key,
            label=new_label or f"{old_row.label} (Rotated)",
            make_active=True,
            validation_status=validation_status,
            validation_error=validation_error,
            actor_username=actor_username,
        )

        audit_service.log_audit(
            db=db,
            action="API_KEY_ROTATED",
            actor_id=user_id,
            actor_username=actor_username,
            target_type="user_api_key",
            target_id=f"{old_row.id}->{new_row.id}",
            details=f"Rotated {old_row.masked_key} -> {new_row.masked_key} (old key revoked).",
        )
        return new_row

    def revoke_key(
        self,
        db: Session,
        user_id: int,
        key_id: int,
        actor_username: Optional[str] = None,
    ) -> UserAPIKey:
        row = self.get_key_by_id(db, user_id, key_id)
        if not row:
            raise ValueError("API key not found.")
        row.is_revoked = True
        row.is_active = False
        row.status = "REVOKED"
        row.updated_at = datetime.datetime.utcnow()
        db.commit()
        db.refresh(row)

        audit_service.log_audit(
            db=db,
            action="API_KEY_REVOKED",
            actor_id=user_id,
            actor_username=actor_username,
            target_type="user_api_key",
            target_id=str(row.id),
            details=f"Revoked Gemini key '{row.label}' ({row.masked_key}).",
        )
        return row

    def delete_key(
        self,
        db: Session,
        user_id: int,
        key_id: int,
        actor_username: Optional[str] = None,
    ) -> None:
        row = self.get_key_by_id(db, user_id, key_id)
        if not row:
            raise ValueError("API key not found.")
        masked = row.masked_key
        label = row.label
        db.delete(row)
        db.commit()

        audit_service.log_audit(
            db=db,
            action="API_KEY_DELETED",
            actor_id=user_id,
            actor_username=actor_username,
            target_type="user_api_key",
            target_id=str(key_id),
            details=f"Deleted Gemini key '{label}' ({masked}).",
        )

    def update_validation(
        self,
        db: Session,
        row: UserAPIKey,
        status: str,
        error_message: Optional[str] = None,
    ) -> None:
        row.status = status
        row.last_error = redact_secrets(error_message) if error_message else None
        row.last_validated_at = datetime.datetime.utcnow()
        row.updated_at = datetime.datetime.utcnow()
        db.commit()

    def record_usage(
        self,
        db: Optional[Session],
        row: Optional[UserAPIKey],
        tokens_used: int = 0,
        error_status: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> None:
        if db is None or row is None:
            return
        try:
            today = datetime.datetime.utcnow().strftime("%Y-%m-%d")
            if row.quota_reset_date != today:
                row.quota_reset_date = today
                row.requests_today = 0

            row.requests_today = (row.requests_today or 0) + 1
            row.requests_total = (row.requests_total or 0) + 1
            row.tokens_total = (row.tokens_total or 0) + max(0, int(tokens_used or 0))
            row.last_used_at = datetime.datetime.utcnow()
            row.updated_at = datetime.datetime.utcnow()

            if error_status:
                row.errors_count = (row.errors_count or 0) + 1
                row.status = error_status
                row.last_error = redact_secrets(error_message) if error_message else None
            else:
                row.status = "VALID"
                row.last_error = None

            db.commit()
        except Exception as e:
            logger.warning("Could not record API key usage metadata: %s", redact_secrets(str(e)))
            db.rollback()


key_vault = KeyVaultService()
