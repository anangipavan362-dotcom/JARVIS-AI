/**
 * JARVIS Action Execution Engine (Client-Side)
 * 
 * Provides:
 * 1. Natural Language Intent Router (10 categories)
 * 2. Safe AST-free Arithmetic Parser (Zero eval() usage)
 * 3. Safe URL Validation & Protocol Filtering (Blocks javascript:, data:, file:)
 * 4. Real Browser Action Execution (window.open with popup blocker detection & fallback)
 * 5. Honest Local OS Binary Bridging
 * 6. Action Execution Status Lifecycle: IDLE -> LISTENING -> UNDERSTANDING -> EXECUTING -> SUCCESS / FAILED / NEEDS_CONFIRMATION
 */

import { detectClientLanguage, normalizeUnicodeDigits, localizeActionText } from '../utils/languages';

export type CommandCategory =
  | 'LOCAL_COMMAND'
  | 'BROWSER_ACTION'
  | 'WEB_SEARCH'
  | 'SYSTEM_ACTION'
  | 'CALCULATION'
  | 'AI_CONVERSATION'
  | 'TRANSLATION'
  | 'TASK_MANAGEMENT'
  | 'INFORMATION_RETRIEVAL'
  | 'UNKNOWN_COMMAND';

export type ActionState =
  | 'IDLE'
  | 'LISTENING'
  | 'UNDERSTANDING'
  | 'EXECUTING'
  | 'SUCCESS'
  | 'FAILED'
  | 'NEEDS_CONFIRMATION';

export interface ActionContract {
  category: CommandCategory;
  action: string;
  title: string;
  spoken_response: string;
  status: ActionState;
  target?: string;
  data?: Record<string, any>;
}

export interface ExecutionResult {
  success: boolean;
  status: ActionState;
  message: string;
  target?: string;
  opened?: boolean;
  popupBlocked?: boolean;
  fallbackUrl?: string;
  data?: Record<string, any>;
}

// Pre-approved Safe Web Destinations
export const SAFE_WEBSITES: Record<string, { name: string; url: string; icon: string }> = {
  youtube: { name: 'YouTube', url: 'https://www.youtube.com/', icon: 'youtube' },
  google: { name: 'Google', url: 'https://www.google.com/', icon: 'globe' },
  gmail: { name: 'Gmail', url: 'https://mail.google.com/', icon: 'mail' },
  github: { name: 'GitHub', url: 'https://github.com/', icon: 'github' },
  chatgpt: { name: 'ChatGPT', url: 'https://chatgpt.com/', icon: 'cpu' },
  facebook: { name: 'Facebook', url: 'https://www.facebook.com/', icon: 'facebook' },
  instagram: { name: 'Instagram', url: 'https://www.instagram.com/', icon: 'camera' },
  linkedin: { name: 'LinkedIn', url: 'https://www.linkedin.com/', icon: 'linkedin' },
  twitter: { name: 'X / Twitter', url: 'https://x.com/', icon: 'twitter' },
  x: { name: 'X', url: 'https://x.com/', icon: 'twitter' },
  reddit: { name: 'Reddit', url: 'https://www.reddit.com/', icon: 'message-square' },
  wikipedia: { name: 'Wikipedia', url: 'https://www.wikipedia.org/', icon: 'book' },
  spotify: { name: 'Spotify', url: 'https://open.spotify.com/', icon: 'music' },
  netflix: { name: 'Netflix', url: 'https://www.netflix.com/', icon: 'tv' },
};

// Safe Windows Desktop Applications
export const SAFE_DESKTOP_APPS: Record<string, { name: string; cmd: string; desc: string; webFallback?: string }> = {
  notepad: { name: 'Notepad', cmd: 'notepad.exe', desc: 'Windows Text Editor' },
  calculator: { name: 'Calculator', cmd: 'calc.exe', desc: 'Windows Calculator' },
  'file explorer': { name: 'File Explorer', cmd: 'explorer.exe', desc: 'Windows File Manager' },
  explorer: { name: 'File Explorer', cmd: 'explorer.exe', desc: 'Windows File Manager' },
  settings: { name: 'Windows Settings', cmd: 'ms-settings:', desc: 'Windows Settings Console' },
  'task manager': { name: 'Task Manager', cmd: 'taskmgr.exe', desc: 'System Process Manager' },
  'vs code': { name: 'Visual Studio Code', cmd: 'code', desc: 'VS Code Editor', webFallback: 'https://vscode.dev/' },
  vscode: { name: 'Visual Studio Code', cmd: 'code', desc: 'VS Code Editor', webFallback: 'https://vscode.dev/' },
};

