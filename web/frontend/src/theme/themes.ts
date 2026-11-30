/**
 * JARVIS Professional Theme Customization Engine
 * 
 * 8 Fully-Engineered Themes with complete visual identities:
 * 1. STARK HOLOGRAPHIC (Default)
 * 2. TITANIUM CORE
 * 3. WAR MACHINE
 * 4. GOLDEN SENTINEL
 * 5. ARCTIC REACTOR
 * 6. DARK REACTOR
 * 7. HOLOGRAM INTELLIGENCE
 * 8. PLATINUM EDITION
 */

export interface ThemeColors {
  primary: string;
  secondary: string;
  accent: string;
  bg: string;
  panelBg: string;
  border: string;
  borderGlow: string;
  glowShadow: string;
  text: string;
  textMuted: string;
  buttonBg: string;
  buttonText: string;
  badgeBg: string;
  badgeText: string;
}

export interface Avatar3DConfig {
  skinColor: string;
  skinRoughness: number;
  skinMetalness: number;
  skinTransmission: number;
  skinOpacity: number;
  skinWireframe: boolean;
  wireframeColor: string;
  wireframeOpacity: number;
  trimColor: string;
  trimMetalness: number;
  trimRoughness: number;
  eyeColor: string;
  eyeEmissive: string;
  eyeEmissiveIntensity: number;
  pupilColor: string;
  corneaGlow: string;
  neuralParticleColor: string;
  ambientParticleColor: string;
  canvasBg: string;
  keyLightColor: string;
  fillLightColor: string;
  rimLightColor: string;
  pointLightColor: string;
}

export interface ThemeDefinition {
  id: string;
  name: string;
  tagline: string;
  description: string;
  swatches: string[];
  colors: ThemeColors;
  avatar3D: Avatar3DConfig;
  previewGraphic: {
    gradient: string;
    glow: string;
    border: string;
    reactorRing: string;
    armorBadge: string;
  };
}

