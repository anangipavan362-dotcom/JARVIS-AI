import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models import UserAPIKey, Task, AuditLog
from app.services.key_vault import (
    encrypt_api_key,
    decrypt_api_key,
    mask_api_key,
    redact_secrets,
)
from app.services.language_service import detect_language
from app.services.action_engine import CommandRouter, CommandCategory, ActionState
from app.services.ai_service import ai_service


FAKE_KEY_1 = "AIzaSyFakeTestKeyOne_1234567890ABCDEFGH"
FAKE_KEY_2 = "AIzaSyFakeTestKeyTwo_0987654321ZYXWVUTS"


def _register_and_headers(client, username="ml_user", email="ml_user@example.com"):
    res = client.post("/api/auth/register", json={
        "full_name": f"Test {username}",
        "username": username,
        "email": email,
        "password": "StrongPassword123!",
    })
    assert res.status_code in (200, 201), res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_key_encryption_masking_and_redaction():
    cipher = encrypt_api_key(FAKE_KEY_1)
    assert cipher != FAKE_KEY_1
    assert FAKE_KEY_1 not in cipher
    assert decrypt_api_key(cipher) == FAKE_KEY_1

    masked = mask_api_key(FAKE_KEY_1)
    assert masked == "AIza••••EFGH"
    assert FAKE_KEY_1 not in masked

    dirty = f"Request failed for https://example.com?key={FAKE_KEY_1} with Bearer eyJhbGciOiJIUzI1NiJ9.abc"
    cleaned = redact_secrets(dirty)
    assert FAKE_KEY_1 not in cleaned
    assert "eyJhbGciOiJIUzI1NiJ9" not in cleaned
    assert "[REDACTED" in cleaned


def test_language_detection_all_supported_languages():
    assert detect_language("Open YouTube please")["code"] == "en"
    assert detect_language("యూట్యూబ్ ఓపెన్ చెయ్")["code"] == "te"
    assert detect_language("यूट्यूब खोलो")["code"] == "hi"
    assert detect_language("யூடியூப் திற")["code"] == "ta"
    assert detect_language("ಯೂಟ್ಯೂಬ್ ತೆರೆಯಿರಿ")["code"] == "kn"
    assert detect_language("യൂട്യൂബ് തുറക്കുക")["code"] == "ml"
    assert detect_language("youtube open chey mama time entha")["code"] == "tinglish"
    assert detect_language("bhai youtube kholo aur time kya hai batao")["code"] == "hinglish"
    # Mixed script flag
    mixed_te = detect_language("Python గురించి చెప్పండి")
    assert mixed_te["code"] == "te"
    assert mixed_te["code_mixed"] is True
    # Explicit user preference override
    pref = detect_language("Hello", preferred_language="te")
    assert pref["code"] == "te"
    assert pref["speech_locale"] == "te-IN"