/**
 * URL Validator
 * Enforces HTTPS / HTTP protocol validation and blocks javascript:, file:, data:, blob:, etc.
 */
export class URLValidator {
  private static DANGEROUS_SCHEMES = ['javascript:', 'data:', 'vbscript:', 'file:', 'blob:', 'about:'];

  public static isSafeUrl(url: string): boolean {
    if (!url || typeof url !== 'string') return false;
    const trimmed = url.trim().toLowerCase();
    for (const scheme of this.DANGEROUS_SCHEMES) {
      if (trimmed.startsWith(scheme)) return false;
    }
    try {
      const parsed = new URL(trimmed);
      return parsed.protocol === 'http:' || parsed.protocol === 'https:';
    } catch {
      return false;
    }
  }

  public static sanitizeOrDefault(url: string): string | null {
    if (!url) return null;
    let trimmed = url.trim();
    if (!/^[a-zA-Z]+:\/\//.test(trimmed)) {
      trimmed = `https://${trimmed}`;
    }
    if (this.isSafeUrl(trimmed)) {
      return trimmed;
    }
    return null;
  }
}

/**
 * Safe Arithmetic Calculator
 * Strict tokenized arithmetic evaluator without eval(), new Function(), or shell execution.
 * Supports +, -, *, /, %, ^, parentheses, unary minus, and natural language phrases.
 */
export class SafeCalculator {
  public static parseNaturalLanguage(text: string): string | null {
    let s = normalizeUnicodeDigits(text).toLowerCase().trim();

    // Remove polite prefixes & suffixes across English/Tinglish/Hinglish
    s = s.replace(/^(hey\s+|hi\s+|hello\s+)?jarvis[,.]?\s*/i, '');
    s = s.replace(/^(can you|could you|please|calculate|what is|compute|tell me|solve|how much is|cheppu|batao)\s+/i, '');
    s = s.replace(/^(the result of|the answer to|the calculation of)\s+/i, '');
    s = s.replace(/[?.!।]+$/, '').trim();

    // Explicit phrasing
    const divMatch = s.match(/divide\s+([\d.]+)\s+by\s+([\d.]+)/i);
    if (divMatch) {
      return `${divMatch[1]} / ${divMatch[2]}`;
    }

    const mulMatch = s.match(/multiply\s+([\d.]+)\s+by\s+([\d.]+)/i);
    if (mulMatch) {
      return `${mulMatch[1]} * ${mulMatch[2]}`;
    }

    const addDirectMatch = s.match(/add\s+([\d.]+)\s+(?:and|to)\s+([\d.]+)/i);
    if (addDirectMatch) {
      return `${addDirectMatch[1]} + ${addDirectMatch[2]}`;
    }

    const subDirectMatch = s.match(/subtract\s+([\d.]+)\s+from\s+([\d.]+)/i);
    if (subDirectMatch) {
      return `${subDirectMatch[2]} - ${subDirectMatch[1]}`;
    }

    // Percentages: "15% of 80" or "15 percent of 80"
    const pctMatch = s.match(/([\d.]+)\s*(?:%|percent)\s+of\s+([\d.]+)/i);
    if (pctMatch) {
      return `(${pctMatch[1]} / 100) * ${pctMatch[2]}`;
    }

    // Natural language replacements (English + Tinglish + Hinglish + native terms)
    s = s.replace(/\btimes\b/g, '*')
      .replace(/\bmultiplied by\b/g, '*')
      .replace(/\binto\b/g, '*')
      .replace(/\bdivided by\b/g, '/')
      .replace(/\bover\b/g, '/')
      .replace(/\bplus\b/g, '+')
      .replace(/\badd\b/g, '+')
      .replace(/\band\b/g, '+')
      .replace(/\bminus\b/g, '-')
      .replace(/\bsubtracted by\b/g, '-')
      .replace(/\bto the power of\b/g, '^')
      .replace(/\b(?:guna|guninchu|गुणा|హెచ్చింపు)\b/g, '*')
      .replace(/\b(?:bhag|bhaginchu|भाग|భాగహారం)\b/g, '/')
      .replace(/\b(?:jodo|kalupu|kalipithe|जोड़ो|जोड़|కూడిక)\b/g, '+')
      .replace(/\b(?:ghatao|theesey|घटाओ|తీసివేత)\b/g, '-')
      .replace(/×/g, '*')
      .replace(/÷/g, '/')
      .replace(/\bx\b/g, '*');

    // Handle "add X and Y"
    const addMatch = s.match(/^\+\s*([\d.]+)\s*\+\s*([\d.]+)$/);
    if (addMatch) {
      return `${addMatch[1]} + ${addMatch[2]}`;
    }

    // Handle "subtract X from Y"
    const subFromMatch = s.match(/subtract\s+([\d.]+)\s+from\s+([\d.]+)/);
    if (subFromMatch) {
      return `${subFromMatch[2]} - ${subFromMatch[1]}`;
    }

    // Retain only digits, operators, parentheses, decimal
    const candidate = s.replace(/[^0-9+\-*/%^(). ]/g, '').trim();
    if (candidate && /\d/.test(candidate) && /[+\-*/%^]/.test(candidate)) {
      return candidate;
    }

    return null;
  }

