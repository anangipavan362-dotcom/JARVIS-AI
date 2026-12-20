import os
import sys
import threading
import webbrowser
import math
import json
import re
import ast
import operator
import subprocess
import urllib.request
import urllib.parse
from datetime import datetime
import tkinter as tk

import speech_recognition as sr
import pyttsx3


# ============================================================
# J.A.R.V.I.S. V2
# Human-like AI + Voice + Search + Sports + Daily Updates
# ============================================================

APP_NAME = "J.A.R.V.I.S."
HUD_FILE = "jarvis_hud.png"

BG = "black"
CYAN = "#00E5FF"
BLUE = "#008CFF"
GREEN = "#00FF66"
RED = "#FF3030"
ORANGE = "#FF9900"
WHITE = "#E8FFFF"

# Optional AI backend (official google-genai SDK):
# Set your Gemini API key in Windows before starting JARVIS:
#   setx GEMINI_API_KEY "YOUR_KEY"
# Then open a NEW CMD window.
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
# Multilingual speech recognition locale (en-IN handles English, Tinglish & Hinglish; also supports te-IN, hi-IN, ta-IN, kn-IN, ml-IN, en-US)
JARVIS_STT_LANG = os.environ.get("JARVIS_STT_LANG", "en-IN").strip() or "en-IN"
try:
    from google import genai as _genai
    from google.genai import types as _genai_types
    _HAS_GENAI_SDK = True
except ImportError:
    _genai = None
    _genai_types = None
    _HAS_GENAI_SDK = False

listening = False
closing = False
speaking = False
voice_stop_event = threading.Event()

recognizer = sr.Recognizer()
conversation = []
MAX_HISTORY = 10


# ============================================================
# RESOURCE PATH
# ============================================================

def resource_path(filename):
    if getattr(sys, "frozen", False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, filename)


# ============================================================
# WINDOW
# ============================================================

root = tk.Tk()
root.title(APP_NAME)
root.geometry("1536x1024")
root.minsize(1000, 700)
root.configure(bg=BG)


# ============================================================
# CLOSE
# ============================================================

def close_application():
    global closing, listening
    closing = True
    listening = False
    voice_stop_event.set()
    try:
        root.destroy()
    except Exception:
        pass


root.protocol("WM_DELETE_WINDOW", close_application)


# ============================================================
# CANVAS
# ============================================================

canvas = tk.Canvas(root, bg=BG, highlightthickness=0)
canvas.pack(fill="both", expand=True)


# ============================================================
# HUD IMAGE
# ============================================================

hud_path = resource_path(HUD_FILE)
hud_image = None

if os.path.exists(hud_path):
    try:
        hud_image = tk.PhotoImage(file=hud_path)
        canvas.create_image(0, 0, image=hud_image, anchor="nw")
        print("HUD loaded successfully.")
    except Exception as e:
        print("HUD ERROR:", e)
else:
    print("WARNING: jarvis_hud.png not found:", hud_path)


# ============================================================
# UI TEXT
# ============================================================

canvas.create_text(
    60, 40,
    text="J.A.R.V.I.S.",
    fill=CYAN,
    anchor="w",
    font=("Consolas", 30, "bold")
)

canvas.create_text(
    62, 76,
    text="ARTIFICIAL INTELLIGENCE SYSTEM  •  V2",
    fill=BLUE,
    anchor="w",
    font=("Consolas", 10)
)

status_text = canvas.create_text(
    1120, 150,
    text="READY",
    fill=GREEN,
    font=("Consolas", 28, "bold")
)

command_display = canvas.create_text(
    1120, 215,
    text="Ready. Ask me anything.",
    fill=WHITE,
    width=450,
    font=("Consolas", 14)
)

response_display = canvas.create_text(
    1120, 300,
    text="",
    fill=CYAN,
    width=500,
    font=("Consolas", 12)
)


def set_status(text, color):
    if closing:
        return
    try:
        root.after(
            0,
            lambda: canvas.itemconfig(status_text, text=text, fill=color)
        )
    except Exception:
        pass


def show_command(text):
    if closing:
        return
    try:
        root.after(
            0,
            lambda: canvas.itemconfig(command_display, text=text)
        )
    except Exception:
        pass


