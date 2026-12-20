import re
from typing import Dict, Any, Tuple

SUPPORTED_LANGUAGES: Dict[str, Dict[str, str]] = {
    "auto": {
        "name": "Auto-Detect",
        "native_name": "Auto-Detect",
        "speech_locale": "en-IN",
        "script": "auto",
    },
    "en": {
        "name": "English",
        "native_name": "English",
        "speech_locale": "en-IN",
        "script": "latin",
    },
    "te": {
        "name": "Telugu",
        "native_name": "తెలుగు",
        "speech_locale": "te-IN",
        "script": "telugu",
    },
    "hi": {
        "name": "Hindi",
        "native_name": "हिन्दी",
        "speech_locale": "hi-IN",
        "script": "devanagari",
    },
    "ta": {
        "name": "Tamil",
        "native_name": "தமிழ்",
        "speech_locale": "ta-IN",
        "script": "tamil",
    },
    "kn": {
        "name": "Kannada",
        "native_name": "ಕನ್ನಡ",
        "speech_locale": "kn-IN",
        "script": "kannada",
    },
    "ml": {
        "name": "Malayalam",
        "native_name": "മലയാളം",
        "speech_locale": "ml-IN",
        "script": "malayalam",
    },
    "tinglish": {
        "name": "Tinglish (Telugu + English)",
        "native_name": "Tinglish",
        "speech_locale": "en-IN",
        "script": "latin",
    },
    "hinglish": {
        "name": "Hinglish (Hindi + English)",
        "native_name": "Hinglish",
        "speech_locale": "en-IN",
        "script": "latin",
    },
    "bn": {"name": "Bengali", "native_name": "বাংলা", "speech_locale": "bn-IN", "script": "bengali"},
    "gu": {"name": "Gujarati", "native_name": "ગુજરાતી", "speech_locale": "gu-IN", "script": "gujarati"},
    "pa": {"name": "Punjabi", "native_name": "ਪੰਜਾਬੀ", "speech_locale": "pa-IN", "script": "gurmukhi"},
    "or": {"name": "Odia", "native_name": "ଓଡ଼ିଆ", "speech_locale": "or-IN", "script": "odia"},
    "ar": {"name": "Arabic", "native_name": "العربية", "speech_locale": "ar-SA", "script": "arabic"},
    "ja": {"name": "Japanese", "native_name": "日本語", "speech_locale": "ja-JP", "script": "japanese"},
    "ko": {"name": "Korean", "native_name": "한국어", "speech_locale": "ko-KR", "script": "korean"},
    "zh": {"name": "Chinese", "native_name": "中文", "speech_locale": "zh-CN", "script": "cjk"},
    "ru": {"name": "Russian", "native_name": "Русский", "speech_locale": "ru-RU", "script": "cyrillic"},
    "th": {"name": "Thai", "native_name": "ไทย", "speech_locale": "th-TH", "script": "thai"},
}

# High-precision Unicode script character ranges
_SCRIPT_RANGES = [
    ("te", re.compile(r"[\u0C00-\u0C7F]")),
    ("hi", re.compile(r"[\u0900-\u097F]")),
    ("ta", re.compile(r"[\u0B80-\u0BFF]")),
    ("kn", re.compile(r"[\u0C80-\u0CFF]")),
    ("ml", re.compile(r"[\u0D00-\u0D7F]")),
    ("bn", re.compile(r"[\u0980-\u09FF]")),
    ("gu", re.compile(r"[\u0A80-\u0AFF]")),
    ("pa", re.compile(r"[\u0A00-\u0A7F]")),
    ("or", re.compile(r"[\u0B00-\u0B7F]")),
    ("ar", re.compile(r"[\u0600-\u06FF]")),
    ("ja", re.compile(r"[\u3040-\u30FF]")),
    ("ko", re.compile(r"[\uAC00-\uD7AF]")),
    ("zh", re.compile(r"[\u4E00-\u9FFF]")),
    ("ru", re.compile(r"[\u0400-\u04FF]")),
    ("th", re.compile(r"[\u0E00-\u0E7F]")),
]