  public static evaluate(expression: string): { success: boolean; result: number | null; message: string } {
    try {
      const tokens = this.tokenize(expression);
      if (!tokens.length) return { success: false, result: null, message: 'Empty expression.' };
      const rpn = this.shuntingYard(tokens);
      const val = this.evalRPN(rpn);
      if (!isFinite(val)) {
        return { success: false, result: null, message: 'Division by zero is undefined, Sir.' };
      }
      return { success: true, result: val, message: `The result is ${val}.` };
    } catch (err: any) {
      return { success: false, result: null, message: err?.message || 'Invalid mathematical expression.' };
    }
  }

  private static tokenize(expr: string): string[] {
    const tokens: string[] = [];
    let i = 0;
    while (i < expr.length) {
      const c = expr[i];
      if (/\s/.test(c)) {
        i++;
        continue;
      }
      if (/[0-9.]/.test(c)) {
        let numStr = '';
        while (i < expr.length && /[0-9.]/.test(expr[i])) {
          numStr += expr[i];
          i++;
        }
        tokens.push(numStr);
        continue;
      }
      if ('+-*/%^()'.includes(c)) {
        // Handle unary minus
        if (c === '-' && (tokens.length === 0 || '+-*/%^('.includes(tokens[tokens.length - 1]))) {
          let numStr = '-';
          i++;
          while (i < expr.length && /[0-9.]/.test(expr[i])) {
            numStr += expr[i];
            i++;
          }
          if (numStr === '-') {
            tokens.push('0');
            tokens.push('-');
          } else {
            tokens.push(numStr);
          }
          continue;
        }
        tokens.push(c);
        i++;
        continue;
      }
      throw new Error(`Unexpected character: ${c}`);
    }
    return tokens;
  }

  private static shuntingYard(tokens: string[]): string[] {
    const output: string[] = [];
    const ops: string[] = [];
    const precedence: Record<string, number> = { '+': 1, '-': 1, '*': 2, '/': 2, '%': 2, '^': 3 };
    const rightAssoc: Record<string, boolean> = { '^': true };

    for (const token of tokens) {
      if (!isNaN(Number(token))) {
        output.push(token);
      } else if (token in precedence) {
        while (
          ops.length &&
          ops[ops.length - 1] in precedence &&
          ((!rightAssoc[token] && precedence[ops[ops.length - 1]] >= precedence[token]) ||
            (rightAssoc[token] && precedence[ops[ops.length - 1]] > precedence[token]))
        ) {
          output.push(ops.pop()!);
        }
        ops.push(token);
      } else if (token === '(') {
        ops.push(token);
      } else if (token === ')') {
        while (ops.length && ops[ops.length - 1] !== '(') {
          output.push(ops.pop()!);
        }
        if (!ops.length) throw new Error('Mismatched parentheses.');
        ops.pop(); // discard '('
      }
    }
    while (ops.length) {
      const op = ops.pop()!;
      if (op === '(' || op === ')') throw new Error('Mismatched parentheses.');
      output.push(op);
    }
    return output;
  }