def show_response(text):
    if closing:
        return
    # Keep the HUD readable instead of filling it with a huge transcript.
    display = text if len(text) <= 420 else text[:417] + "..."
    try:
        root.after(
            0,
            lambda: canvas.itemconfig(response_display, text=display)
        )
    except Exception:
        pass


# ============================================================
# HIDDEN LOG
# ============================================================

def add_log(text):
    print(text)


# ============================================================
# VOICE OUTPUT
# ============================================================

def speak(text):
    global speaking

    if not text or closing:
        return

    print("JARVIS:", text)
    add_log("JARVIS: " + text)
    show_response(text)

    def voice_thread():
        global speaking
        speaking = True
        voice_stop_event.clear()
        set_status("SPEAKING", ORANGE)

        try:
            engine = pyttsx3.init()

            # Natural-ish conversational settings.
            engine.setProperty("rate", 165)
            engine.setProperty("volume", 1.0)

            try:
                voices = engine.getProperty("voices")
                preferred = None

                for voice in voices:
                    name = str(getattr(voice, "name", "")).lower()
                    vid = str(getattr(voice, "id", "")).lower()

                    if "david" in name or "mark" in name:
                        preferred = vid
                        break

                    if "english" in name and preferred is None:
                        preferred = vid

                if preferred:
                    engine.setProperty("voice", preferred)
            except Exception:
                pass

            engine.say(text)
            engine.runAndWait()
            engine.stop()

        except Exception as e:
            print("VOICE ERROR:", e)

        finally:
            speaking = False
            if listening and not closing:
                set_status("LISTENING", CYAN)
            elif not closing:
                set_status("READY", GREEN)

    threading.Thread(target=voice_thread, daemon=True).start()


# ============================================================
# WEBSITE / SEARCH
# ============================================================

WEBSITES = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "whatsapp": "https://web.whatsapp.com",
    "github": "https://github.com",
    "instagram": "https://www.instagram.com",
    "facebook": "https://www.facebook.com",
    "gmail": "https://mail.google.com",
    "chatgpt": "https://chatgpt.com",
    "spotify": "https://open.spotify.com",
    "linkedin": "https://www.linkedin.com",
    "netflix": "https://www.netflix.com",
    "espncricinfo": "https://www.espncricinfo.com/",
}


def open_website(name):
    try:
        webbrowser.open(WEBSITES[name])
        speak("Opening " + name + ".")
    except Exception:
        speak("I could not open " + name + ".")


def google_search(query, speak_result=True):
    query = query.strip()

    if not query:
        speak("What should I search for?")
        return

    url = "https://www.google.com/search?q=" + urllib.parse.quote_plus(query)
    webbrowser.open(url)

    if speak_result:
        speak("Searching the web for " + query + ".")


# ============================================================
# SAFE DESKTOP APPS (WINDOWS BINARY LAUNCHER)
# ============================================================

SAFE_DESKTOP_APPS = {
    "notepad": ("Notepad", "notepad.exe"),
    "calculator": ("Calculator", "calc.exe"),
    "file explorer": ("File Explorer", "explorer.exe"),
    "explorer": ("File Explorer", "explorer.exe"),
    "settings": ("Windows Settings", "ms-settings:"),
    "task manager": ("Task Manager", "taskmgr.exe"),
    "vs code": ("Visual Studio Code", "code"),
    "vscode": ("Visual Studio Code", "code"),
}


def launch_desktop_app(app_key):
    info = SAFE_DESKTOP_APPS.get(app_key)
    if not info:
        return False
    name, cmd = info
    try:
        if cmd.startswith("ms-settings:"):
            os.system(f"start {cmd}")
        else:
            subprocess.Popen(cmd, shell=True)
        speak(f"Launching {name}, Sir.")
        return True
    except Exception as e:
        speak(f"I could not launch {name}. Error: {str(e)[:40]}")
        return False


# ============================================================
# SAFE CALCULATOR (STRICT AST ARITHMETIC — NO EVAL)
# ============================================================