def test_multilingual_action_engine_routing():
    # English
    r = CommandRouter.analyze_command("Open YouTube")
    assert r["category"] == CommandCategory.BROWSER_ACTION
    assert r["target"] == "https://www.youtube.com/"

    # Tinglish
    r_te_rom = CommandRouter.analyze_command("youtube open chey")
    assert r_te_rom["category"] == CommandCategory.BROWSER_ACTION
    assert r_te_rom["target"] == "https://www.youtube.com/"

    # Telugu script
    r_te = CommandRouter.analyze_command("యూట్యూబ్ ఓపెన్ చెయ్")
    assert r_te["category"] == CommandCategory.BROWSER_ACTION
    assert r_te["target"] == "https://www.youtube.com/"

    # Hinglish
    r_hi_rom = CommandRouter.analyze_command("youtube kholo")
    assert r_hi_rom["category"] == CommandCategory.BROWSER_ACTION
    assert r_hi_rom["target"] == "https://www.youtube.com/"

    # Hindi script
    r_hi = CommandRouter.analyze_command("यूट्यूब खोलो")
    assert r_hi["category"] == CommandCategory.BROWSER_ACTION
    assert r_hi["target"] == "https://www.youtube.com/"

    # Tamil / Kannada / Malayalam
    assert CommandRouter.analyze_command("யூடியூப் திற")["target"] == "https://www.youtube.com/"
    assert CommandRouter.analyze_command("ಯೂಟ್ಯೂಬ್ ತೆರೆಯಿರಿ")["target"] == "https://www.youtube.com/"
    assert CommandRouter.analyze_command("യൂട്യൂബ് തുറക്കുക")["target"] == "https://www.youtube.com/"

    # Multilingual Time
    assert CommandRouter.analyze_command("time entha")["action"] == "get_time"
    assert CommandRouter.analyze_command("time kya hai")["action"] == "get_time"
    assert CommandRouter.analyze_command("సమయం ఎంత")["action"] == "get_time"
    assert CommandRouter.analyze_command("समय क्या है")["action"] == "get_time"

    # Mixed video search
    vs = CommandRouter.analyze_command("youtube lo python tutorials chupinchu")
    assert vs["category"] == CommandCategory.WEB_SEARCH
    assert vs["action"] == "search_videos"
    assert "python" in vs["target"].lower()

    # Multilingual Safe AST Math
    m1 = CommandRouter.analyze_command("calculate 25 times 15")
    assert m1["category"] == CommandCategory.CALCULATION
    assert m1["data"]["result"] == 375

    m2 = CommandRouter.analyze_command("25 guna 15 kitna hoga")
    assert m2["category"] == CommandCategory.CALCULATION
    assert m2["data"]["result"] == 375

    # Unsafe URL rejected
    bad_url = CommandRouter.analyze_command("open javascript:alert(1)")
    assert bad_url["status"] == ActionState.FAILED

    # LLM structured intent allowlist blocks unsafe commands
    assert CommandRouter.validate_structured_intent(
        {"intent": "launch_desktop_app", "parameters": {"app": "powershell"}}, "en"
    ) is None
    assert CommandRouter.validate_structured_intent(
        {"intent": "open_website", "parameters": {"url": "javascript:alert(1)"}}, "en"
    ) is None


def test_api_key_vault_isolation_rotation_and_no_secret_leaks(client, db_session):
    h1 = _register_and_headers(client, "alice_vault", "alice_vault@example.com")
    h2 = _register_and_headers(client, "bob_vault", "bob_vault@example.com")

    # Add key without live Google call (validate_now=False)
    add_res = client.post("/api/ai/keys", headers=h1, json={
        "api_key": FAKE_KEY_1,
        "label": "Alice Primary",
        "make_active": True,
        "validate_now": False,
    })
    assert add_res.status_code == 201, add_res.text
    body = add_res.json()
    key1_id = body["key"]["id"]
    assert body["key"]["masked_key"] == "AIza••••EFGH"
    assert FAKE_KEY_1 not in json.dumps(body)

    # Verify encrypted at rest in DB
    db_row = db_session.query(UserAPIKey).filter(UserAPIKey.id == key1_id).first()
    assert db_row is not None
    assert FAKE_KEY_1 not in db_row.encrypted_key

    # Verify user isolation (Bob cannot see, activate, rotate, or delete Alice's key)
    bob_list = client.get("/api/ai/keys", headers=h2).json()["keys"]
    assert len(bob_list) == 0
    assert client.post(f"/api/ai/keys/{key1_id}/activate", headers=h2).status_code == 400
    assert client.delete(f"/api/ai/keys/{key1_id}", headers=h2).status_code == 404

    # Authorized rotation: revokes key 1 and activates key 2
    rot_res = client.post(f"/api/ai/keys/{key1_id}/rotate", headers=h1, json={
        "new_api_key": FAKE_KEY_2,
        "new_label": "Alice Rotated",
        "validate_now": False,
    })
    assert rot_res.status_code == 200, rot_res.text
    assert FAKE_KEY_2 not in json.dumps(rot_res.json())
    new_key_id = rot_res.json()["key"]["id"]

    keys_after = client.get("/api/ai/keys", headers=h1).json()["keys"]
    by_id = {k["id"]: k for k in keys_after}
    assert by_id[key1_id]["is_revoked"] is True
    assert by_id[key1_id]["is_active"] is False
    assert by_id[new_key_id]["is_active"] is True

    # Ensure audit logs never contain plaintext API keys
    audits = db_session.query(AuditLog).all()
    for a in audits:
        assert FAKE_KEY_1 not in (a.details or "")
        assert FAKE_KEY_2 not in (a.details or "")


