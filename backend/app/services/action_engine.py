import re
import ast
import operator
import urllib.parse
from datetime import datetime
from typing import Dict, Any, Optional, Tuple
from enum import Enum

from app.services.language_service import (
    detect_language,
    normalize_digits,
    localize_action_reply,
)


class CommandCategory(str, Enum):
    LOCAL_COMMAND = "LOCAL_COMMAND"
    BROWSER_ACTION = "BROWSER_ACTION"
    WEB_SEARCH = "WEB_SEARCH"
    SYSTEM_ACTION = "SYSTEM_ACTION"
    CALCULATION = "CALCULATION"
    AI_CONVERSATION = "AI_CONVERSATION"
    TRANSLATION = "TRANSLATION"
    TASK_MANAGEMENT = "TASK_MANAGEMENT"
    INFORMATION_RETRIEVAL = "INFORMATION_RETRIEVAL"
    UNKNOWN_COMMAND = "UNKNOWN_COMMAND"


class ActionState(str, Enum):
    IDLE = "IDLE"
    LISTENING = "LISTENING"
    UNDERSTANDING = "UNDERSTANDING"
    EXECUTING = "EXECUTING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    NEEDS_CONFIRMATION = "NEEDS_CONFIRMATION"


# Allowed standard websites + native script aliases
SAFE_WEBSITES: Dict[str, str] = {
    "youtube": "https://www.youtube.com/",
    "google": "https://www.google.com/",
    "gmail": "https://mail.google.com/",
    "github": "https://github.com/",
    "chatgpt": "https://chatgpt.com/",
    "facebook": "https://www.facebook.com/",
    "instagram": "https://www.instagram.com/",
    "linkedin": "https://www.linkedin.com/",
    "twitter": "https://x.com/",
    "x": "https://x.com/",
    "reddit": "https://www.reddit.com/",
    "wikipedia": "https://www.wikipedia.org/",
    "spotify": "https://open.spotify.com/",
    "netflix": "https://www.netflix.com/",
}

SITE_DISPLAY_NAMES: Dict[str, str] = {
    "youtube": "YouTube",
    "google": "Google",
    "gmail": "Gmail",
    "github": "GitHub",
    "chatgpt": "ChatGPT",
    "facebook": "Facebook",
    "instagram": "Instagram",
    "linkedin": "LinkedIn",
    "twitter": "Twitter",
    "x": "X",
    "reddit": "Reddit",
    "wikipedia": "Wikipedia",
    "spotify": "Spotify",
    "netflix": "Netflix",
}

SITE_MULTILINGUAL_ALIASES: Dict[str, list] = {
    "youtube": ["youtube", "యూట్యూబ్", "यूट्यूब", "யூடியூப்", "ಯೂಟ್ಯೂಬ್", "യൂട്യൂബ്"],
    "google": ["google", "గూగుల్", "गूगल", "கூகுள்", "ಗೂಗಲ್", "ഗൂഗിൾ"],
    "gmail": ["gmail", "జీమెయిల్", "जीमेल", "ஜிமெயில்", "ಜಿಮೇಲ್", "ജിമെയിൽ"],
    "github": ["github", "గిట్‌హబ్", "గిట్హబ్", "गिटहब", "கிட்ஹப்", "ಗಿಟ್‌ಹಬ್", "ഗിറ്റ്ഹബ്"],
    "chatgpt": ["chatgpt", "చాట్‌జిపిటి", "चैटजीपीटी"],
    "facebook": ["facebook", "ఫేస్‌బుక్", "फेसबुक"],
    "instagram": ["instagram", "ఇన్‌స్టాగ్రామ్", "इंस्टाग्राम"],
    "linkedin": ["linkedin", "లింక్డ్‌ఇన్", "लिंक्डइन"],
    "whatsapp": [],
    "spotify": ["spotify", "స్పాటిఫై", "स्पॉटिफाई"],
    "netflix": ["netflix", "నెట్‌ఫ్లిక్స్", "नेटफ्लिक्स"],
    "wikipedia": ["wikipedia", "వికీపీడియా", "विकिपीडिया"],
    "reddit": ["reddit"],
    "twitter": ["twitter"],
    "x": [],
}