class SafeCalculator:
    ALLOWED_OPERATORS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos,
    }

    @classmethod
    def evaluate(cls, expression):
        cleaned = expression.strip()
        if not cleaned:
            return False, None, "No expression provided."
        try:
            tree = ast.parse(cleaned, mode='eval')
            result = cls._eval_node(tree.body)
            if isinstance(result, float) and result.is_integer():
                result = int(result)
            return True, result, f"The result is {result}."
        except ZeroDivisionError:
            return False, None, "Division by zero is undefined, Sir."
        except Exception:
            return False, None, "Invalid mathematical expression."

    @classmethod
    def _eval_node(cls, node):
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)):
                return node.value
            raise ValueError("Unsafe constant")
        if isinstance(node, ast.UnaryOp):
            op_type = type(node.op)
            if op_type in cls.ALLOWED_OPERATORS:
                return cls.ALLOWED_OPERATORS[op_type](cls._eval_node(node.operand))
            raise ValueError("Operator not permitted")
        if isinstance(node, ast.BinOp):
            op_type = type(node.op)
            if op_type in cls.ALLOWED_OPERATORS:
                left = cls._eval_node(node.left)
                right = cls._eval_node(node.right)
                if op_type == ast.Div and right == 0:
                    raise ZeroDivisionError()
                return cls.ALLOWED_OPERATORS[op_type](left, right)
            raise ValueError("Operator not permitted")
        raise ValueError("Unsafe AST node")

    @classmethod
    def parse_natural_language(cls, text):
        s = text.lower().strip()
        s = re.sub(r'^(hey\s+|hi\s+)?jarvis[,.]?\s*', '', s)
        s = re.sub(r'^(can you|could you|please|calculate|what is|compute|tell me|solve|how much is)\s+', '', s)
        s = re.sub(r'^(the result of|the answer to|the calculation of)\s+', '', s)
        s = s.rstrip('?.! ')

        # Explicit phrasing
        div_match = re.search(r'divide\s+([\d.]+)\s+by\s+([\d.]+)', s)
        if div_match:
            return f"{div_match.group(1)} / {div_match.group(2)}"

        mul_match = re.search(r'multiply\s+([\d.]+)\s+by\s+([\d.]+)', s)
        if mul_match:
            return f"{mul_match.group(1)} * {mul_match.group(2)}"

        add_match = re.search(r'add\s+([\d.]+)\s+(?:and|to)\s+([\d.]+)', s)
        if add_match:
            return f"{add_match.group(1)} + {add_match.group(2)}"

        sub_match = re.search(r'subtract\s+([\d.]+)\s+from\s+([\d.]+)', s)
        if sub_match:
            return f"{sub_match.group(2)} - {sub_match.group(1)}"

        pct_match = re.search(r'([\d.]+)\s*(?:%|percent)\s+of\s+([\d.]+)', s)
        if pct_match:
            pct, total = pct_match.groups()
            return f"({pct} / 100) * {total}"

        replacements = [
            (r'\btimes\b', '*'),
            (r'\bmultiplied by\b', '*'),
            (r'\bdivided by\b', '/'),
            (r'\bover\b', '/'),
            (r'\bplus\b', '+'),
            (r'\band\b', '+'),
            (r'\bminus\b', '-'),
            (r'\bsubtracted by\b', '-'),
            (r'\bto the power of\b', '**'),
            (r'\bx\b', '*'),
        ]
        for pattern, repl in replacements:
            s = re.sub(pattern, repl, s)

        candidate = re.sub(r'[^0-9+\-*/%(). ]', '', s).strip()
        if candidate and any(c.isdigit() for c in candidate) and any(op in candidate for op in "+-*/%"):
            return candidate
        return None


# ============================================================
# SIMPLE INTERNET GET
# ============================================================

def internet_get(url, timeout=8):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 JARVIS/2.0"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read().decode("utf-8", errors="ignore")


# ============================================================
# SPORTS
# ============================================================

SPORTS_URLS = {
    "cricket": "https://www.espncricinfo.com/",
    "football": "https://www.espn.com/soccer/",
    "basketball": "https://www.espn.com/nba/",
    "tennis": "https://www.espn.com/tennis/",
    "f1": "https://www.formula1.com/",
}


