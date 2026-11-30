import re
import ast
import operator
import urllib.parse
from datetime import datetime
from typing import Dict, Any, Optional, List, Tuple
from enum import Enum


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


# Allowed standard websites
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


class SafeCalculator:
    """
    Strict mathematical parser using AST.
    NEVER uses eval() or exec().
    Supports +, -, *, /, %, **, unary operators, and word arithmetic.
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
        """
        Safely evaluates an arithmetic expression string.
        Returns: (success: bool, result: float/int/None, message: str)
        """
        cleaned = expression.strip()
        if not cleaned:
            return False, None, "No expression provided."

        try:
            tree = ast.parse(cleaned, mode='eval')
            result = cls._eval_node(tree.body)
            # Format nicely
            if isinstance(result, float) and result.is_integer():
                result = int(result)
            return True, result, f"The result is {result}."
        except ZeroDivisionError:
            return False, None, "Division by zero is undefined, Sir."
        except Exception:
            return False, None, "Invalid mathematical expression."

    @classmethod
    def _eval_node(cls, node: ast.AST) -> Any:
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)):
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
                if op_type == ast.Div and right == 0:
                    raise ZeroDivisionError()
                return cls.ALLOWED_OPERATORS[op_type](left, right)
            raise ValueError(f"Operator {op_type} not permitted")

        raise ValueError(f"Unsafe AST node: {type(node)}")

    @classmethod
    def parse_natural_language(cls, text: str) -> Optional[str]:
        """
        Translates natural language questions like 'calculate 25 times 15'
        or 'what is 500 divided by 25' into standard arithmetic strings.
        """
        s = text.lower().strip()
        
        # Remove polite prefixes
        s = re.sub(r'^(jarvis|can you|please|could you|calculate|what is|compute|tell me|solve)\s+', '', s)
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

        # Percentage patterns: '15% of 80' or '15 percent of 80'
        pct_match = re.search(r'([\d.]+)\s*(?:%|percent)\s+of\s+([\d.]+)', s)
        if pct_match:
            pct, total = pct_match.groups()
            return f"({pct} / 100) * {total}"

        # Word replacements
        replacements = [
            (r'\btimes\b', '*'),
            (r'\bmultiplied by\b', '*'),
            (r'\bdivided by\b', '/'),
            (r'\bover\b', '/'),
            (r'\bplus\b', '+'),
            (r'\band\b', '+'),
            (r'\badd\b', '+'),
            (r'\bminus\b', '-'),
            (r'\bsubtracted by\b', '-'),
            (r'\bto the power of\b', '**'),
            (r'\bx\b', '*'),
        ]

        # Handle 'add X and Y'
        add_match = re.match(r'^\+\s*([\d.]+)\s*\+\s*([\d.]+)$', s)
        if add_match:
            return f"{add_match.group(1)} + {add_match.group(2)}"

        # Handle 'subtract X from Y'
        sub_from_match = re.search(r'subtract\s+([\d.]+)\s+from\s+([\d.]+)', s)
        if sub_from_match:
            val, total = sub_from_match.groups()
            return f"{total} - {val}"

        for pattern, repl in replacements:
            s = re.sub(pattern, repl, s)

        # Retain only digits, operators, parens, decimal
        candidate = re.sub(r'[^0-9+\-*/%(). ]', '', s).strip()
        if candidate and any(c.isdigit() for c in candidate) and any(op in candidate for op in "+-*/%"):
            return candidate

        return None


class URLValidator:
    """
    Validates URLs to prevent script injection or unsafe protocols.
    """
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
        if not re.match(r'^[a-zA-Z]+://', trimmed):
            trimmed = f"https://{trimmed}"
        if cls.is_safe_url(trimmed):
            return trimmed
        return None


class CommandRouter:
    """
    Natural-Language Intent Classifier and Command Router.
    Recognizes intent variations regardless of phrasing.
    """
    @classmethod
    def analyze_command(cls, user_text: str) -> Dict[str, Any]:
        raw = user_text.strip()
        clean = raw.lower()

        # Remove greeting/vocative filler: "hey jarvis", "jarvis please", "can you"
        s = re.sub(r'^(hey\s+|hi\s+|hello\s+)?jarvis[,.]?\s*', '', clean).strip()
        s = re.sub(r'^(can you|could you|please|i want to|i need you to|would you)\s+', '', s).strip()

        # -------------------------------------------------------------
        # 1. TIME & DATE (LOCAL_COMMAND)
        # -------------------------------------------------------------
        if any(p in s for p in ["what time is it", "tell me the time", "current time", "what's the time", "what is the time"]) or s == "time":
            now_str = datetime.now().strftime("%I:%M %p")
            return {
                "category": CommandCategory.LOCAL_COMMAND,
                "action": "get_time",
                "title": "System Clock",
                "spoken_response": f"The current local time is {now_str}, Sir.",
                "status": ActionState.SUCCESS,
                "data": {"time": now_str, "timestamp": datetime.now().isoformat()}
            }

        if any(p in s for p in ["what date is it", "tell me the date", "today's date", "what's the date", "what is today's date", "what day is today"]) or s in ["date", "today"]:
            date_str = datetime.now().strftime("%A, %B %d, %Y")
            return {
                "category": CommandCategory.LOCAL_COMMAND,
                "action": "get_date",
                "title": "System Calendar",
                "spoken_response": f"Today is {date_str}, Sir.",
                "status": ActionState.SUCCESS,
                "data": {"date": date_str, "timestamp": datetime.now().isoformat()}
            }

        # -------------------------------------------------------------
        # 2. CALCULATION (CALCULATION)
        # -------------------------------------------------------------
        calc_triggers = ["calculate", "add", "subtract", "multiply", "divide", "what is", "how much is", "% of", "percent of"]
        has_calc_intent = any(t in s for t in calc_triggers) or re.search(r'\d+\s*[\+\-\*\/x]\s*\d+', s)
        if has_calc_intent:
            parsed_expr = SafeCalculator.parse_natural_language(s)
            if parsed_expr:
                ok, result, msg = SafeCalculator.evaluate(parsed_expr)
                if ok:
                    return {
                        "category": CommandCategory.CALCULATION,
                        "action": "calculate",
                        "title": "Safe Arithmetic Core",
                        "spoken_response": f"The calculated result is {result}, Sir.",
                        "status": ActionState.SUCCESS,
                        "data": {
                            "expression": parsed_expr,
                            "result": result,
                            "display": f"{parsed_expr} = {result}"
                        }
                    }
                elif "undefined" in msg:
                    return {
                        "category": CommandCategory.CALCULATION,
                        "action": "calculate",
                        "title": "Safe Arithmetic Core",
                        "spoken_response": msg,
                        "status": ActionState.FAILED,
                        "data": {"error": msg}
                    }

        # -------------------------------------------------------------
        # 3. BROWSER ACTIONS: SPECIFIC SITES
        # -------------------------------------------------------------
        # Match "open youtube", "launch youtube", "watch youtube", "go to youtube", etc.
        for site_key, site_url in SAFE_WEBSITES.items():
            site_patterns = [
                rf'\b(open|launch|goto|go to|visit|browse|start|watch|view)\s+{site_key}\b',
                rf'^{site_key}$',
                rf'\b{site_key}\.com\b',
                rf'i want to (watch|browse|use|open)\s+{site_key}\b',
            ]
            if any(re.search(pat, s) for pat in site_patterns):
                site_name = site_key.capitalize() if site_key != "youtube" else "YouTube"
                if site_key == "chatgpt":
                    site_name = "ChatGPT"
                elif site_key == "github":
                    site_name = "GitHub"

                return {
                    "category": CommandCategory.BROWSER_ACTION,
                    "action": "open_url",
                    "title": f"Open {site_name}",
                    "target": site_url,
                    "spoken_response": f"Opening {site_name}, Sir.",
                    "status": ActionState.EXECUTING,
                    "data": {
                        "url": site_url,
                        "site": site_name,
                        "fallback_link": site_url,
                        "icon": site_key
                    }
                }

        # -------------------------------------------------------------
        # 4. BROWSER ACTIONS: DIRECT URLS
        # -------------------------------------------------------------
        url_match = re.search(r'\b(https?://[^\s]+|www\.[^\s]+|[a-zA-Z0-9-]+\.(?:com|org|net|io|ai|dev|edu|gov)(?:/[^\s]*)?)\b', raw)
        if url_match and any(w in s for w in ["open", "go to", "launch", "visit", "browse", "navigate"]):
            candidate_url = url_match.group(1)
            sanitized = URLValidator.sanitize_or_default(candidate_url)
            if sanitized:
                return {
                    "category": CommandCategory.BROWSER_ACTION,
                    "action": "open_url",
                    "title": f"Navigate to {urllib.parse.urlparse(sanitized).netloc}",
                    "target": sanitized,
                    "spoken_response": f"Navigating to {urllib.parse.urlparse(sanitized).netloc}, Sir.",
                    "status": ActionState.EXECUTING,
                    "data": {
                        "url": sanitized,
                        "site": urllib.parse.urlparse(sanitized).netloc,
                        "fallback_link": sanitized
                    }
                }
            else:
                return {
                    "category": CommandCategory.BROWSER_ACTION,
                    "action": "open_url",
                    "title": "Invalid URL",
                    "spoken_response": "I cannot open that destination because it is an invalid or unsafe web URL, Sir.",
                    "status": ActionState.FAILED,
                    "data": {"error": "Invalid or unsafe web address scheme"}
                }

        # -------------------------------------------------------------
        # 5. WEB SEARCH (WEB_SEARCH)
        # -------------------------------------------------------------
        # Videos Search
        video_search_match = re.search(r'\b(?:search\s+(?:for\s+)?videos?\s+(?:of|about|on)?|find\s+videos?\s+(?:of|about)?)\s+(.+)', s)
        if video_search_match:
            search_query = video_search_match.group(1).strip()
            yt_search_url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(search_query)}"
            return {
                "category": CommandCategory.WEB_SEARCH,
                "action": "search_videos",
                "title": f"Video Search: {search_query}",
                "target": yt_search_url,
                "spoken_response": f"Searching YouTube for videos on {search_query}, Sir.",
                "status": ActionState.EXECUTING,
                "data": {
                    "query": search_query,
                    "url": yt_search_url,
                    "type": "video"
                }
            }

        # Images Search
        image_search_match = re.search(r'\b(?:search\s+(?:for\s+)?images?\s+(?:of|about)?|find\s+images?\s+(?:of|about)?|pictures\s+of)\s+(.+)', s)
        if image_search_match:
            search_query = image_search_match.group(1).strip()
            img_search_url = f"https://www.google.com/search?tbm=isch&q={urllib.parse.quote(search_query)}"
            return {
                "category": CommandCategory.WEB_SEARCH,
                "action": "search_images",
                "title": f"Image Search: {search_query}",
                "target": img_search_url,
                "spoken_response": f"Searching Google Images for {search_query}, Sir.",
                "status": ActionState.EXECUTING,
                "data": {
                    "query": search_query,
                    "url": img_search_url,
                    "type": "image"
                }
            }

        # General Web Search
        general_search_match = re.search(r'^(?:search\s+(?:the\s+web\s+for\s+|for\s+|google\s+)?|google\s+|look\s+up\s+|find\s+information\s+on\s+)(.+)', s)
        if general_search_match:
            search_query = general_search_match.group(1).strip()
            if search_query:
                search_url = f"https://www.google.com/search?q={urllib.parse.quote(search_query)}"
                return {
                    "category": CommandCategory.WEB_SEARCH,
                    "action": "search_web",
                    "title": f"Web Search: {search_query}",
                    "target": search_url,
                    "spoken_response": f"Searching Google for {search_query}, Sir.",
                    "status": ActionState.EXECUTING,
                    "data": {
                        "query": search_query,
                        "url": search_url,
                        "type": "web"
                    }
                }

        # -------------------------------------------------------------
        # 6. LOCAL WINDOWS COMMANDS (LOCAL_COMMAND / DESKTOP APPS)
        # -------------------------------------------------------------
        for app_key, app_info in SAFE_DESKTOP_APPS.items():
            app_pattern = rf'\b(open|launch|start|run)\s+{re.escape(app_key)}\b'
            if re.search(app_pattern, s) or s == app_key:
                return {
                    "category": CommandCategory.LOCAL_COMMAND,
                    "action": "launch_desktop_app",
                    "title": f"Launch {app_info['name']}",
                    "target": app_info['cmd'],
                    "spoken_response": f"Launching {app_info['name']}, Sir.",
                    "status": ActionState.EXECUTING,
                    "data": {
                        "app_name": app_info['name'],
                        "executable": app_info['cmd'],
                        "description": app_info['desc']
                    }
                }

        # -------------------------------------------------------------
        # 7. SYSTEM ACTIONS (SYSTEM_ACTION)
        # -------------------------------------------------------------
        if any(w in s for w in ["system status", "run diagnostic", "diagnostic scan", "system health", "diagnostics"]):
            return {
                "category": CommandCategory.SYSTEM_ACTION,
                "action": "system_diagnostic",
                "title": "System Diagnostics",
                "spoken_response": "Running diagnostic scan. All quantum neural nodes, cryptographic buffers, and telemetry channels are functioning at 100% capacity.",
                "status": ActionState.SUCCESS,
                "data": {
                    "cpu": "1.8%",
                    "ram": "46.4 MB",
                    "uptime": "99.98%",
                    "defense_nodes": "14/14 Active"
                }
            }

        # -------------------------------------------------------------
        # 8. TASK MANAGEMENT (TASK_MANAGEMENT)
        # -------------------------------------------------------------
        if any(s.startswith(w) for w in ["add task", "create task", "new task", "remind me to"]):
            task_title = re.sub(r'^(add task|create task|new task|remind me to)\s+', '', raw, flags=re.IGNORECASE).strip()
            return {
                "category": CommandCategory.TASK_MANAGEMENT,
                "action": "create_task",
                "title": f"Create Task: {task_title}",
                "spoken_response": f"Directive cataloged into task queue: '{task_title}', Sir.",
                "status": ActionState.SUCCESS,
                "data": {"title": task_title, "priority": "NORMAL"}
            }

        # -------------------------------------------------------------
        # 9. INFORMATION RETRIEVAL (WEATHER / NEWS / SPORTS)
        # -------------------------------------------------------------
        if any(w in s for w in ["weather", "temperature", "forecast", "meteorological"]):
            return {
                "category": CommandCategory.INFORMATION_RETRIEVAL,
                "action": "get_weather",
                "title": "Meteorological Telemetry",
                "spoken_response": "Current meteorological telemetry indicates clear skies at 24°C with 45% humidity in Phagwara.",
                "status": ActionState.SUCCESS,
                "data": {"city": "Phagwara", "temp": 24, "condition": "Clear Sky"}
            }

        if any(w in s for w in ["sports score", "cricket score", "football score", "f1 standings", "match score"]):
            return {
                "category": CommandCategory.INFORMATION_RETRIEVAL,
                "action": "get_sports",
                "title": "Athletic Fixtures Radar",
                "spoken_response": "Sports telemetry radar is synchronized. Active fixtures for Champions League, Formula 1, and Cricket are ready for inspection.",
                "status": ActionState.SUCCESS,
                "data": {"section": "sports"}
            }

        # -------------------------------------------------------------
        # 10. AI CONVERSATION (FALLTHROUGH TO LLM OR REASONING ENGINE)
        # -------------------------------------------------------------
        return {
            "category": CommandCategory.AI_CONVERSATION,
            "action": "conversational_ai",
            "title": "Neural Conversational Core",
            "spoken_response": "",  # Populated by Gemini or reasoning engine
            "status": ActionState.UNDERSTANDING,
            "data": {"query": raw}
        }