  private static evalRPN(tokens: string[]): number {
    const stack: number[] = [];
    for (const token of tokens) {
      if (!isNaN(Number(token))) {
        stack.push(Number(token));
      } else {
        if (stack.length < 2) throw new Error('Invalid syntax in arithmetic expression.');
        const b = stack.pop()!;
        const a = stack.pop()!;
        let res = 0;
        switch (token) {
          case '+': res = a + b; break;
          case '-': res = a - b; break;
          case '*': res = a * b; break;
          case '/':
            if (b === 0) throw new Error('Division by zero is undefined, Sir.');
            res = a / b;
            break;
          case '%':
            if (b === 0) throw new Error('Modulo by zero is undefined, Sir.');
            res = a % b;
            break;
          case '^': res = Math.pow(a, b); break;
          default: throw new Error(`Unknown operator: ${token}`);
        }
        stack.push(res);
      }
    }
    if (stack.length !== 1) throw new Error('Malformed arithmetic expression.');
    return stack[0];
  }
}

/**
 * Intelligent Command Router
 * Classifies user directives into 10 categories and builds structured ActionContracts.
 */
export class CommandRouter {
  public static analyzeCommand(userText: string, preferredLanguage: string = 'auto'): ActionContract {
    const raw = (userText || '').trim();
    const detected =
      preferredLanguage && preferredLanguage !== 'auto'
        ? { code: preferredLanguage.split('-')[0], speechLocale: preferredLanguage, codeMixed: false }
        : detectClientLanguage(raw);
    const langCode = detected.code;

    let s = normalizeUnicodeDigits(raw).toLowerCase();

    // Clean polite phrasing across English/Telugu/Hindi/Tinglish/Hinglish
    s = s.replace(/^(hey\s+|hi\s+|hello\s+|namaste\s+|namaskaram\s+)?jarvis[,.]?\s*/i, '');
    s = s.replace(/^(can you|could you|please|i want to|i need you to|would you)\s+/i, '').trim();

    // 1. Time & Date (LOCAL_COMMAND)
    const timeTriggers = [
      'what time is it', 'tell me the time', 'current time', "what's the time", 'what is the time',
      'time entha', 'samayam entha', 'entha time', 'ippudu time', 'time cheppu', 'time cheppandi',
      'సమయం ఎంత', 'టైమ్ ఎంత', 'టైమ్ చెప్పు',
      'time kya hai', 'samay kya hai', 'waqt kya hai', 'kitna baja', 'time batao',
      'समय क्या है', 'टाइम क्या है', 'कितने बजे हैं',
      'நேரம் என்ன', 'ಸಮಯ ಎಷ್ಟು', 'സമയം എത്ര',
    ];
    if (s === 'time' || ['సమయం', 'समय', 'நேரம்', 'ಸಮಯ', 'സമയം'].includes(s) || timeTriggers.some((t) => s.includes(t))) {
      const now = new Date();
      const timeStr = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
      return {
        category: 'LOCAL_COMMAND',
        action: 'get_time',
        title: 'System Clock',
        spoken_response: localizeActionText('get_time', langCode, { time: timeStr }),
        status: 'SUCCESS',
        data: { time: timeStr, timestamp: now.toISOString(), detected_language: langCode },
      };
    }

    const dateTriggers = [
      'what date is it', 'tell me the date', "today's date", "what's the date", 'what day is today',
      'date entha', 'ivvala date', 'ee roju date', 'teedi entha', 'ఈ రోజు తేదీ', 'నేటి తేదీ',
      'aaj ki date', 'date kya hai', 'aaj ki tareekh', 'aaj ki tarikh', 'आज की तारीख',
      'இன்றைய தேதி', 'ಇಂದಿನ ದಿನಾಂಕ', 'ഇന്നത്തെ തീയതി',
    ];
    if (s === 'date' || s === 'today' || dateTriggers.some((t) => s.includes(t))) {
      const now = new Date();
      const dateStr = now.toLocaleDateString([], { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });
      return {
        category: 'LOCAL_COMMAND',
        action: 'get_date',
        title: 'System Calendar',
        spoken_response: localizeActionText('get_date', langCode, { date: dateStr }),
        status: 'SUCCESS',
        data: { date: dateStr, timestamp: now.toISOString(), detected_language: langCode },
      };
    }

    // 2. Calculations (CALCULATION)
    const calcTriggers = [
      'calculate', 'add', 'subtract', 'multiply', 'divide', 'what is', 'how much is', '% of', 'percent of',
      'guna', 'bhag', 'jodo', 'ghatao', 'kalupu', 'kalipithe', 'theesey', 'bhaginchu', 'guninchu', 'entha',
    ];
    const hasCalcIntent = calcTriggers.some((t) => s.includes(t)) || /\d+\s*[\+\-\*\/x×÷]\s*\d+/.test(s);
    if (hasCalcIntent) {
      const expr = SafeCalculator.parseNaturalLanguage(s);
      if (expr) {
        const evalRes = SafeCalculator.evaluate(expr);
        if (evalRes.success && evalRes.result !== null) {
          return {
            category: 'CALCULATION',
            action: 'calculate',
            title: 'Safe Arithmetic Core',
            spoken_response: localizeActionText('calculate', langCode, { result: evalRes.result }),
            status: 'SUCCESS',
            data: {
              expression: expr,
              result: evalRes.result,
              display: `${expr} = ${evalRes.result}`,
              detected_language: langCode,
            },
          };
        } else if (evalRes.message.includes('undefined') || evalRes.message.includes('zero')) {
          return {
            category: 'CALCULATION',
            action: 'calculate',
            title: 'Safe Arithmetic Core',
            spoken_response: evalRes.message,
            status: 'FAILED',
            data: { error: evalRes.message },
          };
        }
      }
    }

    // 3. Web Search (Check YouTube mixed-language search BEFORE site open!)
    const ytMixed = raw.match(/(?:youtube\s+(?:lo|par|mein|లో|पर|में))\s+(.+?)(?:\s+(?:videos?|tutorials?)?\s*(?:chupinchu|pettu|search chey\w*|vethuku|dikhao|chalao|search karo|చూపించు|పెట్టు|सर्च करो|दिखाओ))?$/i);
    if (ytMixed && ytMixed[1]?.trim()) {
      const q = ytMixed[1].trim();
      const ytUrl = `https://www.youtube.com/results?search_query=${encodeURIComponent(q)}`;
      return {
        category: 'WEB_SEARCH',
        action: 'search_videos',
        title: `Video Search: ${q}`,
        target: ytUrl,
        spoken_response: localizeActionText('search_videos', langCode, { query: q }),
        status: 'EXECUTING',
        data: { query: q, url: ytUrl, type: 'video', detected_language: langCode },
      };
    }

    // 4. Browser Actions: Specific Sites (English + Telugu/Hindi/Tamil/Kannada/Malayalam/Tinglish/Hinglish)
    const openVerbs = [
      'open', 'launch', 'goto', 'go to', 'visit', 'browse', 'start', 'watch', 'view',
      'chey', 'cheyyi', 'cheyandi', 'teruvu', 'teruvandi', 'ఓపెన్', 'తెరువు', 'తెరవండి',
      'kholo', 'khol do', 'karo', 'chalu', 'खोलो', 'चालू', 'திற', 'ತೆರೆಯಿರಿ', 'തുറക്കുക',
    ];
    const siteAliases: Record<string, string[]> = {
      youtube: ['youtube', 'యూట్యూబ్', 'यूट्यूब', 'யூடியூப்', 'ಯೂಟ್ಯೂಬ್', 'യൂട്യൂബ്'],
      google: ['google', 'గూగుల్', 'गूगल', 'கூகுள்', 'ಗೂಗಲ್', 'ഗൂഗിൾ'],
      gmail: ['gmail', 'జీమెయిల్', 'जीमेल'],
      github: ['github', 'గిట్హబ్', 'గిట్‌హబ్', 'गिटहब'],
      chatgpt: ['chatgpt', 'चैटजीपीटी'],
      facebook: ['facebook', 'फेसबुक'],
      instagram: ['instagram', 'इंस्टाग्राम'],
      linkedin: ['linkedin', 'लिंक्डइन'],
      spotify: ['spotify', 'स्पॉटिफाई'],
      netflix: ['netflix', 'नेटफ्लिक्स'],
      wikipedia: ['wikipedia', 'विकिपीडिया'],
    };

    const hasOpenVerb = openVerbs.some((v) => s.includes(v));
    for (const [siteKey, siteInfo] of Object.entries(SAFE_WEBSITES)) {
      const aliases = siteAliases[siteKey] || [siteKey];
      const matched = aliases.some((alias) => {
        if (s === alias.toLowerCase()) return true;
        if (/^[a-z0-9]+$/i.test(alias)) {
          return new RegExp(`\\b${alias}\\b`, 'i').test(s) && (hasOpenVerb || s.includes(`${alias}.com`));
        }
        return raw.includes(alias) && hasOpenVerb;
      });
      if (matched) {
        return {
          category: 'BROWSER_ACTION',
          action: 'open_url',
          title: `Open ${siteInfo.name}`,
          target: siteInfo.url,
          spoken_response: localizeActionText('open_url', langCode, { site: siteInfo.name }),
          status: 'EXECUTING',
          data: {
            url: siteInfo.url,
            site: siteInfo.name,
            fallback_link: siteInfo.url,
            icon: siteInfo.icon,
            detected_language: langCode,
          },
        };
      }
    }

    // 4. Browser Actions: Direct URLs (explicitly catches unsafe schemes like javascript:, data:, file:)
    const urlMatch = raw.match(/\b((?:https?|file):\/\/[^\s]+|(?:javascript|data|vbscript|blob):[^\s]+|www\.[^\s]+|[a-zA-Z0-9-]+\.(?:com|org|net|io|ai|dev|edu|gov)(?:\/[^\s]*)?)\b/i);
    if (urlMatch && ['open', 'go to', 'launch', 'visit', 'browse', 'navigate'].some((w) => s.includes(w))) {
      const candidateUrl = urlMatch[1];
      const sanitized = URLValidator.sanitizeOrDefault(candidateUrl);
      if (sanitized) {
        let domain = 'Destination';
        try { domain = new URL(sanitized).hostname; } catch {}
        return {
          category: 'BROWSER_ACTION',
          action: 'open_url',
          title: `Navigate to ${domain}`,
          target: sanitized,
          spoken_response: `Navigating to ${domain}, Sir.`,
          status: 'EXECUTING',
          data: {
            url: sanitized,
            site: domain,
            fallback_link: sanitized,
          },
        };
      } else {
        return {
          category: 'BROWSER_ACTION',
          action: 'open_url',
          title: 'Invalid Destination',
          spoken_response: 'I cannot open that destination because it is an invalid or unsafe web URL, Sir.',
          status: 'FAILED',
          data: { error: 'Invalid or unsafe URL scheme.' },
        };
      }
    }

    // 5. Web Search: Video Search
    const videoMatch = s.match(/\b(?:search\s+(?:for\s+)?videos?\s+(?:of|about|on)?|find\s+videos?\s+(?:of|about)?)\s+(.+)/i);
    if (videoMatch) {
      const q = videoMatch[1].trim();
      const ytUrl = `https://www.youtube.com/results?search_query=${encodeURIComponent(q)}`;
      return {
        category: 'WEB_SEARCH',
        action: 'search_videos',
        title: `Video Search: ${q}`,
        target: ytUrl,
        spoken_response: `Searching YouTube for videos on ${q}, Sir.`,
        status: 'EXECUTING',
        data: { query: q, url: ytUrl, type: 'video' },
      };
    }

    // Web Search: Image Search
    const imgMatch = s.match(/\b(?:search\s+(?:for\s+)?images?\s+(?:of|about)?|find\s+images?\s+(?:of|about)?|pictures\s+of)\s+(.+)/i);
    if (imgMatch) {
      const q = imgMatch[1].trim();
      const imgUrl = `https://www.google.com/search?tbm=isch&q=${encodeURIComponent(q)}`;
      return {
        category: 'WEB_SEARCH',
        action: 'search_images',
        title: `Image Search: ${q}`,
        target: imgUrl,
        spoken_response: `Searching Google Images for ${q}, Sir.`,
        status: 'EXECUTING',
        data: { query: q, url: imgUrl, type: 'image' },
      };
    }

    // Web Search: General
    const searchMatch = s.match(/^(?:search\s+(?:the\s+web\s+for\s+|for\s+|google\s+)?|google\s+|look\s+up\s+|find\s+information\s+on\s+)(.+)/i);
    if (searchMatch) {
      const q = searchMatch[1].trim();
      if (q) {
        const searchUrl = `https://www.google.com/search?q=${encodeURIComponent(q)}`;
        return {
          category: 'WEB_SEARCH',
          action: 'search_web',
          title: `Web Search: ${q}`,
          target: searchUrl,
          spoken_response: `Searching Google for ${q}, Sir.`,
          status: 'EXECUTING',
          data: { query: q, url: searchUrl, type: 'web' },
        };
      }
    }

    // Web Search: Suffix patterns (Tinglish / Hinglish / Indic)
    const searchSuffixes = [
      'gurinchi search chey', 'kosam search chey', 'search chey', 'search cheyyi', 'vethuku',
      'search karo', 'khojo', 'dhundo', 'గురించి సెర్చ్ చెయ్', 'సెర్చ్ చెయ్', 'सर्च करो', 'खोजो',
    ];
    for (const suffix of searchSuffixes) {
      const idx = s.lastIndexOf(suffix);
      if (idx > 1) {
        const q = raw.slice(0, idx).replace(/^(?:hey\s+|hi\s+)?jarvis[,.]?\s*/i, '').trim();
        if (q) {
          const searchUrl = `https://www.google.com/search?q=${encodeURIComponent(q)}`;
          return {
            category: 'WEB_SEARCH',
            action: 'search_web',
            title: `Web Search: ${q}`,
            target: searchUrl,
            spoken_response: localizeActionText('search_web', langCode, { query: q }),
            status: 'EXECUTING',
            data: { query: q, url: searchUrl, type: 'web', detected_language: langCode },
          };
        }
      }
    }

    // 6. Windows Desktop Applications
    for (const [appKey, appInfo] of Object.entries(SAFE_DESKTOP_APPS)) {
      const appRegex = new RegExp(`\\b${appKey}\\b`, 'i');
      if (s === appKey || (appRegex.test(s) && hasOpenVerb)) {
        return {
          category: 'LOCAL_COMMAND',
          action: 'launch_desktop_app',
          title: `Launch ${appInfo.name}`,
          target: appInfo.cmd,
          spoken_response: localizeActionText('launch_desktop_app', langCode, { app_name: appInfo.name }),
          status: 'EXECUTING',
          data: {
            app_name: appInfo.name,
            executable: appInfo.cmd,
            description: appInfo.desc,
            web_fallback: appInfo.webFallback,
            detected_language: langCode,
          },
        };
      }
    }

    // 7. System Diagnostics (never fabricate fake telemetry!)
    if (s.includes('system status') || s.includes('run diagnostic') || s.includes('diagnostic scan') || s.includes('system health') || s === 'diagnostics') {
      return {
        category: 'SYSTEM_ACTION',
        action: 'system_diagnostic',
        title: 'System Diagnostics',
        spoken_response: 'Backend diagnostic telemetry requires an active server connection.',
        status: 'EXECUTING',
        data: { detected_language: langCode },
      };
    }

    // 8. Task Management
    if (['add task', 'create task', 'new task', 'remind me to', 'task add chey', 'task add karo', 'yaad dila'].some((w) => s.startsWith(w))) {
      const taskTitle = raw.replace(/^(add task|create task|new task|remind me to|task add chey|task add karo|yaad dila(?:na| do)?)\s+/i, '').trim();
      return {
        category: 'TASK_MANAGEMENT',
        action: 'create_task',
        title: `Create Task: ${taskTitle}`,
        spoken_response: localizeActionText('create_task', langCode, { title: taskTitle }),
        status: 'SUCCESS',
        data: { title: taskTitle, priority: 'NORMAL', detected_language: langCode },
      };
    }

    // 9. Information Retrieval (let backend fetch REAL live weather instead of hardcoded values!)
    if (['weather', 'temperature', 'forecast', 'meteorological', 'mausam', 'వాతావరణం', 'मौसम'].some((w) => s.includes(w))) {
      return {
        category: 'INFORMATION_RETRIEVAL',
        action: 'get_weather',
        title: 'Meteorological Telemetry',
        spoken_response: '',
        status: 'UNDERSTANDING',
        data: { query: raw, detected_language: langCode },
      };
    }

    // 10. AI Conversation (Fallthrough to real Gemini backend!)
    return {
      category: 'AI_CONVERSATION',
      action: 'conversational_ai',
      title: 'Gemini Multilingual Core',
      spoken_response: '',
      status: 'UNDERSTANDING',
      data: { query: raw, detected_language: langCode },
    };
  }
}