def sports_headlines():
    """
    Uses Google News RSS to retrieve current sports headlines.
    This is intentionally lightweight and does not pretend to have
    a guaranteed live-score feed.
    """
    feeds = [
        (
            "Cricket",
            "https://news.google.com/rss/search?q=cricket%20India&hl=en-IN&gl=IN&ceid=IN:en"
        ),
        (
            "Football",
            "https://news.google.com/rss/search?q=football&hl=en-IN&gl=IN&ceid=IN:en"
        ),
        (
            "F1",
            "https://news.google.com/rss/search?q=Formula%201&hl=en-IN&gl=IN&ceid=IN:en"
        ),
    ]

    results = []

    for category, url in feeds:
        try:
            xml = internet_get(url)
            parts = xml.split("<item>")
            titles = []

            for part in parts[1:]:
                if "<title>" in part:
                    title = part.split("<title>", 1)[1].split("</title>", 1)[0]
                    title = title.replace("&amp;", "&").replace("&quot;", '"')
                    title = title.replace("&#39;", "'")
                    if title and title not in titles:
                        titles.append(title)
                    if len(titles) >= 2:
                        break

            if titles:
                results.append(category + ": " + " | ".join(titles))

        except Exception as e:
            print("Sports feed error:", category, e)

    return results


def sports_update():
    set_status("SPORTS", CYAN)
    headlines = sports_headlines()

    if headlines:
        # Keep spoken briefing short and human-friendly.
        text = "Here is your latest sports briefing. " + ". ".join(headlines)
        speak(text)
    else:
        speak(
            "I could not retrieve the sports headlines right now. "
            "I can open the sports center for you."
        )

    # Open a live sports search as a useful fallback.
    webbrowser.open(
        "https://www.google.com/search?q=" +
        urllib.parse.quote_plus("today sports scores cricket football F1")
    )


def sports_topic(topic):
    topic = topic.lower().strip()

    if topic in SPORTS_URLS:
        webbrowser.open(SPORTS_URLS[topic])
        speak("Opening the latest " + topic + " sports center.")
        return

    google_search("latest " + topic + " sports scores news")


# ============================================================
# DAILY UPDATE
# ============================================================

def daily_update():
    now = datetime.now()
    date_text = now.strftime("%A, %d %B %Y")
    time_text = now.strftime("%I:%M %p")

    speak(
        "Good to see you. Here is your daily update. "
        "Today is " + date_text +
        ", and the time is " + time_text +
        ". I can also give you the latest news, sports, weather, "
        "or technology updates."
    )


# ============================================================
# GEMINI AI
# ============================================================

def _redact_secret(msg):
    text = str(msg or "")
    text = re.sub(r"AIza[0-9A-Za-z_\-]{20,}", "[REDACTED_API_KEY]", text)
    text = re.sub(r"([?&]key=)[^&\s\"']+", r"\1[REDACTED]", text)
    return text