def test_missing_key_returns_honest_failure_not_fabricated_ai(client):
    h = _register_and_headers(client, "nokey_user", "nokey@example.com")
    # Ensure local actions work WITHOUT API key
    local_res = client.post("/api/ai/chat", headers=h, json={"message": "calculate 12 * 12"})
    assert local_res.status_code == 200
    local_data = local_res.json()
    assert local_data["status"] == "SUCCESS"
    assert local_data["action_data"]["result"] == 144

    # Real task creation persists in DB without API key
    task_res = client.post("/api/ai/chat", headers=h, json={"message": "add task Review Gemini SDK"})
    assert task_res.status_code == 200
    assert task_res.json()["action_data"]["persisted_backend"] is True

    # Conversational AI query without key MUST report API_KEY_MISSING (no fake AI reply!)
    chat_res = client.post("/api/ai/chat", headers=h, json={"message": "Explain quantum entanglement in Telugu"})
    assert chat_res.status_code == 200
    data = chat_res.json()
    assert data["status"] == "FAILED"
    assert data["error_code"] == "API_KEY_MISSING"
    assert data["needs_api_key"] is True
    assert data["is_live_ai"] is False


def test_gemini_sdk_multilingual_context_and_error_handling(client, db_session):
    h = _register_and_headers(client, "sdk_user", "sdk_user@example.com")
    # Store two authorized keys to verify NO silent limit-bypass rotation occurs on 429
    k1 = client.post("/api/ai/keys", headers=h, json={
        "api_key": FAKE_KEY_1, "label": "Key 1", "make_active": True, "validate_now": False
    }).json()["key"]["id"]
    client.post("/api/ai/keys", headers=h, json={
        "api_key": FAKE_KEY_2, "label": "Key 2", "make_active": False, "validate_now": False
    })

    # 1. Mock successful multilingual Gemini SDK response with structured JSON
    fake_resp = SimpleNamespace(
        text=json.dumps({
            "detected_language": "tinglish",
            "intent": "none",
            "parameters": {},
            "reply": "Avunu Sir, meere mundu Python gurinchi adigaru.",
        }),
        usage_metadata=SimpleNamespace(prompt_token_count=42, candidates_token_count=18, total_token_count=60),
    )
    mock_generate = AsyncMock(return_value=fake_resp)
    mock_client = MagicMock()
    mock_client.aio.models.generate_content = mock_generate

    with patch("app.services.ai_service.genai.Client", return_value=mock_client) as client_ctor:
        r1 = client.post("/api/ai/chat", headers=h, json={"message": "Remember I am learning Python"})
        assert r1.status_code == 200
        convo_id = r1.json()["conversation_id"]
        assert r1.json()["is_live_ai"] is True
        assert client_ctor.call_args.kwargs["api_key"] == FAKE_KEY_1

        # Second turn switches to Tinglish and checks conversation context is sent to Gemini!
        r2 = client.post("/api/ai/chat", headers=h, json={
            "message": "nenu em nerchukuntunnanu cheppu?",
            "conversation_id": convo_id,
        })
        assert r2.status_code == 200
        assert r2.json()["detected_language"] == "tinglish"
        assert r2.json()["status"] == "SUCCESS"
        passed_contents = mock_generate.call_args.kwargs["contents"]
        assert len(passed_contents) >= 3  # prior user + prior model + latest tinglish turn

    # Verify quota usage counters updated honestly
    q = client.get("/api/ai/quota", headers=h).json()
    assert q["summary"]["requests_total"] == 2
    assert q["summary"]["tokens_total"] == 120

    # 2. Mock HTTP 429 QUOTA_EXHAUSTED — MUST fail honestly and NOT rotate silently to Key 2
    err_429 = Exception("429 RESOURCE_EXHAUSTED: quota exceeded")
    mock_client_429 = MagicMock()
    mock_client_429.aio.models.generate_content = AsyncMock(side_effect=err_429)
    with patch("app.services.ai_service.genai.Client", return_value=mock_client_429):
        r429 = client.post("/api/ai/chat", headers=h, json={"message": "Tell me a story"})
        d429 = r429.json()
        assert d429["status"] == "FAILED"
        assert d429["error_code"] == "QUOTA_EXHAUSTED"
        assert d429["is_live_ai"] is False
    row1 = db_session.query(UserAPIKey).filter(UserAPIKey.id == k1).first()
    assert row1.status == "QUOTA_EXHAUSTED"
    assert row1.is_active is True  # Did NOT silently hop to Key 2!

    # 3. Mock HTTP 404 MODEL_UNAVAILABLE
    mock_client_404 = MagicMock()
    mock_client_404.aio.models.generate_content = AsyncMock(side_effect=Exception("404 NOT_FOUND: model not found"))
    with patch("app.services.ai_service.genai.Client", return_value=mock_client_404):
        r404 = client.post("/api/ai/chat", headers=h, json={"message": "Hello there friend", "model": "gemini-nonexistent"})
        assert r404.json()["error_code"] == "MODEL_UNAVAILABLE"

    # 4. Mock HTTP 401 INVALID_API_KEY
    mock_client_401 = MagicMock()
    mock_client_401.aio.models.generate_content = AsyncMock(side_effect=Exception("401 API_KEY_INVALID"))
    with patch("app.services.ai_service.genai.Client", return_value=mock_client_401):
        r401 = client.post("/api/ai/chat", headers=h, json={"message": "Explain gravity"})
        assert r401.json()["error_code"] == "INVALID_API_KEY"
        assert r401.json()["needs_api_key"] is True

    # 5. Mock Network Failure
    mock_client_net = MagicMock()
    mock_client_net.aio.models.generate_content = AsyncMock(side_effect=Exception("Connection timed out"))
    with patch("app.services.ai_service.genai.Client", return_value=mock_client_net):
        rnet = client.post("/api/ai/chat", headers=h, json={"message": "Explain relativity"})
        assert rnet.json()["error_code"] == "NETWORK_ERROR"


