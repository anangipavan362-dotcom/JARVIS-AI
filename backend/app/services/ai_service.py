import json
import logging
import os
import platform
import time
from typing import List, Dict, Any, Optional, Tuple, AsyncGenerator

from google import genai
from google.genai import types
from google.genai import errors as genai_errors
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Task
from app.services.action_engine import CommandRouter, CommandCategory, ActionState
from app.services.key_vault import key_vault, redact_secrets
from app.services.language_service import (
    detect_language,
    get_language_prompt_instruction,
    localize_error_message,
)
from app.services.weather_service import weather_service

logger = logging.getLogger("jarvis.ai_service")

PROCESS_START_TIME = time.time()

# Configurable catalog of officially supported Google Gemini models
SUPPORTED_GEMINI_MODELS: List[Dict[str, Any]] = [
    {
        "id": "gemini-2.5-flash",
        "name": "Gemini 2.5 Flash",
        "description": "Balanced speed, reasoning, and strong multilingual understanding (Telugu, Hindi, Tamil, Kannada, Malayalam, Tinglish, Hinglish).",
        "recommended": True,
        "tier": "standard",
    },
    {
        "id": "gemini-2.5-pro",
        "name": "Gemini 2.5 Pro",
        "description": "Highest reasoning depth for complex coding, analysis, translation, and multi-turn planning.",
        "recommended": False,
        "tier": "pro",
    },
    {
        "id": "gemini-2.5-flash-lite",
        "name": "Gemini 2.5 Flash-Lite",
        "description": "Ultra-fast, lowest-cost responses for quick multilingual commands and high-frequency use.",
        "recommended": False,
        "tier": "lite",
    },
    {
        "id": "gemini-2.0-flash",
        "name": "Gemini 2.0 Flash",
        "description": "Widely compatible fast multimodal model (use if newer models are unavailable on your key).",
        "recommended": False,
        "tier": "legacy",
    },
]

JARVIS_BASE_SYSTEM_PROMPT = """You are J.A.R.V.I.S. (Just A Rather Very Intelligent System), an intelligent personal multilingual AI assistant.
Core behavior:
- Calm, intelligent, respectful, natural, and concise. Avoid robotic cliches or filler.
- Address the user naturally and respectfully (e.g., 'Sir' or their preferred style).
- Maintain FULL conversation context seamlessly even when the user switches languages across turns (e.g., English -> Tinglish -> Telugu -> Hindi -> Hinglish).
- Never claim you executed a real-world action (opening apps, sending emails, deleting files, etc.) unless it is strictly represented by a validated structured intent in your JSON response.
- Never reveal, invent, or request API keys in chat messages.
- If asked for live facts you do not have access to, state that honestly instead of fabricating facts.

Structured Multilingual Intent Extraction:
Return ONLY a valid JSON object matching this exact schema:
{
  "detected_language": "en|te|hi|ta|kn|ml|tinglish|hinglish|...",
  "intent": "none|open_website|search_web|search_videos|search_images|calculate|launch_desktop_app|create_task|get_time|get_date",
  "parameters": {},
  "reply": "Your natural response in the EXACT same language/script as the user's latest message"
}

Rules for `intent` and `parameters`:
- Use `intent: "none"` for normal Q&A, explanations, translations, writing, coding, and general chat.
- Use `intent: "open_website"` with `{"site": "youtube|google|gmail|github|chatgpt|facebook|instagram|linkedin|twitter|reddit|wikipedia|spotify|netflix"}` or `{"url": "https://..."}` ONLY when the user genuinely wants to open a site.
- Use `intent: "search_web"`, `"search_videos"`, or `"search_images"` with `{"query": "..."}` when the user wants to search Google/YouTube/Images.
- Use `intent: "calculate"` with `{"expression": "25 * 15"}` (safe arithmetic only) when the user asks for a math calculation.
- Use `intent: "launch_desktop_app"` with `{"app": "notepad|calculator|file explorer|settings|task manager|vscode"}` ONLY for supported Windows apps.
- Use `intent: "create_task"` with `{"title": "...", "priority": "LOW|MEDIUM|HIGH|URGENT"}` when the user asks to add a task or reminder.
- Use `intent: "get_time"` or `"get_date"` when asking for the current time or date.
- For `translation` requests, use `intent: "none"` and write the accurate translation in `reply`.
"""