/**
 * Action Executor
 * Handles actual browser execution (window.open with popup detection) and OS coordination.
 */
export class ActionExecutor {
  public static async execute(contract: ActionContract): Promise<ExecutionResult> {
    switch (contract.category) {
      case 'BROWSER_ACTION':
      case 'WEB_SEARCH': {
        const targetUrl = contract.target || contract.data?.url;
        if (!targetUrl || !URLValidator.isSafeUrl(targetUrl)) {
          return {
            success: false,
            status: 'FAILED',
            message: 'Destination URL is unsafe or invalid.',
            target: targetUrl,
          };
        }

        try {
          const openedWin = window.open(targetUrl, '_blank', 'noopener,noreferrer');
          if (!openedWin || openedWin.closed || typeof openedWin.closed === 'undefined') {
            return {
              success: true,
              status: 'SUCCESS',
              opened: false,
              popupBlocked: true,
              fallbackUrl: targetUrl,
              target: targetUrl,
              message: `Navigating to ${contract.title}. Browser popup blocker prevented automatic launch; click the link below to open.`,
              data: contract.data,
            };
          } else {
            return {
              success: true,
              status: 'SUCCESS',
              opened: true,
              popupBlocked: false,
              fallbackUrl: targetUrl,
              target: targetUrl,
              message: `Successfully launched ${contract.title}.`,
              data: contract.data,
            };
          }
        } catch (err: any) {
          return {
            success: false,
            status: 'FAILED',
            opened: false,
            fallbackUrl: targetUrl,
            target: targetUrl,
            message: `Execution error: ${err?.message || 'Access denied by browser security'}`,
            data: contract.data,
          };
        }
      }

      case 'LOCAL_COMMAND': {
        if (contract.action === 'launch_desktop_app') {
          const appName = contract.data?.app_name || 'Application';
          const webFallback = contract.data?.web_fallback;
          if (webFallback) {
            window.open(webFallback, '_blank', 'noopener,noreferrer');
          }
          return {
            success: true,
            status: 'SUCCESS',
            message: `Native binary execution for ${appName} is handled in the JARVIS Desktop runtime (desktop/jarvis.py). Web session bridged.`,
            data: contract.data,
          };
        }
        return {
          success: true,
          status: 'SUCCESS',
          message: contract.spoken_response,
          data: contract.data,
        };
      }

      case 'CALCULATION': {
        return {
          success: contract.status === 'SUCCESS',
          status: contract.status,
          message: contract.spoken_response,
          data: contract.data,
        };
      }

      case 'TASK_MANAGEMENT': {
        // Persist to local tasks storage if available
        try {
          const tasksKey = 'jarvis_local_tasks';
          const stored = localStorage.getItem(tasksKey);
          const tasks = stored ? JSON.parse(stored) : [];
          tasks.unshift({
            id: Date.now(),
            title: contract.data?.title || 'New Directive',
            priority: contract.data?.priority || 'NORMAL',
            status: 'PENDING',
            created_at: new Date().toISOString(),
          });
          localStorage.setItem(tasksKey, JSON.stringify(tasks.slice(0, 50)));
        } catch {}
        return {
          success: true,
          status: 'SUCCESS',
          message: contract.spoken_response,
          data: contract.data,
        };
      }

      case 'SYSTEM_ACTION':
      case 'INFORMATION_RETRIEVAL':
      default: {
        return {
          success: true,
          status: 'SUCCESS',
          message: contract.spoken_response,
          data: contract.data,
        };
      }
    }
  }
}