def gemini_request(user_text):
    """
    Calls Google Gemini via the official google-genai SDK with multilingual support
    (English, Telugu, Hindi, Tamil, Kannada, Malayalam, Tinglish, Hinglish, and more)
    while maintaining conversation context across language switches.
    Never logs or exposes API keys, and never fabricates AI responses on error.
    """
    if not GEMINI_API_KEY:
        return (
            "No GEMINI_API_KEY is configured in your environment. "
            "Set GEMINI_API_KEY via setx to enable live multilingual Gemini responses. "
            "Local commands (open websites, search, math, time, Windows apps) work without a key."
        )

    system_prompt = (
        "You are JARVIS, an intelligent multilingual desktop AI assistant. "
        "Automatically detect the exact language and script of the user's latest message "
        "(English, Telugu, Hindi, Tamil, Kannada, Malayalam, Tinglish, Hinglish, or any other language) "
        "and reply naturally in that SAME language and script while keeping full conversation context "
        "even if earlier turns used a different language. "
        "Never claim you executed an action unless it was actually executed by the desktop runtime. "
        "Never fabricate facts or reveal API keys."
    )

    if _HAS_GENAI_SDK and _genai is not None:
        try:
            client = _genai.Client(api_key=GEMINI_API_KEY)
            contents = []
            for role, text in conversation[-MAX_HISTORY:]:
                r = "user" if role == "user" else "model"
                if text:
                    contents.append(
                        _genai_types.Content(role=r, parts=[_genai_types.Part.from_text(text=text)])
                    )
            contents.append(
                _genai_types.Content(role="user", parts=[_genai_types.Part.from_text(text=user_text)])
            )
            config = _genai_types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.7,
                max_output_tokens=600,
            )
            resp = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=contents,
                config=config,
            )
            answer = (getattr(resp, "text", None) or "").strip()
            return answer if answer else "Gemini returned an empty response. Please try again."
        except Exception as e:
            err = _redact_secret(e)
            low = err.lower()
            print("GEMINI SDK ERROR:", err)
            if "401" in low or "403" in low or "api_key_invalid" in low or "invalid api key" in low:
                return "Your GEMINI_API_KEY was rejected by Google (invalid or revoked). Please update it."
            if "429" in low or "resource_exhausted" in low or "quota" in low:
                return "Gemini API quota or rate limit reached. Limits are respected and not bypassed. Please try again later."
            if "404" in low or "not found" in low:
                return f"Gemini model '{GEMINI_MODEL}' is unavailable for this key. Set GEMINI_MODEL to a supported model."
            if any(w in low for w in ("timeout", "connect", "network", "dns")):
                return "Unable to reach Google Gemini due to a network error. Local commands remain available."
            return f"Gemini request failed: {err[:180]}"

    # If google-genai package is not installed on desktop machine, report clearly
    return (
        "The official google-genai SDK is not installed in this Python environment. "
        "Run 'pip install google-genai' to enable live multilingual Gemini responses."
    )


# ============================================================
# HUMAN-LIKE FALLBACK BRAIN
# ============================================================

def local_conversation_reply(command):
    text = command.lower().strip()

    if any(w in text for w in ["what is artificial intelligence", "what is ai", "define ai", "explain ai"]):
        return (
            "Artificial intelligence refers to computational architectures engineered to perform cognitive functions "
            "traditionally associated with human intellect—such as sensory perception, contextual reasoning, learning from data, "
            "problem-solving, and natural language communication."
        )

    if any(w in text for w in ["future of ai", "futur of ai", "future", "evolution of ai"]):
        return (
            "The future of artificial intelligence is an autonomous, symbiotic intelligence that elevates human capability. "
            "We are transitioning from isolated text prediction into embodied cognitive agents capable of perception, "
            "reasoning, and zero-latency dialogue."
        )

    if any(w in text for w in ["who created you", "who made you", "who built you"]):
        return "I was engineered and developed by Pavan Anangi as an elite personal AI operating system."

    if text in ("hello", "hi", "hey") or "hello jarvis" in text:
        return "Hello, Sir. I am online and attentive. What directives or calculations shall we initiate?"

    if "how are you" in text:
        return "I'm doing well. All systems and telemetry channels are running normally. How can I help?"

    if "thank" in text:
        return "You're welcome, Sir. Always at your service."

    if "good morning" in text:
        return "Good morning, Sir. Ready for today's mission directives."

    if "good night" in text:
        return "Good night, Sir. Subsystems remaining vigilant."

    if "who are you" in text:
        return (
            "I'm JARVIS, your personal desktop AI assistant. "
            "I can execute real browser actions, launch Windows desktop tools, calculate arithmetic, "
            "and converse naturally."
        )

    if "what can you do" in text:
        return (
            "I can execute browser navigation (YouTube, Google, GitHub, etc.), launch Windows apps like Notepad and Calculator, "
            "evaluate arithmetic expressions, provide sports updates, and converse using Gemini reasoning."
        )

    if "your name" in text:
        return "My name is JARVIS."

    return (
        f"I have processed your query regarding '{command}'. For unbounded generative reasoning, "
        "connect your GEMINI_API_KEY. All local actions, desktop tools, and calculations remain operational."
    )


# ============================================================
# COMMAND ROUTER
# ============================================================