# Strong Tinglish (Romanized Telugu + English) lexicon
_TINGLISH_STRONG = {
    "chey", "cheyyi", "cheyandi", "cheppu", "cheppandi", "cheppava", "cheptha", "cheppu",
    "enti", "entha", "ela", "unnava", "unnav", "unnaru", "undi", "unnayi", "ledu", "levu",
    "kavali", "kavaali", "veldam", "chudali", "chupinchu", "chupinchandi", "naku", "naaku",
    "nuvvu", "meeru", "manam", "namaskaram", "enduku", "ekkada", "eppudu", "evaru",
    "bagunnava", "bagunnara", "bagundi", "ippudu", "pampinchu", "teruvu", "teruvandi",
    "pettu", "kottu", "telusu", "telsu", "teliyadu", "avunu", "kaadu", "kadu", "vethuku",
    "vetuku", "samayam", "teedi", "kalupu", "kalipi", "theesey", "theesi", "bhaginchu",
    "gurinchi", "ra", "andi", "guru", "mama", "em", "emi", "ani", "lo", "ki", "nundi",
    "kosam", "kooda", "kuda", "chala", "konchem", "koncham", "malli", "tarvata", "ivvala",
    "repu", "ninna", "panichey", "cheyachu", "vachindi", "vastundi", "vellu", "raava",
}

_TINGLISH_PHRASES = [
    r"\bopen\s+chey\w*\b",
    r"\bsearch\s+chey\w*\b",
    r"\bcalculate\s+chey\w*\b",
    r"\badd\s+chey\w*\b",
    r"\bstart\s+chey\w*\b",
    r"\bplay\s+chey\w*\b",
    r"\bela\s+unn\w*\b",
    r"\bem\s+chestunn\w*\b",
    r"\btime\s+entha\b",
    r"\bdate\s+entha\b",
    r"\bsamayam\s+entha\b",
    r"\bnaku\s+\w+",
    r"\bnaaku\s+\w+",
    r"\bcheppu\b",
    r"\bcheppandi\b",
    r"\bteruvu\b",
    r"\bvethuku\b",
    r"\bchupinchu\b",
]

# Strong Hinglish (Romanized Hindi + English) lexicon
_HINGLISH_STRONG = {
    "kya", "hai", "hain", "kaise", "kaisa", "kaisi", "hun", "hoon", "kholo", "khol",
    "kholna", "batao", "bata", "bataiye", "karo", "karna", "kariye", "chahiye", "nahi",
    "nahin", "haan", "han", "mujhe", "mera", "meri", "mere", "tum", "aap", "bhai",
    "yaar", "namaste", "samay", "waqt", "kitna", "kitni", "kitne", "abhi", "kahan",
    "kyun", "kyo", "kab", "sunao", "dikhao", "chalao", "band", "shuru", "tera", "teri",
    "uska", "uski", "kuch", "bahut", "bohot", "accha", "acha", "theek", "thik", "wala",
    "wali", "mein", "banao", "likho", "jodo", "ghatao", "guna", "bhag", "tareekh",
    "tarikh", "aaj", "kal", "parso", "mausam", "khojo", "dhundo", "dhoondo", "yaad",
    "dila", "dilao", "aur", "par", "lekin", "matlab", "samjhao", "samjha", "padho",
    "sikhao", "madad", "zaroori", "chalo", "bhejo", "dikhana", "sunna",
}

_HINGLISH_PHRASES = [
    r"\bkya\s+hai\b",
    r"\bkaise\s+ho\b",
    r"\btime\s+kya\b",
    r"\bdate\s+kya\b",
    r"\bopen\s+karo\b",
    r"\bsearch\s+karo\b",
    r"\bcalculate\s+karo\b",
    r"\badd\s+karo\b",
    r"\bchalu\s+karo\b",
    r"\bband\s+karo\b",
    r"\bkhol\s+do\b",
    r"\byaad\s+dila\w*\b",
    r"\bmujhe\s+\w+",
    r"\bkholo\b",
    r"\bbatao\b",
    r"\bmera\s+\w+",
    r"\baaj\s+ka\b",
]

