export interface LanguageOption {
  code: string;
  label: string;
  nativeLabel: string;
  speechLocale: string;
  shortBadge: string;
}

export const LANGUAGE_OPTIONS: LanguageOption[] = [
  { code: 'auto', label: 'Auto-Detect (Recommended)', nativeLabel: 'Auto', speechLocale: 'en-IN', shortBadge: 'AUTO' },
  { code: 'en', label: 'English (India)', nativeLabel: 'English', speechLocale: 'en-IN', shortBadge: 'EN' },
  { code: 'en-US', label: 'English (US)', nativeLabel: 'English (US)', speechLocale: 'en-US', shortBadge: 'EN-US' },
  { code: 'te', label: 'Telugu', nativeLabel: 'తెలుగు', speechLocale: 'te-IN', shortBadge: 'TE' },
  { code: 'hi', label: 'Hindi', nativeLabel: 'हिन्दी', speechLocale: 'hi-IN', shortBadge: 'HI' },
  { code: 'ta', label: 'Tamil', nativeLabel: 'தமிழ்', speechLocale: 'ta-IN', shortBadge: 'TA' },
  { code: 'kn', label: 'Kannada', nativeLabel: 'ಕನ್ನಡ', speechLocale: 'kn-IN', shortBadge: 'KN' },
  { code: 'ml', label: 'Malayalam', nativeLabel: 'മലയാളം', speechLocale: 'ml-IN', shortBadge: 'ML' },
  { code: 'tinglish', label: 'Tinglish (Telugu + English)', nativeLabel: 'Tinglish', speechLocale: 'en-IN', shortBadge: 'TINGLISH' },
  { code: 'hinglish', label: 'Hinglish (Hindi + English)', nativeLabel: 'Hinglish', speechLocale: 'en-IN', shortBadge: 'HINGLISH' },
];

export const SPEECH_INPUT_LANGUAGES: LanguageOption[] = [
  { code: 'en-IN', label: 'Auto / EN-IN (Mixed)', nativeLabel: 'EN-IN', speechLocale: 'en-IN', shortBadge: 'EN-IN' },
  { code: 'te-IN', label: 'Telugu', nativeLabel: 'తెలుగు', speechLocale: 'te-IN', shortBadge: 'TE' },
  { code: 'hi-IN', label: 'Hindi', nativeLabel: 'हिन्दी', speechLocale: 'hi-IN', shortBadge: 'HI' },
  { code: 'ta-IN', label: 'Tamil', nativeLabel: 'தமிழ்', speechLocale: 'ta-IN', shortBadge: 'TA' },
  { code: 'kn-IN', label: 'Kannada', nativeLabel: 'ಕನ್ನಡ', speechLocale: 'kn-IN', shortBadge: 'KN' },
  { code: 'ml-IN', label: 'Malayalam', nativeLabel: 'മലയാളം', speechLocale: 'ml-IN', shortBadge: 'ML' },
  { code: 'en-US', label: 'English (US)', nativeLabel: 'EN-US', speechLocale: 'en-US', shortBadge: 'EN-US' },
];

export function getSpeechLocale(code?: string): string {
  if (!code || code === 'auto') return 'en-IN';
  const exact = LANGUAGE_OPTIONS.find((l) => l.code === code || l.speechLocale === code);
  if (exact) return exact.speechLocale;
  const map: Record<string, string> = {
    en: 'en-IN',
    te: 'te-IN',
    hi: 'hi-IN',
    ta: 'ta-IN',
    kn: 'kn-IN',
    ml: 'ml-IN',
    tinglish: 'en-IN',
    hinglish: 'en-IN',
    bn: 'bn-IN',
    gu: 'gu-IN',
    pa: 'pa-IN',
    ar: 'ar-SA',
    ja: 'ja-JP',
    ko: 'ko-KR',
    zh: 'zh-CN',
    ru: 'ru-RU',
    th: 'th-TH',
  };
  return map[code.toLowerCase()] || 'en-IN';
}