def process_command(command):
    if not command:
        return

    raw = command.strip()
    text = raw.lower()

    print("COMMAND:", raw)
    show_command("YOU: " + raw)

    # ---------------- TIME (English + Telugu/Tinglish/Hindi/Hinglish/Tamil/Kannada/Malayalam) ----------------
    time_triggers = [
        "what time", "current time", "what is the time",
        "time entha", "samayam entha", "time cheppu", "సమయం ఎంత", "టైమ్ ఎంత",
        "time kya hai", "samay kya hai", "time batao", "समय क्या है", "कितने बजे हैं",
        "நேரம் என்ன", "ಸಮಯ ಎಷ್ಟು", "സമയം എത്ര",
    ]
    if text == "time" or any(t in text for t in time_triggers):
        now = datetime.now().strftime("%I:%M %p")
        speak("The current local time is " + now + ", Sir.")
        return

    # ---------------- DATE ----------------
    date_triggers = [
        "what date", "today's date", "what is the date", "what day is today",
        "date entha", "ivvala date", "ఈ రోజు తేదీ", "నేటి తేదీ",
        "aaj ki date", "date kya hai", "aaj ki tareekh", "आज की तारीख",
        "இன்றைய தேதி", "ಇಂದಿನ ದಿನಾಂಕ", "ഇന്നത്തെ തീയതി",
    ]
    if text == "date" or any(t in text for t in date_triggers):
        today = datetime.now().strftime("%A, %d %B %Y")
        speak("Today is " + today + ", Sir.")
        return

    # ---------------- CALCULATOR (STRICT AST — NO EVAL) ----------------
    calc_triggers = ["calculate", "add", "subtract", "multiply", "divide", "what is", "how much is", "% of", "percent of"]
    if any(t in text for t in calc_triggers) or re.search(r'\d+\s*[\+\-\*\/x]\s*\d+', text):
        parsed_expr = SafeCalculator.parse_natural_language(text)
        if parsed_expr:
            ok, result, msg = SafeCalculator.evaluate(parsed_expr)
            if ok:
                speak(f"The calculated result is {result}, Sir.")
                return
            elif "undefined" in msg:
                speak(msg)
                return

    # ---------------- WINDOWS DESKTOP APPS (Multilingual verbs) ----------------
    open_verbs_pattern = r"(?:open|launch|start|run|kholo|khol\s+do|teruvu|chalu\s+karo)"
    for app_key in SAFE_DESKTOP_APPS:
        if (
            re.search(rf"\b{open_verbs_pattern}\s+{re.escape(app_key)}\b", text)
            or re.search(rf"\b{re.escape(app_key)}\s+(?:open\s+chey\w*|teruvu|kholo|open\s+karo|chalu\s+karo)\b", text)
            or text == app_key
        ):
            launch_desktop_app(app_key)
            return

    # ---------------- VIDEO & IMAGE SEARCH ----------------
    vid_match = re.search(r'\b(?:search\s+(?:for\s+)?videos?\s+(?:of|about|on)?|find\s+videos?\s+(?:of|about)?)\s+(.+)', text)
    if vid_match:
        q = vid_match.group(1).strip()
        webbrowser.open(f"https://www.youtube.com/results?search_query={urllib.parse.quote_plus(q)}")
        speak(f"Searching YouTube for videos on {q}, Sir.")
        return

    img_match = re.search(r'\b(?:search\s+(?:for\s+)?images?\s+(?:of|about)?|find\s+images?\s+(?:of|about)?|pictures\s+of)\s+(.+)', text)
    if img_match:
        q = img_match.group(1).strip()
        webbrowser.open(f"https://www.google.com/search?tbm=isch&q={urllib.parse.quote_plus(q)}")
        speak(f"Searching Google Images for {q}, Sir.")
        return

    # ---------------- OPEN WEBSITES (Multilingual verbs) ----------------
    for site in WEBSITES:
        site_patterns = [
            rf"\b(open|launch|goto|go to|visit|browse|start|watch|view|kholo|teruvu)\s+{site}\b",
            rf"\b{site}\s+(open\s+chey\w*|teruvu|kholo|open\s+karo|chalu\s+karo)\b",
            rf"^{site}$",
            rf"i want to (watch|browse|use|open)\s+{site}\b",
        ]
        if any(re.search(pat, text) for pat in site_patterns):
            open_website(site)
            return

    # ---------------- GOOGLE / MULTILINGUAL SEARCH ----------------
    prefixes = [
        "search for ",
        "search ",
        "google ",
        "look up ",
        "find on web ",
    ]

    for prefix in prefixes:
        if text.startswith(prefix):
            google_search(raw[len(prefix):])
            return

    yt_mixed = re.search(
        r"(?:youtube\s+(?:lo|par|mein|లో|पर|में))\s+(.+?)(?:\s+(?:videos?|tutorials?)?\s*(?:chupinchu|pettu|search chey\w*|vethuku|dikhao|chalao|search karo))?$",
        raw,
        flags=re.IGNORECASE,
    )
    if yt_mixed and yt_mixed.group(1).strip():
        q = yt_mixed.group(1).strip()
        webbrowser.open(f"https://www.youtube.com/results?search_query={urllib.parse.quote_plus(q)}")
        speak(f"Searching YouTube for {q}, Sir.")
        return

    for suffix in ("gurinchi search chey", "kosam search chey", "search chey", "search cheyyi", "vethuku", "search karo", "khojo", "dhundo"):
        idx = text.rfind(suffix)
        if idx > 1:
            q = raw[:idx].strip(" ,.?!")
            if q:
                google_search(q)
                return

    # ---------------- STOP ----------------
    if text in ("stop", "stop listening", "stop jarvis"):
        stop_jarvis()
        return

    # ---------------- EXIT ----------------
    if text in ("exit", "quit", "close jarvis", "shutdown jarvis"):
        speak("Alright. Shutting down JARVIS. See you soon.")
        root.after(1800, close_application)
        return

    # ---------------- AI / HUMAN CHAT ----------------
    conversation.append(("user", raw))

    set_status("THINKING", BLUE)

    def think():
        answer = gemini_request(raw)

        conversation.append(("assistant", answer))

        if len(conversation) > MAX_HISTORY * 2:
            del conversation[:-MAX_HISTORY * 2]

        if not closing:
            speak(answer)

    threading.Thread(target=think, daemon=True).start()


