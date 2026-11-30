import React from 'react';
import { useTheme } from '../../context/ThemeContext';
import { ThemeDefinition } from '../../theme/themes';
import { Check, Eye, Sparkles, Shield, Cpu, Zap } from 'lucide-react';
import { sound } from '../../utils/sound';

export const ThemeGallery: React.FC = () => {
  const { themes, activeThemeId, previewTheme, isPreviewing, setPreview, applyTheme } = useTheme();

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-white/10">
        <div>
          <h3 className="text-base font-hud font-bold text-white uppercase tracking-wider flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-white" />
            <span>EXECUTIVE THEME GALLERY & VISUAL IDENTITIES</span>
          </h3>
          <p className="text-xs font-mono text-gray-400 mt-1">
            Choose from 8 professionally engineered themes. Each theme features custom 3D armor materials, cranial lighting, and HUD telemetry.
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs font-mono text-gray-400 self-start sm:self-auto px-3 py-1.5 rounded-full bg-white/5 border border-white/10">
          <span className="w-2 h-2 rounded-full bg-white animate-pulse" />
          <span>8 THEMES INSTALLED</span>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {themes.map((th) => {
          const isActive = activeThemeId === th.id;
          const isCurrentlyPreviewed = isPreviewing && previewTheme?.id === th.id;

          return (
            <div
              key={th.id}
              className={`group relative rounded-3xl border transition-all duration-300 overflow-hidden flex flex-col justify-between ${
                isActive
                  ? 'bg-black/80 border-white/40 shadow-[0_0_25px_rgba(255,255,255,0.15)] ring-1 ring-white/30'
                  : isCurrentlyPreviewed
                  ? 'bg-black/80 border-cyan-400/60 shadow-[0_0_25px_rgba(0,229,255,0.25)] ring-1 ring-cyan-400/40'
                  : 'bg-black/60 border-white/10 hover:border-white/25 hover:bg-black/70'
              }`}
            >
              {/* Top High-Quality Visual Preview Banner */}
              <div
                className={`relative h-44 w-full bg-gradient-to-b ${th.previewGraphic.gradient} p-4 flex flex-col justify-between overflow-hidden border-b border-white/10`}
              >
                {/* Visual Reactor Glow Background Effect */}
                <div
                  className="absolute -right-8 -top-8 w-44 h-44 rounded-full blur-3xl opacity-40 transition-opacity group-hover:opacity-60"
                  style={{ backgroundColor: th.colors.accent }}
                />

                {/* Armor Badge & Indicators */}
                <div className="relative z-10 flex items-center justify-between">
                  <span
                    className={`text-[9px] font-mono px-2.5 py-1 rounded-full uppercase tracking-wider font-bold border border-white/15 ${th.previewGraphic.armorBadge}`}
                  >
                    {th.name}
                  </span>

                  {isActive ? (
                    <span className="flex items-center gap-1.5 text-[10px] font-mono font-bold px-2.5 py-1 rounded-full bg-white text-black shadow-md">
                      <Check className="w-3 h-3" />
                      <span>ACTIVE THEME</span>
                    </span>
                  ) : isCurrentlyPreviewed ? (
                    <span className="flex items-center gap-1.5 text-[10px] font-mono font-bold px-2.5 py-1 rounded-full bg-cyan-400 text-black shadow-md animate-pulse">
                      <Eye className="w-3 h-3" />
                      <span>PREVIEWING</span>
                    </span>
                  ) : null}
                </div>

                {/* Central Futuristic 3D Helmet / Reactor Projection */}
                <div className="relative z-10 flex items-center justify-center py-2">
                  <div
                    className="relative w-20 h-20 rounded-2xl flex items-center justify-center border shadow-2xl transition-transform duration-300 group-hover:scale-105"
                    style={{
                      backgroundColor: th.avatar3D.canvasBg,
                      borderColor: th.colors.border,
                      boxShadow: th.colors.glowShadow,
                    }}
                  >
                    {/* Concentric Reactor Ring */}
                    <div
                      className="absolute inset-1 rounded-xl border border-dashed opacity-60 animate-spin-slow"
                      style={{ borderColor: th.colors.accent }}
                    />
                    <div
                      className="w-10 h-10 rounded-full flex items-center justify-center shadow-inner"
                      style={{ backgroundColor: th.avatar3D.skinColor }}
                    >
                      <Cpu
                        className="w-6 h-6 transition-transform group-hover:scale-110"
                        style={{ color: th.avatar3D.trimColor }}
                      />
                    </div>
                    {/* Glowing Core Dot */}
                    <div
                      className="absolute w-2 h-2 rounded-full animate-ping"
                      style={{ backgroundColor: th.colors.accent }}
                    />
                  </div>
                </div>

                {/* Palette Swatches Bar */}
                <div className="relative z-10 flex items-center justify-between pt-2 border-t border-white/10">
                  <span className="text-[9px] font-mono text-gray-400 uppercase tracking-widest">
                    COLOR MATRIX
                  </span>
                  <div className="flex items-center gap-1.5">
                    {th.swatches.map((swatch, idx) => (
                      <span
                        key={idx}
                        className="w-3.5 h-3.5 rounded-full border border-white/30 shadow-sm"
                        style={{ backgroundColor: swatch }}
                        title={`Color: ${swatch}`}
                      />
                    ))}
                  </div>
                </div>
              </div>

              {/* Card Content & Details */}
              <div className="p-5 flex-1 flex flex-col justify-between space-y-4">
                <div>
                  <h4 className="text-sm font-hud font-bold text-white uppercase tracking-wider">
                    {th.name}
                  </h4>
                  <p className="text-[11px] font-mono text-gray-400 mt-0.5">
                    {th.tagline}
                  </p>
                  <p className="text-xs font-sans text-gray-300 mt-2.5 leading-relaxed">
                    {th.description}
                  </p>
                </div>

                {/* Action Controls */}
                <div className="pt-4 border-t border-white/10 flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      sound.playClick();
                      setPreview(th.id);
                    }}
                    className={`flex-1 flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-xl border text-xs font-mono uppercase tracking-wider transition-all cursor-pointer ${
                      isCurrentlyPreviewed
                        ? 'bg-cyan-500/20 border-cyan-400 text-cyan-300'
                        : 'border-white/15 bg-white/5 hover:bg-white/10 text-gray-300 hover:text-white'
                    }`}
                  >
                    <Eye className="w-3.5 h-3.5" />
                    <span>{isCurrentlyPreviewed ? 'PREVIEWING' : 'LIVE PREVIEW'}</span>
                  </button>

                  <button
                    type="button"
                    onClick={() => {
                      applyTheme(th.id);
                    }}
                    disabled={isActive}
                    className={`flex-1 flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-xl text-xs font-hud font-bold uppercase tracking-wider transition-all cursor-pointer ${
                      isActive
                        ? 'bg-white/15 text-gray-400 border border-white/10 cursor-default'
                        : 'text-black hover:opacity-90 shadow-md'
                    }`}
                    style={
                      !isActive
                        ? {
                            backgroundColor: th.colors.buttonBg,
                            color: th.colors.buttonText,
                          }
                        : {}
                    }
                  >
                    <Check className="w-3.5 h-3.5" />
                    <span>{isActive ? 'CURRENT' : 'APPLY THEME'}</span>
                  </button>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