# Allowed Windows desktop applications (safe executables only)
SAFE_DESKTOP_APPS: Dict[str, Dict[str, str]] = {
    "notepad": {"name": "Notepad", "cmd": "notepad.exe", "desc": "Windows Text Editor"},
    "calculator": {"name": "Calculator", "cmd": "calc.exe", "desc": "Windows Calculator"},
    "file explorer": {"name": "File Explorer", "cmd": "explorer.exe", "desc": "Windows File Manager"},
    "explorer": {"name": "File Explorer", "cmd": "explorer.exe", "desc": "Windows File Manager"},
    "settings": {"name": "Windows Settings", "cmd": "ms-settings:", "desc": "Windows System Settings"},
    "task manager": {"name": "Task Manager", "cmd": "taskmgr.exe", "desc": "System Process Manager"},
    "vs code": {"name": "Visual Studio Code", "cmd": "code", "desc": "Code Editor"},
    "vscode": {"name": "Visual Studio Code", "cmd": "code", "desc": "Code Editor"},
}

APP_MULTILINGUAL_ALIASES: Dict[str, list] = {
    "notepad": ["notepad", "నోట్‌ప్యాడ్", "నోట్ప్యాడ్", "नोटपैड", "நோட்பேட்", "ನೋಟ್‌ಪ್ಯಾಡ್", "നോട്ട്പാഡ്"],
    "calculator": ["calculator", "క్యాలిక్యులేటర్", "कैलकुलेटर", "கால்குலேட்டர்", "ಕ್ಯಾಲ್ಕುಲೇಟರ್", "കാൽക്കുലേറ്റർ"],
    "file explorer": ["file explorer", "ఫైల్ ఎక్స్‌ప్లోరర్", "फाइल एक्सप्लोरर"],
    "explorer": ["explorer"],
    "settings": ["settings", "సెట్టింగ్స్", "सेटिंग्स", "அமைப்புகள்", "ಸೆಟ್ಟಿಂಗ್‌ಗಳು", "ക്രമീകരണങ്ങൾ"],
    "task manager": ["task manager", "టాస్క్ మేనేజర్", "टास्क मैनेजर"],
    "vs code": ["vs code", "visual studio code"],
    "vscode": ["vscode"],
}

# Multilingual action verbs
OPEN_VERBS = [
    "open", "launch", "goto", "go to", "visit", "browse", "start", "watch", "view",
    # Tinglish / Telugu
    "open chey", "open cheyyi", "open cheyandi", "teruvu", "teruvandi", "pettu",
    "ఓపెన్ చెయ్", "ఓపెన్ చెయ్యి", "ఓపెన్ చేయండి", "తెరువు", "తెరవండి", "చూపించు",
    # Hinglish / Hindi
    "kholo", "khol do", "kholna", "open karo", "chalu karo", "chala do",
    "खोलो", "खोल दो", "चालू करो", "ओपन करो",
    # Tamil / Kannada / Malayalam
    "திற", "திறக்கவும்", "ತೆರೆಯಿರಿ", "ತೆರೆ", "തുറക്കുക", "തുറക്കൂ",
]

SEARCH_SUFFIX_VERBS = [
    "gurinchi search chey", "kosam search chey", "search chey", "search cheyyi", "search cheyandi",
    "vethuku", "vetuku", "chupinchu",
    "search karo", "ke baare mein search karo", "khojo", "dhundo", "dhoondo", "batao",
    "గురించి సెర్చ్ చెయ్", "కోసం వెతుకు", "సెర్చ్ చెయ్", "వెతుకు",
    "सर्च करो", "खोजो", "ढूंढो",
    "தேடு", "ಹುಡುಕು", "തിരയുക",
]

TIME_PATTERNS = [
    "what time is it", "tell me the time", "current time", "what's the time", "what is the time",
    # Tinglish / Telugu
    "time entha", "samayam entha", "entha time", "ippudu time", "time cheppu", "time cheppandi",
    "సమయం ఎంత", "టైమ్ ఎంత", "ఇప్పుడు టైమ్", "టైమ్ చెప్పు",
    # Hinglish / Hindi
    "time kya hai", "samay kya hai", "waqt kya hai", "abhi kitna baja", "kitna baja hai", "time batao",
    "समय क्या है", "टाइम क्या है", "कितने बजे हैं", "कितना बजा है", "समय बताओ",
    # Tamil / Kannada / Malayalam
    "நேரம் என்ன", "டைம் என்ன", "ಸಮಯ ಎಷ್ಟು", "ಟೈಮ್ ಎಷ್ಟು", "സമയം എത്ര", "ടൈം എത്ര",
]