# Native Unicode digit translation tables -> ASCII 0-9
_UNICODE_DIGIT_MAP = str.maketrans(
    "०१२३४५६७८९"  # Devanagari
    "౦౧౨౩౪౫౬౭౮౯"  # Telugu
    "௦௧௨௩௪௫௬௭௮௯"  # Tamil
    "೦೧೨೩೪೫೬೭೮೯"  # Kannada
    "൦൧൨൩൪൫൬൭൮൯"  # Malayalam
    "০১২৩৪৫৬৭৮৯"  # Bengali
    "૦૧૨૩૪૫૬૭૮૯"  # Gujarati
    "٠١٢٣٤٥٦٧٨٩",  # Arabic-Indic
    "0123456789" * 8,
)


def normalize_digits(text: str) -> str:
    """Convert Indic / Arabic-Indic numerals into standard ASCII digits."""
    return (text or "").translate(_UNICODE_DIGIT_MAP)


def detect_language(text: str, preferred_language: str = "auto") -> Dict[str, Any]:
    """
    Detect language, script, and code-mixing from user text.
    Supports English, Telugu, Hindi, Tamil, Kannada, Malayalam, Tinglish, Hinglish,
    plus other major non-Latin scripts. For other Latin-script languages (Spanish,
    French, German, etc.), Gemini itself detects and matches automatically.
    """
    cleaned = (text or "").strip()
    pref = (preferred_language or "auto").strip().lower()
    if pref.startswith("en-"):
        pref = "en"
    elif pref.startswith("te-"):
        pref = "te"
    elif pref.startswith("hi-"):
        pref = "hi"
    elif pref.startswith("ta-"):
        pref = "ta"
    elif pref.startswith("kn-"):
        pref = "kn"
    elif pref.startswith("ml-"):
        pref = "ml"

    # Explicit non-auto override
    if pref != "auto" and pref in SUPPORTED_LANGUAGES:
        meta = SUPPORTED_LANGUAGES[pref]
        return {
            "code": pref,
            "name": meta["name"],
            "native_name": meta["native_name"],
            "speech_locale": meta["speech_locale"],
            "script": meta["script"],
            "code_mixed": pref in ("tinglish", "hinglish"),
            "source": "user_preference",
        }

    if not cleaned:
        meta = SUPPORTED_LANGUAGES["en"]
        return {
            "code": "en",
            "name": meta["name"],
            "native_name": meta["native_name"],
            "speech_locale": meta["speech_locale"],
            "script": meta["script"],
            "code_mixed": False,
            "source": "default",
        }

    # 1. Check non-Latin Unicode scripts first (count characters to handle mixed scripts)
    script_counts = []
    for code, pattern in _SCRIPT_RANGES:
        matches = pattern.findall(cleaned)
        if matches:
            script_counts.append((code, len(matches)))

    if script_counts:
        script_counts.sort(key=lambda x: x[1], reverse=True)
        top_code, _ = script_counts[0]
        has_latin_words = bool(re.search(r"[A-Za-z]{2,}", cleaned))
        meta = SUPPORTED_LANGUAGES.get(top_code, SUPPORTED_LANGUAGES["en"])
        return {
            "code": top_code,
            "name": meta["name"],
            "native_name": meta["native_name"],
            "speech_locale": meta["speech_locale"],
            "script": meta["script"],
            "code_mixed": has_latin_words,
            "source": "script_detection",
        }

    # 2. Check Latin-script Tinglish & Hinglish code-mixed markers
    lower = cleaned.lower()
    tokens = re.findall(r"[a-z]+", lower)
    token_set = set(tokens)

    te_score = len(token_set.intersection(_TINGLISH_STRONG))
    hi_score = len(token_set.intersection(_HINGLISH_STRONG))

    for pat in _TINGLISH_PHRASES:
        if re.search(pat, lower):
            te_score += 2

    for pat in _HINGLISH_PHRASES:
        if re.search(pat, lower):
            hi_score += 2

    # Disambiguate ties using specific distinctive markers
    if te_score >= 2 and te_score > hi_score:
        meta = SUPPORTED_LANGUAGES["tinglish"]
        return {
            "code": "tinglish",
            "name": meta["name"],
            "native_name": meta["native_name"],
            "speech_locale": meta["speech_locale"],
            "script": "latin",
            "code_mixed": True,
            "source": "lexical_detection",
        }

    if hi_score >= 2 and hi_score > te_score:
        meta = SUPPORTED_LANGUAGES["hinglish"]
        return {
            "code": "hinglish",
            "name": meta["name"],
            "native_name": meta["native_name"],
            "speech_locale": meta["speech_locale"],
            "script": "latin",
            "code_mixed": True,
            "source": "lexical_detection",
        }

    # 3. Single strong unique word check (e.g. "namaskaram", "cheppu", "kholo", "namaste")
    if token_set.intersection({"namaskaram", "cheppu", "cheppandi", "bagunnava", "unnava", "teruvu", "vethuku"}):
        meta = SUPPORTED_LANGUAGES["tinglish"]
        return {
            "code": "tinglish",
            "name": meta["name"],
            "native_name": meta["native_name"],
            "speech_locale": meta["speech_locale"],
            "script": "latin",
            "code_mixed": True,
            "source": "lexical_detection",
        }

    if token_set.intersection({"namaste", "kholo", "batao", "chahiye", "kaise", "mujhe"}):
        meta = SUPPORTED_LANGUAGES["hinglish"]
        return {
            "code": "hinglish",
            "name": meta["name"],
            "native_name": meta["native_name"],
            "speech_locale": meta["speech_locale"],
            "script": "latin",
            "code_mixed": True,
            "source": "lexical_detection",
        }

    # Default English (Gemini will still auto-match any other Latin language like Spanish/French/German)
    meta = SUPPORTED_LANGUAGES["en"]
    return {
        "code": "en",
        "name": meta["name"],
        "native_name": meta["native_name"],
        "speech_locale": meta["speech_locale"],
        "script": "latin",
        "code_mixed": False,
        "source": "default",
    }


