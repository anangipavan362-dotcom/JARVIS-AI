// ============================================================================
// J.A.R.V.I.S. MULTILINGUAL VOICE AI & SPEECH SYNTHESIS ENGINE
// Real-time Multilingual STT, Language-Matched TTS & Viseme Audio Analysis
// Synchronized with Holographic 3D Iron Man / Digital Human Avatar
// ============================================================================

import { ApiClient } from './api';
import { getSpeechLocale, detectClientLanguage } from '../utils/languages';

export type AvatarState = 'IDLE' | 'LISTENING' | 'THINKING' | 'SPEAKING' | 'PROCESSING' | 'ERROR' | 'SLEEPING';

export interface VoiceSettings {
  pitch: number;
  rate: number;
  volume: number;
  voiceIndex: number;
  continuous: boolean;
  recognitionLang: string; // e.g. 'en-IN', 'te-IN', 'hi-IN', 'ta-IN', 'kn-IN', 'ml-IN', 'en-US'
  autoMatchTtsLanguage: boolean;
}

type StateListener = (state: AvatarState) => void;
type AudioLevelListener = (level: number) => void;
type TranscriptListener = (transcript: string, isFinal: boolean) => void;
type ActionResultListener = (result: any) => void;
type NoticeListener = (notice: string | null) => void;

class VoiceEngine {
  private state: AvatarState = 'IDLE';
  private audioLevel: number = 0;
  private settings: VoiceSettings = {
    pitch: 1.0,
    rate: 1.0,
    volume: 1.0,
    voiceIndex: 0,
    continuous: false,
    recognitionLang: localStorage.getItem('jarvis_stt_lang') || 'en-IN',
    autoMatchTtsLanguage: localStorage.getItem('jarvis_tts_auto_lang') !== 'false',
  };

  private recognition: any = null;
  private audioContext: AudioContext | null = null;
  private analyser: AnalyserNode | null = null;
  private mediaStream: MediaStream | null = null;
  private animFrameId: number | null = null;
  private speechOscillatorTimer: any = null;
  private availableVoices: SpeechSynthesisVoice[] = [];

  private stateListeners: Set<StateListener> = new Set();
  private audioListeners: Set<AudioLevelListener> = new Set();
  private transcriptListeners: Set<TranscriptListener> = new Set();
  private actionListeners: Set<ActionResultListener> = new Set();
  private noticeListeners: Set<NoticeListener> = new Set();

  constructor() {
    this.initVoices();
  }

  private emitNotice(notice: string | null): void {
    this.noticeListeners.forEach((fn) => fn(notice));
  }

  private initVoices(): void {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) return;

    const loadVoices = () => {
      const voices = window.speechSynthesis.getVoices();
      if (voices.length > 0) {
        this.availableVoices = voices;
        const preferred = voices.findIndex(
          (v) =>
            v.lang.startsWith('en') &&
            (v.name.includes('Natural') ||
              v.name.includes('Google') ||
              v.name.includes('David') ||
              v.name.includes('George') ||
              v.name.includes('Daniel') ||
              v.name.includes('Guy'))
        );
        if (preferred >= 0) {
          this.settings.voiceIndex = preferred;
        }
      }
    };

