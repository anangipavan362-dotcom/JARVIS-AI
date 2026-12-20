import json
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, sessionmaker
from typing import List, Optional, Dict, Any

from app.database import get_db
from app.models import User, Conversation, Message, Memory, UserSettings
from app.schemas import (
    AIChatRequest,
    AIChatResponse,
    AISummarizeRequest,
    APIKeyCreateRequest,
    APIKeyValidateRequest,
    APIKeyRotateRequest,
    LanguageDetectRequest,
)
from app.auth.dependencies import get_current_user, get_optional_current_user
from app.services.ai_service import ai_service
from app.services.key_vault import key_vault, serialize_key
from app.services.language_service import SUPPORTED_LANGUAGES, detect_language
from app.services.activity_service import activity_service
from app.config import settings

router = APIRouter(prefix="/api/ai", tags=["AI Core"])


def _get_user_ai_prefs(db: Session, user_id: int) -> Dict[str, Any]:
    s = db.query(UserSettings).filter(UserSettings.user_id == user_id).first()
    if not s:
        return {
            "ai_personality": "jarvis",
            "response_length": "adaptive",
            "ai_model": settings.GEMINI_MODEL or "gemini-2.5-flash",
            "preferred_language": "auto",
            "history_retention": True,
        }
    return {
        "ai_personality": s.ai_personality or "jarvis",
        "response_length": s.response_length or "adaptive",
        "ai_model": s.ai_model or settings.GEMINI_MODEL or "gemini-2.5-flash",
        "preferred_language": getattr(s, "preferred_language", None) or "auto",
        "history_retention": bool(s.history_retention),
    }


def _to_chat_response(ai_result: Dict[str, Any], convo_id: int) -> AIChatResponse:
    return AIChatResponse(
        response=ai_result["response"],
        conversation_id=convo_id,
        is_demo=ai_result.get("is_demo", False),
        is_live_ai=ai_result.get("is_live_ai", False),
        model=ai_result.get("model", settings.GEMINI_MODEL),
        category=ai_result.get("category"),
        action=ai_result.get("action"),
        status=ai_result.get("status"),
        target=ai_result.get("target"),
        action_data=ai_result.get("action_data"),
        detected_language=ai_result.get("detected_language"),
        detected_language_name=ai_result.get("detected_language_name"),
        speech_locale=ai_result.get("speech_locale"),
        code_mixed=ai_result.get("code_mixed", False),
        error_code=ai_result.get("error_code"),
        needs_api_key=ai_result.get("needs_api_key", False),
        usage=ai_result.get("usage"),
    )


# ============================================================
# STATUS, MODELS & LANGUAGE DETECTION
# ============================================================