def get_language_prompt_instruction(lang_info: Dict[str, Any]) -> str:
    code = lang_info.get("code", "en")
    if code == "tinglish":
        return (
            "Respond naturally in Tinglish (Telugu written in English/Latin letters mixed naturally with English technical words). "
            "Match the user's friendly, respectful tone (e.g. 'Cheppandi Sir', 'Avunu'). Keep technical terms in English."
        )
    if code == "hinglish":
        return (
            "Respond naturally in Hinglish (Hindi written in English/Latin letters mixed naturally with English technical words). "
            "Match the user's respectful tone (e.g. 'Ji Sir', 'Bilkul'). Keep technical terms in English."
        )
    if code == "te":
        return "Respond fluently in Telugu (తెలుగు script). Keep technical identifiers, URLs, and code clear."
    if code == "hi":
        return "Respond fluently in Hindi (हिन्दी Devanagari script). Keep technical identifiers, URLs, and code clear."
    if code == "ta":
        return "Respond fluently in Tamil (தமிழ் script). Keep technical identifiers, URLs, and code clear."
    if code == "kn":
        return "Respond fluently in Kannada (ಕನ್ನಡ script). Keep technical identifiers, URLs, and code clear."
    if code == "ml":
        return "Respond fluently in Malayalam (മലയാളം script). Keep technical identifiers, URLs, and code clear."
    if code != "en" and code in SUPPORTED_LANGUAGES:
        return f"Respond fluently in {lang_info['name']} ({lang_info['native_name']})."
    return (
        "Automatically detect the exact language and script of the user's LATEST message (English, Telugu, Hindi, Tamil, "
        "Kannada, Malayalam, Tinglish, Hinglish, or any other language) and reply in that SAME language and script, "
        "while preserving full conversation context even if earlier turns were in different languages."
    )