export const THEMES: Record<string, ThemeDefinition> = {
  stark_holographic: {
    id: 'stark_holographic',
    name: 'STARK HOLOGRAPHIC',
    tagline: 'Iconic Cinematic Iron Man Command Chamber',
    description: 'Polished red and gold metallic armor, brilliant blue-white holographic projections, and a dark cinematic command chamber environment.',
    swatches: ['#A00E17', '#E5B83B', '#00E5FF', '#080404'],
    colors: {
      primary: '#E5B83B',
      secondary: '#A00E17',
      accent: '#00E5FF',
      bg: '#080404',
      panelBg: 'rgba(22, 10, 10, 0.78)',
      border: 'rgba(229, 184, 59, 0.22)',
      borderGlow: 'rgba(0, 229, 255, 0.45)',
      glowShadow: '0 0 25px rgba(0, 229, 255, 0.35)',
      text: '#FFFFFF',
      textMuted: '#B8A4A4',
      buttonBg: '#E5B83B',
      buttonText: '#000000',
      badgeBg: 'rgba(160, 14, 23, 0.35)',
      badgeText: '#E5B83B',
    },
    avatar3D: {
      skinColor: '#8C0B12',
      skinRoughness: 0.22,
      skinMetalness: 0.92,
      skinTransmission: 0.35,
      skinOpacity: 0.92,
      skinWireframe: false,
      wireframeColor: '#E5B83B',
      wireframeOpacity: 0.3,
      trimColor: '#D4AF37',
      trimMetalness: 0.95,
      trimRoughness: 0.12,
      eyeColor: '#E0F7FA',
      eyeEmissive: '#00E5FF',
      eyeEmissiveIntensity: 2.5,
      pupilColor: '#002B33',
      corneaGlow: '#00E5FF',
      neuralParticleColor: '#00E5FF',
      ambientParticleColor: '#E5B83B',
      canvasBg: '#080404',
      keyLightColor: '#FFE082',
      fillLightColor: '#8C0B12',
      rimLightColor: '#00E5FF',
      pointLightColor: '#00E5FF',
    },
    previewGraphic: {
      gradient: 'from-[#2A0508] via-[#150406] to-[#080404]',
      glow: 'shadow-[0_0_30px_rgba(0,229,255,0.35)]',
      border: 'border-[#E5B83B]/40',
      reactorRing: '#00E5FF',
      armorBadge: 'bg-[#A00E17] text-[#E5B83B]',
    },
  },

  titanium_core: {
    id: 'titanium_core',
    name: 'TITANIUM CORE',
    tagline: 'Brushed Aerospace Metal & Chrome Reflections',
    description: 'Precision silver titanium armor, liquid chrome specular reflections, and ice-blue illumination in a deep metallic aerospace environment.',
    swatches: ['#8FA2AD', '#ECEFF1', '#00B0FF', '#0A0E14'],
    colors: {
      primary: '#CFD8DC',
      secondary: '#78909C',
      accent: '#00B0FF',
      bg: '#0A0E14',
      panelBg: 'rgba(16, 24, 34, 0.78)',
      border: 'rgba(144, 164, 174, 0.22)',
      borderGlow: 'rgba(0, 176, 255, 0.45)',
      glowShadow: '0 0 25px rgba(0, 176, 255, 0.35)',
      text: '#FFFFFF',
      textMuted: '#90A4AE',
      buttonBg: '#00B0FF',
      buttonText: '#000000',
      badgeBg: 'rgba(0, 176, 255, 0.2)',
      badgeText: '#00B0FF',
    },
    avatar3D: {
      skinColor: '#78909C',
      skinRoughness: 0.15,
      skinMetalness: 0.95,
      skinTransmission: 0.4,
      skinOpacity: 0.88,
      skinWireframe: false,
      wireframeColor: '#CFD8DC',
      wireframeOpacity: 0.25,
      trimColor: '#ECEFF1',
      trimMetalness: 0.98,
      trimRoughness: 0.05,
      eyeColor: '#E1F5FE',
      eyeEmissive: '#00B0FF',
      eyeEmissiveIntensity: 2.2,
      pupilColor: '#001424',
      corneaGlow: '#80D8FF',
      neuralParticleColor: '#80D8FF',
      ambientParticleColor: '#CFD8DC',
      canvasBg: '#0A0E14',
      keyLightColor: '#FFFFFF',
      fillLightColor: '#546E7A',
      rimLightColor: '#00B0FF',
      pointLightColor: '#80D8FF',
    },
    previewGraphic: {
      gradient: 'from-[#141C24] via-[#0D141C] to-[#0A0E14]',
      glow: 'shadow-[0_0_30px_rgba(0,176,255,0.35)]',
      border: 'border-[#00B0FF]/40',
      reactorRing: '#00B0FF',
      armorBadge: 'bg-[#1E293B] text-[#00B0FF]',
    },
  },

  war_machine: {
    id: 'war_machine',
    name: 'WAR MACHINE',
    tagline: 'Tactical Gunmetal Armor & Crimson Threat HUD',
    description: 'Matte dark gunmetal armor, ballistic black carbon surfaces, military targeting reticles, and high-threat red illumination.',
    swatches: ['#37474F', '#212121', '#FF1744', '#0B0C0E'],
    colors: {
      primary: '#90A4AE',
      secondary: '#37474F',
      accent: '#FF1744',
      bg: '#0B0C0E',
      panelBg: 'rgba(18, 20, 24, 0.82)',
      border: 'rgba(255, 23, 68, 0.25)',
      borderGlow: 'rgba(255, 23, 68, 0.5)',
      glowShadow: '0 0 25px rgba(255, 23, 68, 0.35)',
      text: '#FFFFFF',
      textMuted: '#78909C',
      buttonBg: '#FF1744',
      buttonText: '#FFFFFF',
      badgeBg: 'rgba(255, 23, 68, 0.25)',
      badgeText: '#FF5252',
    },
    avatar3D: {
      skinColor: '#2B303A',
      skinRoughness: 0.32,
      skinMetalness: 0.92,
      skinTransmission: 0.2,
      skinOpacity: 0.95,
      skinWireframe: false,
      wireframeColor: '#FF1744',
      wireframeOpacity: 0.25,
      trimColor: '#1A1C20',
      trimMetalness: 0.88,
      trimRoughness: 0.22,
      eyeColor: '#FFEBEE',
      eyeEmissive: '#FF1744',
      eyeEmissiveIntensity: 2.6,
      pupilColor: '#210206',
      corneaGlow: '#FF5252',
      neuralParticleColor: '#FF1744',
      ambientParticleColor: '#546E7A',
      canvasBg: '#0B0C0E',
      keyLightColor: '#CFD8DC',
      fillLightColor: '#263238',
      rimLightColor: '#FF1744',
      pointLightColor: '#FF1744',
    },
    previewGraphic: {
      gradient: 'from-[#1E1719] via-[#120E10] to-[#0B0C0E]',
      glow: 'shadow-[0_0_30px_rgba(255,23,68,0.35)]',
      border: 'border-[#FF1744]/40',
      reactorRing: '#FF1744',
      armorBadge: 'bg-[#2D1217] text-[#FF5252]',
    },
  },

  golden_sentinel: {
    id: 'golden_sentinel',
    name: 'GOLDEN SENTINEL',
    tagline: 'Imperial Luxury Gold & Solar Radiance',
    description: 'Hand-burnished imperial gold and bronze armor, warm solar illumination, and a luxury futuristic command presence.',
    swatches: ['#D4AF37', '#CD7F32', '#FFA000', '#0E0A04'],
    colors: {
      primary: '#FFE082',
      secondary: '#CD7F32',
      accent: '#FFB300',
      bg: '#0E0A04',
      panelBg: 'rgba(26, 18, 8, 0.8)',
      border: 'rgba(212, 175, 55, 0.3)',
      borderGlow: 'rgba(255, 179, 0, 0.5)',
      glowShadow: '0 0 25px rgba(255, 179, 0, 0.35)',
      text: '#FFF8E1',
      textMuted: '#BCAAA4',
      buttonBg: '#FFB300',
      buttonText: '#000000',
      badgeBg: 'rgba(255, 179, 0, 0.25)',
      badgeText: '#FFE082',
    },
    avatar3D: {
      skinColor: '#D4AF37',
      skinRoughness: 0.14,
      skinMetalness: 0.95,
      skinTransmission: 0.3,
      skinOpacity: 0.92,
      skinWireframe: false,
      wireframeColor: '#FFE082',
      wireframeOpacity: 0.35,
      trimColor: '#CD7F32',
      trimMetalness: 0.92,
      trimRoughness: 0.2,
      eyeColor: '#FFF8E1',
      eyeEmissive: '#FFB300',
      eyeEmissiveIntensity: 2.4,
      pupilColor: '#261400',
      corneaGlow: '#FFE082',
      neuralParticleColor: '#FFE082',
      ambientParticleColor: '#D4AF37',
      canvasBg: '#0E0A04',
      keyLightColor: '#FFF9C4',
      fillLightColor: '#8D6E63',
      rimLightColor: '#FFB300',
      pointLightColor: '#FFD54F',
    },
    previewGraphic: {
      gradient: 'from-[#2A1E0A] via-[#181105] to-[#0E0A04]',
      glow: 'shadow-[0_0_30px_rgba(255,179,0,0.35)]',
      border: 'border-[#D4AF37]/50',
      reactorRing: '#FFB300',
      armorBadge: 'bg-[#3E2723] text-[#FFE082]',
    },
  },

  arctic_reactor: {
    id: 'arctic_reactor',
    name: 'ARCTIC REACTOR',
    tagline: 'Glacial Ceramic White & Cryo-Cyan Lighting',
    description: 'Pristine arctic ceramic armor, frosted silver structural joints, and vivid cryo-cyan holographic lasers in a clinical laboratory atmosphere.',
    swatches: ['#F5F7FA', '#B0BEC5', '#00E5FF', '#061016'],
    colors: {
      primary: '#FFFFFF',
      secondary: '#90A4AE',
      accent: '#00E5FF',
      bg: '#061016',
      panelBg: 'rgba(10, 24, 34, 0.78)',
      border: 'rgba(0, 229, 255, 0.28)',
      borderGlow: 'rgba(0, 229, 255, 0.5)',
      glowShadow: '0 0 25px rgba(0, 229, 255, 0.35)',
      text: '#FFFFFF',
      textMuted: '#90A4AE',
      buttonBg: '#00E5FF',
      buttonText: '#000000',
      badgeBg: 'rgba(0, 229, 255, 0.2)',
      badgeText: '#00E5FF',
    },
    avatar3D: {
      skinColor: '#F0F4F8',
      skinRoughness: 0.1,
      skinMetalness: 0.85,
      skinTransmission: 0.45,
      skinOpacity: 0.9,
      skinWireframe: false,
      wireframeColor: '#00E5FF',
      wireframeOpacity: 0.3,
      trimColor: '#CFD8DC',
      trimMetalness: 0.92,
      trimRoughness: 0.12,
      eyeColor: '#E0F7FA',
      eyeEmissive: '#00E5FF',
      eyeEmissiveIntensity: 2.5,
      pupilColor: '#001E24',
      corneaGlow: '#18FFFF',
      neuralParticleColor: '#00E5FF',
      ambientParticleColor: '#CFD8DC',
      canvasBg: '#061016',
      keyLightColor: '#FFFFFF',
      fillLightColor: '#607D8B',
      rimLightColor: '#00E5FF',
      pointLightColor: '#18FFFF',
    },
    previewGraphic: {
      gradient: 'from-[#0E202C] via-[#0A1620] to-[#061016]',
      glow: 'shadow-[0_0_30px_rgba(0,229,255,0.35)]',
      border: 'border-[#00E5FF]/50',
      reactorRing: '#00E5FF',
      armorBadge: 'bg-[#102A38] text-[#00E5FF]',
    },
  },

  dark_reactor: {
    id: 'dark_reactor',
    name: 'DARK REACTOR',
    tagline: 'Abyssal Void Carbon & Molten Core Glow',
    description: 'Vantablack light-absorbing carbon armor, deep obsidian textures, and a menacing molten red reactor core pulsing with thermonuclear intensity.',
    swatches: ['#0A0A0A', '#1E1E1E', '#FF5252', '#040404'],
    colors: {
      primary: '#FF5252',
      secondary: '#B71C1C',
      accent: '#FF1744',
      bg: '#040404',
      panelBg: 'rgba(14, 8, 8, 0.85)',
      border: 'rgba(255, 82, 82, 0.25)',
      borderGlow: 'rgba(255, 23, 68, 0.55)',
      glowShadow: '0 0 30px rgba(183, 28, 28, 0.45)',
      text: '#FFFFFF',
      textMuted: '#9E9E9E',
      buttonBg: '#FF1744',
      buttonText: '#FFFFFF',
      badgeBg: 'rgba(183, 28, 28, 0.35)',
      badgeText: '#FF5252',
    },
    avatar3D: {
      skinColor: '#0A0A0A',
      skinRoughness: 0.1,
      skinMetalness: 0.95,
      skinTransmission: 0.2,
      skinOpacity: 0.96,
      skinWireframe: false,
      wireframeColor: '#B71C1C',
      wireframeOpacity: 0.35,
      trimColor: '#181818',
      trimMetalness: 0.9,
      trimRoughness: 0.2,
      eyeColor: '#FFEBEE',
      eyeEmissive: '#FF1744',
      eyeEmissiveIntensity: 2.8,
      pupilColor: '#000000',
      corneaGlow: '#FF5252',
      neuralParticleColor: '#FF5252',
      ambientParticleColor: '#B71C1C',
      canvasBg: '#040404',
      keyLightColor: '#FFFFFF',
      fillLightColor: '#212121',
      rimLightColor: '#FF1744',
      pointLightColor: '#FF5252',
    },
    previewGraphic: {
      gradient: 'from-[#1F080A] via-[#100405] to-[#040404]',
      glow: 'shadow-[0_0_30px_rgba(255,82,82,0.4)]',
      border: 'border-[#FF5252]/40',
      reactorRing: '#FF5252',
      armorBadge: 'bg-[#2E0B0F] text-[#FF5252]',
    },
  },

  hologram_intelligence: {
    id: 'hologram_intelligence',
    name: 'HOLOGRAM INTELLIGENCE',
    tagline: 'Pure Translucent Wireframe & Quantum Cobalt',
    description: 'Fully translucent crystalline projection, electric cyan geometric wireframes, and vibrant cobalt synaptic pulses traversing digital space.',
    swatches: ['#00E5FF', '#2979FF', '#80D8FF', '#020814'],
    colors: {
      primary: '#00E5FF',
      secondary: '#2979FF',
      accent: '#80D8FF',
      bg: '#020814',
      panelBg: 'rgba(4, 16, 36, 0.74)',
      border: 'rgba(0, 229, 255, 0.35)',
      borderGlow: 'rgba(0, 229, 255, 0.6)',
      glowShadow: '0 0 30px rgba(0, 229, 255, 0.45)',
      text: '#FFFFFF',
      textMuted: '#90CAF9',
      buttonBg: '#00E5FF',
      buttonText: '#000000',
      badgeBg: 'rgba(41, 121, 255, 0.3)',
      badgeText: '#80D8FF',
    },
    avatar3D: {
      skinColor: '#00E5FF',
      skinRoughness: 0.05,
      skinMetalness: 0.4,
      skinTransmission: 0.88,
      skinOpacity: 0.55,
      skinWireframe: false,
      wireframeColor: '#00E5FF',
      wireframeOpacity: 0.65,
      trimColor: '#2979FF',
      trimMetalness: 0.9,
      trimRoughness: 0.1,
      eyeColor: '#FFFFFF',
      eyeEmissive: '#00E5FF',
      eyeEmissiveIntensity: 3.0,
      pupilColor: '#001026',
      corneaGlow: '#80D8FF',
      neuralParticleColor: '#00E5FF',
      ambientParticleColor: '#2979FF',
      canvasBg: '#020814',
      keyLightColor: '#80D8FF',
      fillLightColor: '#1A237E',
      rimLightColor: '#00E5FF',
      pointLightColor: '#00E5FF',
    },
    previewGraphic: {
      gradient: 'from-[#061830] via-[#041022] to-[#020814]',
      glow: 'shadow-[0_0_35px_rgba(0,229,255,0.45)]',
      border: 'border-[#00E5FF]/60',
      reactorRing: '#00E5FF',
      armorBadge: 'bg-[#0B2545] text-[#80D8FF]',
    },
  },

  platinum_edition: {
    id: 'platinum_edition',
    name: 'PLATINUM EDITION',
    tagline: 'Prestige Platinum Luster & Graphite Luxury',
    description: 'Prestige mirror-polished platinum, diamond-clear chrome accents, deep graphite glass surfaces, and pristine neutral white illumination.',
    swatches: ['#E5E4E2', '#C8C8C8', '#FFFFFF', '#050505'],
    colors: {
      primary: '#FFFFFF',
      secondary: '#E5E4E2',
      accent: '#FFFFFF',
      bg: '#050505',
      panelBg: 'rgba(18, 18, 18, 0.8)',
      border: 'rgba(255, 255, 255, 0.22)',
      borderGlow: 'rgba(255, 255, 255, 0.5)',
      glowShadow: '0 0 25px rgba(255, 255, 255, 0.3)',
      text: '#FFFFFF',
      textMuted: '#9E9E9E',
      buttonBg: '#FFFFFF',
      buttonText: '#000000',
      badgeBg: 'rgba(255, 255, 255, 0.15)',
      badgeText: '#FFFFFF',
    },
    avatar3D: {
      skinColor: '#E5E4E2',
      skinRoughness: 0.08,
      skinMetalness: 0.96,
      skinTransmission: 0.65,
      skinOpacity: 0.85,
      skinWireframe: false,
      wireframeColor: '#FFFFFF',
      wireframeOpacity: 0.25,
      trimColor: '#F5F5F7',
      trimMetalness: 0.98,
      trimRoughness: 0.04,
      eyeColor: '#FFFFFF',
      eyeEmissive: '#FFFFFF',
      eyeEmissiveIntensity: 2.2,
      pupilColor: '#000000',
      corneaGlow: '#E5E4E2',
      neuralParticleColor: '#FFFFFF',
      ambientParticleColor: '#C8C8C8',
      canvasBg: '#050505',
      keyLightColor: '#FFFFFF',
      fillLightColor: '#9E9E9E',
      rimLightColor: '#FFFFFF',
      pointLightColor: '#FFFFFF',
    },
    previewGraphic: {
      gradient: 'from-[#1C1C1C] via-[#101010] to-[#050505]',
      glow: 'shadow-[0_0_30px_rgba(255,255,255,0.3)]',
      border: 'border-white/50',
      reactorRing: '#FFFFFF',
      armorBadge: 'bg-[#242424] text-white',
    },
  },
};

export const DEFAULT_THEME_ID = 'stark_holographic';