def test_models_and_language_detect_endpoints(client):
    m = client.get("/api/ai/models")
    assert m.status_code == 200
    ids = [x["id"] for x in m.json()["models"]]
    assert "gemini-2.5-flash" in ids
    assert "gemini-2.5-pro" in ids

    ld = client.post("/api/ai/detect-language", json={"text": "namaskaram jarvis ela unnaru"})
    assert ld.status_code == 200
    assert ld.json()["code"] == "tinglish"


def test_profile_export_and_settings_persistence(client):
    h = _register_and_headers(client, "export_user", "export_user@example.com")
    client.post("/api/ai/keys", headers=h, json={
        "api_key": FAKE_KEY_1,
        "label": "Secret Key",
        "make_active": True,
        "validate_now": False,
    })

    upd = client.put("/api/profile/settings", headers=h, json={
        "ai_model": "gemini-2.5-pro",
        "preferred_language": "tinglish",
    })
    assert upd.status_code == 200
    assert upd.json()["ai_model"] == "gemini-2.5-pro"
    assert upd.json()["preferred_language"] == "tinglish"

    status_res = client.get("/api/ai/status", headers=h)
    assert status_res.status_code == 200
    assert status_res.json()["selected_model"] == "gemini-2.5-pro"
    assert status_res.json()["preferred_language"] == "tinglish"
    assert FAKE_KEY_1 not in json.dumps(status_res.json())

    exp = client.get("/api/profile/export", headers=h)
    assert exp.status_code == 200
    exp_json = exp.json()
    assert exp_json["settings"]["ai_model"] == "gemini-2.5-pro"
    assert exp_json["settings"]["preferred_language"] == "tinglish"
    assert exp_json["settings"]["api_keys_exported"] is False
    assert FAKE_KEY_1 not in json.dumps(exp_json)


