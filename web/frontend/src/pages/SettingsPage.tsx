import React, { useState, useEffect } from 'react';
import {
  Settings,
  User,
  Bot,
  Mic,
  Monitor,
  Shield,
  Bell,
  Laptop,
  CheckCircle2
} from 'lucide-react';
import { ApiClient } from '../services/api';
import { UserSettings } from '../types';
import { NeonButton } from '../components/common/NeonButton';
import { ThemeGallery } from '../components/theme/ThemeGallery';
import { GeminiVaultSection } from '../components/settings/GeminiVaultSection';
import { voiceEngine } from '../services/voiceEngine';
import { SPEECH_INPUT_LANGUAGES } from '../utils/languages';
import { sound } from '../utils/sound';

export const SettingsPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'account' | 'ai' | 'voice' | 'appearance' | 'privacy' | 'notifications'>('account');
  const [settings, setSettings] = useState<UserSettings | null>(null);
  const [sessions, setSessions] = useState<any[]>([
    {
      id: 1,
      device_info: 'Primary Tactical Command Node',
      browser: 'Chrome / Neural Web Engine',
      ip_address: '127.0.0.1 (Localhost)',
      last_active: new Date().toISOString(),
      is_active: true
    }
  ]);
  const [saving, setSaving] = useState(false);
  const [savedSuccess, setSavedSuccess] = useState(false);
  const [sttLang, setSttLang] = useState<string>(voiceEngine.getSettings().recognitionLang);
  const [autoTtsLang, setAutoTtsLang] = useState<boolean>(voiceEngine.getSettings().autoMatchTtsLanguage);
  const [voiceSupport, setVoiceSupport] = useState<Record<string, boolean>>(voiceEngine.getInstalledLanguageSupport());

  useEffect(() => {
    // Honor URL hash like /settings#ai
    const hash = window.location.hash.replace('#', '');
    if (['account', 'ai', 'voice', 'appearance', 'privacy', 'notifications'].includes(hash)) {
      setActiveTab(hash as any);
    }
    const timer = setTimeout(() => {
      setVoiceSupport(voiceEngine.getInstalledLanguageSupport());
    }, 600);
    return () => clearTimeout(timer);
  }, []);

  useEffect(() => {
    const fetchConfig = async () => {
      try {
        const [config, sessionList] = await Promise.all([
          ApiClient.getUserSettings(),
          ApiClient.getSessions(),
        ]);
        if (config && typeof config === 'object') {
          setSettings(config);
        }
        if (Array.isArray(sessionList)) {
          setSessions(sessionList);
        }
      } catch {}
    };
    fetchConfig();
  }, []);

  const handleUpdate = async (updates: Partial<UserSettings>) => {
    if (!settings) return;
    const newSettings = { ...settings, ...updates };
    setSettings(newSettings);
    setSaving(true);
    sound.playClick();
    try {
      await ApiClient.updateUserSettings(updates);
      setSavedSuccess(true);
      setTimeout(() => setSavedSuccess(false), 2000);
    } catch {
    } finally {
      setSaving(false);
    }
  };

  const handleRevokeOtherSessions = async () => {
    sound.playAlert();
    try {
      await ApiClient.revokeOtherSessions();
      const updated = await ApiClient.getSessions();
      if (Array.isArray(updated)) {
        setSessions(updated);
      }
    } catch {}
  };

  const tabs = [
    { id: 'account', label: 'Account & Sessions', icon: User },
    { id: 'ai', label: 'AI Parameters', icon: Bot },
    { id: 'voice', label: 'Voice & Speech', icon: Mic },
    { id: 'appearance', label: 'HUD & Appearance', icon: Monitor },
    { id: 'privacy', label: 'Privacy & Retention', icon: Shield },
    { id: 'notifications', label: 'Notifications', icon: Bell },
  ];

  return (
    <div className="max-w-5xl mx-auto space-y-6 select-none pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-hud font-black tracking-widest text-white uppercase">
            SYSTEM CONFIGURATION
          </h1>
          <p className="text-xs font-mono text-gray-400 tracking-widest uppercase mt-1">
            CUSTOMIZE J.A.R.V.I.S. INTERACTION & TELEMETRY PARAMETERS
          </p>
        </div>

        {savedSuccess && (
          <div className="px-3 py-1 rounded bg-white/5 border border-green-400 text-gray-200 text-xs font-mono flex items-center gap-1.5 animate-pulse">
            <CheckCircle2 className="w-4 h-4" />
            <span>CONFIG SAVED</span>
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-2 overflow-x-auto pb-2 border-b border-white/10">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const isSelected = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              id={tab.id}
              onClick={() => {
                sound.playClick();
                setActiveTab(tab.id as any);
              }}
              className={`flex items-center gap-2 px-4 py-2 rounded text-xs font-hud uppercase tracking-wider transition-all whitespace-nowrap border ${
                isSelected
                  ? 'bg-white/5 border-white/40 text-white shadow-[0_0_12px_rgba(255, 255, 255, 0.3)]'
                  : 'bg-black/40 border-white/10 text-gray-400 hover:text-white'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Settings Panels */}
      <div className="cyber-panel rounded-lg p-6 tech-corner-tl tech-corner-br">
        {/* ACCOUNT TAB */}
        {activeTab === 'account' && (
          <div className="space-y-6">
            <div>
              <h3 className="text-sm font-hud font-bold text-white uppercase tracking-wider mb-2">
                ACTIVE HARDWARE SESSIONS
              </h3>
              <p className="text-xs font-mono text-gray-400 mb-4">
                Active access nodes connected to this personal command center.
              </p>

              <div className="space-y-3">
                {(Array.isArray(sessions) ? sessions : []).map((s, i) => (
                  <div
                    key={s.id || i}
                    className="p-3.5 rounded bg-black/50 border border-white/10 flex items-center justify-between text-xs font-mono"
                  >
                    <div className="flex items-center gap-3">
                      <div className="p-2 rounded bg-white/5 border border-white/10 text-gray-200">
                        <Laptop className="w-4 h-4" />
                      </div>
                      <div>
                        <span className="font-bold text-white block">
                          {s.device_info || 'Terminal Node'} ({s.browser || 'Web Client'})
                        </span>
                        <span className="text-[10px] text-gray-400">
                          IP: {s.ip_address} • Last Active: {new Date(s.last_active).toLocaleString()}
                        </span>
                      </div>
                    </div>
                    <span className="text-[10px] font-hud uppercase text-white">
                      ● ACTIVE
                    </span>
                  </div>
                ))}
              </div>

              <div className="mt-6 pt-4 border-t border-white/10">
                <NeonButton
                  variant="alert"
                  size="sm"
                  onClick={handleRevokeOtherSessions}
                >
                  LOG OUT OTHER SESSIONS
                </NeonButton>
              </div>
            </div>
          </div>
        )}

        {/* AI PARAMETERS TAB */}
        {activeTab === 'ai' && settings && (
          <div className="space-y-6">
            <div>
              <h3 className="text-sm font-hud font-bold text-white uppercase tracking-wider mb-2">
                COGNITIVE ARCHITECTURE & PERSONALITY
              </h3>
              <p className="text-xs font-mono text-gray-400 mb-4">
                Configure voice demeanor, response length, and conversational tone.
              </p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs font-mono">
              <div>
                <label className="block text-gray-400 mb-1">AI PERSONALITY PROFILE:</label>
                <select
                  value={settings.ai_personality}
                  onChange={(e) => handleUpdate({ ai_personality: e.target.value })}
                  className="w-full px-3 py-2 bg-black/60 border border-white/10 rounded text-white focus:outline-none"
                >
                  <option value="jarvis">J.A.R.V.I.S. (Intelligent, Polite, Witty)</option>
                  <option value="friday">F.R.I.D.A.Y. (Direct, Tactical, Fast)</option>
                  <option value="academic">Scientific & Technical (Formal)</option>
                </select>
              </div>

              <div>
                <label className="block text-gray-400 mb-1">RESPONSE LENGTH BEHAVIOR:</label>
                <select
                  value={settings.response_length}
                  onChange={(e) => handleUpdate({ response_length: e.target.value })}
                  className="w-full px-3 py-2 bg-black/60 border border-white/10 rounded text-white focus:outline-none"
                >
                  <option value="adaptive">Adaptive (Auto-Sized)</option>
                  <option value="concise">Tactical Concise (Military style)</option>
                  <option value="exhaustive">Comprehensive Exhaustive</option>
                </select>
              </div>
            </div>

            <GeminiVaultSection settings={settings} onUpdateSettings={handleUpdate} />
          </div>
        )}

        {/* VOICE & SPEECH TAB */}
        {activeTab === 'voice' && settings && (
          <div className="space-y-6">
            <div>
              <h3 className="text-sm font-hud font-bold text-white uppercase tracking-wider mb-2">
                SPEECH RECOGNITION & SYNTHESIS
              </h3>
              <p className="text-xs font-mono text-gray-400 mb-4">
                Control speech recognition heuristics and audio playback speed.
              </p>
            </div>

            <div className="space-y-4 text-xs font-mono">
              <label className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={settings.voice_enabled}
                  onChange={(e) => handleUpdate({ voice_enabled: e.target.checked })}
                  className="w-4 h-4 accent-white"
                />
                <span className="text-white">ENABLE VOICE RECOGNITION MODULE</span>
              </label>

              <label className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={autoTtsLang}
                  onChange={(e) => {
                    setAutoTtsLang(e.target.checked);
                    voiceEngine.updateSettings({ autoMatchTtsLanguage: e.target.checked });
                  }}
                  className="w-4 h-4 accent-white"
                />
                <span className="text-white">AUTO-MATCH TEXT-TO-SPEECH VOICE TO DETECTED LANGUAGE</span>
              </label>

              <div>
                <label className="block text-gray-400 mb-1">SPEECH RECOGNITION (STT) INPUT LANGUAGE:</label>
                <select
                  value={sttLang}
                  onChange={(e) => {
                    setSttLang(e.target.value);
                    voiceEngine.updateSettings({ recognitionLang: e.target.value });
                    sound.playClick();
                  }}
                  className="w-full px-3 py-2 bg-black/60 border border-white/15 rounded text-white focus:outline-none"
                >
                  {SPEECH_INPUT_LANGUAGES.map((l) => (
                    <option key={l.code} value={l.speechLocale} className="bg-black text-white">
                      {l.label} — {l.nativeLabel} ({l.speechLocale})
                    </option>
                  ))}
                </select>
                <p className="text-[10px] text-gray-500 mt-1">
                  Use EN-IN for mixed Tinglish/Hinglish voice input, or pick Telugu/Hindi/Tamil/Kannada/Malayalam for native script dictation.
                </p>
              </div>

              <div className="p-3.5 rounded-xl bg-black/40 border border-white/10 space-y-2">
                <div className="text-[10px] font-hud uppercase tracking-wider text-gray-300">
                  DEVICE TTS VOICE READINESS (INSTALLED ON THIS BROWSER / OS)
                </div>
                <div className="flex flex-wrap gap-2">
                  {Object.entries(voiceSupport).map(([loc, ok]) => (
                    <span
                      key={loc}
                      className={`px-2.5 py-1 rounded-full border text-[10px] ${
                        ok
                          ? 'bg-green-500/15 text-green-300 border-green-500/30'
                          : 'bg-white/5 text-gray-400 border-white/15'
                      }`}
                    >
                      {loc}: {ok ? 'READY' : 'INSTALL OS PACK'}
                    </span>
                  ))}
                </div>
              </div>

              <div>
                <div className="flex justify-between text-gray-400 mb-1">
                  <span>SPEECH RATE MULTIPLIER:</span>
                  <span className="text-white">{settings.voice_speed}x</span>
                </div>
                <input
                  type="range"
                  min="0.7"
                  max="1.5"
                  step="0.1"
                  value={settings.voice_speed}
                  onChange={(e) => handleUpdate({ voice_speed: parseFloat(e.target.value) })}
                  className="w-full accent-white"
                />
              </div>
            </div>
          </div>
        )}

        {/* APPEARANCE TAB */}
        {activeTab === 'appearance' && (
          <div className="space-y-8">
            {/* Multi-Theme Selection Gallery */}
            <ThemeGallery />

            {/* Performance, Motion, & Holographic Tuning */}
            <div className="pt-6 border-t border-white/10">
              <h3 className="text-sm font-hud font-bold text-white uppercase tracking-wider mb-2">
                HOLOGRAPHIC & PERFORMANCE TUNING
              </h3>
              <p className="text-xs font-mono text-gray-400 mb-4">
                Adjust 3D rendering parameters, particle density, and motion sensitivity.
              </p>

              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4 text-xs font-mono">
                <div>
                  <label className="block text-gray-400 mb-1">GLOW INTENSITY:</label>
                  <select
                    value={settings?.glow_intensity || 'high'}
                    onChange={(e) => handleUpdate({ glow_intensity: e.target.value })}
                    className="w-full px-3 py-2 bg-black/60 border border-white/10 rounded text-white focus:outline-none"
                  >
                    <option value="high">High Luminous Aura</option>
                    <option value="normal">Standard Hologram</option>
                    <option value="low">Subtle Minimal</option>
                  </select>
                </div>

                <div>
                  <label className="block text-gray-400 mb-1">3D HOLOGRAPHIC CORE:</label>
                  <select
                    defaultValue={localStorage.getItem('jarvis_3d_enabled') || 'enabled'}
                    onChange={(e) => {
                      localStorage.setItem('jarvis_3d_enabled', e.target.value);
                      sound.playClick();
                    }}
                    className="w-full px-3 py-2 bg-black/60 border border-white/10 rounded text-white focus:outline-none"
                  >
                    <option value="enabled">Enabled (WebGL 3D Core)</option>
                    <option value="disabled">Disabled (Lightweight 2D Mode)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-gray-400 mb-1">PERFORMANCE MODE:</label>
                  <select
                    defaultValue={localStorage.getItem('jarvis_perf_mode') || 'high'}
                    onChange={(e) => {
                      localStorage.setItem('jarvis_perf_mode', e.target.value);
                      sound.playClick();
                    }}
                    className="w-full px-3 py-2 bg-black/60 border border-white/10 rounded text-white focus:outline-none"
                  >
                    <option value="high">High Fidelity (60 FPS)</option>
                    <option value="battery">Battery Saver (Optimized FPS)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-gray-400 mb-1">MOTION SENSITIVITY:</label>
                  <select
                    defaultValue={localStorage.getItem('jarvis_motion_mode') || 'standard'}
                    onChange={(e) => {
                      localStorage.setItem('jarvis_motion_mode', e.target.value);
                      sound.playClick();
                    }}
                    className="w-full px-3 py-2 bg-black/60 border border-white/10 rounded text-white focus:outline-none"
                  >
                    <option value="standard">Full Dynamic Float</option>
                    <option value="reduced">Reduced Motion (Energy Saving / Low GPU)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-gray-400 mb-1">ANIMATION INTENSITY:</label>
                  <select
                    defaultValue={localStorage.getItem('jarvis_anim_intensity') || 'high'}
                    onChange={(e) => {
                      localStorage.setItem('jarvis_anim_intensity', e.target.value);
                      sound.playClick();
                    }}
                    className="w-full px-3 py-2 bg-black/60 border border-white/10 rounded text-white focus:outline-none"
                  >
                    <option value="high">Dynamic Kinetic Orbitals</option>
                    <option value="balanced">Balanced Motion</option>
                    <option value="minimal">Minimal Ambient</option>
                  </select>
                </div>

                <div>
                  <label className="block text-gray-400 mb-1">INTERFACE SOUND EFFECTS:</label>
                  <select
                    defaultValue={localStorage.getItem('jarvis_sound_enabled') || 'true'}
                    onChange={(e) => {
                      localStorage.setItem('jarvis_sound_enabled', e.target.value);
                      sound.playClick();
                    }}
                    className="w-full px-3 py-2 bg-black/60 border border-white/10 rounded text-white focus:outline-none"
                  >
                    <option value="true">Active (Tactile Audio Feedback)</option>
                    <option value="false">Muted (Silent Protocol)</option>
                  </select>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* PRIVACY TAB */}
        {activeTab === 'privacy' && settings && (
          <div className="space-y-4 text-xs font-mono">
            <h3 className="text-sm font-hud font-bold text-white uppercase tracking-wider mb-2">
              PRIVACY & DATA RETENTION
            </h3>
            <p className="text-gray-400 mb-4">
              Control local storage and encrypted history retention policies.
            </p>

            <label className="flex items-center gap-3 cursor-pointer">
              <input
                type="checkbox"
                checked={settings.history_retention}
                onChange={(e) => handleUpdate({ history_retention: e.target.checked })}
                className="w-4 h-4 accent-white"
              />
              <span className="text-white">Retain Conversation History Locally</span>
            </label>
          </div>
        )}

        {/* NOTIFICATIONS TAB */}
        {activeTab === 'notifications' && settings && (
          <div className="space-y-4 text-xs font-mono">
            <h3 className="text-sm font-hud font-bold text-white uppercase tracking-wider mb-2">
              NOTIFICATION PREFERENCES
            </h3>

            <div className="space-y-2">
              <label className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={settings.notify_news}
                  onChange={(e) => handleUpdate({ notify_news: e.target.checked })}
                  className="w-4 h-4 accent-white"
                />
                <span className="text-white">News & Intelligence Updates</span>
              </label>

              <label className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={settings.notify_sports}
                  onChange={(e) => handleUpdate({ notify_sports: e.target.checked })}
                  className="w-4 h-4 accent-white"
                />
                <span className="text-white">Live Sports Telemetry & Scores</span>
              </label>

              <label className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={settings.notify_tasks}
                  onChange={(e) => handleUpdate({ notify_tasks: e.target.checked })}
                  className="w-4 h-4 accent-white"
                />
                <span className="text-white">Task & Agenda Notifications</span>
              </label>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