export function getLanguageBadge(code?: string): string {
  if (!code) return '';
  const low = code.toLowerCase();
  const found = LANGUAGE_OPTIONS.find((l) => l.code.toLowerCase() === low);
  return found ? found.shortBadge : low.toUpperCase();
}

const SCRIPT_PATTERNS: [string, RegExp][] = [
  ['te', /[\u0C00-\u0C7F]/g],
  ['hi', /[\u0900-\u097F]/g],
  ['ta', /[\u0B80-\u0BFF]/g],
  ['kn', /[\u0C80-\u0CFF]/g],
  ['ml', /[\u0D00-\u0D7F]/g],
  ['bn', /[\u0980-\u09FF]/g],
  ['gu', /[\u0A80-\u0AFF]/g],
  ['pa', /[\u0A00-\u0A7F]/g],
  ['ar', /[\u0600-\u06FF]/g],
  ['ja', /[\u3040-\u30FF]/g],
  ['ko', /[\uAC00-\uD7AF]/g],
  ['zh', /[\u4E00-\u9FFF]/g],
  ['ru', /[\u0400-\u04FF]/g],
];

const TINGLISH_WORDS = new Set([
  'chey', 'cheyyi', 'cheyandi', 'cheppu', 'cheppandi', 'cheppava', 'enti', 'entha',
  'ela', 'unnava', 'unnav', 'undi', 'ledu', 'kavali', 'veldam', 'chupinchu', 'naku',
  'naaku', 'nuvvu', 'meeru', 'namaskaram', 'enduku', 'ekkada', 'eppudu', 'bagunnava',
  'ippudu', 'teruvu', 'pettu', 'vethuku', 'samayam', 'teedi', 'kalupu', 'theesey',
  'bhaginchu', 'gurinchi', 'ivvala', 'repu', 'ninna', 'konchem',
]);

const HINGLISH_WORDS = new Set([
  'kya', 'hai', 'hain', 'kaise', 'kaisa', 'hoon', 'kholo', 'khol', 'batao', 'bataiye',
  'karo', 'karna', 'chahiye', 'nahi', 'nahin', 'haan', 'mujhe', 'mera', 'meri', 'aap',
  'bhai', 'yaar', 'namaste', 'samay', 'waqt', 'kitna', 'abhi', 'kahan', 'kyun', 'kab',
  'dikhao', 'chalao', 'jodo', 'ghatao', 'guna', 'bhag', 'tareekh', 'aaj', 'kal', 'mausam',
  'khojo', 'dhundo', 'yaad', 'dila', 'samjhao',
]);

export function detectClientLanguage(text: string): { code: string; speechLocale: string; codeMixed: boolean } {
  const cleaned = (text || '').trim();
  if (!cleaned) return { code: 'en', speechLocale: 'en-IN', codeMixed: false };

  let bestCode = '';
  let bestCount = 0;
  for (const [code, regex] of SCRIPT_PATTERNS) {
    const matches = cleaned.match(regex);
    if (matches && matches.length > bestCount) {
      bestCode = code;
      bestCount = matches.length;
    }
  }
  if (bestCode) {
    return {
      code: bestCode,
      speechLocale: getSpeechLocale(bestCode),
      codeMixed: /[A-Za-z]{2,}/.test(cleaned),
    };
  }

  const tokens = cleaned.toLowerCase().match(/[a-z]+/g) || [];
  let teScore = 0;
  let hiScore = 0;
  for (const t of tokens) {
    if (TINGLISH_WORDS.has(t)) teScore++;
    if (HINGLISH_WORDS.has(t)) hiScore++;
  }
  if (teScore >= 1 && teScore > hiScore && (teScore >= 2 || /namaskaram|cheppu|cheppandi|teruvu|vethuku|entha|bagunnava/.test(cleaned.toLowerCase()))) {
    return { code: 'tinglish', speechLocale: 'en-IN', codeMixed: true };
  }
  if (hiScore >= 1 && hiScore > teScore && (hiScore >= 2 || /namaste|kholo|batao|kaise|mujhe/.test(cleaned.toLowerCase()))) {
    return { code: 'hinglish', speechLocale: 'en-IN', codeMixed: true };
  }

  return { code: 'en', speechLocale: 'en-IN', codeMixed: false };
}