    loadVoices();
    window.speechSynthesis.onvoiceschanged = loadVoices;
  }

  public isSpeechRecognitionSupported(): boolean {
    if (typeof window === 'undefined') return false;
    return Boolean((window as any).SpeechRecognition || (window as any).webkitSpeechRecognition);
  }

  public isSpeechSynthesisSupported(): boolean {
    return typeof window !== 'undefined' && 'speechSynthesis' in window;
  }

  public getVoices(): SpeechSynthesisVoice[] {
    return this.availableVoices;
  }

  public findBestVoiceForLocale(locale: string): SpeechSynthesisVoice | null {
    if (!this.availableVoices.length) return null;
    const target = (locale || 'en-IN').toLowerCase();
    const base = target.split('-')[0];

    // 1. Exact locale match (e.g., te-in)
    const exact = this.availableVoices.find((v) => v.lang.toLowerCase() === target);
    if (exact) return exact;

    // 2. Prefix language match (e.g., te, hi, ta, kn, ml)
    const prefix = this.availableVoices.find((v) => v.lang.toLowerCase().startsWith(base));
    if (prefix) return prefix;

    // 3. Name match fallback (some browsers label voices by language name)
    const langNames: Record<string, string> = {
      te: 'telugu',
      hi: 'hindi',
      ta: 'tamil',
      kn: 'kannada',
      ml: 'malayalam',
    };
    if (langNames[base]) {
      const byName = this.availableVoices.find((v) => v.name.toLowerCase().includes(langNames[base]));
      if (byName) return byName;
    }

    return null;
  }

  public getInstalledLanguageSupport(): Record<string, boolean> {
    return {
      'en-IN': Boolean(this.findBestVoiceForLocale('en-IN') || this.findBestVoiceForLocale('en-US')),
      'te-IN': Boolean(this.findBestVoiceForLocale('te-IN')),
      'hi-IN': Boolean(this.findBestVoiceForLocale('hi-IN')),
      'ta-IN': Boolean(this.findBestVoiceForLocale('ta-IN')),
      'kn-IN': Boolean(this.findBestVoiceForLocale('kn-IN')),
      'ml-IN': Boolean(this.findBestVoiceForLocale('ml-IN')),
    };
  }

  public getSettings(): VoiceSettings {
    return { ...this.settings };
  }

  public updateSettings(partial: Partial<VoiceSettings>): void {
    this.settings = { ...this.settings, ...partial };
    if (partial.recognitionLang) {
      try {
        localStorage.setItem('jarvis_stt_lang', partial.recognitionLang);
      } catch {}
    }
    if (typeof partial.autoMatchTtsLanguage === 'boolean') {
      try {
        localStorage.setItem('jarvis_tts_auto_lang', String(partial.autoMatchTtsLanguage));
      } catch {}
    }
  }

  public getState(): AvatarState {
    return this.state;
  }

  public setState(next: AvatarState): void {
    if (this.state === next) return;
    this.state = next;
    this.stateListeners.forEach((fn) => fn(next));
  }

  public getAudioLevel(): number {
    return this.audioLevel;
  }

  private setAudioLevel(lvl: number): void {
    const clamped = Math.max(0, Math.min(1, lvl));
    this.audioLevel = clamped;
    this.audioListeners.forEach((fn) => fn(clamped));
  }

  public onStateChange(listener: StateListener): () => void {
    this.stateListeners.add(listener);
    listener(this.state);
    return () => this.stateListeners.delete(listener);
  }

  public onAudioLevel(listener: AudioLevelListener): () => void {
    this.audioListeners.add(listener);
    return () => this.audioListeners.delete(listener);
  }

  public onTranscript(listener: TranscriptListener): () => void {
    this.transcriptListeners.add(listener);
    return () => this.transcriptListeners.delete(listener);
  }

  public onActionResult(listener: ActionResultListener): () => void {
    this.actionListeners.add(listener);
    return () => this.actionListeners.delete(listener);
  }

  public onNotice(listener: NoticeListener): () => void {
    this.noticeListeners.add(listener);
    return () => this.noticeListeners.delete(listener);
  }

  private async setupMicrophoneAnalysis(): Promise<void> {
    try {
      if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        this.mediaStream = stream;

        const AudioCtx = window.AudioContext || (window as any).webkitAudioContext;
        if (!AudioCtx) return;

        this.audioContext = new AudioCtx();
        const source = this.audioContext.createMediaStreamSource(stream);
        this.analyser = this.audioContext.createAnalyser();
        this.analyser.fftSize = 256;
        source.connect(this.analyser);

        const bufferLength = this.analyser.frequencyBinCount;
        const dataArray = new Uint8Array(bufferLength);

        const pollAudio = () => {
          if (!this.analyser || this.state !== 'LISTENING') return;
          this.analyser.getByteFrequencyData(dataArray);

          let sum = 0;
          for (let i = 0; i < bufferLength; i++) {
            sum += dataArray[i];
          }
          const avg = sum / bufferLength;
          const norm = Math.min(1.0, Math.pow(avg / 128.0, 1.4));
          this.setAudioLevel(norm);

          this.animFrameId = requestAnimationFrame(pollAudio);
        };

        pollAudio();
      }
    } catch {
      this.emitNotice('Microphone permission unavailable. You can still type commands below.');
    }
  }

  private teardownMicrophoneAnalysis(): void {
    if (this.animFrameId) {
      cancelAnimationFrame(this.animFrameId);
      this.animFrameId = null;
    }
    if (this.mediaStream) {
      this.mediaStream.getTracks().forEach((track) => track.stop());
      this.mediaStream = null;
    }
    if (this.audioContext && this.audioContext.state !== 'closed') {
      this.audioContext.close().catch(() => {});
      this.audioContext = null;
    }
    this.analyser = null;
  }

  public async startListening(langOverride?: string): Promise<boolean> {
    if (typeof window === 'undefined') return false;

    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (!SpeechRecognition) {
      this.emitNotice('Speech recognition is not supported in this browser. Use Chrome or Edge, or type below.');
      this.setState('ERROR');
      return false;
    }

    this.stopSpeaking();
    this.emitNotice(null);

    try {
      await this.setupMicrophoneAnalysis();

      const recog = new SpeechRecognition();
      recog.continuous = this.settings.continuous;
      recog.interimResults = true;
      recog.lang = langOverride || this.settings.recognitionLang || 'en-IN';

      recog.onstart = () => {
        this.setState('LISTENING');
      };

      recog.onresult = (event: any) => {
        let interimText = '';
        let finalText = '';

        for (let i = event.resultIndex; i < event.results.length; ++i) {
          if (event.results[i].isFinal) {
            finalText += event.results[i][0].transcript;
          } else {
            interimText += event.results[i][0].transcript;
          }
        }

        const text = finalText || interimText;
        this.transcriptListeners.forEach((fn) => fn(text, Boolean(finalText)));

        if (finalText.trim().length > 0) {
          this.stopListening();
          this.processDirective(finalText.trim(), recog.lang);
        }
      };

      recog.onerror = (ev: any) => {
        const err = ev?.error || 'unknown';
        if (err !== 'no-speech' && err !== 'aborted') {
          this.emitNotice(`Speech recognition error (${err}) for locale ${recog.lang}.`);
        }
        this.setState('ERROR');
        setTimeout(() => {
          if (this.state === 'ERROR') this.setState('IDLE');
        }, 1800);
      };

      recog.onend = () => {
        this.teardownMicrophoneAnalysis();
        if (this.state === 'LISTENING') {
          this.setState('IDLE');
        }
      };

      this.recognition = recog;
      recog.start();
      return true;
    } catch {
      this.emitNotice('Could not start speech recognition.');
      this.setState('ERROR');
      return false;
    }
  }

  public stopListening(): void {
    if (this.recognition) {
      try {
        this.recognition.stop();
      } catch {}
      this.recognition = null;
    }
    this.teardownMicrophoneAnalysis();
    if (this.state === 'LISTENING') {
      this.setState('IDLE');
    }
    this.setAudioLevel(0);
  }

  public speak(text: string, langCode?: string): Promise<void> {
    return new Promise((resolve) => {
      if (typeof window === 'undefined' || !('speechSynthesis' in window) || !text?.trim()) {
        this.setState('IDLE');
        resolve();
        return;
      }

      this.stopSpeaking();
      this.setState('SPEAKING');

      const utterance = new SpeechSynthesisUtterance(text);
      const detected = langCode ? { code: langCode, speechLocale: getSpeechLocale(langCode) } : detectClientLanguage(text);
      const targetLocale = detected.speechLocale;
      utterance.lang = targetLocale;

      if (this.settings.autoMatchTtsLanguage) {
        const matchedVoice = this.findBestVoiceForLocale(targetLocale);
        if (matchedVoice) {
          utterance.voice = matchedVoice;
          this.emitNotice(null);
        } else if (!targetLocale.startsWith('en')) {
          this.emitNotice(
            `No native ${targetLocale} TTS voice is installed on this device. Text response is shown accurately; install the OS language pack for native speech playback.`
          );
          if (this.availableVoices[this.settings.voiceIndex]) {
            utterance.voice = this.availableVoices[this.settings.voiceIndex];
          }
        } else if (this.availableVoices[this.settings.voiceIndex]) {
          utterance.voice = this.availableVoices[this.settings.voiceIndex];
        }
      } else if (this.availableVoices[this.settings.voiceIndex]) {
        utterance.voice = this.availableVoices[this.settings.voiceIndex];
      }

      utterance.pitch = this.settings.pitch;
      utterance.rate = this.settings.rate;
      utterance.volume = this.settings.volume;

      let phase = 0;
      this.speechOscillatorTimer = setInterval(() => {
        phase += 0.35;
        const speechWave =
          Math.sin(phase) * 0.4 +
          Math.sin(phase * 2.3) * 0.3 +
          Math.cos(phase * 0.7) * 0.2 +
          0.3;
        this.setAudioLevel(Math.max(0.08, Math.min(0.95, speechWave)));
      }, 50);

      utterance.onend = () => {
        this.cleanupSpeech();
        if (this.settings.continuous) {
          this.startListening();
        } else {
          this.setState('IDLE');
        }
        resolve();
      };

      utterance.onerror = () => {
        this.cleanupSpeech();
        this.setState('IDLE');
        resolve();
      };

      window.speechSynthesis.speak(utterance);
    });
  }

  public stopSpeaking(): void {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    this.cleanupSpeech();
    if (this.state === 'SPEAKING') {
      this.setState('IDLE');
    }
  }

  private cleanupSpeech(): void {
    if (this.speechOscillatorTimer) {
      clearInterval(this.speechOscillatorTimer);
      this.speechOscillatorTimer = null;
    }
    this.setAudioLevel(0);
  }

  public async processDirective(command: string, sttLocale?: string): Promise<string> {
    this.setState('THINKING');

    try {
      const preferred =
        sttLocale && !sttLocale.startsWith('en') ? sttLocale.split('-')[0] : undefined;
      const res = await ApiClient.sendChatMessage(command, undefined, preferred);
      const answer =
        res?.response ||
        res?.message?.content ||
        res?.content ||
        'No response received from the backend.';

      this.actionListeners.forEach((fn) => fn(res));

      await this.speak(answer, res?.speech_locale || res?.detected_language);
      return answer;
    } catch (err: any) {
      this.setState('ERROR');
      const errMsg = err?.message || 'Unable to process directive right now.';
      this.emitNotice(errMsg);
      this.actionListeners.forEach((fn) => fn({ status: 'FAILED', response: errMsg, error_code: 'NETWORK_ERROR' }));
      return errMsg;
    }
  }

  public interrupt(): void {
    this.stopListening();
    this.stopSpeaking();
    this.setState('IDLE');
  }
}

export const voiceEngine = new VoiceEngine();