def localize_action_reply(action: str, lang_code: str, **kwargs) -> str:
    """Natural, localized confirmation text for real executed actions."""
    site = kwargs.get("site", "")
    query = kwargs.get("query", "")
    time_str = kwargs.get("time_str", "")
    date_str = kwargs.get("date_str", "")
    result = kwargs.get("result", "")
    app_name = kwargs.get("app_name", "")
    task_title = kwargs.get("task_title", "")

    templates: Dict[str, Dict[str, str]] = {
        "get_time": {
            "en": f"The current local time is {time_str}, Sir.",
            "te": f"ప్రస్తుత సమయం {time_str}, సర్.",
            "tinglish": f"Ippudu time {time_str} ayyindi, Sir.",
            "hi": f"अभी समय {time_str} है, सर।",
            "hinglish": f"Abhi time {time_str} ho raha hai, Sir.",
            "ta": f"தற்போதைய நேரம் {time_str}, சார்.",
            "kn": f"ಈಗಿನ ಸಮಯ {time_str}, ಸರ್.",
            "ml": f"ഇപ്പോഴത്തെ സമയം {time_str} ആണ്, സാർ.",
        },
        "get_date": {
            "en": f"Today is {date_str}, Sir.",
            "te": f"ఈ రోజు తేదీ {date_str}, సర్.",
            "tinglish": f"Ivvala date {date_str}, Sir.",
            "hi": f"आज की तारीख {date_str} है, सर।",
            "hinglish": f"Aaj ki date {date_str} hai, Sir.",
            "ta": f"இன்று {date_str}, சார்.",
            "kn": f"ಇಂದು {date_str}, ಸರ್.",
            "ml": f"ഇന്ന് {date_str} ആണ്, സാർ.",
        },
        "calculate": {
            "en": f"The calculated result is {result}, Sir.",
            "te": f"గణన ఫలితం {result}, సర్.",
            "tinglish": f"Answer {result}, Sir.",
            "hi": f"गणना का परिणाम {result} है, सर।",
            "hinglish": f"Iska answer {result} hai, Sir.",
            "ta": f"கணக்கீட்டு முடிவு {result}, சார்.",
            "kn": f"ಲೆಕ್ಕದ ಫಲಿತಾಂಶ {result}, ಸರ್.",
            "ml": f"കണക്കുകൂട്ടൽ ഫലം {result} ആണ്, സാർ.",
        },
        "open_url": {
            "en": f"Opening {site}, Sir.",
            "te": f"{site} తెరుస్తున్నాను, సర్.",
            "tinglish": f"{site} open chestunnanu, Sir.",
            "hi": f"{site} खोल रहा हूँ, सर।",
            "hinglish": f"{site} open kar raha hoon, Sir.",
            "ta": f"{site} திறக்கிறேன், சார்.",
            "kn": f"{site} ತೆರೆಯುತ್ತಿದ್ದೇನೆ, ಸರ್.",
            "ml": f"{site} തുറക്കുന്നു, സാർ.",
        },
        "search_web": {
            "en": f"Searching Google for {query}, Sir.",
            "te": f"Google లో '{query}' కోసం వెతుకుతున్నాను, సర్.",
            "tinglish": f"Google lo '{query}' kosam search chestunnanu, Sir.",
            "hi": f"Google पर '{query}' खोज रहा हूँ, सर।",
            "hinglish": f"Google par '{query}' search kar raha hoon, Sir.",
            "ta": f"Google-இல் '{query}' தேடுகிறேன், சார்.",
            "kn": f"Google ನಲ್ಲಿ '{query}' ಹುಡುಕುತ್ತಿದ್ದೇನೆ, ಸರ್.",
            "ml": f"Google-ൽ '{query}' തിരയുന്നു, സാർ.",
        },
        "search_videos": {
            "en": f"Searching YouTube for videos on {query}, Sir.",
            "te": f"YouTube లో '{query}' వీడియోల కోసం వెతుకుతున్నాను, సర్.",
            "tinglish": f"YouTube lo '{query}' videos search chestunnanu, Sir.",
            "hi": f"YouTube पर '{query}' के वीडियो खोज रहा हूँ, सर।",
            "hinglish": f"YouTube par '{query}' ke videos search kar raha hoon, Sir.",
            "ta": f"YouTube-இல் '{query}' வீடியோக்களைத் தேடுகிறேன், சார்.",
            "kn": f"YouTube ನಲ್ಲಿ '{query}' ವೀಡಿಯೊಗಳನ್ನು ಹುಡುಕುತ್ತಿದ್ದೇನೆ, ಸರ್.",
            "ml": f"YouTube-ൽ '{query}' വീഡിയോകൾ തിരയുന്നു, സാർ.",
        },
        "search_images": {
            "en": f"Searching Google Images for {query}, Sir.",
            "te": f"Google Images లో '{query}' చిత్రాల కోసం వెతుకుతున్నాను, సర్.",
            "tinglish": f"Google Images lo '{query}' photos search chestunnanu, Sir.",
            "hi": f"Google Images पर '{query}' की तस्वीरें खोज रहा हूँ, सर।",
            "hinglish": f"Google Images par '{query}' ki images search kar raha hoon, Sir.",
            "ta": f"Google Images-இல் '{query}' படங்களைத் தேடுகிறேன், சார்.",
            "kn": f"Google Images ನಲ್ಲಿ '{query}' ಚಿತ್ರಗಳನ್ನು ಹುಡುಕುತ್ತಿದ್ದೇನೆ, ಸರ್.",
            "ml": f"Google Images-ൽ '{query}' ചിത്രങ്ങൾ തിരയുന്നു, സാർ.",
        },
        "launch_desktop_app": {
            "en": f"Launching {app_name}, Sir.",
            "te": f"{app_name} ప్రారంభిస్తున్నాను, సర్.",
            "tinglish": f"{app_name} open chestunnanu, Sir.",
            "hi": f"{app_name} चालू कर रहा हूँ, सर।",
            "hinglish": f"{app_name} open kar raha hoon, Sir.",
            "ta": f"{app_name} தொடங்குகிறேன், சார்.",
            "kn": f"{app_name} ತೆರೆಯುತ್ತಿದ್ದೇನೆ, ಸರ್.",
            "ml": f"{app_name} തുറക്കുന്നു, സാർ.",
        },
        "create_task": {
            "en": f"Task added to your queue: '{task_title}', Sir.",
            "te": f"మీ టాస్క్ జాబితాలో చేర్చబడింది: '{task_title}', సర్.",
            "tinglish": f"Task add chesanu: '{task_title}', Sir.",
            "hi": f"आपका टास्क जोड़ दिया गया है: '{task_title}', सर।",
            "hinglish": f"Task add kar diya hai: '{task_title}', Sir.",
            "ta": f"பணி சேர்க்கப்பட்டது: '{task_title}', சார்.",
            "kn": f"ಕಾರ್ಯ ಸೇರಿಸಲಾಗಿದೆ: '{task_title}', ಸರ್.",
            "ml": f"ടാസ്ക് ചേർത്തു: '{task_title}', സാർ.",
        },
        "invalid_url": {
            "en": "I cannot open that destination because it is an invalid or unsafe URL, Sir.",
            "te": "ఆ URL సురక్షితం కాదు లేదా చెల్లనిది, కాబట్టి తెరవలేను, సర్.",
            "tinglish": "Aa URL safe ledu leda invalid, anduke open cheyalenu, Sir.",
            "hi": "यह URL अमान्य या असुरक्षित है, इसलिए इसे नहीं खोल सकता, सर।",
            "hinglish": "Ye URL invalid ya unsafe hai, isliye open nahi kar sakta, Sir.",
        },
    }

    action_map = templates.get(action, {})
    return action_map.get(lang_code) or action_map.get("en") or ""