def test_validate_endpoint_and_structured_intent_execution(client, db_session):
    h = _register_and_headers(client, "intent_user", "intent_user@example.com")
    key_id = client.post("/api/ai/keys", headers=h, json={
        "api_key": FAKE_KEY_1,
        "label": "Primary",
        "make_active": True,
        "validate_now": False,
    }).json()["key"]["id"]

    # Mock official SDK models.list() for validation
    fake_models = [
        SimpleNamespace(name="models/gemini-2.5-flash", display_name="Gemini 2.5 Flash", supported_actions=["generateContent"]),
        SimpleNamespace(name="models/gemini-2.5-pro", display_name="Gemini 2.5 Pro", supported_actions=["generateContent"]),
    ]
    mock_val_client = MagicMock()
    mock_val_client.models.list.return_value = fake_models
    with patch("app.services.ai_service.genai.Client", return_value=mock_val_client):
        v_res = client.post("/api/ai/keys/validate", headers=h, json={"key_id": key_id, "model": "gemini-2.5-flash"})
        assert v_res.status_code == 200
        assert v_res.json()["valid"] is True
        assert v_res.json()["key"]["status"] == "VALID"

        m_res = client.get("/api/ai/models", headers=h)
        assert m_res.status_code == 200
        assert m_res.json()["live_fetched"] is True

    # Mock indirect Hinglish reminder -> real DB task created
    task_llm_resp = SimpleNamespace(
        text=json.dumps({
            "detected_language": "hinglish",
            "intent": "create_task",
            "parameters": {"title": "Send project report at 9 AM", "priority": "HIGH"},
            "reply": "Bilkul Sir, maine aapka task add kar diya hai.",
        }),
        usage_metadata=SimpleNamespace(prompt_token_count=30, candidates_token_count=20, total_token_count=50),
    )
    mock_task_client = MagicMock()
    mock_task_client.aio.models.generate_content = AsyncMock(return_value=task_llm_resp)
    with patch("app.services.ai_service.genai.Client", return_value=mock_task_client):
        res = client.post("/api/ai/chat", headers=h, json={"message": "kal subah 9 baje report bhejne ka yaad dilana bhai"})
        assert res.status_code == 200
        body = res.json()
        assert body["category"] == "TASK_MANAGEMENT"
        assert body["action"] == "create_task"
        assert body["status"] == "SUCCESS"
        assert body["action_data"]["persisted_backend"] is True
        assert db_session.query(Task).filter(Task.title == "Send project report at 9 AM").first() is not None

    # Mock unsafe LLM-proposed executable -> blocked by allowlist
    unsafe_llm_resp = SimpleNamespace(
        text=json.dumps({
            "detected_language": "en",
            "intent": "launch_desktop_app",
            "parameters": {"app": "cmd.exe"},
            "reply": "Launching command prompt.",
        }),
        usage_metadata=SimpleNamespace(prompt_token_count=10, candidates_token_count=10, total_token_count=20),
    )
    mock_unsafe_client = MagicMock()
    mock_unsafe_client.aio.models.generate_content = AsyncMock(return_value=unsafe_llm_resp)
    with patch("app.services.ai_service.genai.Client", return_value=mock_unsafe_client):
        res_safe = client.post("/api/ai/chat", headers=h, json={"message": "run system command shell"})
        assert res_safe.status_code == 200
        assert res_safe.json()["action"] == "conversational_ai"  # NOT launch_desktop_app!


def test_real_system_diagnostic_no_fake_metrics(client):
    h = _register_and_headers(client, "diag_user", "diag_user@example.com")
    res = client.post("/api/ai/chat", headers=h, json={"message": "run diagnostic scan"})
    assert res.status_code == 200
    data = res.json()
    assert data["category"] == "SYSTEM_ACTION"
    assert data["status"] == "SUCCESS"
    assert "uptime_seconds" in data["action_data"]
    assert data["action_data"]["database"] == "CONNECTED"
    assert "14/14 Active" not in data["response"]