export function normalizeUnicodeDigits(text: string): string {
  const maps = [
    '०१२३४५६७८९', // Devanagari
    '౦౧౨౩౪౫౬౭౮౯', // Telugu
    '௦௧௨௩௪௫௬௭௮௯', // Tamil
    '೦೧೨೩೪೫೬೭೮೯', // Kannada
    '൦൧൨൩൪൫൬൭൮൯', // Malayalam
    '০১২৩৪৫৬৭৮৯', // Bengali
    '૦૧૨૩૪૫૬૭૮૯', // Gujarati
    '٠١٢٣٤٥٦٧٨٩', // Arabic-Indic
  ];
  let out = text || '';
  for (const set of maps) {
    for (let i = 0; i < 10; i++) {
      out = out.split(set[i]).join(String(i));
    }
  }
  return out;
}

export function localizeActionText(
  action: 'get_time' | 'get_date' | 'calculate' | 'open_url' | 'search_web' | 'search_videos' | 'search_images' | 'launch_desktop_app' | 'create_task' | 'invalid_url',
  langCode: string,
  params: Record<string, string | number> = {}
): string {
  const table: Record<string, Record<string, string>> = {
    get_time: {
      en: `The current local time is ${params.time}, Sir.`,
      te: `ప్రస్తుత సమయం ${params.time}, సర్.`,
      tinglish: `Ippudu time ${params.time} ayyindi, Sir.`,
      hi: `अभी समय ${params.time} है, सर।`,
      hinglish: `Abhi time ${params.time} ho raha hai, Sir.`,
      ta: `தற்போதைய நேரம் ${params.time}, சார்.`,
      kn: `ಈಗಿನ ಸಮಯ ${params.time}, ಸರ್.`,
      ml: `ഇപ്പോഴത്തെ സമയം ${params.time} ആണ്, സാർ.`,
    },
    get_date: {
      en: `Today is ${params.date}, Sir.`,
      te: `ఈ రోజు తేదీ ${params.date}, సర్.`,
      tinglish: `Ivvala date ${params.date}, Sir.`,
      hi: `आज की तारीख ${params.date} है, सर।`,
      hinglish: `Aaj ki date ${params.date} hai, Sir.`,
      ta: `இன்று ${params.date}, சார்.`,
      kn: `ಇಂದು ${params.date}, ಸರ್.`,
      ml: `ഇന്ന് ${params.date} ആണ്, സാർ.`,
    },
    calculate: {
      en: `The calculated result is ${params.result}, Sir.`,
      te: `గణన ఫలితం ${params.result}, సర్.`,
      tinglish: `Answer ${params.result}, Sir.`,
      hi: `गणना का परिणाम ${params.result} है, सर।`,
      hinglish: `Iska answer ${params.result} hai, Sir.`,
      ta: `கணக்கீட்டு முடிவு ${params.result}, சார்.`,
      kn: `ಲೆಕ್ಕದ ಫಲಿತಾಂಶ ${params.result}, ಸರ್.`,
      ml: `കണക്കുകൂട്ടൽ ഫലം ${params.result} ആണ്, സാർ.`,
    },
    open_url: {
      en: `Opening ${params.site}, Sir.`,
      te: `${params.site} తెరుస్తున్నాను, సర్.`,
      tinglish: `${params.site} open chestunnanu, Sir.`,
      hi: `${params.site} खोल रहा हूँ, सर।`,
      hinglish: `${params.site} open kar raha hoon, Sir.`,
      ta: `${params.site} திறக்கிறேன், சார்.`,
      kn: `${params.site} ತೆರೆಯುತ್ತಿದ್ದೇನೆ, ಸರ್.`,
      ml: `${params.site} തുറക്കുന്നു, സാർ.`,
    },
    search_web: {
      en: `Searching Google for ${params.query}, Sir.`,
      te: `Google లో '${params.query}' కోసం వెతుకుతున్నాను, సర్.`,
      tinglish: `Google lo '${params.query}' kosam search chestunnanu, Sir.`,
      hi: `Google पर '${params.query}' खोज रहा हूँ, सर।`,
      hinglish: `Google par '${params.query}' search kar raha hoon, Sir.`,
      ta: `Google-இல் '${params.query}' தேடுகிறேன், சார்.`,
      kn: `Google ನಲ್ಲಿ '${params.query}' ಹುಡುಕುತ್ತಿದ್ದೇನೆ, ಸರ್.`,
      ml: `Google-ൽ '${params.query}' തിരയുന്നു, സാർ.`,
    },
    search_videos: {
      en: `Searching YouTube for videos on ${params.query}, Sir.`,
      te: `YouTube లో '${params.query}' వీడియోల కోసం వెతుకుతున్నాను, సర్.`,
      tinglish: `YouTube lo '${params.query}' videos search chestunnanu, Sir.`,
      hi: `YouTube पर '${params.query}' के वीडियो खोज रहा हूँ, सर।`,
      hinglish: `YouTube par '${params.query}' ke videos search kar raha hoon, Sir.`,
      ta: `YouTube-இல் '${params.query}' வீடியோக்களைத் தேடுகிறேன், சார்.`,
      kn: `YouTube ನಲ್ಲಿ '${params.query}' ವೀಡಿಯೊಗಳನ್ನು ಹುಡುಕುತ್ತಿದ್ದೇನೆ, ಸರ್.`,
      ml: `YouTube-ൽ '${params.query}' വീഡിയോകൾ തിരയുന്നു, സാർ.`,
    },
    search_images: {
      en: `Searching Google Images for ${params.query}, Sir.`,
      te: `Google Images లో '${params.query}' చిత్రాల కోసం వెతుకుతున్నాను, సర్.`,
      tinglish: `Google Images lo '${params.query}' photos search chestunnanu, Sir.`,
      hi: `Google Images पर '${params.query}' की तस्वीरें खोज रहा हूँ, सर।`,
      hinglish: `Google Images par '${params.query}' ki images search kar raha hoon, Sir.`,
    },
    launch_desktop_app: {
      en: `Launching ${params.app_name}, Sir.`,
      te: `${params.app_name} ప్రారంభిస్తున్నాను, సర్.`,
      tinglish: `${params.app_name} open chestunnanu, Sir.`,
      hi: `${params.app_name} चालू कर रहा हूँ, सर।`,
      hinglish: `${params.app_name} open kar raha hoon, Sir.`,
    },
    create_task: {
      en: `Task added to your queue: '${params.title}', Sir.`,
      te: `మీ టాస్క్ జాబితాలో చేర్చబడింది: '${params.title}', సర్.`,
      tinglish: `Task add chesanu: '${params.title}', Sir.`,
      hi: `आपका टास्क जोड़ दिया गया है: '${params.title}', सर।`,
      hinglish: `Task add kar diya hai: '${params.title}', Sir.`,
    },
    invalid_url: {
      en: 'I cannot open that destination because it is an invalid or unsafe web URL, Sir.',
      te: 'ఆ URL సురక్షితం కాదు లేదా చెల్లనిది, కాబట్టి తెరవలేను, సర్.',
      tinglish: 'Aa URL safe ledu leda invalid, anduke open cheyalenu, Sir.',
      hi: 'यह URL अमान्य या असुरक्षित है, इसलिए इसे नहीं खोल सकता, सर।',
      hinglish: 'Ye URL invalid ya unsafe hai, isliye open nahi kar sakta, Sir.',
    },
  };
  return table[action]?.[langCode] || table[action]?.en || '';
}