DATE_PATTERNS = [
    "what date is it", "tell me the date", "today's date", "what's the date",
    "what is today's date", "what day is today",
    # Tinglish / Telugu
    "date entha", "ivvala date", "ee roju date", "teedi entha", "ivvala em roju",
    "ఈ రోజు తేదీ", "నేటి తేదీ", "తేదీ ఎంత", "ఈ రోజు ఏ రోజు",
    # Hinglish / Hindi
    "aaj ki date", "aaj kya date", "date kya hai", "aaj ki tareekh", "aaj ki tarikh", "aaj kaun sa din hai",
    "आज की तारीख", "आज क्या तारीख है", "आज कौन सा दिन है",
    # Tamil / Kannada / Malayalam
    "இன்றைய தேதி", "இன்று என்ன தேதி", "ಇಂದಿನ ದಿನಾಂಕ", "ഇന്നത്തെ തീയതി",
]

WEATHER_KEYWORDS = [
    "weather", "temperature", "forecast", "meteorological",
    "వాతావరణం", "ఉష్ణోగ్రత", "varsham", "weather ela undi",
    "मौसम", "तापमान", "mausam", "barish",
    "வானிலை", "ಹವಾಮಾನ", "കാലാവസ്ഥ",
]

DIAGNOSTIC_KEYWORDS = [
    "system status", "run diagnostic", "diagnostic scan", "system health", "diagnostics",
    "system ela undi", "సిస్టమ్ స్టేటస్", "system kaisa hai", "सिस्टम स्टेटस",
]

TASK_PREFIXES = [
    "add task", "create task", "new task", "remind me to",
    "task add chey", "task chey", "remind chey", "టాస్క్ యాడ్ చెయ్",
    "task add karo", "task jodo", "yaad dilana", "yaad dila do", "मुझे याद दिलाना",
]


class SafeCalculator:
    """
    Strict mathematical parser using AST.
    NEVER uses eval() or exec().
    Supports +, -, *, /, %, **, unary operators, Unicode digits, and multilingual words.
    """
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
    def evaluate(cls, expression: str) -> Tuple[bool, Any, str]:
        cleaned = normalize_digits((expression or "").strip())
        if not cleaned:
            return False, None, "No expression provided."

        try:
            tree = ast.parse(cleaned, mode="eval")
            result = cls._eval_node(tree.body)
            if isinstance(result, float):
                if result.is_integer():
                    result = int(result)
                else:
                    result = round(result, 6)
            return True, result, f"The result is {result}."
        except ZeroDivisionError:
            return False, None, "Division by zero is undefined, Sir."
        except Exception:
            return False, None, "Invalid mathematical expression."

    @classmethod
    def _eval_node(cls, node: ast.AST) -> Any:
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                return node.value
            raise ValueError(f"Unsafe constant type: {type(node.value)}")

        if isinstance(node, ast.UnaryOp):
            op_type = type(node.op)
            if op_type in cls.ALLOWED_OPERATORS:
                return cls.ALLOWED_OPERATORS[op_type](cls._eval_node(node.operand))
            raise ValueError(f"Operator {op_type} not permitted")

        if isinstance(node, ast.BinOp):
            op_type = type(node.op)
            if op_type in cls.ALLOWED_OPERATORS:
                left = cls._eval_node(node.left)
                right = cls._eval_node(node.right)
                if op_type == ast.Pow and abs(right) > 1000:
                    raise ValueError("Exponent too large")
                if op_type == ast.Div and right == 0:
                    raise ZeroDivisionError()
                return cls.ALLOWED_OPERATORS[op_type](left, right)
            raise ValueError(f"Operator {op_type} not permitted")

        raise ValueError(f"Unsafe AST node: {type(node)}")

    @classmethod
    def parse_natural_language(cls, text: str) -> Optional[str]:
        s = normalize_digits(text).lower().strip()

        # Strip polite fillers across English/Tinglish/Hinglish
        s = re.sub(r"^(hey\s+|hi\s+|hello\s+)?jarvis[,.]?\s*", "", s)
        s = re.sub(
            r"^(can you|could you|please|calculate|what is|compute|tell me|solve|how much is|cheppu|batao)\s+",
            "",
            s,
        )
        s = re.sub(r"^(the result of|the answer to|the calculation of)\s+", "", s)
        s = s.rstrip("?.!। ")

        div_match = re.search(r"divide\s+([\d.]+)\s+by\s+([\d.]+)", s)
        if div_match:
            return f"{div_match.group(1)} / {div_match.group(2)}"

        mul_match = re.search(r"multiply\s+([\d.]+)\s+by\s+([\d.]+)", s)
        if mul_match:
            return f"{mul_match.group(1)} * {mul_match.group(2)}"

        add_match = re.search(r"add\s+([\d.]+)\s+(?:and|to)\s+([\d.]+)", s)
        if add_match:
            return f"{add_match.group(1)} + {add_match.group(2)}"

        sub_match = re.search(r"subtract\s+([\d.]+)\s+from\s+([\d.]+)", s)
        if sub_match:
            return f"{sub_match.group(2)} - {sub_match.group(1)}"

        # Percentage patterns: '15% of 80', '80 ka 15%', '80 lo 15%'
        pct_match = re.search(r"([\d.]+)\s*(?:%|percent|శాతం|प्रतिशत)\s+(?:of|ka|ki)\s+([\d.]+)", s)
        if pct_match:
            pct, total = pct_match.groups()
            return f"({pct} / 100) * {total}"
        pct_rev = re.search(r"([\d.]+)\s+(?:ka|ki|lo)\s+([\d.]+)\s*(?:%|percent|శాతం|प्रतिशत)", s)
        if pct_rev:
            total, pct = pct_rev.groups()
            return f"({pct} / 100) * {total}"

        replacements = [
            # English
            (r"\btimes\b", "*"),
            (r"\bmultiplied by\b", "*"),
            (r"\binto\b", "*"),
            (r"\bdivided by\b", "/"),
            (r"\bover\b", "/"),
            (r"\bplus\b", "+"),
            (r"\band\b", "+"),
            (r"\badd\b", "+"),
            (r"\bminus\b", "-"),
            (r"\bsubtracted by\b", "-"),
            (r"\bto the power of\b", "**"),
            (r"\bx\b", "*"),
            # Tinglish / Hinglish / native words
            (r"\b(?:guna|guninchu|హెచ్చింపు|गुणा)\b", "*"),
            (r"\b(?:bhag|bhaginchu|భాగహారం|भाग)\b", "/"),
            (r"\b(?:jodo|kalupu|kalipithe|కూడిక|जोड़|जोड़ो|प्लस)\b", "+"),
            (r"\b(?:ghatao|theesey|తీసివేత|घटाओ|माइनस)\b", "-"),
            (r"×", "*"),
            (r"÷", "/"),
        ]

        for pattern, repl in replacements:
            s = re.sub(pattern, repl, s)

        candidate = re.sub(r"[^0-9+\-*/%(). ]", "", s).strip()
        if candidate and any(c.isdigit() for c in candidate) and any(op in candidate for op in "+-*/%"):
            # Collapse duplicate leading + if 'add X and Y' converted twice
            candidate = re.sub(r"^\+\s*", "", candidate)
            return candidate

        return None