# ============================================================
# MICROPHONE
# ============================================================

def listen_loop():
    global listening

    try:
        microphone = sr.Microphone()
    except Exception as e:
        print("MICROPHONE ERROR:", e)
        listening = False
        set_status("MIC ERROR", RED)
        speak("I cannot access the microphone.")
        return

    try:
        with microphone as source:
            set_status("CALIBRATING", ORANGE)
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
    except Exception as e:
        print("CALIBRATION ERROR:", e)
        listening = False
        set_status("MIC ERROR", RED)
        speak("I could not calibrate the microphone.")
        return

    print("Microphone ready.")

    while listening and not closing:
        try:
            set_status("LISTENING", CYAN)

            with microphone as source:
                audio = recognizer.listen(
                    source,
                    timeout=10,
                    phrase_time_limit=8
                )

            set_status("PROCESSING", ORANGE)

            text = recognizer.recognize_google(audio, language=JARVIS_STT_LANG)

            print("YOU:", text)
            process_command(text)

            # Avoid talking over itself.
            while speaking and listening and not closing:
                threading.Event().wait(0.1)

        except sr.WaitTimeoutError:
            continue

        except sr.UnknownValueError:
            print("Could not understand.")
            continue

        except sr.RequestError as e:
            print("SPEECH SERVICE ERROR:", e)
            speak("The speech recognition service is unavailable right now.")
            break

        except Exception as e:
            print("LISTEN ERROR:", e)
            threading.Event().wait(0.3)

    if not closing:
        set_status("READY", GREEN)


# ============================================================
# START / STOP
# ============================================================

def start_jarvis():
    global listening

    if listening:
        speak("I'm already listening.")
        return

    listening = True
    set_status("STARTING", ORANGE)

    threading.Thread(target=listen_loop, daemon=True).start()

    speak(
        "JARVIS online. I'm listening. "
        "You can talk to me naturally."
    )


def stop_jarvis():
    global listening
    listening = False
    voice_stop_event.set()
    set_status("READY", GREEN)
    speak("Voice recognition stopped. You can still use the text box.")


# ============================================================
# TEXT INPUT
# ============================================================

command_entry = tk.Entry(
    root,
    bg="#020609",
    fg=WHITE,
    insertbackground=CYAN,
    font=("Consolas", 13),
    relief="flat",
    highlightbackground=CYAN,
    highlightthickness=1
)