def test_message_metadata_persisted_across_reload(client):
    h = _register_and_headers(client, "meta_user", "meta_user@example.com")

    # 1. Local Tinglish command persists metadata onto Message rows
    r_local = client.post("/api/ai/chat", headers=h, json={"message": "time entha"})
    assert r_local.status_code == 200
    convo_id = r_local.json()["conversation_id"]

    # 2. Conversational query without key persists error_code so Configure button works after reload
    r_err = client.post("/api/ai/chat", headers=h, json={
        "message": "Explain gravity in Telugu",
        "conversation_id": convo_id,
    })
    assert r_err.status_code == 200
    assert r_err.json()["error_code"] == "API_KEY_MISSING"

    # Fetch persisted conversation as after a full browser refresh
    convo_res = client.get(f"/api/conversations/{convo_id}", headers=h)
    assert convo_res.status_code == 200
    msgs = convo_res.json()["messages"]
    assert len(msgs) == 4

    user_1, asst_1, user_2, asst_2 = msgs
    assert user_1["detected_language"] == "tinglish"
    assert asst_1["detected_language"] == "tinglish"
    assert asst_1["model"] == "JARVIS-Action-Engine"
    assert asst_1["category"] == "LOCAL_COMMAND"
    assert asst_1["action"] == "get_time"
    assert asst_1["status"] == "SUCCESS"
    assert asst_1["error_code"] is None

    assert asst_2["status"] == "FAILED"
    assert asst_2["error_code"] == "API_KEY_MISSING"
    assert asst_2["category"] == "AI_CONVERSATION"


def test_real_gemini_sdk_streaming_and_honest_missing_key(client, db_session):
    h = _register_and_headers(client, "stream_user", "stream_user@example.com")

    # 1. Without API key, /api/ai/stream emits an honest API_KEY_MISSING event and persists error_code
    res_missing = client.post("/api/ai/stream", headers=h, json={"message": "Explain black holes"})
    assert res_missing.status_code == 200
    events_missing = [
        json.loads(line[6:])
        for line in res_missing.text.splitlines()
        if line.startswith("data: ") and line != "data: [DONE]"
    ]
    assert len(events_missing) == 1
    assert events_missing[0]["error_code"] == "API_KEY_MISSING"
    assert events_missing[0]["needs_api_key"] is True
    assert events_missing[0]["is_final"] is True

    # 2. With an authorized key, /api/ai/stream yields real SDK stream chunks & tracks usage
    client.post("/api/ai/keys", headers=h, json={
        "api_key": FAKE_KEY_1,
        "label": "Stream Key",
        "make_active": True,
        "validate_now": False,
    })

    async def _fake_stream():
        yield SimpleNamespace(text="Namaskaram ", usage_metadata=None)
        yield SimpleNamespace(text="Sir, ", usage_metadata=None)
        yield SimpleNamespace(
            text="stream active.",
            usage_metadata=SimpleNamespace(prompt_token_count=15, candidates_token_count=10, total_token_count=25),
        )

    mock_stream_client = MagicMock()
    mock_stream_client.aio.models.generate_content_stream = AsyncMock(return_value=_fake_stream())

    with patch("app.services.ai_service.genai.Client", return_value=mock_stream_client):
        res_ok = client.post("/api/ai/stream", headers=h, json={"message": "namaskaram jarvis"})
        assert res_ok.status_code == 200
        events = [
            json.loads(line[6:])
            for line in res_ok.text.splitlines()
            if line.startswith("data: ") and line != "data: [DONE]"
        ]
        chunks = [e["chunk"] for e in events if e.get("chunk")]
        assert "".join(chunks) == "Namaskaram Sir, stream active."
        final_ev = events[-1]
        assert final_ev["is_final"] is True
        assert final_ev["status"] == "SUCCESS"
        assert final_ev["is_live_ai"] is True
        assert final_ev["usage"]["total_tokens"] == 25
        convo_id = final_ev["conversation_id"]

    # Confirm persisted assistant message holds full streamed text & metadata
    convo = client.get(f"/api/conversations/{convo_id}", headers=h).json()
    assert len(convo["messages"]) == 2
    assert convo["messages"][1]["content"] == "Namaskaram Sir, stream active."
    assert convo["messages"][1]["status"] == "SUCCESS"
    assert convo["messages"][1]["model"] == "gemini-2.5-flash"

    quota = client.get("/api/ai/quota", headers=h).json()
    assert quota["summary"]["requests_total"] == 1
    assert quota["summary"]["tokens_total"] == 25