class URLValidator:
    """Validates URLs to prevent script injection or unsafe protocols."""
    DANGEROUS_SCHEMES = ("javascript:", "data:", "vbscript:", "file:", "blob:", "about:")

    @classmethod
    def is_safe_url(cls, url: str) -> bool:
        if not url or not isinstance(url, str):
            return False
        trimmed = url.strip().lower()
        for scheme in cls.DANGEROUS_SCHEMES:
            if trimmed.startswith(scheme):
                return False

        parsed = urllib.parse.urlparse(trimmed)
        if parsed.scheme not in ("http", "https"):
            return False

        if not parsed.netloc or "." not in parsed.netloc:
            return False

        return True

    @classmethod
    def sanitize_or_default(cls, url: str) -> Optional[str]:
        if not url:
            return None
        trimmed = url.strip()
        if not re.match(r"^[a-zA-Z]+://", trimmed):
            trimmed = f"https://{trimmed}"
        if cls.is_safe_url(trimmed):
            return trimmed
        return None


class CommandRouter:
    """
    Multilingual Natural-Language Intent Classifier and Command Router.
    Supports English, Telugu, Hindi, Tamil, Kannada, Malayalam, Tinglish, Hinglish.
    """

    @classmethod
    def _match_site(cls, text: str) -> Optional[Tuple[str, str]]:
        for site_key, site_url in SAFE_WEBSITES.items():
            aliases = SITE_MULTILINGUAL_ALIASES.get(site_key, [site_key])
            for alias in aliases:
                if not alias:
                    continue
                if text == alias.lower():
                    return site_key, site_url
                has_open = any(v in text for v in OPEN_VERBS)
                if alias.isascii():
                    if re.search(rf"\b{re.escape(alias.lower())}\b", text) and (
                        has_open or f"{alias.lower()}.com" in text
                    ):
                        return site_key, site_url
                else:
                    if alias in text and has_open:
                        return site_key, site_url
        return None

    @classmethod
    def _match_desktop_app(cls, text: str) -> Optional[Tuple[str, Dict[str, str]]]:
        has_open = any(v in text for v in OPEN_VERBS) or "run " in text or "start " in text
        for app_key, app_info in SAFE_DESKTOP_APPS.items():
            aliases = APP_MULTILINGUAL_ALIASES.get(app_key, [app_key])
            for alias in aliases:
                if text == alias.lower():
                    return app_key, app_info
                if alias.isascii():
                    if re.search(rf"\b{re.escape(alias.lower())}\b", text) and has_open:
                        return app_key, app_info
                else:
                    if alias in text and has_open:
                        return app_key, app_info
        return None

    @classmethod
    def _extract_multilingual_search(cls, raw: str, s: str) -> Optional[Tuple[str, str]]:
        # Check English video search
        video_match = re.search(
            r"\b(?:search\s+(?:for\s+)?videos?\s+(?:of|about|on)?|find\s+videos?\s+(?:of|about)?)\s+(.+)",
            s,
        )
        if video_match:
            return "search_videos", video_match.group(1).strip()

        # Check Tinglish/Hinglish YouTube video search ("youtube lo python tutorials chupinchu")
        yt_mixed = re.search(
            r"(?:youtube\s+(?:lo|par|mein|లో|पर|में))\s+(.+?)(?:\s+(?:videos?|tutorials?)?\s*(?:chupinchu|pettu|search chey\w*|vethuku|dikhao|chalao|search karo|చూపించు|పెట్టు|सर्च करो|दिखाओ))?$",
            raw,
            flags=re.IGNORECASE,
        )
        if yt_mixed:
            q = yt_mixed.group(1).strip()
            if q and len(q) > 1:
                return "search_videos", q

        # Check English image search
        image_match = re.search(
            r"\b(?:search\s+(?:for\s+)?images?\s+(?:of|about)?|find\s+images?\s+(?:of|about)?|pictures\s+of)\s+(.+)",
            s,
        )
        if image_match:
            return "search_images", image_match.group(1).strip()

        # Check English prefix search
        general_match = re.search(
            r"^(?:search\s+(?:the\s+web\s+for\s+|for\s+|google\s+)?|google\s+|look\s+up\s+|find\s+information\s+on\s+)(.+)",
            s,
        )
        if general_match:
            q = general_match.group(1).strip()
            if q:
                return "search_web", q

        # Check Indic / Tinglish / Hinglish suffix search ("python gurinchi search chey", "weather ke baare mein search karo")
        for verb in SEARCH_SUFFIX_VERBS:
            if verb in s and s != verb:
                idx = s.rfind(verb)
                if idx > 1:
                    q = raw[:idx].strip(" ,.?!")
                    q = re.sub(r"^(?:hey\s+|hi\s+|hello\s+)?jarvis[,.]?\s*", "", q, flags=re.IGNORECASE).strip()
                    q = re.sub(r"^(?:google\s+(?:lo|par|mein|లో|पर|में)\s+)", "", q, flags=re.IGNORECASE).strip()
                    # Avoid intercepting general conversational "batao" questions unless explicitly search
                    if verb == "batao" and not ("search" in s or "google" in s):
                        continue
                    if q:
                        return "search_web", q

        return None

    @classmethod
    def analyze_command(cls, user_text: str, preferred_language: str = "auto") -> Dict[str, Any]:
        raw = (user_text or "").strip()
        lang_info = detect_language(raw, preferred_language=preferred_language)
        lang_code = lang_info["code"]

        clean = normalize_digits(raw).lower()
        s = re.sub(r"^(hey\s+|hi\s+|hello\s+|namaste\s+|namaskaram\s+)?jarvis[,.]?\s*", "", clean).strip()
        s = re.sub(r"^(can you|could you|please|i want to|i need you to|would you)\s+", "", s).strip()

        def attach_lang(payload: Dict[str, Any]) -> Dict[str, Any]:
            payload["language"] = lang_info
            return payload

        # 1. TIME & DATE
        if any(p in s for p in TIME_PATTERNS) or s in ("time", "సమయం", "समय", "நேரம்", "ಸಮಯ", "സമയം"):
            now_str = datetime.now().strftime("%I:%M %p")
            return attach_lang({
                "category": CommandCategory.LOCAL_COMMAND,
                "action": "get_time",
                "title": "System Clock",
                "spoken_response": localize_action_reply("get_time", lang_code, time_str=now_str),
                "status": ActionState.SUCCESS,
                "data": {"time": now_str, "timestamp": datetime.now().isoformat()},
            })

        if any(p in s for p in DATE_PATTERNS) or s in ("date", "today", "తేదీ", "तारीख"):
            date_str = datetime.now().strftime("%A, %B %d, %Y")
            return attach_lang({
                "category": CommandCategory.LOCAL_COMMAND,
                "action": "get_date",
                "title": "System Calendar",
                "spoken_response": localize_action_reply("get_date", lang_code, date_str=date_str),
                "status": ActionState.SUCCESS,
                "data": {"date": date_str, "timestamp": datetime.now().isoformat()},
            })

        # 2. CALCULATION (Multilingual Safe AST)
        calc_triggers = [
            "calculate", "add", "subtract", "multiply", "divide", "what is", "how much is",
            "% of", "percent of", "guna", "bhag", "jodo", "ghatao", "kalupu", "kalipithe",
            "theesey", "bhaginchu", "guninchu", "kitna hoga", "entha avutundi", "entha",
        ]
        has_calc_intent = (
            any(t in s for t in calc_triggers)
            or bool(re.search(r"\d+\s*[\+\-\*\/x×÷]\s*\d+", s))
        )
        if has_calc_intent:
            parsed_expr = SafeCalculator.parse_natural_language(s)
            if parsed_expr:
                ok, result, msg = SafeCalculator.evaluate(parsed_expr)
                if ok:
                    return attach_lang({
                        "category": CommandCategory.CALCULATION,
                        "action": "calculate",
                        "title": "Safe Arithmetic Core",
                        "spoken_response": localize_action_reply("calculate", lang_code, result=result),
                        "status": ActionState.SUCCESS,
                        "data": {
                            "expression": parsed_expr,
                            "result": result,
                            "display": f"{parsed_expr} = {result}",
                        },
                    })
                elif "undefined" in msg:
                    return attach_lang({
                        "category": CommandCategory.CALCULATION,
                        "action": "calculate",
                        "title": "Safe Arithmetic Core",
                        "spoken_response": msg,
                        "status": ActionState.FAILED,
                        "data": {"error": msg},
                    })

        # 3. WEB SEARCH (check before site open so "youtube lo python tutorials" searches instead of just opening homepage)
        search_hit = cls._extract_multilingual_search(raw, s)
        if search_hit:
            search_action, search_query = search_hit
            if search_action == "search_videos":
                url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(search_query)}"
                return attach_lang({
                    "category": CommandCategory.WEB_SEARCH,
                    "action": "search_videos",
                    "title": f"Video Search: {search_query}",
                    "target": url,
                    "spoken_response": localize_action_reply("search_videos", lang_code, query=search_query),
                    "status": ActionState.EXECUTING,
                    "data": {"query": search_query, "url": url, "type": "video"},
                })
            if search_action == "search_images":
                url = f"https://www.google.com/search?tbm=isch&q={urllib.parse.quote(search_query)}"
                return attach_lang({
                    "category": CommandCategory.WEB_SEARCH,
                    "action": "search_images",
                    "title": f"Image Search: {search_query}",
                    "target": url,
                    "spoken_response": localize_action_reply("search_images", lang_code, query=search_query),
                    "status": ActionState.EXECUTING,
                    "data": {"query": search_query, "url": url, "type": "image"},
                })
            url = f"https://www.google.com/search?q={urllib.parse.quote(search_query)}"
            return attach_lang({
                "category": CommandCategory.WEB_SEARCH,
                "action": "search_web",
                "title": f"Web Search: {search_query}",
                "target": url,
                "spoken_response": localize_action_reply("search_web", lang_code, query=search_query),
                "status": ActionState.EXECUTING,
                "data": {"query": search_query, "url": url, "type": "web"},
            })

        # 4. BROWSER ACTIONS: KNOWN SAFE SITES
        matched_site = cls._match_site(s)
        if matched_site:
            site_key, site_url = matched_site
            site_name = SITE_DISPLAY_NAMES.get(site_key, site_key.capitalize())
            return attach_lang({
                "category": CommandCategory.BROWSER_ACTION,
                "action": "open_url",
                "title": f"Open {site_name}",
                "target": site_url,
                "spoken_response": localize_action_reply("open_url", lang_code, site=site_name),
                "status": ActionState.EXECUTING,
                "data": {
                    "url": site_url,
                    "site": site_name,
                    "fallback_link": site_url,
                    "icon": site_key,
                },
            })

        # 5. BROWSER ACTIONS: DIRECT URLs (also explicitly catches dangerous schemes like javascript: / data: / file:)
        url_match = re.search(
            r"\b((?:https?|file)://[^\s]+|(?:javascript|data|vbscript|blob):[^\s]+|www\.[^\s]+|[a-zA-Z0-9-]+\.(?:com|org|net|io|ai|dev|edu|gov)(?:/[^\s]*)?)",
            raw,
            flags=re.IGNORECASE,
        )
        if url_match and any(v in s for v in OPEN_VERBS):
            candidate_url = url_match.group(1)
            sanitized = URLValidator.sanitize_or_default(candidate_url)
            if sanitized:
                domain = urllib.parse.urlparse(sanitized).netloc
                return attach_lang({
                    "category": CommandCategory.BROWSER_ACTION,
                    "action": "open_url",
                    "title": f"Navigate to {domain}",
                    "target": sanitized,
                    "spoken_response": localize_action_reply("open_url", lang_code, site=domain),
                    "status": ActionState.EXECUTING,
                    "data": {"url": sanitized, "site": domain, "fallback_link": sanitized},
                })
            return attach_lang({
                "category": CommandCategory.BROWSER_ACTION,
                "action": "open_url",
                "title": "Invalid URL",
                "spoken_response": localize_action_reply("invalid_url", lang_code),
                "status": ActionState.FAILED,
                "data": {"error": "Invalid or unsafe web address scheme"},
            })

        # 6. LOCAL WINDOWS DESKTOP APPS
        matched_app = cls._match_desktop_app(s)
        if matched_app:
            _, app_info = matched_app
            return attach_lang({
                "category": CommandCategory.LOCAL_COMMAND,
                "action": "launch_desktop_app",
                "title": f"Launch {app_info['name']}",
                "target": app_info["cmd"],
                "spoken_response": localize_action_reply("launch_desktop_app", lang_code, app_name=app_info["name"]),
                "status": ActionState.EXECUTING,
                "data": {
                    "app_name": app_info["name"],
                    "executable": app_info["cmd"],
                    "description": app_info["desc"],
                },
            })

        # 7. TASK MANAGEMENT (Real DB creation happens in ai_service when authenticated)
        for prefix in TASK_PREFIXES:
            if s.startswith(prefix):
                task_title = raw[len(prefix):].strip(" :-,")
                if not task_title:
                    # Fallback regex
                    task_title = re.sub(re.escape(prefix), "", raw, count=1, flags=re.IGNORECASE).strip(" :-,")
                if task_title:
                    return attach_lang({
                        "category": CommandCategory.TASK_MANAGEMENT,
                        "action": "create_task",
                        "title": f"Create Task: {task_title}",
                        "spoken_response": localize_action_reply("create_task", lang_code, task_title=task_title),
                        "status": ActionState.EXECUTING,
                        "data": {"title": task_title, "priority": "MEDIUM"},
                    })

        # 8. SYSTEM DIAGNOSTICS (Real runtime metrics attached in ai_service)
        if any(w in s for w in DIAGNOSTIC_KEYWORDS):
            return attach_lang({
                "category": CommandCategory.SYSTEM_ACTION,
                "action": "system_diagnostic",
                "title": "System Diagnostics",
                "spoken_response": "",
                "status": ActionState.EXECUTING,
                "data": {},
            })

        # 9. WEATHER (Real Open-Meteo call attached in ai_service)
        if any(w in s for w in WEATHER_KEYWORDS):
            city = None
            city_match = re.search(r"\b(?:weather|temperature|forecast|mausam)\s+(?:in|at|for|lo|mein|కి|లో)\s+([A-Za-z\s]{2,30})", raw, flags=re.IGNORECASE)
            if city_match:
                city = city_match.group(1).strip()
            return attach_lang({
                "category": CommandCategory.INFORMATION_RETRIEVAL,
                "action": "get_weather",
                "title": "Meteorological Telemetry",
                "spoken_response": "",
                "status": ActionState.EXECUTING,
                "data": {"city": city or "Hyderabad"},
            })

        # 10. AI CONVERSATION (Also eligible for Gemini multilingual structured intent extraction)
        return attach_lang({
            "category": CommandCategory.AI_CONVERSATION,
            "action": "conversational_ai",
            "title": "Gemini Multilingual Core",
            "spoken_response": "",
            "status": ActionState.UNDERSTANDING,
            "data": {"query": raw},
        })

    @classmethod
    def validate_structured_intent(cls, intent_payload: Dict[str, Any], lang_code: str) -> Optional[Dict[str, Any]]:
        """
        Strictly validate an LLM-proposed structured intent against allowlists.
        The LLM can NEVER execute arbitrary shell commands or unsafe URLs.
        """
        if not isinstance(intent_payload, dict):
            return None

        intent = str(intent_payload.get("intent", "")).strip().lower()
        params = intent_payload.get("parameters") or {}
        if not isinstance(params, dict):
            params = {}

        if intent == "open_website":
            site_key = str(params.get("site", "")).strip().lower()
            raw_url = str(params.get("url", "")).strip()
            if site_key in SAFE_WEBSITES:
                url = SAFE_WEBSITES[site_key]
                name = SITE_DISPLAY_NAMES.get(site_key, site_key.capitalize())
                return {
                    "category": CommandCategory.BROWSER_ACTION,
                    "action": "open_url",
                    "target": url,
                    "status": ActionState.EXECUTING,
                    "data": {"url": url, "site": name, "fallback_link": url, "icon": site_key},
                    "default_reply": localize_action_reply("open_url", lang_code, site=name),
                }
            if raw_url:
                sanitized = URLValidator.sanitize_or_default(raw_url)
                if sanitized:
                    domain = urllib.parse.urlparse(sanitized).netloc
                    return {
                        "category": CommandCategory.BROWSER_ACTION,
                        "action": "open_url",
                        "target": sanitized,
                        "status": ActionState.EXECUTING,
                        "data": {"url": sanitized, "site": domain, "fallback_link": sanitized},
                        "default_reply": localize_action_reply("open_url", lang_code, site=domain),
                    }
            return None

        if intent in ("search_web", "search_videos", "search_images"):
            q = str(params.get("query", "")).strip()
            if not q:
                return None
            if intent == "search_videos":
                url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(q)}"
            elif intent == "search_images":
                url = f"https://www.google.com/search?tbm=isch&q={urllib.parse.quote(q)}"
            else:
                url = f"https://www.google.com/search?q={urllib.parse.quote(q)}"
            return {
                "category": CommandCategory.WEB_SEARCH,
                "action": intent,
                "target": url,
                "status": ActionState.EXECUTING,
                "data": {"query": q, "url": url, "type": intent.replace("search_", "")},
                "default_reply": localize_action_reply(intent, lang_code, query=q),
            }

        if intent == "calculate":
            expr = str(params.get("expression", "")).strip()
            if not expr:
                return None
            ok, result, msg = SafeCalculator.evaluate(expr)
            if ok:
                return {
                    "category": CommandCategory.CALCULATION,
                    "action": "calculate",
                    "target": None,
                    "status": ActionState.SUCCESS,
                    "data": {"expression": expr, "result": result, "display": f"{expr} = {result}"},
                    "default_reply": localize_action_reply("calculate", lang_code, result=result),
                }
            return None

        if intent == "launch_desktop_app":
            app_key = str(params.get("app", "")).strip().lower()
            if app_key in SAFE_DESKTOP_APPS:
                info = SAFE_DESKTOP_APPS[app_key]
                return {
                    "category": CommandCategory.LOCAL_COMMAND,
                    "action": "launch_desktop_app",
                    "target": info["cmd"],
                    "status": ActionState.EXECUTING,
                    "data": {"app_name": info["name"], "executable": info["cmd"], "description": info["desc"]},
                    "default_reply": localize_action_reply("launch_desktop_app", lang_code, app_name=info["name"]),
                }
            return None

        if intent == "create_task":
            title = str(params.get("title", "")).strip()
            if not title:
                return None
            priority = str(params.get("priority", "MEDIUM")).upper()
            if priority not in ("LOW", "MEDIUM", "HIGH", "URGENT"):
                priority = "MEDIUM"
            return {
                "category": CommandCategory.TASK_MANAGEMENT,
                "action": "create_task",
                "target": None,
                "status": ActionState.EXECUTING,
                "data": {"title": title[:200], "priority": priority},
                "default_reply": localize_action_reply("create_task", lang_code, task_title=title[:200]),
            }

        if intent == "get_time":
            now_str = datetime.now().strftime("%I:%M %p")
            return {
                "category": CommandCategory.LOCAL_COMMAND,
                "action": "get_time",
                "target": None,
                "status": ActionState.SUCCESS,
                "data": {"time": now_str, "timestamp": datetime.now().isoformat()},
                "default_reply": localize_action_reply("get_time", lang_code, time_str=now_str),
            }

        if intent == "get_date":
            date_str = datetime.now().strftime("%A, %B %d, %Y")
            return {
                "category": CommandCategory.LOCAL_COMMAND,
                "action": "get_date",
                "target": None,
                "status": ActionState.SUCCESS,
                "data": {"date": date_str, "timestamp": datetime.now().isoformat()},
                "default_reply": localize_action_reply("get_date", lang_code, date_str=date_str),
            }

        return None
