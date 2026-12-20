import React, { useEffect, useState } from 'react';
import {
  Key,
  ShieldCheck,
  RefreshCw,
  CheckCircle2,
  AlertTriangle,
  Trash2,
  RotateCw,
  Activity,
  Globe,
} from 'lucide-react';
import { ApiClient } from '../../services/api';
import { GeminiModelInfo, QuotaReport, UserAPIKeyInfo, UserSettings } from '../../types';
import { LANGUAGE_OPTIONS } from '../../utils/languages';
import { sound } from '../../utils/sound';

interface GeminiVaultSectionProps {
  settings: UserSettings;
  onUpdateSettings: (updates: Partial<UserSettings>) => Promise<void>;
}

const STATUS_BADGES: Record<string, { label: string; cls: string }> = {
  VALID: { label: 'VALID', cls: 'bg-green-500/15 text-green-300 border-green-500/40' },
  INVALID: { label: 'INVALID', cls: 'bg-red-500/15 text-red-300 border-red-500/40' },
  QUOTA_EXHAUSTED: { label: 'QUOTA LIMIT', cls: 'bg-amber-500/15 text-amber-300 border-amber-500/40' },
  NETWORK_ERROR: { label: 'NETWORK ERR', cls: 'bg-amber-500/15 text-amber-300 border-amber-500/40' },
  REVOKED: { label: 'REVOKED', cls: 'bg-gray-500/15 text-gray-400 border-gray-500/40' },
  UNCHECKED: { label: 'UNCHECKED', cls: 'bg-white/10 text-gray-300 border-white/20' },
};

