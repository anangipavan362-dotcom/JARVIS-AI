import React, { createContext, useContext, useState, useEffect, useCallback, useMemo } from 'react';
import { THEMES, DEFAULT_THEME_ID, ThemeDefinition } from '../theme/themes';
import { ApiClient } from '../services/api';
import { sound } from '../utils/sound';

interface ThemeContextType {
  activeTheme: ThemeDefinition;
  activeThemeId: string;
  previewTheme: ThemeDefinition | null;
  isPreviewing: boolean;
  effectiveTheme: ThemeDefinition; // Either previewTheme or activeTheme
  setPreview: (themeId: string | null) => void;
  applyTheme: (themeId?: string) => Promise<void>;
  cancelPreview: () => void;
  themes: ThemeDefinition[];
}

const ThemeContext = createContext<ThemeContextType | undefined>(undefined);

export const ThemeProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [activeThemeId, setActiveThemeId] = useState<string>(() => {
    try {
      const saved = localStorage.getItem('jarvis_theme');
      if (saved && THEMES[saved]) return saved;
    } catch {}
    return DEFAULT_THEME_ID;
  });

  const [previewThemeId, setPreviewThemeId] = useState<string | null>(null);

  const activeTheme = useMemo(() => THEMES[activeThemeId] || THEMES[DEFAULT_THEME_ID], [activeThemeId]);
  const previewTheme = useMemo(() => (previewThemeId && THEMES[previewThemeId] ? THEMES[previewThemeId] : null), [previewThemeId]);
  const isPreviewing = !!previewTheme;
  const effectiveTheme = previewTheme || activeTheme;

  // Apply CSS variables to root element dynamically
  const applyThemeToDOM = useCallback((theme: ThemeDefinition) => {
    if (typeof document === 'undefined') return;
    const root = document.documentElement;
    const { colors } = theme;

    root.style.setProperty('--theme-primary', colors.primary);
    root.style.setProperty('--theme-secondary', colors.secondary);
    root.style.setProperty('--theme-accent', colors.accent);
    root.style.setProperty('--theme-bg', colors.bg);
    root.style.setProperty('--theme-panel-bg', colors.panelBg);
    root.style.setProperty('--theme-border', colors.border);
    root.style.setProperty('--theme-border-glow', colors.borderGlow);
    root.style.setProperty('--theme-glow-shadow', colors.glowShadow);
    root.style.setProperty('--theme-text', colors.text);
    root.style.setProperty('--theme-text-muted', colors.textMuted);
    root.style.setProperty('--theme-button-bg', colors.buttonBg);
    root.style.setProperty('--theme-button-text', colors.buttonText);
    root.style.setProperty('--theme-badge-bg', colors.badgeBg);
    root.style.setProperty('--theme-badge-text', colors.badgeText);

    document.body.style.backgroundColor = colors.bg;
    root.setAttribute('data-theme', theme.id);
  }, []);

  // Update DOM variables whenever effectiveTheme changes
  useEffect(() => {
    applyThemeToDOM(effectiveTheme);
  }, [effectiveTheme, applyThemeToDOM]);

  // Sync with backend profile settings on mount if available
  useEffect(() => {
    const fetchRemoteSettings = async () => {
      try {
        const localTheme = localStorage.getItem('jarvis_theme');
        const settings = await ApiClient.getUserSettings();
        if (!localTheme && settings?.theme && THEMES[settings.theme] && settings.theme !== activeThemeId) {
          setActiveThemeId(settings.theme);
          localStorage.setItem('jarvis_theme', settings.theme);
        }
      } catch {}
    };
    fetchRemoteSettings();
  }, [activeThemeId]);

  const setPreview = useCallback((themeId: string | null) => {
    if (!themeId) {
      setPreviewThemeId(null);
      return;
    }
    if (THEMES[themeId]) {
      sound.playProcessing();
      setPreviewThemeId(themeId);
    }
  }, []);

  const cancelPreview = useCallback(() => {
    sound.playClick();
    setPreviewThemeId(null);
  }, []);

  const applyTheme = useCallback(async (themeId?: string) => {
    const targetId = themeId || previewThemeId || activeThemeId;
    if (!THEMES[targetId]) return;

    sound.playAccessGranted();
    setActiveThemeId(targetId);
    setPreviewThemeId(null);

    // Persist locally
    try {
      localStorage.setItem('jarvis_theme', targetId);
    } catch {}

    // Persist remotely to user settings
    try {
      await ApiClient.updateUserSettings({ theme: targetId });
    } catch {}
  }, [previewThemeId, activeThemeId]);

  const value = useMemo(() => ({
    activeTheme,
    activeThemeId,
    previewTheme,
    isPreviewing,
    effectiveTheme,
    setPreview,
    applyTheme,
    cancelPreview,
    themes: Object.values(THEMES),
  }), [activeTheme, activeThemeId, previewTheme, isPreviewing, effectiveTheme, setPreview, applyTheme, cancelPreview]);

  return (
    <ThemeContext.Provider value={value}>
      {children}
    </ThemeContext.Provider>
  );
};

export const useTheme = (): ThemeContextType => {
  const context = useContext(ThemeContext);
  if (!context) {
    throw new Error('useTheme must be used within a ThemeProvider');
  }
  return context;
};