PERSONALITY_NOTES = {
    "jarvis": "Tone: intelligent, poised, subtly witty, respectful (JARVIS style).",
    "friday": "Tone: direct, crisp, tactical, efficient (F.R.I.D.A.Y. style).",
    "academic": "Tone: formal, analytical, precise, structured (scientific/technical style).",
}

LENGTH_NOTES = {
    "concise": "Length: brief and crisp (1-3 sentences unless detailed output is explicitly requested).",
    "adaptive": "Length: match question complexity naturally.",
    "exhaustive": "Length: thorough, well-structured, comprehensive.",
}


def classify_gemini_error(exc: Exception) -> Tuple[str, str]:
    """
    Map official google-genai SDK exceptions and HTTP statuses to honest error codes.
    Always redacts any secret material.
    """
    raw_msg = redact_secrets(str(exc))
    low = raw_msg.lower()

    status_code = getattr(exc, "code", None) or getattr(exc, "status_code", None)

    if status_code in (401, 403) or "api_key_invalid" in low or "api key not valid" in low or "invalid api key" in low or "permission_denied" in low:
        return "INVALID_API_KEY", "API key was rejected by Google."

    if status_code == 429 or "resource_exhausted" in low or "quota" in low or "rate limit" in low or "too many requests" in low:
        return "QUOTA_EXHAUSTED", "Provider quota or rate limit exceeded."

    if status_code == 404 or "not_found" in low or "model" in low and ("not found" in low or "not supported" in low):
        return "MODEL_UNAVAILABLE", f"Model not found or unavailable: {raw_msg[:180]}"

    if any(w in low for w in ["connect", "timeout", "timed out", "network", "dns", "getaddrinfo", "unreachable", "ssl"]):
        return "NETWORK_ERROR", "Network connection to Google Gemini failed."

    return "PROVIDER_ERROR", raw_msg[:220]


def _extract_json_object(text: str) -> Optional[Dict[str, Any]]:
    if not text:
        return None
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(cleaned[start : end + 1])
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            return None
    return None