@router.get("/status")
def get_ai_status(
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    user_id = current_user.id if current_user else None
    prefs = _get_user_ai_prefs(db, user_id) if user_id else {
        "ai_model": settings.GEMINI_MODEL or "gemini-2.5-flash",
        "preferred_language": "auto",
        "ai_personality": "jarvis",
        "response_length": "adaptive",
    }
    api_key, key_row, key_source = key_vault.get_active_key(db, user_id)
    return {
        "configured": bool(api_key),
        "key_source": key_source,
        "active_key": serialize_key(key_row) if key_row else None,
        "selected_model": prefs["ai_model"],
        "preferred_language": prefs["preferred_language"],
        "ai_personality": prefs["ai_personality"],
        "response_length": prefs["response_length"],
        "supported_languages": [
            {"code": code, **meta} for code, meta in SUPPORTED_LANGUAGES.items()
        ],
        "sdk": "google-genai (official)",
        "provider_limit_policy": "Strict compliance — provider quotas and rate limits are never bypassed.",
    }


@router.get("/models")
def list_models(
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    user_id = current_user.id if current_user else None
    api_key, _, _ = key_vault.get_active_key(db, user_id)
    return ai_service.get_supported_models(api_key=api_key)


@router.post("/detect-language")
def detect_text_language(payload: LanguageDetectRequest):
    return detect_language(payload.text, preferred_language=payload.preferred_language or "auto")


# ============================================================
# SECURE ENCRYPTED API KEY VAULT & AUTHORIZED ROTATION
# ============================================================

@router.get("/keys")
def list_api_keys(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = key_vault.list_keys(db, current_user.id)
    has_server_env = bool((settings.GEMINI_API_KEY or "").strip())
    return {
        "keys": [serialize_key(r) for r in rows],
        "server_env_configured": has_server_env,
        "security_note": "Keys are encrypted at rest on the backend and never returned in full, stored in browser storage, or logged.",
    }


@router.post("/keys", status_code=status.HTTP_201_CREATED)
def add_api_key(
    payload: APIKeyCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    validation_status = "UNCHECKED"
    validation_error = None
    validation_result = None

    if payload.validate_now:
        prefs = _get_user_ai_prefs(db, current_user.id)
        validation_result = ai_service.validate_api_key(
            payload.api_key, model=payload.model or prefs["ai_model"]
        )
        validation_status = validation_result["status"]
        if not validation_result["valid"]:
            validation_error = validation_result["message"]
        elif validation_result.get("error_code") == "MODEL_UNAVAILABLE":
            validation_error = validation_result["message"]

    try:
        row = key_vault.add_key(
            db=db,
            user_id=current_user.id,
            api_key=payload.api_key,
            label=payload.label,
            make_active=payload.make_active,
            validation_status=validation_status,
            validation_error=validation_error,
            actor_username=current_user.username,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    activity_service.log(db, current_user.id, "GEMINI_KEY_ADDED", f"Added encrypted key {row.masked_key}.")
    return {"key": serialize_key(row), "validation": validation_result}


@router.post("/keys/validate")
def validate_api_key(
    payload: APIKeyValidateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prefs = _get_user_ai_prefs(db, current_user.id)
    target_model = payload.model or prefs["ai_model"]

    if payload.key_id is not None:
        row = key_vault.get_key_by_id(db, current_user.id, payload.key_id)
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API key not found.")
        if row.is_revoked:
            return {"valid": False, "status": "REVOKED", "error_code": "REVOKED", "message": "This key is revoked."}
        from app.services.key_vault import decrypt_api_key
        decrypted = decrypt_api_key(row.encrypted_key)
        if not decrypted:
            key_vault.update_validation(db, row, "INVALID", "Stored key could not be decrypted.")
            return {"valid": False, "status": "INVALID", "error_code": "INVALID_API_KEY", "message": "Stored key could not be decrypted."}
        result = ai_service.validate_api_key(decrypted, model=target_model)
        err_msg = None if (result["valid"] and not result.get("error_code")) else result["message"]
        key_vault.update_validation(db, row, result["status"], err_msg)
        return {**result, "key": serialize_key(row)}

    if payload.api_key:
        return ai_service.validate_api_key(payload.api_key, model=target_model)

    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Provide either key_id or api_key.")


@router.post("/keys/{key_id}/activate")
def activate_api_key(
    key_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        row = key_vault.activate_key(db, current_user.id, key_id, actor_username=current_user.username)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return {"key": serialize_key(row), "message": f"Activated key '{row.label}' ({row.masked_key})."}


@router.post("/keys/{key_id}/rotate")
def rotate_api_key(
    key_id: int,
    payload: APIKeyRotateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    validation_status = "UNCHECKED"
    validation_error = None
    validation_result = None

    if payload.validate_now:
        prefs = _get_user_ai_prefs(db, current_user.id)
        validation_result = ai_service.validate_api_key(
            payload.new_api_key, model=payload.model or prefs["ai_model"]
        )
        validation_status = validation_result["status"]
        if not validation_result["valid"] or validation_result.get("error_code"):
            validation_error = validation_result["message"]

    try:
        new_row = key_vault.rotate_key(
            db=db,
            user_id=current_user.id,
            old_key_id=key_id,
            new_api_key=payload.new_api_key,
            new_label=payload.new_label,
            validation_status=validation_status,
            validation_error=validation_error,
            actor_username=current_user.username,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    activity_service.log(db, current_user.id, "GEMINI_KEY_ROTATED", f"Rotated authorized key to {new_row.masked_key}.")
    return {"key": serialize_key(new_row), "validation": validation_result}


@router.delete("/keys/{key_id}")
def delete_api_key(
    key_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        key_vault.delete_key(db, current_user.id, key_id, actor_username=current_user.username)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return {"status": "SUCCESS", "message": "API key deleted from vault."}


@router.get("/quota")
def get_quota_monitoring(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = key_vault.list_keys(db, current_user.id)
    serialized = [serialize_key(r) for r in rows]
    total_today = sum(k["requests_today"] for k in serialized)
    total_all = sum(k["requests_total"] for k in serialized)
    total_tokens = sum(k["tokens_total"] for k in serialized)
    total_errors = sum(k["errors_count"] for k in serialized)
    return {
        "summary": {
            "requests_today": total_today,
            "requests_total": total_all,
            "tokens_total": total_tokens,
            "errors_count": total_errors,
            "active_keys_count": sum(1 for k in serialized if k["is_active"]),
            "revoked_keys_count": sum(1 for k in serialized if k["is_revoked"]),
        },
        "keys": serialized,
        "notice": "Usage counters reflect requests tracked by this JARVIS backend. Authoritative remaining quota and billing limits are enforced by Google AI Studio.",
    }


# ============================================================
# MULTILINGUAL CHAT, STREAMING & SUMMARIZATION
# ============================================================

@router.post("/chat", response_model=AIChatResponse)
async def chat(
    payload: AIChatRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    if not current_user:
        ai_result = await ai_service.generate_response(
            message=payload.message,
            history=[],
            memories=[],
            preferred_language=payload.preferred_language or "auto",
            model=payload.model,
            db=db,
            user_id=None,
            context_window=payload.context_window,
        )
        return _to_chat_response(ai_result, convo_id=1)

    prefs = _get_user_ai_prefs(db, current_user.id)

    convo = None
    if payload.conversation_id:
        convo = db.query(Conversation).filter(
            Conversation.id == payload.conversation_id,
            Conversation.user_id == current_user.id,
        ).first()
        if not convo:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    else:
        title_snippet = payload.message[:40].strip() or "New Consultation"
        convo = Conversation(user_id=current_user.id, title=title_snippet)
        db.add(convo)
        db.commit()
        db.refresh(convo)

    # Fetch most recent N turns in chronological order (keeps context intact across language switches!)
    history_records = (
        db.query(Message)
        .filter(Message.conversation_id == convo.id)
        .order_by(Message.created_at.desc())
        .limit(max(4, min(payload.context_window, 24)))
        .all()
    )
    history_records.reverse()
    history = [{"role": m.role, "content": m.content} for m in history_records]

    memory_records = db.query(Memory).filter(Memory.user_id == current_user.id).all()
    memories = [{"key": m.key, "value": m.value} for m in memory_records]

    ai_result = await ai_service.generate_response(
        message=payload.message,
        history=history,
        memories=memories,
        personality=prefs["ai_personality"],
        response_length=prefs["response_length"],
        preferred_language=payload.preferred_language or prefs["preferred_language"],
        model=payload.model or prefs["ai_model"],
        db=db,
        user_id=current_user.id,
        context_window=payload.context_window,
    )

    if prefs["history_retention"]:
        user_msg = Message(
            conversation_id=convo.id,
            user_id=current_user.id,
            role="user",
            content=payload.message,
            detected_language=ai_result.get("detected_language"),
        )
        assistant_msg = Message(
            conversation_id=convo.id,
            user_id=current_user.id,
            role="assistant",
            content=ai_result["response"],
            detected_language=ai_result.get("detected_language"),
            model=ai_result.get("model"),
            category=ai_result.get("category"),
            action=ai_result.get("action"),
            status=ai_result.get("status"),
            error_code=ai_result.get("error_code"),
        )
        db.add(user_msg)
        db.add(assistant_msg)
        db.commit()

    activity_service.log(
        db,
        current_user.id,
        "AI_CHAT_COMPLETED" if ai_result.get("status") != "FAILED" else "AI_CHAT_FAILED",
        f"Conversation {convo.id}, lang={ai_result.get('detected_language')}, model={ai_result.get('model')}, code={ai_result.get('error_code')}",
    )

    return _to_chat_response(ai_result, convo_id=convo.id)


@router.post("/stream")
async def chat_stream(
    payload: AIChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prefs = _get_user_ai_prefs(db, current_user.id)

    convo = None
    if payload.conversation_id:
        convo = db.query(Conversation).filter(
            Conversation.id == payload.conversation_id,
            Conversation.user_id == current_user.id,
        ).first()
        if not convo:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    else:
        title_snippet = payload.message[:40].strip() or "New Consultation"
        convo = Conversation(user_id=current_user.id, title=title_snippet)
        db.add(convo)
        db.commit()
        db.refresh(convo)

    history_records = (
        db.query(Message)
        .filter(Message.conversation_id == convo.id)
        .order_by(Message.created_at.desc())
        .limit(max(4, min(payload.context_window, 24)))
        .all()
    )
    history_records.reverse()
    convo_id = convo.id
    user_id = current_user.id
    db_bind = db.get_bind()
    StreamSession = sessionmaker(autocommit=False, autoflush=False, bind=db_bind)
    history = [{"role": m.role, "content": m.content} for m in history_records]
    memory_records = db.query(Memory).filter(Memory.user_id == current_user.id).all()
    memories = [{"key": m.key, "value": m.value} for m in memory_records]
    preferred_lang = payload.preferred_language or prefs["preferred_language"]
    selected_model = payload.model or prefs["ai_model"]

    async def sse_generator():
        stream_db = StreamSession()
        accumulated: List[str] = []
        final_meta: Dict[str, Any] = {}
        try:
            async for event in ai_service.stream_response(
                message=payload.message,
                history=history,
                memories=memories,
                personality=prefs["ai_personality"],
                response_length=prefs["response_length"],
                preferred_language=preferred_lang,
                model=selected_model,
                db=stream_db,
                user_id=user_id,
                context_window=payload.context_window,
            ):
                chunk_text = event.get("chunk", "")
                if chunk_text:
                    accumulated.append(chunk_text)
                if event.get("is_final"):
                    final_meta = event

                payload_data = {
                    "chunk": chunk_text,
                    "is_final": bool(event.get("is_final")),
                    "conversation_id": convo_id,
                    "is_demo": event.get("is_demo", False),
                    "is_live_ai": event.get("is_live_ai", False),
                    "model": event.get("model", selected_model),
                    "category": event.get("category"),
                    "action": event.get("action"),
                    "status": event.get("status"),
                    "target": event.get("target"),
                    "action_data": event.get("action_data"),
                    "detected_language": event.get("detected_language"),
                    "detected_language_name": event.get("detected_language_name"),
                    "speech_locale": event.get("speech_locale"),
                    "code_mixed": event.get("code_mixed", False),
                    "error_code": event.get("error_code"),
                    "needs_api_key": event.get("needs_api_key", False),
                    "usage": event.get("usage"),
                }
                yield f"data: {json.dumps(payload_data, ensure_ascii=False)}\n\n"

            final_text = final_meta.get("full_text") or "".join(accumulated).strip()
            if prefs["history_retention"] and final_text:
                stream_db.add(Message(
                    conversation_id=convo_id,
                    user_id=user_id,
                    role="user",
                    content=payload.message,
                    detected_language=final_meta.get("detected_language"),
                ))
                stream_db.add(Message(
                    conversation_id=convo_id,
                    user_id=user_id,
                    role="assistant",
                    content=final_text,
                    detected_language=final_meta.get("detected_language"),
                    model=final_meta.get("model") or selected_model,
                    category=final_meta.get("category"),
                    action=final_meta.get("action"),
                    status=final_meta.get("status"),
                    error_code=final_meta.get("error_code"),
                ))
                stream_db.commit()

            activity_service.log(
                stream_db,
                user_id,
                "AI_CHAT_COMPLETED" if final_meta.get("status") != "FAILED" else "AI_CHAT_FAILED",
                f"Stream convo {convo_id}, lang={final_meta.get('detected_language')}, model={final_meta.get('model')}, code={final_meta.get('error_code')}",
            )
        finally:
            stream_db.close()

        yield "data: [DONE]\n\n"

    return StreamingResponse(sse_generator(), media_type="text/event-stream")


@router.post("/summarize")
async def summarize(
    payload: AISummarizeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prefs = _get_user_ai_prefs(db, current_user.id)
    summary_prompt = f"Provide a crisp executive summary of the following content in 2-3 sentences in the same language as the content:\n\n{payload.text}"
    result = await ai_service.generate_response(
        message=summary_prompt,
        history=[],
        memories=[],
        personality=prefs["ai_personality"],
        response_length="concise",
        preferred_language="auto",
        model=prefs["ai_model"],
        db=db,
        user_id=current_user.id,
    )
    return {
        "summary": result["response"],
        "is_demo": result["is_demo"],
        "is_live_ai": result.get("is_live_ai", False),
        "status": result.get("status"),
        "error_code": result.get("error_code"),
        "detected_language": result.get("detected_language"),
    }