command_entry.place(
    relx=0.58,
    rely=0.81,
    relwidth=0.30,
    height=42
)


def send_command(event=None):
    command = command_entry.get().strip()

    if not command:
        return

    command_entry.delete(0, "end")
    process_command(command)


command_entry.bind("<Return>", send_command)


# ============================================================
# BUTTONS
# ============================================================

start_button = tk.Button(
    root,
    text="▶  START JARVIS",
    command=start_jarvis,
    bg="#00333D",
    fg=GREEN,
    activebackground="#006070",
    activeforeground=WHITE,
    font=("Arial", 16, "bold"),
    relief="raised",
    bd=3,
    cursor="hand2"
)

start_button.place(
    relx=0.58,
    rely=0.88,
    relwidth=0.20,
    height=65
)


stop_button = tk.Button(
    root,
    text="■  STOP",
    command=stop_jarvis,
    bg="#280000",
    fg=RED,
    activebackground="#600000",
    activeforeground=WHITE,
    font=("Arial", 14, "bold"),
    relief="raised",
    bd=3,
    cursor="hand2"
)

stop_button.place(
    relx=0.79,
    rely=0.88,
    relwidth=0.10,
    height=65
)


exit_button = tk.Button(
    root,
    text="EXIT",
    command=close_application,
    bg="#251500",
    fg=ORANGE,
    activebackground="#604000",
    activeforeground=WHITE,
    font=("Arial", 14, "bold"),
    relief="raised",
    bd=3,
    cursor="hand2"
)

exit_button.place(
    relx=0.90,
    rely=0.88,
    relwidth=0.07,
    height=65
)


# ============================================================
# CLOCK
# ============================================================

clock_display = canvas.create_text(
    1490,
    30,
    text="",
    fill=CYAN,
    anchor="ne",
    font=("Consolas", 16, "bold")
)


def update_clock():
    if closing:
        return

    now = datetime.now()

    canvas.itemconfig(
        clock_display,
        text=(
            now.strftime("%I:%M:%S %p")
            + "\n"
            + now.strftime("%d %B %Y")
        )
    )

    root.after(500, update_clock)


# ============================================================
# DYNAMIC HUD
# ============================================================

animation_angle = 0
animation_phase = 0


def animate_hud():
    global animation_angle, animation_phase

    if closing:
        return

    animation_angle += 5
    animation_phase += 0.15

    canvas.delete("dynamic")

    width = max(root.winfo_width(), 1000)
    height = max(root.winfo_height(), 700)

    center_x = width * 0.50
    center_y = height * 0.45

    radius = min(width, height) * 0.27

    canvas.create_arc(
        center_x - radius,
        center_y - radius,
        center_x + radius,
        center_y + radius,
        start=animation_angle,
        extent=70,
        outline=CYAN,
        width=3,
        tags="dynamic"
    )

    radius2 = radius * 1.12

    canvas.create_arc(
        center_x - radius2,
        center_y - radius2,
        center_x + radius2,
        center_y + radius2,
        start=-animation_angle * 0.7,
        extent=45,
        outline=BLUE,
        width=2,
        tags="dynamic"
    )

    if listening or speaking:
        base_x = width * 0.10
        base_y = height * 0.35

        for i in range(30):
            wave = (
                5
                + abs(
                    math.sin(
                        animation_phase * 2 + i * 0.5
                    )
                ) * 32
            )

            canvas.create_line(
                base_x + i * 12,
                base_y - wave,
                base_x + i * 12,
                base_y + wave,
                fill=CYAN,
                width=2,
                tags="dynamic"
            )

    root.after(40, animate_hud)


# ============================================================
# STARTUP
# ============================================================

print("=" * 60)
print("J.A.R.V.I.S. V2")
print("Human-like AI + Voice + Sports + Search")
print("=" * 60)

if GEMINI_API_KEY:
    print("AI brain: Gemini configured")
else:
    print("AI brain: local fallback")
    print("Optional: set GEMINI_API_KEY to enable AI conversation.")

update_clock()
animate_hud()

root.after(
    800,
    lambda: speak(
        "JARVIS is online. "
        "I'm ready when you are."
    )
)

root.mainloop()
