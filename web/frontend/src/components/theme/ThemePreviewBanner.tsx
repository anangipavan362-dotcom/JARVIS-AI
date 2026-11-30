import React from 'react';
import { useTheme } from '../../context/ThemeContext';
import { Check, X, Sparkles } from 'lucide-react';

export const ThemePreviewBanner: React.FC = () => {
  const { isPreviewing, previewTheme, applyTheme, cancelPreview } = useTheme();

  if (!isPreviewing || !previewTheme) return null;

  return (
    <div className="fixed top-3 inset-x-4 max-w-2xl mx-auto z-50 flex items-center justify-between p-3.5 rounded-2xl bg-black/90 border border-white/20 backdrop-blur-2xl shadow-[0_10px_40px_rgba(0,0,0,0.8)] animate-in fade-in slide-in-from-top-4 duration-300">
      <div className="flex items-center gap-3 min-w-0 mr-2">
        <div
          className="w-8 h-8 rounded-xl flex items-center justify-center shrink-0 border border-white/20 shadow-sm"
          style={{ backgroundColor: previewTheme.colors.secondary }}
        >
          <Sparkles className="w-4 h-4" style={{ color: previewTheme.colors.primary }} />
        </div>
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-mono px-2 py-0.5 rounded-full uppercase tracking-widest font-bold" style={{ backgroundColor: previewTheme.colors.badgeBg, color: previewTheme.colors.badgeText }}>
              LIVE PREVIEW
            </span>
            <span className="text-xs font-hud font-black text-white uppercase tracking-wider truncate">
              {previewTheme.name}
            </span>
          </div>
          <p className="text-[10px] font-mono text-gray-400 truncate mt-0.5">
            {previewTheme.tagline}
          </p>
        </div>
      </div>

      <div className="flex items-center gap-2 shrink-0">
        <button
          onClick={cancelPreview}
          className="px-3 py-1.5 rounded-xl border border-white/20 hover:bg-white/10 text-xs font-mono text-gray-300 hover:text-white flex items-center gap-1.5 transition-colors cursor-pointer"
        >
          <X className="w-3.5 h-3.5" />
          <span className="hidden sm:inline">CANCEL</span>
        </button>
        <button
          onClick={() => applyTheme()}
          className="px-4 py-1.5 rounded-xl font-hud font-bold text-xs uppercase tracking-wider flex items-center gap-1.5 transition-all shadow-[0_0_15px_rgba(255,255,255,0.2)] cursor-pointer"
          style={{ backgroundColor: previewTheme.colors.buttonBg, color: previewTheme.colors.buttonText }}
        >
          <Check className="w-3.5 h-3.5" />
          <span>APPLY THEME</span>
        </button>
      </div>
    </div>
  );
};
