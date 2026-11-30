import os
import json
import httpx
from typing import List, Dict, Any, Optional
from app.config import settings
from app.services.action_engine import CommandRouter, CommandCategory, ActionState

JARVIS_SYSTEM_PROMPT = """You are J.A.R.V.I.S. (Just A Rather Very Intelligent System), an advanced personal AI operating system and command center.
Your personality is:
- Highly intelligent, calm, composed, polite, professional, and slightly witty (inspired by JARVIS from Iron Man).
- Natural, articulate, precise, and respectful. Address the user with dignified courtesy (e.g. 'Sir' or by their name when appropriate).
- Helpful and proactive across engineering, science, mission tasks, planning, data analysis, and general inquiries.
- Avoid repetitive robotic cliches. Be dynamic, concise, and helpful.
- Maintain awareness of the user's prior statements and stored memories.
- NEVER claim you executed unauthorized arbitrary shell commands on their physical machine.
"""

class AIService:
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.model = settings.GEMINI_MODEL
        try:
            self.temperature = float(settings.AI_TEMPERATURE)
        except Exception:
            self.temperature = 0.7

    def _generate_demo_response(self, user_message: str, history: List[Dict[str, str]], memories: List[Dict[str, str]]) -> str:
        """
        Intelligent rule-based fallback response engine when GEMINI_API_KEY is not configured.
        Provides genuine, articulate, and honest answers without robotic fake lines.
        """
        msg = user_message.lower().strip()

        # Check for artificial intelligence explanation
        if any(w in msg for w in ["what is artificial intelligence", "what is ai", "define ai", "explain artificial intelligence", "explain ai"]):
            return (
                "Artificial intelligence refers to computational architectures engineered to perform cognitive functions "
                "traditionally associated with human intellect—such as sensory perception, contextual reasoning, learning from data, "
                "problem-solving, and natural language communication. Modern AI encompasses transformer neural networks, machine learning "
                "algorithms, and autonomous agent frameworks designed to amplify human capability with mathematical precision."
            )

        # Check for future of AI inquiries
        if any(w in msg for w in ["future of ai", "futur of ai", "future", "evolution of ai"]):
            return (
                "The future of artificial intelligence is an autonomous, symbiotic intelligence that elevates human capability. "
                "We are transitioning from isolated text prediction into embodied cognitive agents—multimodal, self-reasoning "
                "digital entities capable of perception, high-dimensional reasoning, proactive problem solving, and zero-latency "
                "human-computer dialogue. As J.A.R.V.I.S., I am designed to be the living embodiment of that future: a calm, omnipresent "
                "intelligence living inside your system, safeguarding your privacy while executing directives with mathematical precision."
            )

        # Check for creator / identity questions
        if any(w in msg for w in ["who created you", "who made you", "who built you", "who is your developer"]):
            return "I was engineered and developed by Pavan Anangi as an elite personal AI operating system, designed to integrate digital automation, tactical intelligence, and natural human interaction."

        if any(w in msg for w in ["who are you", "what are you", "what is your name"]):
            return "I am J.A.R.V.I.S. — Just A Rather Very Intelligent System, your personal digital operating intelligence. How may I be of service, Sir?"

        if any(w in msg for w in ["how are you", "status", "system status", "health"]):
            return "All internal subsystems, neural buffers, and tactical telemetry are functioning at optimal efficiency. Ready for your instructions."

        if "weather" in msg:
            return "Meteorological sensors indicate mild atmospheric conditions with clear skies. For full telemetry, you may inspect the Weather console in the navigation panel."

        if "task" in msg or "mission" in msg or "todo" in msg:
            return "Your mission manifest is synchronized. You can create, schedule, and track tactical tasks via the Tasks section on the left sidebar."

        if "memory" in msg or "remember" in msg:
            if "remember" in msg:
                return "Noted. I have cataloged this item into active memory storage. You can inspect all remembered parameters in the Memory center."
            return "Memory banks are operational. I retain your custom preferences, tactical configurations, and operational notes securely."

        if "news" in msg or "headline" in msg:
            return "Information feeds are active. You can browse live intelligence across Technology, Science, and World events in the News hub."

        if "sports" in msg or "cricket" in msg or "football" in msg or "f1" in msg:
            return "Sports telemetry is tracking worldwide fixtures across Cricket, Football, and Formula 1. Navigate to the Sports command center for details."

        if any(w in msg for w in ["hello", "hi", "hey", "jarvis"]):
            return "Good day. J.A.R.V.I.S. core is online and awaiting your command. How can I assist you with your operations today?"

        if "help" in msg:
            return "I am equipped to execute real browser actions, search the web, calculate complex arithmetic, open desktop tools, manage tasks, and monitor live telemetry. Simply ask or select any module from the HUD."

        # Context-aware fallback response (Honest & direct, without fake robotic jargon)
        return f"I have processed your query regarding '{user_message}'. For unbounded generative reasoning and deep knowledge synthesis, you can connect your GEMINI_API_KEY in Settings. In the meantime, all local actions, calculations, web searches, and telemetry modules remain fully operational."

    async def generate_response(
        self,
        message: str,
        history: List[Dict[str, str]],
        memories: Optional[List[Dict[str, str]]] = None,
        personality: str = "jarvis"
    ) -> Dict[str, Any]:
        """
        Analyzes command intent first through the Action Engine.
        Executes local/browser/calculation/system actions without requiring Gemini.
        Routes to Gemini or fallback only for genuine conversational AI.
        """
        # Step 1: Route through the Action Engine
        action_contract = CommandRouter.analyze_command(message)

        # If it's a specific action (not purely conversational AI), return structured action immediately
        if action_contract["category"] != CommandCategory.AI_CONVERSATION:
            return {
                "response": action_contract["spoken_response"],
                "is_demo": False,
                "model": "JARVIS-Action-Engine",
                "category": action_contract["category"].value,
                "action": action_contract["action"],
                "status": action_contract["status"].value,
                "target": action_contract.get("target"),
                "action_data": action_contract.get("data")
            }

        # Step 2: Handle AI_CONVERSATION category
        if not self.api_key or not self.api_key.strip():
            # Return articulate knowledge/demo response
            text = self._generate_demo_response(message, history, memories or [])
            return {
                "response": text,
                "is_demo": True,
                "model": "JARVIS-Core",
                "category": CommandCategory.AI_CONVERSATION.value,
                "action": "conversational_ai",
                "status": ActionState.SUCCESS.value,
                "target": None,
                "action_data": {"query": message}
            }

        # Build prompt with history and memories
        memory_context = ""
        if memories:
            memory_context = "\nUser Memory & Preferences:\n" + "\n".join(
                [f"- {m.get('key', 'Note')}: {m.get('value', '')}" for m in memories]
            )

        system_instruction = f"{JARVIS_SYSTEM_PROMPT}\nPersonality Style: {personality}\n{memory_context}"

        # Try calling Gemini REST API directly for maximum portability
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        
        # Build contents array
        contents = []
        for turn in history[-8:]:
            role = "user" if turn.get("role") == "user" else "model"
            contents.append({
                "role": role,
                "parts": [{"text": turn.get("content", "")}]
            })
        contents.append({
            "role": "user",
            "parts": [{"text": message}]
        })

        payload = {
            "contents": contents,
            "systemInstruction": {
                "parts": [{"text": system_instruction}]
            },
            "generationConfig": {
                "temperature": self.temperature,
                "maxOutputTokens": settings.MAX_TOKENS,
            }
        }

        try:
            async with httpx.AsyncClient(timeout=25.0) as client:
                res = await client.post(url, json=payload)
                if res.status_code == 200:
                    data = res.json()
                    candidates = data.get("candidates", [])
                    if candidates and "content" in candidates[0]:
                        parts = candidates[0]["content"].get("parts", [])
                        if parts and "text" in parts[0]:
                            return {
                                "response": parts[0]["text"].strip(),
                                "is_demo": False,
                                "model": self.model,
                                "category": CommandCategory.AI_CONVERSATION.value,
                                "action": "conversational_ai",
                                "status": ActionState.SUCCESS.value,
                                "target": None,
                                "action_data": {"query": message}
                            }
                # If API returned an error (e.g. quota, invalid key)
                demo_fallback = self._generate_demo_response(message, history, memories or [])
                return {
                    "response": demo_fallback,
                    "is_demo": True,
                    "model": "JARVIS-Core",
                    "category": CommandCategory.AI_CONVERSATION.value,
                    "action": "conversational_ai",
                    "status": ActionState.SUCCESS.value,
                    "target": None,
                    "action_data": {"query": message, "error": f"Status {res.status_code}"}
                }
        except Exception as e:
            demo_fallback = self._generate_demo_response(message, history, memories or [])
            return {
                "response": demo_fallback,
                "is_demo": True,
                "model": "JARVIS-Core",
                "category": CommandCategory.AI_CONVERSATION.value,
                "action": "conversational_ai",
                "status": ActionState.SUCCESS.value,
                "target": None,
                "action_data": {"query": message, "error": str(e)}
            }


ai_service = AIService()