export const GeminiVaultSection: React.FC<GeminiVaultSectionProps> = ({
  settings,
  onUpdateSettings,
}) => {
  const [models, setModels] = useState<GeminiModelInfo[]>([
    { id: 'gemini-2.5-flash', name: 'Gemini 2.5 Flash', description: 'Balanced speed & multilingual reasoning.', recommended: true, tier: 'standard' },
    { id: 'gemini-2.5-pro', name: 'Gemini 2.5 Pro', description: 'Highest reasoning depth.', recommended: false, tier: 'pro' },
    { id: 'gemini-2.5-flash-lite', name: 'Gemini 2.5 Flash-Lite', description: 'Fastest lightweight model.', recommended: false, tier: 'lite' },
    { id: 'gemini-2.0-flash', name: 'Gemini 2.0 Flash', description: 'Broad compatibility fallback.', recommended: false, tier: 'legacy' },
  ]);
  const [liveModelsLoaded, setLiveModelsLoaded] = useState(false);
  const [keys, setKeys] = useState<UserAPIKeyInfo[]>([]);
  const [serverEnvConfigured, setServerEnvConfigured] = useState(false);
  const [quota, setQuota] = useState<QuotaReport | null>(null);
  const [vaultAvailable, setVaultAvailable] = useState(true);
  const [vaultError, setVaultError] = useState<string | null>(null);
  const [notice, setNotice] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  // Add key form state (cleared immediately after submit — NEVER persisted in browser!)
  const [newKeyValue, setNewKeyValue] = useState('');
  const [newKeyLabel, setNewKeyLabel] = useState('Personal Gemini Key');
  const [validateBeforeSave, setValidateBeforeSave] = useState(true);
  const [busyAction, setBusyAction] = useState<string | null>(null);

  // Rotate key inline dialog state
  const [rotatingKeyId, setRotatingKeyId] = useState<number | null>(null);
  const [rotateKeyValue, setRotateKeyValue] = useState('');
  const [rotateKeyLabel, setRotateKeyLabel] = useState('');

  const loadVaultState = async () => {
    setVaultError(null);
    try {
      const [modelsRes, keysRes, quotaRes] = await Promise.all([
        ApiClient.getAiModels(),
        ApiClient.listApiKeys(),
        ApiClient.getAiQuota(),
      ]);
      if (Array.isArray(modelsRes?.models) && modelsRes.models.length > 0) {
        setModels(modelsRes.models);
        setLiveModelsLoaded(Boolean(modelsRes.live_fetched));
      }
      if (Array.isArray(keysRes?.keys)) {
        setKeys(keysRes.keys);
        setServerEnvConfigured(Boolean(keysRes.server_env_configured));
      }
      if (quotaRes?.summary) {
        setQuota(quotaRes);
      }
      setVaultAvailable(true);
    } catch (err: any) {
      setVaultAvailable(false);
      setVaultError(
        err?.message ||
          'Backend API key vault is unreachable. Sign in to the live backend to store and manage encrypted Gemini API keys.'
      );
    }
  };

  useEffect(() => {
    loadVaultState();
  }, []);

  const handleAddKey = async (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = newKeyValue.trim();
    if (!cleaned) return;
    sound.playClick();
    setBusyAction('add');
    setNotice(null);
    try {
      const res = await ApiClient.addApiKey({
        api_key: cleaned,
        label: newKeyLabel.trim() || 'Gemini Key',
        make_active: true,
        validate_now: validateBeforeSave,
        model: settings.ai_model,
      });
      // Immediately clear secret from React state memory
      setNewKeyValue('');
      setNewKeyLabel('Personal Gemini Key');
      const vMsg = res?.validation?.message || 'API key encrypted and stored on backend.';
      setNotice({
        type: res?.validation && !res.validation.valid ? 'err' : 'ok',
        text: vMsg,
      });
      await loadVaultState();
    } catch (err: any) {
      setNotice({ type: 'err', text: err?.message || 'Failed to save API key.' });
    } finally {
      setBusyAction(null);
    }
  };

  const handleValidateStored = async (keyId: number) => {
    sound.playClick();
    setBusyAction(`val-${keyId}`);
    setNotice(null);
    try {
      const res = await ApiClient.validateApiKey({ key_id: keyId, model: settings.ai_model });
      setNotice({ type: res.valid ? 'ok' : 'err', text: res.message });
      await loadVaultState();
    } catch (err: any) {
      setNotice({ type: 'err', text: err?.message || 'Validation failed.' });
    } finally {
      setBusyAction(null);
    }
  };

  const handleActivate = async (keyId: number) => {
    sound.playClick();
    setBusyAction(`act-${keyId}`);
    setNotice(null);
    try {
      const res = await ApiClient.activateApiKey(keyId);
      setNotice({ type: 'ok', text: res.message || 'Active key updated.' });
      await loadVaultState();
    } catch (err: any) {
      setNotice({ type: 'err', text: err?.message || 'Activation failed.' });
    } finally {
      setBusyAction(null);
    }
  };

  const handleRotateSubmit = async (keyId: number) => {
    const cleaned = rotateKeyValue.trim();
    if (!cleaned) return;
    sound.playClick();
    setBusyAction(`rot-${keyId}`);
    setNotice(null);
    try {
      const res = await ApiClient.rotateApiKey(keyId, {
        new_api_key: cleaned,
        new_label: rotateKeyLabel.trim() || undefined,
        validate_now: true,
        model: settings.ai_model,
      });
      setRotateKeyValue('');
      setRotateKeyLabel('');
      setRotatingKeyId(null);
      setNotice({
        type: res?.validation && !res.validation.valid ? 'err' : 'ok',
        text: res?.validation?.message || 'Authorized key rotation complete (old key revoked).',
      });
      await loadVaultState();
    } catch (err: any) {
      setNotice({ type: 'err', text: err?.message || 'Key rotation failed.' });
    } finally {
      setBusyAction(null);
    }
  };

  const handleDelete = async (keyId: number) => {
    sound.playAlert();
    setBusyAction(`del-${keyId}`);
    setNotice(null);
    try {
      await ApiClient.deleteApiKey(keyId);
      setNotice({ type: 'ok', text: 'API key removed from backend vault.' });
      await loadVaultState();
    } catch (err: any) {
      setNotice({ type: 'err', text: err?.message || 'Could not delete key.' });
    } finally {
      setBusyAction(null);
    }
  };

  return (
    <div className="space-y-6 pt-6 border-t border-white/10">
      {/* Model & Multilingual Language Controls */}
      <div>
        <div className="flex items-center justify-between gap-2 mb-2">
          <h3 className="text-sm font-hud font-bold text-white uppercase tracking-wider flex items-center gap-2">
            <Globe className="w-4 h-4 text-white" />
            GEMINI MODEL & MULTILINGUAL ENGINE
          </h3>
          {liveModelsLoaded && (
            <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-green-500/15 text-green-300 border border-green-500/30">
              LIVE CATALOG
            </span>
          )}
        </div>
        <p className="text-xs font-mono text-gray-400 mb-4">
          Powered by the official Google Gemini SDK. Supports English, Telugu, Hindi, Tamil, Kannada, Malayalam, Tinglish, Hinglish, and all model languages.
        </p>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs font-mono">
          <div>
            <label className="block text-gray-400 mb-1">GEMINI MODEL:</label>
            <select
              value={settings.ai_model || 'gemini-2.5-flash'}
              onChange={(e) => onUpdateSettings({ ai_model: e.target.value })}
              className="w-full px-3 py-2 bg-black/60 border border-white/15 rounded text-white focus:outline-none focus:border-white/40"
            >
              {models.map((m) => (
                <option key={m.id} value={m.id} className="bg-black text-white">
                  {m.name} ({m.id}){m.recommended ? ' — Recommended' : ''}
                </option>
              ))}
            </select>
            <p className="text-[10px] text-gray-500 mt-1">
              {models.find((m) => m.id === settings.ai_model)?.description || 'Configurable supported Gemini model.'}
            </p>
          </div>

          <div>
            <label className="block text-gray-400 mb-1">RESPONSE LANGUAGE MODE:</label>
            <select
              value={settings.preferred_language || 'auto'}
              onChange={(e) => onUpdateSettings({ preferred_language: e.target.value })}
              className="w-full px-3 py-2 bg-black/60 border border-white/15 rounded text-white focus:outline-none focus:border-white/40"
            >
              {LANGUAGE_OPTIONS.map((lang) => (
                <option key={lang.code} value={lang.code} className="bg-black text-white">
                  {lang.label} — {lang.nativeLabel}
                </option>
              ))}
            </select>
            <p className="text-[10px] text-gray-500 mt-1">
              Auto-Detect matches your latest message language and keeps context when you switch languages.
            </p>
          </div>
        </div>
      </div>

      {/* Secure Backend-Encrypted API Key Vault */}
      <div className="pt-6 border-t border-white/10 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-hud font-bold text-white uppercase tracking-wider flex items-center gap-2">
              <Key className="w-4 h-4 text-white" />
              ENCRYPTED GEMINI API KEY VAULT
            </h3>
            <p className="text-xs font-mono text-gray-400 mt-1">
              Keys are encrypted at rest on the backend and never exposed in browser storage, frontend JS, GitHub, or logs.
            </p>
          </div>
          <button
            type="button"
            onClick={() => {
              sound.playClick();
              loadVaultState();
            }}
            className="px-3 py-1.5 rounded-lg bg-white/5 hover:bg-white/10 border border-white/15 text-[10px] font-mono text-white flex items-center gap-1.5 cursor-pointer"
          >
            <RefreshCw className="w-3 h-3" />
            REFRESH
          </button>
        </div>

        {/* Security & Provider Limits Notice */}
        <div className="p-3 rounded-xl bg-white/[0.03] border border-white/10 text-[11px] font-mono text-gray-300 flex items-start gap-2.5">
          <ShieldCheck className="w-4 h-4 text-white shrink-0 mt-0.5" />
          <div>
            Only add your own authorized Google AI Studio Gemini API key. Authorized rotation revokes your old key and activates the replacement. Provider quotas and rate limits are strictly respected and never bypassed.
          </div>
        </div>

        {notice && (
          <div
            className={`p-3 rounded-xl border text-xs font-mono flex items-center gap-2 ${
              notice.type === 'ok'
                ? 'bg-green-500/10 border-green-500/40 text-green-200'
                : 'bg-red-500/10 border-red-500/40 text-red-200'
            }`}
          >
            {notice.type === 'ok' ? (
              <CheckCircle2 className="w-4 h-4 shrink-0" />
            ) : (
              <AlertTriangle className="w-4 h-4 shrink-0" />
            )}
            <span>{notice.text}</span>
          </div>
        )}

        {!vaultAvailable ? (
          <div className="p-4 rounded-xl bg-amber-500/10 border border-amber-500/30 text-xs font-mono text-amber-200 space-y-1">
            <div className="font-bold flex items-center gap-2">
              <AlertTriangle className="w-4 h-4" />
              BACKEND VAULT UNAVAILABLE
            </div>
            <p>{vaultError}</p>
            <p className="text-[10px] text-amber-200/80">
              For security, API keys are never saved in browser localStorage.
            </p>
          </div>
        ) : (
          <>
            {/* Quota & Usage Summary */}
            {quota && (
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs font-mono">
                <div className="p-3 rounded-xl bg-black/50 border border-white/10">
                  <div className="text-[10px] text-gray-400">REQUESTS TODAY</div>
                  <div className="text-lg font-hud font-bold text-white mt-0.5">{quota.summary.requests_today}</div>
                </div>
                <div className="p-3 rounded-xl bg-black/50 border border-white/10">
                  <div className="text-[10px] text-gray-400">TOTAL REQUESTS</div>
                  <div className="text-lg font-hud font-bold text-white mt-0.5">{quota.summary.requests_total}</div>
                </div>
                <div className="p-3 rounded-xl bg-black/50 border border-white/10">
                  <div className="text-[10px] text-gray-400">TOKENS TRACKED</div>
                  <div className="text-lg font-hud font-bold text-white mt-0.5">{quota.summary.tokens_total}</div>
                </div>
                <div className="p-3 rounded-xl bg-black/50 border border-white/10">
                  <div className="text-[10px] text-gray-400">ERRORS RECORDED</div>
                  <div className="text-lg font-hud font-bold text-white mt-0.5">{quota.summary.errors_count}</div>
                </div>
              </div>
            )}

            {/* Add New Authorized Key Form */}
            <form onSubmit={handleAddKey} className="p-4 rounded-xl bg-black/50 border border-white/10 space-y-3 text-xs font-mono" autoComplete="off">
              <div className="text-[11px] font-hud font-bold text-white uppercase tracking-wider">
                ADD AUTHORIZED GEMINI API KEY
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <input
                  type="text"
                  value={newKeyLabel}
                  onChange={(e) => setNewKeyLabel(e.target.value)}
                  placeholder="Key Label (e.g. Personal Key)"
                  maxLength={80}
                  autoComplete="off"
                  className="px-3 py-2 bg-black/70 border border-white/15 rounded text-white focus:outline-none focus:border-white/40"
                />
                <input
                  type="password"
                  value={newKeyValue}
                  onChange={(e) => setNewKeyValue(e.target.value)}
                  placeholder="Paste Gemini API key (never saved in browser)"
                  autoComplete="new-password"
                  className="sm:col-span-2 px-3 py-2 bg-black/70 border border-white/15 rounded text-white focus:outline-none focus:border-white/40"
                />
              </div>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <label className="flex items-center gap-2 text-[11px] text-gray-300 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={validateBeforeSave}
                    onChange={(e) => setValidateBeforeSave(e.target.checked)}
                    className="w-3.5 h-3.5 accent-white"
                  />
                  Validate key with Google Gemini SDK on save
                </label>
                <button
                  type="submit"
                  disabled={!newKeyValue.trim() || busyAction === 'add'}
                  className="px-4 py-2 rounded-lg bg-white text-black font-hud font-black text-[11px] uppercase tracking-wider hover:bg-gray-200 disabled:opacity-40 cursor-pointer"
                >
                  {busyAction === 'add' ? 'SAVING & VALIDATING...' : 'ENCRYPT & SAVE KEY'}
                </button>
              </div>
            </form>

            {/* Stored Keys List */}
            <div className="space-y-2.5 text-xs font-mono">
              {keys.length === 0 ? (
                <div className="p-4 rounded-xl bg-black/40 border border-white/10 text-gray-400">
                  {serverEnvConfigured
                    ? 'No personal vault key added. Requests currently use the server-configured GEMINI_API_KEY.'
                    : 'No Gemini API keys stored yet. Add your authorized key above to enable live multilingual AI responses.'}
                </div>
              ) : (
                keys.map((k) => {
                  const badge = STATUS_BADGES[k.status] || STATUS_BADGES.UNCHECKED;
                  return (
                    <div
                      key={k.id}
                      className={`p-3.5 rounded-xl border space-y-2.5 ${
                        k.is_active ? 'bg-white/[0.05] border-white/30' : 'bg-black/40 border-white/10'
                      }`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-bold text-white">{k.label}</span>
                          <code className="px-2 py-0.5 rounded bg-black/70 border border-white/10 text-[11px] text-gray-300">
                            {k.masked_key}
                          </code>
                          <span className={`px-2 py-0.5 rounded-full border text-[9px] font-bold ${badge.cls}`}>
                            {badge.label}
                          </span>
                          {k.is_active && (
                            <span className="px-2 py-0.5 rounded-full bg-white text-black text-[9px] font-black">
                              ACTIVE
                            </span>
                          )}
                        </div>

                        <div className="flex flex-wrap items-center gap-1.5">
                          {!k.is_revoked && (
                            <button
                              type="button"
                              onClick={() => handleValidateStored(k.id)}
                              disabled={busyAction === `val-${k.id}`}
                              className="px-2.5 py-1 rounded bg-white/5 hover:bg-white/15 border border-white/15 text-[10px] text-white cursor-pointer"
                            >
                              {busyAction === `val-${k.id}` ? 'Checking...' : 'Validate'}
                            </button>
                          )}
                          {!k.is_active && !k.is_revoked && (
                            <button
                              type="button"
                              onClick={() => handleActivate(k.id)}
                              disabled={busyAction === `act-${k.id}`}
                              className="px-2.5 py-1 rounded bg-white/10 hover:bg-white text-[10px] text-white hover:text-black border border-white/20 cursor-pointer"
                            >
                              Set Active
                            </button>
                          )}
                          {!k.is_revoked && (
                            <button
                              type="button"
                              onClick={() => {
                                setRotatingKeyId(rotatingKeyId === k.id ? null : k.id);
                                setRotateKeyLabel(`${k.label} (Rotated)`);
                                setRotateKeyValue('');
                              }}
                              className="px-2.5 py-1 rounded bg-white/5 hover:bg-white/15 border border-white/15 text-[10px] text-white flex items-center gap-1 cursor-pointer"
                            >
                              <RotateCw className="w-3 h-3" />
                              Rotate
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={() => handleDelete(k.id)}
                            disabled={busyAction === `del-${k.id}`}
                            className="p-1.5 rounded bg-red-500/10 hover:bg-red-500/25 border border-red-500/30 text-red-300 cursor-pointer"
                            title="Delete key from vault"
                          >
                            <Trash2 className="w-3 h-3" />
                          </button>
                        </div>
                      </div>

                      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[10px] text-gray-400">
                        <span className="flex items-center gap-1">
                          <Activity className="w-3 h-3" />
                          Today: {k.requests_today} • Total: {k.requests_total} • Tokens: {k.tokens_total} • Errors: {k.errors_count}
                        </span>
                        {k.last_validated_at && (
                          <span>Validated: {new Date(k.last_validated_at).toLocaleString()}</span>
                        )}
                      </div>

                      {k.last_error && (
                        <div className="text-[10px] text-amber-300 bg-amber-500/10 border border-amber-500/20 rounded px-2.5 py-1.5">
                          {k.last_error}
                        </div>
                      )}

                      {rotatingKeyId === k.id && (
                        <div className="pt-2 border-t border-white/10 space-y-2">
                          <div className="text-[10px] text-gray-300">
                            Enter your new authorized replacement key (this will revoke {k.masked_key} and activate the new key):
                          </div>
                          <div className="flex flex-col sm:flex-row gap-2">
                            <input
                              type="password"
                              value={rotateKeyValue}
                              onChange={(e) => setRotateKeyValue(e.target.value)}
                              placeholder="New authorized Gemini API key"
                              autoComplete="new-password"
                              className="flex-1 px-3 py-1.5 bg-black/80 border border-white/20 rounded text-white text-xs focus:outline-none"
                            />
                            <button
                              type="button"
                              onClick={() => handleRotateSubmit(k.id)}
                              disabled={!rotateKeyValue.trim() || busyAction === `rot-${k.id}`}
                              className="px-3 py-1.5 rounded bg-white text-black font-hud font-bold text-[10px] uppercase cursor-pointer disabled:opacity-40"
                            >
                              {busyAction === `rot-${k.id}` ? 'Rotating...' : 'Confirm Rotation'}
                            </button>
                          </div>
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </div>

            {quota?.notice && (
              <p className="text-[10px] font-mono text-gray-500">{quota.notice}</p>
            )}
          </>
        )}
      </div>
    </div>
  );
};
