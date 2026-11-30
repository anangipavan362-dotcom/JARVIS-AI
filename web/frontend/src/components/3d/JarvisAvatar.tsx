import React, { useRef, useMemo } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { Float, OrbitControls } from '@react-three/drei';
import * as THREE from 'three';
import { useTheme } from '../../context/ThemeContext';
import { THEMES, DEFAULT_THEME_ID, ThemeDefinition } from '../../theme/themes';

export type AvatarState = 'IDLE' | 'LISTENING' | 'THINKING' | 'SPEAKING' | 'PROCESSING' | 'ERROR' | 'SLEEPING';

interface JarvisAvatarProps {
  state?: AvatarState;
  audioLevel?: number; // 0.0 to 1.0 for real-time speech lip-sync
  interactive?: boolean;
  className?: string;
  themeOverride?: ThemeDefinition;
}

// -------------------------------------------------------------
// Procedural Holographic Human Head Model
// -------------------------------------------------------------
const HumanHeadModel: React.FC<{ state: AvatarState; audioLevel: number; theme: ThemeDefinition }> = ({
  state,
  audioLevel,
  theme,
}) => {
  const headGroupRef = useRef<THREE.Group>(null);
  const jawRef = useRef<THREE.Group>(null);
  const leftEyeRef = useRef<THREE.Group>(null);
  const rightEyeRef = useRef<THREE.Group>(null);
  const leftEyelidRef = useRef<THREE.Mesh>(null);
  const rightEyelidRef = useRef<THREE.Mesh>(null);
  const neuralCoreRef = useRef<THREE.Points>(null);
  const haloRingsRef = useRef<THREE.Group>(null);
  const particlesRef = useRef<THREE.Points>(null);

  const cfg = theme.avatar3D;

  // Biological Blink & Saccade State
  const blinkRef = useRef({ isBlinking: false, progress: 0, nextBlink: 2.0 });
  const saccadeRef = useRef({ targetX: 0, targetY: 0, nextSaccade: 1.5 });

  // 1. Holographic Skin & Wireframe Materials (Driven by Active Theme)
  const holographicSkinMat = useMemo(() => {
    return new THREE.MeshPhysicalMaterial({
      color: new THREE.Color(cfg.skinColor),
      roughness: cfg.skinRoughness,
      metalness: cfg.skinMetalness,
      transmission: cfg.skinTransmission,
      thickness: 1.4,
      ior: 1.45,
      transparent: true,
      opacity: cfg.skinOpacity,
      wireframe: cfg.skinWireframe,
    });
  }, [cfg]);

  const wireframeLatticeMat = useMemo(() => {
    return new THREE.MeshBasicMaterial({
      color: new THREE.Color(cfg.wireframeColor),
      wireframe: true,
      transparent: true,
      opacity: cfg.wireframeOpacity,
    });
  }, [cfg]);

  const chromeTrimMat = useMemo(() => {
    return new THREE.MeshStandardMaterial({
      color: new THREE.Color(cfg.trimColor),
      metalness: cfg.trimMetalness,
      roughness: cfg.trimRoughness,
    });
  }, [cfg]);

  const eyeMaterial = useMemo(() => {
    const isError = state === 'ERROR';
    return new THREE.MeshStandardMaterial({
      color: new THREE.Color(isError ? '#FF5252' : cfg.eyeColor),
      emissive: new THREE.Color(isError ? '#FF1744' : cfg.eyeEmissive),
      emissiveIntensity: isError ? 3.5 : cfg.eyeEmissiveIntensity,
      roughness: 0.1,
      metalness: 0.9,
    });
  }, [cfg, state]);

  const pupilMaterial = useMemo(() => {
    return new THREE.MeshBasicMaterial({
      color: new THREE.Color(cfg.pupilColor),
    });
  }, [cfg]);

  // Neural Synapse Particles inside the cranium
  const { neuralGeo, neuralMat } = useMemo(() => {
    const count = 450;
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      const u = Math.random();
      const v = Math.random();
      const theta = u * 2.0 * Math.PI;
      const phi = Math.acos(2.0 * v - 1.0);
      const r = Math.cbrt(Math.random()) * 0.72;
      pos[i * 3] = r * Math.sin(phi) * Math.cos(theta);
      pos[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta) + 0.35;
      pos[i * 3 + 2] = r * Math.cos(phi) - 0.1;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const mat = new THREE.PointsMaterial({
      color: cfg.neuralParticleColor,
      size: 0.035,
      transparent: true,
      opacity: 0.75,
      blending: THREE.AdditiveBlending,
    });
    return { neuralGeo: geo, neuralMat: mat };
  }, [cfg.neuralParticleColor]);

  // Ambient Floating Hologram Particles around avatar
  const { ambientGeo, ambientMat } = useMemo(() => {
    const count = 180;
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      pos[i * 3] = (Math.random() - 0.5) * 3.5;
      pos[i * 3 + 1] = (Math.random() - 0.5) * 4.0;
      pos[i * 3 + 2] = (Math.random() - 0.5) * 3.0;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const mat = new THREE.PointsMaterial({
      color: cfg.ambientParticleColor,
      size: 0.025,
      transparent: true,
      opacity: 0.45,
      blending: THREE.AdditiveBlending,
    });
    return { ambientGeo: geo, ambientMat: mat };
  }, [cfg.ambientParticleColor]);

  // Main Animation Loop
  useFrame((stateContext, delta) => {
    const t = stateContext.clock.getElapsedTime();

    if (!headGroupRef.current) return;

    // 1. Biological Idle Drift & Breathing
    const breathingAmp = state === 'SLEEPING' ? 0.025 : 0.015;
    const breathingSpeed = state === 'SLEEPING' ? 1.2 : 2.0;
    const breathing = Math.sin(t * breathingSpeed) * breathingAmp;

    let targetRotX = breathing;
    let targetRotY = Math.sin(t * 0.7) * 0.06;
    let targetRotZ = Math.cos(t * 0.5) * 0.02;

    // State Adjustments
    if (state === 'LISTENING') {
      targetRotX = 0.08;
      targetRotY = Math.sin(t * 1.5) * 0.03;
    } else if (state === 'THINKING') {
      targetRotX = -0.05;
      targetRotY = -0.12;
    } else if (state === 'SLEEPING') {
      targetRotX = 0.18;
      targetRotY = 0;
    }

    if (!headGroupRef.current?.rotation) return;

    headGroupRef.current.rotation.x = THREE.MathUtils.lerp(headGroupRef.current.rotation.x, targetRotX, delta * 3.5);
    headGroupRef.current.rotation.y = THREE.MathUtils.lerp(headGroupRef.current.rotation.y, targetRotY, delta * 3.5);
    headGroupRef.current.rotation.z = THREE.MathUtils.lerp(headGroupRef.current.rotation.z, targetRotZ, delta * 3.5);

    // 2. Natural Blinking Engine
    blinkRef.current.nextBlink -= delta;
    if (blinkRef.current.nextBlink <= 0 && !blinkRef.current.isBlinking && state !== 'SLEEPING') {
      blinkRef.current.isBlinking = true;
      blinkRef.current.progress = 0;
      blinkRef.current.nextBlink = 3.0 + Math.random() * 3.5;
    }

    let eyelidScaleY = 0.05;
    if (state === 'SLEEPING') {
      eyelidScaleY = 1.0;
    } else if (blinkRef.current.isBlinking) {
      blinkRef.current.progress += delta * 12.0;
      if (blinkRef.current.progress < Math.PI) {
        eyelidScaleY = Math.sin(blinkRef.current.progress);
      } else {
        blinkRef.current.isBlinking = false;
        eyelidScaleY = 0.05;
      }
    }

    if (leftEyelidRef.current?.scale && rightEyelidRef.current?.scale) {
      leftEyelidRef.current.scale.y = THREE.MathUtils.lerp(leftEyelidRef.current.scale.y, eyelidScaleY, delta * 25.0);
      rightEyelidRef.current.scale.y = THREE.MathUtils.lerp(rightEyelidRef.current.scale.y, eyelidScaleY, delta * 25.0);
    }

    // 3. Natural Eye Saccades
    saccadeRef.current.nextSaccade -= delta;
    if (saccadeRef.current.nextSaccade <= 0 && state !== 'SLEEPING') {
      saccadeRef.current.nextSaccade = 1.2 + Math.random() * 2.5;
      saccadeRef.current.targetX = (Math.random() - 0.5) * 0.12;
      saccadeRef.current.targetY = (Math.random() - 0.5) * 0.08;
    }

    if (leftEyeRef.current?.rotation && rightEyeRef.current?.rotation) {
      const eyeX = state === 'SLEEPING' ? 0 : (saccadeRef.current?.targetX || 0);
      const eyeY = state === 'SLEEPING' ? -0.1 : (saccadeRef.current?.targetY || 0);
      leftEyeRef.current.rotation.y = THREE.MathUtils.lerp(leftEyeRef.current.rotation.y, eyeX, delta * 10.0);
      leftEyeRef.current.rotation.x = THREE.MathUtils.lerp(leftEyeRef.current.rotation.x, eyeY, delta * 10.0);
      rightEyeRef.current.rotation.y = THREE.MathUtils.lerp(rightEyeRef.current.rotation.y, eyeX, delta * 10.0);
      rightEyeRef.current.rotation.x = THREE.MathUtils.lerp(rightEyeRef.current.rotation.x, eyeY, delta * 10.0);
    }

    // 4. Speech Lip-Sync & Mouth Articulation
    if (jawRef.current?.rotation) {
      let targetJawOpen = 0.0;
      if (state === 'SPEAKING') {
        const syntheticViseme = Math.abs(Math.sin(t * 14.0) * Math.cos(t * 8.0));
        const effectiveLevel = Math.max(audioLevel, syntheticViseme * 0.7);
        targetJawOpen = -effectiveLevel * 0.22;
      }
      jawRef.current.rotation.x = THREE.MathUtils.lerp(jawRef.current.rotation.x, targetJawOpen, delta * 22.0);
    }

    // 5. Neural Core & Synaptic Pulse Animation
    if (neuralCoreRef.current?.rotation) {
      const neuralPulseSpeed = state === 'THINKING' ? 4.0 : (state === 'PROCESSING' ? 6.0 : 1.5);
      neuralCoreRef.current.rotation.y += delta * 0.3 * neuralPulseSpeed;
      neuralMat.size = 0.035 + Math.sin(t * neuralPulseSpeed) * 0.01;
    }

    // 6. Halo Orbital Rings
    if (haloRingsRef.current?.rotation) {
      haloRingsRef.current.rotation.z += delta * 0.2;
      haloRingsRef.current.rotation.y += delta * 0.15;
    }

    // 7. Ambient Particle Drift
    if (particlesRef.current?.rotation) {
      particlesRef.current.rotation.y += delta * 0.04;
    }
  });

  return (
    <group ref={headGroupRef} position={[0, -0.1, 0]}>
      {/* ----------------- UPPER HEAD & CRANIUM ----------------- */}
      <group position={[0, 0, 0]}>
        {/* Cranium Base Mesh */}
        <mesh position={[0, 0.45, -0.05]} material={holographicSkinMat}>
          <sphereGeometry args={[0.82, 36, 36, 0, Math.PI * 2, 0, Math.PI * 0.7]} />
        </mesh>
        {/* Cranium Wireframe Lattice Overlay */}
        <mesh position={[0, 0.45, -0.05]} material={wireframeLatticeMat}>
          <sphereGeometry args={[0.83, 24, 24, 0, Math.PI * 2, 0, Math.PI * 0.7]} />
        </mesh>

        {/* Forehead & Temporal Planes */}
        <mesh position={[0, 0.35, 0.42]} rotation={[0.2, 0, 0]} material={holographicSkinMat}>
          <boxGeometry args={[0.85, 0.42, 0.45]} />
        </mesh>
        <mesh position={[0, 0.35, 0.42]} rotation={[0.2, 0, 0]} material={wireframeLatticeMat}>
          <boxGeometry args={[0.855, 0.425, 0.455]} />
        </mesh>

        {/* Cheekbones */}
        <mesh position={[-0.48, 0.02, 0.38]} rotation={[0.1, 0.3, -0.1]} material={holographicSkinMat}>
          <boxGeometry args={[0.28, 0.32, 0.38]} />
        </mesh>
        <mesh position={[0.48, 0.02, 0.38]} rotation={[0.1, -0.3, 0.1]} material={holographicSkinMat}>
          <boxGeometry args={[0.28, 0.32, 0.38]} />
        </mesh>

        {/* Nose Bridge & Septum */}
        <mesh position={[0, 0.04, 0.65]} rotation={[-0.15, 0, 0]} material={chromeTrimMat}>
          <coneGeometry args={[0.09, 0.36, 4]} />
        </mesh>
        <mesh position={[0, -0.12, 0.68]} material={chromeTrimMat}>
          <sphereGeometry args={[0.075, 12, 12]} />
        </mesh>

        {/* Upper Lip Articulator */}
        <mesh position={[0, -0.24, 0.61]} material={chromeTrimMat}>
          <boxGeometry args={[0.32, 0.055, 0.12]} />
        </mesh>

        {/* Left Eye Assembly */}
        <group position={[-0.28, 0.12, 0.52]}>
          <group ref={leftEyeRef}>
            <mesh material={eyeMaterial}>
              <sphereGeometry args={[0.11, 24, 24]} />
            </mesh>
            <mesh position={[0, 0, 0.095]} material={pupilMaterial}>
              <circleGeometry args={[0.042, 24]} />
            </mesh>
            <mesh position={[0, 0, 0.096]}>
              <ringGeometry args={[0.045, 0.085, 24]} />
              <meshBasicMaterial color={cfg.corneaGlow} transparent opacity={0.65} />
            </mesh>
          </group>
          <mesh ref={leftEyelidRef} position={[0, 0.01, 0.06]} material={chromeTrimMat}>
            <sphereGeometry args={[0.122, 16, 16, 0, Math.PI * 2, 0, Math.PI * 0.5]} />
          </mesh>
          <mesh position={[0, 0.14, 0.05]} rotation={[0, 0, -0.08]} material={chromeTrimMat}>
            <boxGeometry args={[0.32, 0.035, 0.05]} />
          </mesh>
        </group>

        {/* Right Eye Assembly */}
        <group position={[0.28, 0.12, 0.52]}>
          <group ref={rightEyeRef}>
            <mesh material={eyeMaterial}>
              <sphereGeometry args={[0.11, 24, 24]} />
            </mesh>
            <mesh position={[0, 0, 0.095]} material={pupilMaterial}>
              <circleGeometry args={[0.042, 24]} />
            </mesh>
            <mesh position={[0, 0, 0.096]}>
              <ringGeometry args={[0.045, 0.085, 24]} />
              <meshBasicMaterial color={cfg.corneaGlow} transparent opacity={0.65} />
            </mesh>
          </group>
          <mesh ref={rightEyelidRef} position={[0, 0.01, 0.06]} material={chromeTrimMat}>
            <sphereGeometry args={[0.122, 16, 16, 0, Math.PI * 2, 0, Math.PI * 0.5]} />
          </mesh>
          <mesh position={[0, 0.14, 0.05]} rotation={[0, 0, 0.08]} material={chromeTrimMat}>
            <boxGeometry args={[0.32, 0.035, 0.05]} />
          </mesh>
        </group>
      </group>

      {/* ----------------- ARTICULATED JAW & LOWER MANDIBLE ----------------- */}
      <group ref={jawRef} position={[0, -0.22, 0.28]}>
        <mesh position={[0, -0.24, 0.26]} material={chromeTrimMat}>
          <boxGeometry args={[0.42, 0.14, 0.34]} />
        </mesh>
        <mesh position={[-0.38, -0.14, 0.02]} rotation={[-0.2, 0.2, -0.2]} material={holographicSkinMat}>
          <boxGeometry args={[0.16, 0.24, 0.38]} />
        </mesh>
        <mesh position={[0.38, -0.14, 0.02]} rotation={[-0.2, -0.2, 0.2]} material={holographicSkinMat}>
          <boxGeometry args={[0.16, 0.24, 0.38]} />
        </mesh>
        <mesh position={[0, -0.06, 0.32]} material={chromeTrimMat}>
          <boxGeometry args={[0.26, 0.045, 0.08]} />
        </mesh>
      </group>

      {/* ----------------- NEURAL SYNAPSE CORE ----------------- */}
      <points ref={neuralCoreRef} geometry={neuralGeo} material={neuralMat} />

      {/* ----------------- AMBIENT HOLOGRAPHIC PARTICLES ----------------- */}
      <points ref={particlesRef} geometry={ambientGeo} material={ambientMat} />

      {/* ----------------- ORBITAL TACTICAL RINGS ----------------- */}
      <group ref={haloRingsRef} position={[0, 0.2, 0]}>
        <mesh rotation={[Math.PI / 2.3, 0.1, 0]}>
          <torusGeometry args={[1.35, 0.008, 16, 64]} />
          <meshBasicMaterial color={cfg.wireframeColor} transparent opacity={0.35} />
        </mesh>
        <mesh rotation={[Math.PI / 1.7, -0.2, 0]}>
          <torusGeometry args={[1.5, 0.006, 16, 64]} />
          <meshBasicMaterial color={cfg.corneaGlow} transparent opacity={0.25} />
        </mesh>
      </group>
    </group>
  );
};