def localize_error_message(error_code: str, lang_code: str, detail: str = "") -> str:
    """Honest, localized error explanations — never fabricated AI answers."""
    messages: Dict[str, Dict[str, str]] = {
        "API_KEY_MISSING": {
            "en": "No Gemini API key is configured. Add your authorized key in Settings → AI Parameters to enable live multilingual AI responses. Local actions (open websites, search, math, time, tasks) work without a key.",
            "te": "Gemini API కీ సెటప్ చేయబడలేదు. లైవ్ AI సమాధానాల కోసం Settings → AI Parameters లో మీ API కీని జోడించండి. లోకల్ కమాండ్స్ కీ లేకుండానే పనిచేస్తాయి.",
            "tinglish": "Gemini API key configure cheyaledu, Sir. Live AI answers kosam Settings → AI Parameters lo mee API key add cheyandi. Local actions (YouTube, search, math, time) key lekundane pani chestayi.",
            "hi": "कोई Gemini API कुंजी कॉन्फ़िगर नहीं है। लाइव AI उत्तरों के लिए Settings → AI Parameters में अपनी अधिकृत API कुंजी जोड़ें। लोकल कमांड बिना कुंजी के काम करते हैं।",
            "hinglish": "Gemini API key configure nahi hai, Sir. Live AI answers ke liye Settings → AI Parameters mein apni authorized API key add karein. Local actions bina key ke kaam karte hain.",
            "ta": "Gemini API விசை அமைக்கப்படவில்லை. Settings → AI Parameters-இல் உங்கள் API விசையைச் சேர்க்கவும்.",
            "kn": "Gemini API ಕೀ ಕಾನ್ಫಿಗರ್ ಆಗಿಲ್ಲ. Settings → AI Parameters ನಲ್ಲಿ ನಿಮ್ಮ API ಕೀ ಸೇರಿಸಿ.",
            "ml": "Gemini API കീ സജ്ജമാക്കിയിട്ടില്ല. Settings → AI Parameters-ൽ നിങ്ങളുടെ API കീ ചേർക്കുക.",
        },
        "INVALID_API_KEY": {
            "en": "The configured Gemini API key was rejected by Google (invalid or revoked). Please verify or rotate your key in Settings → AI Parameters.",
            "tinglish": "Mee Gemini API key invalid leda expired ani Google reject chesindi, Sir. Dayachesi Settings → AI Parameters lo check chesi rotate cheyandi.",
            "hinglish": "Aapki Gemini API key invalid ya revoked hai, Google ne reject kar di. Settings → AI Parameters mein verify ya rotate karein.",
            "te": "మీ Gemini API కీ చెల్లనిదిగా తిరస్కరించబడింది. దయచేసి Settings → AI Parameters లో సరిచూడండి లేదా కొత్త కీని అప్‌డేట్ చేయండి.",
            "hi": "आपकी Gemini API कुंजी अमान्य है या रद्द कर दी गई है। कृपया Settings → AI Parameters में जांचें या रोटेट करें।",
        },
        "MODEL_UNAVAILABLE": {
            "en": f"The selected Gemini model is unavailable or not supported for this key. {detail} Select another supported model in Settings → AI Parameters.".strip(),
            "tinglish": f"Select chesina Gemini model available ledu, Sir. {detail} Settings → AI Parameters lo vere supported model choose cheyandi.".strip(),
            "hinglish": f"Selected Gemini model abhi available nahi hai. {detail} Settings → AI Parameters mein doosra supported model chunein.".strip(),
        },
        "QUOTA_EXHAUSTED": {
            "en": "Your Gemini API quota or rate limit has been reached. JARVIS respects provider limits and will not bypass them. Please wait before retrying, switch to a lighter model, or check your Google AI Studio quota.",
            "tinglish": "Mee Gemini API quota / rate limit reach ayyindi, Sir. Provider limits ni bypass cheyam. Konchem sepu aagi try cheyandi, leda Settings lo lighter model select cheyandi.",
            "hinglish": "Aapki Gemini API quota ya rate limit poori ho gayi hai. Provider limits ko bypass nahi kiya jayega. Thodi der baad try karein ya Settings mein lighter model chunein.",
            "te": "మీ Gemini API కోటా లేదా రేట్ లిమిట్ పూర్తయింది. దయచేసి కొంత సమయం తర్వాత మళ్లీ ప్రయత్నించండి లేదా తేలికైన మోడల్‌ను ఎంచుకోండి.",
            "hi": "आपकी Gemini API कोटा या रेट लिमिट पूरी हो गई है। कृपया थोड़ी देर बाद फिर से प्रयास करें या हल्का मॉडल चुनें।",
        },
        "NETWORK_ERROR": {
            "en": "Unable to reach Google Gemini right now due to a network or connectivity error. Local commands remain available.",
            "tinglish": "Network issue valla Google Gemini ki connect avvaledu, Sir. Local actions matram pani chestayi.",
            "hinglish": "Network error ki wajah se Google Gemini se connect nahi ho pa raha. Local commands kaam karte rahenge.",
        },
        "PROVIDER_ERROR": {
            "en": f"Google Gemini returned an unexpected error. {detail}".strip(),
        },
    }
    bucket = messages.get(error_code, messages["PROVIDER_ERROR"])
    return bucket.get(lang_code) or bucket.get("en") or "Unable to reach AI provider."