class AIService:
    def __init__(self):
        self.default_model = settings.GEMINI_MODEL or "gemini-2.5-flash"
        try:
            self.default_temperature = float(settings.AI_TEMPERATURE)
        except Exception:
            self.default_temperature = 0.7

    def get_supported_models(self, api_key: Optional[str] = None) -> Dict[str, Any]:
        """Return curated models and, if an authorized key is provided, live supported models."""
        models = list(SUPPORTED_GEMINI_MODELS)
        live_fetched = False
        live_error = None

        if api_key and api_key.strip():
            try:
                client = genai.Client(api_key=api_key.strip())
                live_list = []
                for m in client.models.list():
                    name = getattr(m, "name", "") or ""
                    clean_id = name.replace("models/", "")
                    actions = getattr(m, "supported_actions", None) or []
                    if clean_id.startswith("gemini") and (not actions or "generateContent" in actions):
                        live_list.append({
                            "id": clean_id,
                            "name": getattr(m, "display_name", None) or clean_id,
                            "description": getattr(m, "description", None) or "Live Google Gemini model available to your key.",
                            "recommended": clean_id == "gemini-2.5-flash",
                            "tier": "live",
                        })
                if live_list:
                    # Merge curated order first, then any additional live models
                    curated_ids = {m["id"] for m in SUPPORTED_GEMINI_MODELS}
                    live_ids = {m["id"] for m in live_list}
                    merged = [m for m in SUPPORTED_GEMINI_MODELS if m["id"] in live_ids]
                    merged.extend([m for m in live_list if m["id"] not in curated_ids])
                    models = merged
                    live_fetched = True
            except Exception as exc:
                err_code, err_msg = classify_gemini_error(exc)
                live_error = {"code": err_code, "message": err_msg}

        return {
            "models": models,
            "default_model": self.default_model,
            "live_fetched": live_fetched,
            "live_error": live_error,
        }

    def validate_api_key(self, api_key: str, model: Optional[str] = None) -> Dict[str, Any]:
        """Validate an authorized Gemini API key using the official google-genai SDK."""
        cleaned = (api_key or "").strip()
        if not cleaned or len(cleaned) < 20:
            return {
                "valid": False,
                "status": "INVALID",
                "error_code": "INVALID_API_KEY",
                "message": "API key format is invalid or too short.",
                "available_models": [],
            }

        target_model = (model or self.default_model).strip()
        try:
            client = genai.Client(api_key=cleaned)
            available = []
            for m in client.models.list():
                name = (getattr(m, "name", "") or "").replace("models/", "")
                if name.startswith("gemini"):
                    available.append(name)
                if len(available) >= 30:
                    break

            model_available = (not available) or (target_model in available)
            if not model_available:
                return {
                    "valid": True,
                    "status": "VALID",
                    "error_code": "MODEL_UNAVAILABLE",
                    "message": f"Key is valid, but model '{target_model}' was not listed for this key.",
                    "available_models": available,
                }

            return {
                "valid": True,
                "status": "VALID",
                "error_code": None,
                "message": f"Gemini API key verified successfully via official SDK ({len(available)} Gemini models accessible).",
                "available_models": available,
            }
        except (genai_errors.APIError, Exception) as exc:
            err_code, err_msg = classify_gemini_error(exc)
            db_status = err_code if err_code in ("INVALID_API_KEY", "QUOTA_EXHAUSTED", "NETWORK_ERROR") else "INVALID"
            if db_status == "INVALID_API_KEY":
                db_status = "INVALID"
            return {
                "valid": False,
                "status": db_status,
                "error_code": err_code,
                "message": err_msg,
                "available_models": [],
            }

    async def _build_real_diagnostic(self, db: Optional[Session], user_id: Optional[int], lang_code: str) -> Dict[str, Any]:
        """Return actual server/runtime diagnostics instead of fabricated numbers."""
        uptime_s = int(time.time() - PROCESS_START_TIME)
        db_ok = False
        if db is not None:
            try:
                db.execute(Task.__table__.select().limit(1))
                db_ok = True
            except Exception:
                db_ok = False

        mem_mb = None
        cpu_pct = None
        try:
            import psutil
            proc = psutil.Process(os.getpid())
            mem_mb = round(proc.memory_info().rss / (1024 * 1024), 1)
            cpu_pct = round(proc.cpu_percent(interval=None), 1)
        except Exception:
            pass

        _, key_row, key_source = key_vault.get_active_key(db, user_id)
        ai_state = f"CONFIGURED ({key_source})" if key_source in ("user_vault", "server_env") else "KEY_MISSING"

        data = {
            "platform": f"{platform.system()} {platform.release()}",
            "uptime_seconds": uptime_s,
            "database": "CONNECTED" if db_ok else "UNAVAILABLE",
            "ai_core": ai_state,
            "cpu_percent": f"{cpu_pct}%" if cpu_pct is not None else "N/A (psutil not installed)",
            "memory_mb": f"{mem_mb} MB" if mem_mb is not None else "N/A",
            "key_status": key_row.status if key_row else ("ENV_CONFIGURED" if key_source == "server_env" else "MISSING"),
        }
        spoken = (
            f"System diagnostics complete. Platform: {data['platform']}, "
            f"Database: {data['database']}, AI Core: {data['ai_core']}, "
            f"Uptime: {uptime_s}s"
            + (f", Memory: {data['memory_mb']}." if mem_mb is not None else ".")
        )
        return {"spoken_response": spoken, "data": data, "status": ActionState.SUCCESS}

    async def _handle_task_creation(
        self,
        db: Optional[Session],
        user_id: Optional[int],
        title: str,
        priority: str,
        lang_code: str,
        default_reply: str,
    ) -> Dict[str, Any]:
        """Persist a real Task record when authenticated; report honestly otherwise."""
        if db is None or user_id is None:
            return {
                "spoken_response": default_reply + " (Sign in to save tasks to your backend database.)",
                "status": ActionState.SUCCESS,
                "data": {"title": title, "priority": priority, "persisted_backend": False},
            }
        try:
            task = Task(
                user_id=user_id,
                title=title[:250],
                priority=priority if priority in ("LOW", "MEDIUM", "HIGH", "URGENT") else "MEDIUM",
                category="Voice/Chat",
                completed=False,
            )
            db.add(task)
            db.commit()
            db.refresh(task)
            return {
                "spoken_response": default_reply,
                "status": ActionState.SUCCESS,
                "data": {"id": task.id, "title": task.title, "priority": task.priority, "persisted_backend": True},
            }
        except Exception as exc:
            db.rollback()
            return {
                "spoken_response": f"Failed to save task to the database: {redact_secrets(str(exc))}",
                "status": ActionState.FAILED,
                "data": {"error": redact_secrets(str(exc))},
            }

    async def generate_response(
        self,
        message: str,
        history: List[Dict[str, str]],
        memories: Optional[List[Dict[str, str]]] = None,
        personality: str = "jarvis",
        response_length: str = "adaptive",
        preferred_language: str = "auto",
        model: Optional[str] = None,
        db: Optional[Session] = None,
        user_id: Optional[int] = None,
        context_window: int = 12,
    ) -> Dict[str, Any]:
        """
        Real multilingual command router + official Google Gemini SDK engine.
        - Executes deterministic local/browser/math/task/weather actions immediately without Gemini.
        - For AI_CONVERSATION (and indirect multilingual commands), calls official google-genai SDK
          with full cross-language conversation history and strict structured intent extraction.
        - Never fabricates AI responses or action successes on error.
        """
        selected_model = (model or self.default_model or "gemini-2.5-flash").strip()
        lang_info = detect_language(message, preferred_language=preferred_language or "auto")
        lang_code = lang_info["code"]

        def base_meta() -> Dict[str, Any]:
            return {
                "detected_language": lang_info["code"],
                "detected_language_name": lang_info["name"],
                "speech_locale": lang_info["speech_locale"],
                "code_mixed": bool(lang_info.get("code_mixed")),
            }

        # Step 1: Deterministic Multilingual Action Engine (works without API key!)
        action_contract = CommandRouter.analyze_command(message, preferred_language=preferred_language or "auto")
        cat = action_contract["category"]

        if cat != CommandCategory.AI_CONVERSATION:
            action_name = action_contract["action"]
            data = action_contract.get("data") or {}
            spoken = action_contract["spoken_response"]
            status_val = action_contract["status"]

            # Real backend execution for system diagnostics
            if action_name == "system_diagnostic":
                diag = await self._build_real_diagnostic(db, user_id, lang_code)
                spoken, data, status_val = diag["spoken_response"], diag["data"], diag["status"]

            # Real backend execution for task creation
            elif action_name == "create_task":
                t_res = await self._handle_task_creation(
                    db, user_id, data.get("title", ""), data.get("priority", "MEDIUM"), lang_code, spoken
                )
                spoken, data, status_val = t_res["spoken_response"], t_res["data"], t_res["status"]

            # Real backend execution for weather retrieval
            elif action_name == "get_weather":
                city = data.get("city") or "Hyderabad"
                try:
                    w = await weather_service.get_weather(city=city)
                    is_live = bool(w.get("is_live", False))
                    temp = w.get("temperature")
                    cond = w.get("condition")
                    hum = w.get("humidity")
                    data = w
                    if is_live:
                        spoken = f"Current weather in {w.get('city', city)}: {temp}°C, {cond}, humidity {hum}%."
                        status_val = ActionState.SUCCESS
                    else:
                        spoken = f"Live weather API could not be reached for {city}. Showing fallback notice; check the Weather tab."
                        status_val = ActionState.FAILED
                except Exception as exc:
                    spoken = f"Unable to retrieve live weather telemetry for {city}: {redact_secrets(str(exc))}"
                    status_val = ActionState.FAILED
                    data = {"city": city, "error": redact_secrets(str(exc))}

            return {
                "response": spoken,
                "is_demo": False,
                "is_live_ai": False,
                "model": "JARVIS-Action-Engine",
                "category": cat.value,
                "action": action_name,
                "status": status_val.value if isinstance(status_val, ActionState) else str(status_val),
                "target": action_contract.get("target"),
                "action_data": data,
                "error_code": None,
                "needs_api_key": False,
                "usage": None,
                **base_meta(),
            }

        # Step 2: Resolve active authorized Gemini API key (user vault -> server env)
        api_key, key_row, key_source = key_vault.get_active_key(db, user_id)
        if not api_key:
            err_code = "INVALID_API_KEY" if key_source == "user_vault_corrupted" else "API_KEY_MISSING"
            return {
                "response": localize_error_message(err_code, lang_code),
                "is_demo": True,
                "is_live_ai": False,
                "model": selected_model,
                "category": CommandCategory.AI_CONVERSATION.value,
                "action": "conversational_ai",
                "status": ActionState.FAILED.value,
                "target": None,
                "action_data": {"query": message, "key_source": key_source},
                "error_code": err_code,
                "needs_api_key": True,
                "usage": None,
                **base_meta(),
            }

        # Step 3: Build multilingual prompt & cross-language history
        memory_context = ""
        if memories:
            memory_context = "\nStored User Memories & Preferences:\n" + "\n".join(
                [f"- {m.get('key', 'Note')}: {m.get('value', '')}" for m in memories[:20]]
            )

        lang_instruction = get_language_prompt_instruction(lang_info)
        personality_note = PERSONALITY_NOTES.get(personality, PERSONALITY_NOTES["jarvis"])
        length_note = LENGTH_NOTES.get(response_length, LENGTH_NOTES["adaptive"])

        system_instruction = (
            f"{JARVIS_BASE_SYSTEM_PROMPT}\n"
            f"{personality_note}\n"
            f"{length_note}\n"
            f"Language Directive: {lang_instruction}\n"
            f"{memory_context}"
        )

        # Build official google-genai Content turns preserving full cross-language thread
        contents: List[types.Content] = []
        max_turns = max(4, min(int(context_window or 12), 24))
        for turn in history[-max_turns:]:
            role = "user" if turn.get("role") == "user" else "model"
            text_part = (turn.get("content") or "").strip()
            if text_part:
                contents.append(types.Content(role=role, parts=[types.Part.from_text(text=text_part)]))
        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message)]))

        # Step 4: Call official Google Gemini SDK (NO silent bypass / NO fabricated replies)
        try:
            client = genai.Client(api_key=api_key)
            gen_config = types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=self.default_temperature,
                max_output_tokens=settings.MAX_TOKENS,
                response_mime_type="application/json",
            )
            response = await client.aio.models.generate_content(
                model=selected_model,
                contents=contents,
                config=gen_config,
            )

            raw_text = (getattr(response, "text", None) or "").strip()
            usage_meta = getattr(response, "usage_metadata", None)
            prompt_tokens = int(getattr(usage_meta, "prompt_token_count", 0) or 0)
            completion_tokens = int(getattr(usage_meta, "candidates_token_count", 0) or 0)
            total_tokens = int(getattr(usage_meta, "total_token_count", prompt_tokens + completion_tokens) or 0)
            usage_dict = {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total_tokens,
                "key_source": key_source,
            }

            if not raw_text:
                key_vault.record_usage(db, key_row, total_tokens, error_status=None)
                return {
                    "response": "Google Gemini returned an empty response. Please rephrase your question and try again.",
                    "is_demo": False,
                    "is_live_ai": True,
                    "model": selected_model,
                    "category": CommandCategory.AI_CONVERSATION.value,
                    "action": "conversational_ai",
                    "status": ActionState.FAILED.value,
                    "target": None,
                    "action_data": {"query": message},
                    "error_code": "EMPTY_RESPONSE",
                    "needs_api_key": False,
                    "usage": usage_dict,
                    **base_meta(),
                }

            # Record successful real usage on the active key
            key_vault.record_usage(db, key_row, tokens_used=total_tokens)

            # Parse structured JSON (language + optional validated intent + reply)
            parsed = _extract_json_object(raw_text)
            reply_text = raw_text
            if parsed:
                reply_text = str(parsed.get("reply") or "").strip() or raw_text
                llm_lang = str(parsed.get("detected_language") or "").strip().lower()
                if llm_lang and lang_info["code"] == "en" and llm_lang != "en":
                    lang_info["code"] = llm_lang
                    lang_info["name"] = llm_lang.upper()

                # Validate any LLM-extracted executable intent strictly against allowlists
                validated = CommandRouter.validate_structured_intent(parsed, lang_info["code"])
                if validated:
                    v_cat = validated["category"]
                    v_action = validated["action"]
                    v_data = validated["data"]
                    v_status = validated["status"]
                    if v_action == "create_task":
                        t_res = await self._handle_task_creation(
                            db,
                            user_id,
                            v_data.get("title", ""),
                            v_data.get("priority", "MEDIUM"),
                            lang_info["code"],
                            reply_text or validated["default_reply"],
                        )
                        v_data = t_res["data"]
                        v_status = t_res["status"]
                        reply_text = t_res["spoken_response"]

                    return {
                        "response": reply_text or validated["default_reply"],
                        "is_demo": False,
                        "is_live_ai": True,
                        "model": selected_model,
                        "category": v_cat.value,
                        "action": v_action,
                        "status": v_status.value if isinstance(v_status, ActionState) else str(v_status),
                        "target": validated.get("target"),
                        "action_data": v_data,
                        "error_code": None,
                        "needs_api_key": False,
                        "usage": usage_dict,
                        **base_meta(),
                    }

            return {
                "response": reply_text,
                "is_demo": False,
                "is_live_ai": True,
                "model": selected_model,
                "category": CommandCategory.AI_CONVERSATION.value,
                "action": "conversational_ai",
                "status": ActionState.SUCCESS.value,
                "target": None,
                "action_data": {"query": message},
                "error_code": None,
                "needs_api_key": False,
                "usage": usage_dict,
                **base_meta(),
            }

        except (genai_errors.APIError, Exception) as exc:
            err_code, err_detail = classify_gemini_error(exc)
            logger.warning("Gemini API error (%s): %s", err_code, redact_secrets(err_detail))

            vault_err_status = None
            if err_code == "INVALID_API_KEY":
                vault_err_status = "INVALID"
            elif err_code == "QUOTA_EXHAUSTED":
                vault_err_status = "QUOTA_EXHAUSTED"
            elif err_code == "NETWORK_ERROR":
                vault_err_status = "NETWORK_ERROR"

            # Honest tracking: record error on this key — DO NOT bypass provider limits by rotating silently!
            key_vault.record_usage(db, key_row, tokens_used=0, error_status=vault_err_status, error_message=err_detail)

            return {
                "response": localize_error_message(err_code, lang_code, detail=err_detail),
                "is_demo": False,
                "is_live_ai": False,
                "model": selected_model,
                "category": CommandCategory.AI_CONVERSATION.value,
                "action": "conversational_ai",
                "status": ActionState.FAILED.value,
                "target": None,
                "action_data": {"query": message, "error": err_detail},
                "error_code": err_code,
                "needs_api_key": err_code in ("API_KEY_MISSING", "INVALID_API_KEY"),
                "usage": None,
                **base_meta(),
            }

    async def stream_response(
        self,
        message: str,
        history: List[Dict[str, str]],
        memories: Optional[List[Dict[str, str]]] = None,
        personality: str = "jarvis",
        response_length: str = "adaptive",
        preferred_language: str = "auto",
        model: Optional[str] = None,
        db: Optional[Session] = None,
        user_id: Optional[int] = None,
        context_window: int = 12,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Real token-by-token streaming via the official google-genai SDK
        (`client.aio.models.generate_content_stream`).
        Deterministic local actions and honest errors emit a single structured event.
        """
        selected_model = (model or self.default_model or "gemini-2.5-flash").strip()
        lang_info = detect_language(message, preferred_language=preferred_language or "auto")
        lang_code = lang_info["code"]

        def base_meta() -> Dict[str, Any]:
            return {
                "detected_language": lang_info["code"],
                "detected_language_name": lang_info["name"],
                "speech_locale": lang_info["speech_locale"],
                "code_mixed": bool(lang_info.get("code_mixed")),
            }

        # Step 1: Deterministic local/browser/math/task/weather actions run immediately
        action_contract = CommandRouter.analyze_command(message, preferred_language=preferred_language or "auto")
        if action_contract["category"] != CommandCategory.AI_CONVERSATION:
            result = await self.generate_response(
                message=message,
                history=history,
                memories=memories,
                personality=personality,
                response_length=response_length,
                preferred_language=preferred_language,
                model=selected_model,
                db=db,
                user_id=user_id,
                context_window=context_window,
            )
            yield {
                "chunk": result["response"],
                "full_text": result["response"],
                "is_final": True,
                **{k: v for k, v in result.items() if k != "response"},
            }
            return

        # Step 2: Resolve active authorized key
        api_key, key_row, key_source = key_vault.get_active_key(db, user_id)
        if not api_key:
            err_code = "INVALID_API_KEY" if key_source == "user_vault_corrupted" else "API_KEY_MISSING"
            msg = localize_error_message(err_code, lang_code)
            yield {
                "chunk": msg,
                "full_text": msg,
                "is_final": True,
                "is_demo": True,
                "is_live_ai": False,
                "model": selected_model,
                "category": CommandCategory.AI_CONVERSATION.value,
                "action": "conversational_ai",
                "status": ActionState.FAILED.value,
                "target": None,
                "action_data": {"query": message, "key_source": key_source},
                "error_code": err_code,
                "needs_api_key": True,
                "usage": None,
                **base_meta(),
            }
            return

        # Step 3: Build multilingual plain-text streaming prompt (no JSON wrapper during live stream)
        memory_context = ""
        if memories:
            memory_context = "\nStored User Memories & Preferences:\n" + "\n".join(
                [f"- {m.get('key', 'Note')}: {m.get('value', '')}" for m in memories[:20]]
            )

        lang_instruction = get_language_prompt_instruction(lang_info)
        personality_note = PERSONALITY_NOTES.get(personality, PERSONALITY_NOTES["jarvis"])
        length_note = LENGTH_NOTES.get(response_length, LENGTH_NOTES["adaptive"])

        stream_system_instruction = (
            "You are J.A.R.V.I.S. (Just A Rather Very Intelligent System), an intelligent personal multilingual AI assistant.\n"
            "Calm, intelligent, respectful, natural, and concise. Avoid robotic cliches or filler.\n"
            "Maintain FULL conversation context seamlessly even when the user switches languages across turns.\n"
            "Never claim you executed real-world actions unless confirmed by the action engine. Never reveal or ask for API keys.\n"
            f"{personality_note}\n"
            f"{length_note}\n"
            f"Language Directive: {lang_instruction}\n"
            f"Respond directly in plain natural text (no JSON wrapper).{memory_context}"
        )

        contents: List[types.Content] = []
        max_turns = max(4, min(int(context_window or 12), 24))
        for turn in history[-max_turns:]:
            role = "user" if turn.get("role") == "user" else "model"
            text_part = (turn.get("content") or "").strip()
            if text_part:
                contents.append(types.Content(role=role, parts=[types.Part.from_text(text=text_part)]))
        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message)]))

        # Step 4: Real Google Gemini SDK async streaming
        full_chunks: List[str] = []
        prompt_tokens = 0
        completion_tokens = 0
        total_tokens = 0
        try:
            client = genai.Client(api_key=api_key)
            gen_config = types.GenerateContentConfig(
                system_instruction=stream_system_instruction,
                temperature=self.default_temperature,
                max_output_tokens=settings.MAX_TOKENS,
            )
            stream = await client.aio.models.generate_content_stream(
                model=selected_model,
                contents=contents,
                config=gen_config,
            )
            async for part in stream:
                usage_meta = getattr(part, "usage_metadata", None)
                if usage_meta is not None:
                    prompt_tokens = int(getattr(usage_meta, "prompt_token_count", prompt_tokens) or prompt_tokens)
                    completion_tokens = int(getattr(usage_meta, "candidates_token_count", completion_tokens) or completion_tokens)
                    total_tokens = int(getattr(usage_meta, "total_token_count", prompt_tokens + completion_tokens) or total_tokens)
                text_delta = getattr(part, "text", None) or ""
                if text_delta:
                    full_chunks.append(text_delta)
                    yield {
                        "chunk": text_delta,
                        "is_final": False,
                        "is_demo": False,
                        "is_live_ai": True,
                        "model": selected_model,
                        "category": CommandCategory.AI_CONVERSATION.value,
                        "action": "conversational_ai",
                        "status": ActionState.EXECUTING.value,
                        "target": None,
                        "action_data": {"query": message},
                        "error_code": None,
                        "needs_api_key": False,
                        **base_meta(),
                    }

            full_text = "".join(full_chunks).strip()
            usage_dict = {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total_tokens,
                "key_source": key_source,
            }

            if not full_text:
                key_vault.record_usage(db, key_row, total_tokens, error_status=None)
                empty_msg = "Google Gemini returned an empty stream response. Please rephrase your question and try again."
                yield {
                    "chunk": empty_msg,
                    "full_text": empty_msg,
                    "is_final": True,
                    "is_demo": False,
                    "is_live_ai": True,
                    "model": selected_model,
                    "category": CommandCategory.AI_CONVERSATION.value,
                    "action": "conversational_ai",
                    "status": ActionState.FAILED.value,
                    "target": None,
                    "action_data": {"query": message},
                    "error_code": "EMPTY_RESPONSE",
                    "needs_api_key": False,
                    "usage": usage_dict,
                    **base_meta(),
                }
                return

            key_vault.record_usage(db, key_row, tokens_used=total_tokens)
            yield {
                "chunk": "",
                "full_text": full_text,
                "is_final": True,
                "is_demo": False,
                "is_live_ai": True,
                "model": selected_model,
                "category": CommandCategory.AI_CONVERSATION.value,
                "action": "conversational_ai",
                "status": ActionState.SUCCESS.value,
                "target": None,
                "action_data": {"query": message},
                "error_code": None,
                "needs_api_key": False,
                "usage": usage_dict,
                **base_meta(),
            }
        except (genai_errors.APIError, Exception) as exc:
            err_code, err_detail = classify_gemini_error(exc)
            logger.warning("Gemini stream error (%s): %s", err_code, redact_secrets(err_detail))

            vault_err_status = None
            if err_code == "INVALID_API_KEY":
                vault_err_status = "INVALID"
            elif err_code == "QUOTA_EXHAUSTED":
                vault_err_status = "QUOTA_EXHAUSTED"
            elif err_code == "NETWORK_ERROR":
                vault_err_status = "NETWORK_ERROR"

            key_vault.record_usage(db, key_row, tokens_used=0, error_status=vault_err_status, error_message=err_detail)
            err_msg = localize_error_message(err_code, lang_code, detail=err_detail)
            partial = "".join(full_chunks).strip()
            yield {
                "chunk": (f"\n\n{err_msg}" if partial else err_msg),
                "full_text": (f"{partial}\n\n{err_msg}" if partial else err_msg),
                "is_final": True,
                "is_demo": False,
                "is_live_ai": False,
                "model": selected_model,
                "category": CommandCategory.AI_CONVERSATION.value,
                "action": "conversational_ai",
                "status": ActionState.FAILED.value,
                "target": None,
                "action_data": {"query": message, "error": err_detail},
                "error_code": err_code,
                "needs_api_key": err_code in ("API_KEY_MISSING", "INVALID_API_KEY"),
                "usage": None,
                **base_meta(),
            }


ai_service = AIService()