// -------------------------------------------------------------
// Exported Responsive 3D Canvas Avatar Component
// -------------------------------------------------------------
export const JarvisAvatar: React.FC<JarvisAvatarProps> = ({
  state = 'IDLE',
  audioLevel = 0,
  interactive = true,
  className = '',
  themeOverride,
}) => {
  let contextTheme: ThemeDefinition | undefined;
  try {
    const { effectiveTheme } = useTheme();
    contextTheme = effectiveTheme;
  } catch {}

  const theme = themeOverride || contextTheme || THEMES[DEFAULT_THEME_ID];
  const cfg = theme.avatar3D;

  return (
    <div
      className={`relative ${className} select-none overflow-hidden rounded-3xl border transition-all duration-500`}
      style={{
        backgroundColor: cfg.canvasBg,
        borderColor: theme.colors.border,
        boxShadow: theme.colors.glowShadow,
      }}
    >
      {/* 3D WebGL Canvas */}
      <Canvas
        camera={{ position: [0, 0.15, 2.8], fov: 42 }}
        gl={{ antialias: true, alpha: true }}
      >
        <color attach="background" args={[cfg.canvasBg]} />

        {/* Studio Three-Point Themed Lighting */}
        <ambientLight intensity={0.48} />
        
        {/* Key Light */}
        <directionalLight position={[2.5, 3.5, 2.0]} intensity={1.6} color={cfg.keyLightColor} />
        
        {/* Fill Light */}
        <directionalLight position={[-2.5, 1.0, 1.5]} intensity={0.9} color={cfg.fillLightColor} />
        
        {/* Rim / Back Light (High-Contrast Silhouette Edge) */}
        <directionalLight position={[0, -2.0, -2.5]} intensity={2.4} color={cfg.rimLightColor} />
        
        {/* Internal Neural Light Source */}
        <pointLight position={[0, 0.35, 0]} intensity={2.0} distance={2.5} color={cfg.pointLightColor} />

        {/* Head Model with Dynamic Float */}
        <Float speed={1.8} rotationIntensity={0.2} floatIntensity={0.3}>
          <HumanHeadModel state={state} audioLevel={audioLevel} theme={theme} />
        </Float>

        {interactive && (
          <OrbitControls
            enableZoom={false}
            enablePan={false}
            maxPolarAngle={Math.PI / 1.7}
            minPolarAngle={Math.PI / 2.5}
            maxAzimuthAngle={Math.PI / 4}
            minAzimuthAngle={-Math.PI / 4}
          />
        )}
      </Canvas>

      {/* Overlay Status Pill in Top-Left */}
      <div
        className="absolute top-4 left-4 z-10 flex items-center gap-2 px-3 py-1.5 rounded-full border backdrop-blur-md transition-all duration-300"
        style={{
          backgroundColor: theme.colors.panelBg,
          borderColor: theme.colors.border,
        }}
      >
        <span
          className={`w-2 h-2 rounded-full ${
            state === 'SPEAKING'
              ? 'animate-ping'
              : state === 'LISTENING'
              ? 'animate-pulse'
              : ''
          }`}
          style={{ backgroundColor: theme.colors.accent }}
        />
        <span
          className="text-[11px] font-mono tracking-widest uppercase font-bold"
          style={{ color: theme.colors.text }}
        >
          {theme.name} // {state}
        </span>
      </div>

      {/* Audio Reactive Waveform Indicator in Bottom */}
      <div
        className="absolute bottom-4 inset-x-4 z-10 flex items-center justify-between px-4 py-2 rounded-2xl border backdrop-blur-md transition-all duration-300"
        style={{
          backgroundColor: theme.colors.panelBg,
          borderColor: theme.colors.border,
        }}
      >
        <div className="flex items-center gap-1.5">
          {[...Array(12)].map((_, i) => {
            const height = state === 'SPEAKING' 
              ? Math.max(4, Math.sin((i + Date.now() * 0.005) * 0.8) * 16 * (audioLevel || 0.8))
              : (state === 'LISTENING' ? Math.max(3, Math.sin(i * 0.5) * 8) : 3);
            return (
              <span
                key={i}
                className="w-1 rounded-full transition-all duration-75"
                style={{
                  height: `${height}px`,
                  backgroundColor: theme.colors.accent,
                }}
              />
            );
          })}
        </div>
        <div
          className="text-[10px] font-mono tracking-wider uppercase font-semibold"
          style={{ color: theme.colors.textMuted }}
        >
          {state === 'SPEAKING' ? 'VOCAL SYNTHESIS ACTIVE' : (state === 'LISTENING' ? 'AURAL SENSORS OPEN' : 'NEURAL IDLE')}
        </div>
      </div>
    </div>
  );
};

export default JarvisAvatar;
