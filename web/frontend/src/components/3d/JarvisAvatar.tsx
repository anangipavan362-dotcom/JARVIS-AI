import React, { useRef, useMemo, useState } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { Float, OrbitControls, Environment, Lightformer } from '@react-three/drei';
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
  avatarModeOverride?: 'ironman' | 'human';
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
// Iconic Iron Man Mark VII / Mark 85 Sculpted 3D Helmet Model
// -------------------------------------------------------------
const getIronManPalette = (theme: ThemeDefinition) => {
  const cfg = theme.avatar3D;
  switch (theme.id) {
    case 'war_machine':
      return { shell: '#2B313B', faceplate: '#7E8A99', eye: '#FF1744', eyeCore: '#FFE5E9', accent: '#FF1744' };
    case 'titanium_core':
      return { shell: '#546E7A', faceplate: '#CFD8DC', eye: '#00B0FF', eyeCore: '#E1F5FE', accent: '#00B0FF' };
    case 'golden_sentinel':
      return { shell: '#9A6B16', faceplate: '#F5CE5E', eye: '#FFE082', eyeCore: '#FFFDE7', accent: '#FFB300' };
    case 'arctic_reactor':
      return { shell: '#B0BEC5', faceplate: '#F5F7FA', eye: '#00E5FF', eyeCore: '#E0F7FA', accent: '#00E5FF' };
    case 'dark_reactor':
      return { shell: '#261417', faceplate: '#751F24', eye: '#FF1744', eyeCore: '#FFD6DC', accent: '#FF1744' };
    case 'hologram_intelligence':
      return { shell: '#0B5E8A', faceplate: '#38BDF8', eye: '#E0F7FA', eyeCore: '#FFFFFF', accent: '#00E5FF' };
    case 'platinum_edition':
      return { shell: '#6E7278', faceplate: '#E8EAED', eye: '#FFFFFF', eyeCore: '#FFFFFF', accent: '#E5E5E5' };
    case 'stark_holographic':
    default:
      return { shell: '#B71C1C', faceplate: '#E6BE4C', eye: '#00E5FF', eyeCore: '#FFFFFF', accent: cfg.corneaGlow || '#00E5FF' };
  }
};

const IronManHelmetModel: React.FC<{ state: AvatarState; audioLevel: number; theme: ThemeDefinition }> = ({
  state,
  audioLevel,
  theme,
}) => {
  const helmetGroupRef = useRef<THREE.Group>(null);
  const jawRef = useRef<THREE.Group>(null);
  const eyeGlowLightRef = useRef<THREE.PointLight>(null);
  const haloRingsRef = useRef<THREE.Group>(null);
  const sparkParticlesRef = useRef<THREE.Points>(null);

  const cfg = theme.avatar3D;
  const palette = useMemo(() => getIronManPalette(theme), [theme]);

  // 1. Sculpted Extruded Geometries (Classic Mark VII Silhouette)
  const geometries = useMemo(() => {
    // Main Gold Faceplate Mask Shield
    const maskShape = new THREE.Shape();
    maskShape.moveTo(0, 0.56);
    maskShape.bezierCurveTo(0.18, 0.56, 0.34, 0.48, 0.39, 0.34);
    maskShape.lineTo(0.41, 0.14);
    maskShape.lineTo(0.36, -0.02);
    maskShape.lineTo(0.31, -0.22);
    maskShape.lineTo(0.18, -0.34);
    maskShape.lineTo(0.08, -0.36);
    maskShape.lineTo(-0.08, -0.36);
    maskShape.lineTo(-0.18, -0.34);
    maskShape.lineTo(-0.31, -0.22);
    maskShape.lineTo(-0.36, -0.02);
    maskShape.lineTo(-0.41, 0.14);
    maskShape.lineTo(-0.39, 0.34);
    maskShape.bezierCurveTo(-0.34, 0.48, -0.18, 0.56, 0, 0.56);
    const maskGeo = new THREE.ExtrudeGeometry(maskShape, {
      depth: 0.14,
      bevelEnabled: true,
      bevelThickness: 0.045,
      bevelSize: 0.032,
      bevelSegments: 4,
    });
    maskGeo.computeVertexNormals();

    // Raised Forehead Crown Panel
    const foreheadShape = new THREE.Shape();
    foreheadShape.moveTo(-0.14, 0.57);
    foreheadShape.lineTo(0.14, 0.57);
    foreheadShape.lineTo(0.28, 0.34);
    foreheadShape.lineTo(0.06, 0.25);
    foreheadShape.lineTo(0, 0.22);
    foreheadShape.lineTo(-0.06, 0.25);
    foreheadShape.lineTo(-0.28, 0.34);
    foreheadShape.closePath();
    const foreheadGeo = new THREE.ExtrudeGeometry(foreheadShape, {
      depth: 0.055,
      bevelEnabled: true,
      bevelThickness: 0.02,
      bevelSize: 0.015,
      bevelSegments: 3,
    });
    foreheadGeo.computeVertexNormals();

    // Red Helmet Side Cowl Cheeks (Wraps around mask left & right)
    const makeSideCowl = (dir: 1 | -1) => {
      const s = new THREE.Shape();
      s.moveTo(dir * 0.34, 0.50);
      s.bezierCurveTo(dir * 0.52, 0.44, dir * 0.58, 0.24, dir * 0.56, 0.02);
      s.lineTo(dir * 0.50, -0.24);
      s.lineTo(dir * 0.31, -0.38);
      s.lineTo(dir * 0.26, -0.24);
      s.lineTo(dir * 0.35, -0.02);
      s.lineTo(dir * 0.40, 0.16);
      s.lineTo(dir * 0.37, 0.36);
      s.closePath();
      const g = new THREE.ExtrudeGeometry(s, {
        depth: 0.36,
        bevelEnabled: true,
        bevelThickness: 0.03,
        bevelSize: 0.022,
        bevelSegments: 3,
      });
      g.computeVertexNormals();
      return g;
    };

    // Sculpted Angular Cheek Plate
    const makeCheek = (dir: 1 | -1) => {
      const s = new THREE.Shape();
      s.moveTo(dir * 0.09, 0.06);
      s.lineTo(dir * 0.36, 0.08);
      s.lineTo(dir * 0.34, -0.08);
      s.lineTo(dir * 0.26, -0.21);
      s.lineTo(dir * 0.10, -0.17);
      s.closePath();
      const g = new THREE.ExtrudeGeometry(s, {
        depth: 0.07,
        bevelEnabled: true,
        bevelThickness: 0.022,
        bevelSize: 0.014,
        bevelSegments: 3,
      });
      g.computeVertexNormals();
      return g;
    };

    // Iconic Slanted Trapezoidal Iron Man Eye Slit
    const makeEyeSlit = (dir: 1 | -1, scale = 1.0) => {
      const s = new THREE.Shape();
      // Wide outer top corner angling down and inward fiercely
      s.moveTo(dir * 0.085, 0.125 - (scale - 1) * 0.02);
      s.lineTo(dir * 0.315, 0.188 + (scale - 1) * 0.03);
      s.lineTo(dir * 0.305, 0.132 - (scale - 1) * 0.02);
      s.lineTo(dir * 0.092, 0.088 - (scale - 1) * 0.03);
      s.closePath();
      const g = new THREE.ExtrudeGeometry(s, {
        depth: 0.028,
        bevelEnabled: false,
      });
      g.computeVertexNormals();
      return g;
    };

    // Dark Eye Visor Socket Recess
    const makeEyeSocket = (dir: 1 | -1) => {
      const s = new THREE.Shape();
      s.moveTo(dir * 0.065, 0.145);
      s.lineTo(dir * 0.345, 0.215);
      s.lineTo(dir * 0.330, 0.112);
      s.lineTo(dir * 0.072, 0.065);
      s.closePath();
      return new THREE.ExtrudeGeometry(s, { depth: 0.035, bevelEnabled: false });
    };

    // Iconic Fierce Angled Brow Ridge
    const makeBrow = (dir: 1 | -1) => {
      const s = new THREE.Shape();
      s.moveTo(dir * 0.035, 0.21);
      s.lineTo(dir * 0.36, 0.29);
      s.lineTo(dir * 0.36, 0.22);
      s.lineTo(dir * 0.045, 0.145);
      s.closePath();
      return new THREE.ExtrudeGeometry(s, {
        depth: 0.06,
        bevelEnabled: true,
        bevelThickness: 0.015,
        bevelSize: 0.01,
        bevelSegments: 2,
      });
    };

    // Sculpted Nose Bridge Ridge
    const noseShape = new THREE.Shape();
    noseShape.moveTo(-0.048, 0.23);
    noseShape.lineTo(0.048, 0.23);
    noseShape.lineTo(0.072, -0.04);
    noseShape.lineTo(0.042, -0.11);
    noseShape.lineTo(-0.042, -0.11);
    noseShape.lineTo(-0.072, -0.04);
    noseShape.closePath();
    const noseGeo = new THREE.ExtrudeGeometry(noseShape, {
      depth: 0.085,
      bevelEnabled: true,
      bevelThickness: 0.02,
      bevelSize: 0.012,
      bevelSegments: 2,
    });
    noseGeo.computeVertexNormals();

    // Sculpted Articulated Chin Plate
    const chinShape = new THREE.Shape();
    chinShape.moveTo(-0.22, -0.18);
    chinShape.lineTo(0.22, -0.18);
    chinShape.lineTo(0.18, -0.37);
    chinShape.lineTo(0.09, -0.43);
    chinShape.lineTo(-0.09, -0.43);
    chinShape.lineTo(-0.18, -0.37);
    chinShape.closePath();
    const chinGeo = new THREE.ExtrudeGeometry(chinShape, {
      depth: 0.11,
      bevelEnabled: true,
      bevelThickness: 0.028,
      bevelSize: 0.018,
      bevelSegments: 3,
    });
    chinGeo.computeVertexNormals();

    // Center Helmet Red Forehead Crest Notch (sleek, flush with crown)
    const crestShape = new THREE.Shape();
    crestShape.moveTo(-0.072, 0.59);
    crestShape.lineTo(0.072, 0.59);
    crestShape.lineTo(0.056, 0.45);
    crestShape.lineTo(0, 0.40);
    crestShape.lineTo(-0.056, 0.45);
    crestShape.closePath();
    const crestGeo = new THREE.ExtrudeGeometry(crestShape, {
      depth: 0.08,
      bevelEnabled: true,
      bevelThickness: 0.016,
      bevelSize: 0.01,
      bevelSegments: 2,
    });
    crestGeo.computeVertexNormals();

    return {
      maskGeo,
      foreheadGeo,
      leftCowlGeo: makeSideCowl(-1),
      rightCowlGeo: makeSideCowl(1),
      leftCheekGeo: makeCheek(-1),
      rightCheekGeo: makeCheek(1),
      leftSocketGeo: makeEyeSocket(-1),
      rightSocketGeo: makeEyeSocket(1),
      leftEyeGeo: makeEyeSlit(-1, 1.0),
      rightEyeGeo: makeEyeSlit(1, 1.0),
      leftEyeCoreGeo: makeEyeSlit(-1, 0.62),
      rightEyeCoreGeo: makeEyeSlit(1, 0.62),
      leftBrowGeo: makeBrow(-1),
      rightBrowGeo: makeBrow(1),
      noseGeo,
      chinGeo,
      crestGeo,
    };
  }, []);

  // 2. Armor Materials (With crisp PBR response paired with studio Lightformers)
  const armorShellMat = useMemo(() => {
    return new THREE.MeshPhysicalMaterial({
      color: new THREE.Color(palette.shell),
      metalness: 0.78,
      roughness: 0.24,
      clearcoat: 0.85,
      clearcoatRoughness: 0.14,
      wireframe: cfg.skinWireframe,
    });
  }, [palette.shell, cfg.skinWireframe]);

  const faceplateMat = useMemo(() => {
    return new THREE.MeshPhysicalMaterial({
      color: new THREE.Color(palette.faceplate),
      metalness: 0.78,
      roughness: 0.28,
      clearcoat: 0.55,
      clearcoatRoughness: 0.18,
    });
  }, [palette.faceplate]);

  const darkSeamMat = useMemo(() => {
    return new THREE.MeshStandardMaterial({
      color: new THREE.Color('#090A0E'),
      metalness: 0.5,
      roughness: 0.75,
    });
  }, []);

  const eyeSlitMat = useMemo(() => {
    const isError = state === 'ERROR';
    const isSleeping = state === 'SLEEPING';
    const emissiveColor = isError ? '#FF1744' : palette.eye;
    return new THREE.MeshStandardMaterial({
      color: new THREE.Color(emissiveColor),
      emissive: new THREE.Color(emissiveColor),
      emissiveIntensity: isSleeping ? 0.35 : isError ? 4.2 : 3.2,
      roughness: 0.08,
      metalness: 0.05,
      toneMapped: false,
    });
  }, [palette.eye, state]);

  const eyeCoreMat = useMemo(() => {
    const isError = state === 'ERROR';
    return new THREE.MeshBasicMaterial({
      color: new THREE.Color(isError ? '#FFE0E5' : palette.eyeCore),
      toneMapped: false,
    });
  }, [palette.eyeCore, state]);

  const arcCollarMat = useMemo(() => {
    return new THREE.MeshBasicMaterial({
      color: new THREE.Color(palette.accent),
      transparent: true,
      opacity: 0.9,
      toneMapped: false,
    });
  }, [palette.accent]);

  const { sparksGeo, sparksMat } = useMemo(() => {
    const count = 110;
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      pos[i * 3] = (Math.random() - 0.5) * 3.4;
      pos[i * 3 + 1] = (Math.random() - 0.5) * 3.6;
      pos[i * 3 + 2] = (Math.random() - 0.5) * 2.8;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const mat = new THREE.PointsMaterial({
      color: palette.accent,
      size: 0.022,
      transparent: true,
      opacity: 0.48,
      blending: THREE.AdditiveBlending,
    });
    return { sparksGeo: geo, sparksMat: mat };
  }, [palette.accent]);

  // Animation Loop
  useFrame((stateContext, delta) => {
    const t = stateContext.clock.getElapsedTime();
    if (!helmetGroupRef.current) return;

    const breathingSpeed = state === 'SLEEPING' ? 1.0 : 1.7;
    const breathingAmp = state === 'SLEEPING' ? 0.015 : 0.022;
    const breathing = Math.sin(t * breathingSpeed) * breathingAmp;

    let targetRotX = breathing - 0.02;
    let targetRotY = Math.sin(t * 0.55) * 0.14; // Subtle heroic turn so bevels catch light
    let targetRotZ = Math.cos(t * 0.42) * 0.02;

    if (state === 'LISTENING') {
      targetRotX = 0.05;
      targetRotY = Math.sin(t * 1.3) * 0.05;
    } else if (state === 'THINKING') {
      targetRotX = -0.05;
      targetRotY = -0.18;
    } else if (state === 'SLEEPING') {
      targetRotX = 0.22;
      targetRotY = 0;
    }

    helmetGroupRef.current.rotation.x = THREE.MathUtils.lerp(helmetGroupRef.current.rotation.x, targetRotX, delta * 3.5);
    helmetGroupRef.current.rotation.y = THREE.MathUtils.lerp(helmetGroupRef.current.rotation.y, targetRotY, delta * 3.5);
    helmetGroupRef.current.rotation.z = THREE.MathUtils.lerp(helmetGroupRef.current.rotation.z, targetRotZ, delta * 3.5);

    // Dynamic Eye Slits Reactor Pulse
    if (eyeSlitMat) {
      if (state === 'SPEAKING') {
        const speech = Math.abs(Math.sin(t * 16.0) * Math.cos(t * 9.0));
        const lvl = Math.max(audioLevel, speech * 0.75);
        eyeSlitMat.emissiveIntensity = 2.6 + lvl * 3.6;
        if (eyeGlowLightRef.current) eyeGlowLightRef.current.intensity = 0.65 + lvl * 1.1;
      } else if (state === 'THINKING' || state === 'PROCESSING') {
        const pulse = (Math.sin(t * 5.0) + 1.0) * 0.5;
        eyeSlitMat.emissiveIntensity = 2.0 + pulse * 2.5;
        if (eyeGlowLightRef.current) eyeGlowLightRef.current.intensity = 0.4 + pulse * 0.6;
      } else if (state === 'SLEEPING') {
        eyeSlitMat.emissiveIntensity = 0.35;
        if (eyeGlowLightRef.current) eyeGlowLightRef.current.intensity = 0.1;
      } else {
        const idlePulse = (Math.sin(t * 2.0) + 1.0) * 0.5;
        eyeSlitMat.emissiveIntensity = 2.8 + idlePulse * 0.8;
        if (eyeGlowLightRef.current) eyeGlowLightRef.current.intensity = 0.42;
      }
    }

    // Subtle Jaw Articulation When Speaking
    if (jawRef.current) {
      let targetJawY = 0;
      let targetJawRot = 0;
      if (state === 'SPEAKING') {
        const viseme = Math.abs(Math.sin(t * 14.0) * Math.cos(t * 8.0));
        const lvl = Math.max(audioLevel, viseme * 0.65);
        targetJawY = -lvl * 0.032;
        targetJawRot = lvl * 0.08;
      }
      jawRef.current.position.y = THREE.MathUtils.lerp(jawRef.current.position.y, targetJawY, delta * 20.0);
      jawRef.current.rotation.x = THREE.MathUtils.lerp(jawRef.current.rotation.x, targetJawRot, delta * 20.0);
    }

    if (haloRingsRef.current) {
      haloRingsRef.current.rotation.z += delta * 0.16;
      haloRingsRef.current.rotation.y += delta * 0.11;
    }
    if (sparkParticlesRef.current) {
      sparkParticlesRef.current.rotation.y += delta * 0.03;
    }
  });

  return (
    <group ref={helmetGroupRef} position={[0, -0.02, 0]} scale={[0.92, 0.92, 0.92]}>
      {/* Subtle Eye Glow Point Light positioned clear of nose bridge */}
      <pointLight
        ref={eyeGlowLightRef}
        position={[0, 0.18, 1.05]}
        distance={2.2}
        intensity={0.42}
        color={state === 'ERROR' ? '#FF1744' : palette.eye}
      />

      {/* ---------------- 1. OUTER ARMOR HELMET SHELL (BACK & SIDES) ---------------- */}
      {/* Back / Top Cranium Dome - Safely BEHIND z = +0.32 so Faceplate is 100% unobstructed */}
      <mesh position={[0, 0.24, -0.18]} rotation={[-0.22, 0, 0]} scale={[0.95, 1.02, 0.92]} material={armorShellMat}>
        <sphereGeometry args={[0.56, 40, 32, 0, Math.PI * 2, 0, Math.PI * 0.62]} />
      </mesh>
      {/* Lower Rear Skull Closure */}
      <mesh position={[0, -0.02, -0.32]} scale={[0.92, 0.92, 0.85]} material={armorShellMat}>
        <sphereGeometry args={[0.48, 32, 24]} />
      </mesh>

      {/* Low-Profile Sculpted Crown Center Ridge (hugs the helmet dome smoothly) */}
      <mesh position={[0, 0.61, -0.08]} rotation={[-0.32, 0, 0]} scale={[1.0, 0.42, 1.0]} material={armorShellMat}>
        <cylinderGeometry args={[0.09, 0.13, 0.62, 16]} />
      </mesh>
      {/* Subtle Crown Seam Strips */}
      <mesh position={[-0.095, 0.59, -0.05]} rotation={[-0.32, 0, 0]} material={darkSeamMat}>
        <boxGeometry args={[0.012, 0.04, 0.52]} />
      </mesh>
      <mesh position={[0.095, 0.59, -0.05]} rotation={[-0.32, 0, 0]} material={darkSeamMat}>
        <boxGeometry args={[0.012, 0.04, 0.52]} />
      </mesh>

      {/* Red Forehead Crest Notch Center (flush with forehead top) */}
      <mesh position={[0, 0.03, 0.34]} geometry={geometries.crestGeo} material={armorShellMat} />

      {/* Left & Right Sculpted Side Armor Cowls */}
      <mesh position={[0, 0, -0.14]} geometry={geometries.leftCowlGeo} material={armorShellMat} />
      <mesh position={[0, 0, -0.14]} geometry={geometries.rightCowlGeo} material={armorShellMat} />

      {/* Ear Transducer Hinge Discs */}
      {([-1, 1] as const).map((dir) => (
        <group
          key={dir}
          position={[dir * 0.56, 0.07, -0.04]}
          rotation={[0, 0, dir === -1 ? Math.PI / 2 : -Math.PI / 2]}
        >
          <mesh material={faceplateMat}>
            <cylinderGeometry args={[0.155, 0.155, 0.075, 32]} />
          </mesh>
          <mesh position={[0, 0.036, 0]} material={darkSeamMat}>
            <cylinderGeometry args={[0.115, 0.115, 0.016, 32]} />
          </mesh>
          <mesh position={[0, 0.046, 0]} material={armorShellMat}>
            <cylinderGeometry args={[0.075, 0.075, 0.02, 32]} />
          </mesh>
          <mesh position={[0, 0.056, 0]} material={arcCollarMat}>
            <torusGeometry args={[0.092, 0.008, 12, 32]} />
          </mesh>
        </group>
      ))}

      {/* ---------------- 2. SCULPTED GOLD FACEPLATE (PROUDLY IN FRONT) ---------------- */}
      {/* Main Shield Mask */}
      <mesh position={[0, 0, 0.22]} geometry={geometries.maskGeo} material={faceplateMat} />

      {/* Forehead Beveled Crown Plate */}
      <mesh position={[0, 0.01, 0.365]} geometry={geometries.foreheadGeo} material={faceplateMat} />
      {/* Center Forehead Panel Seam Line */}
      <mesh position={[0, 0.37, 0.445]} material={darkSeamMat}>
        <boxGeometry args={[0.012, 0.16, 0.02]} />
      </mesh>
      {/* Side Temple Seam Lines */}
      <mesh position={[-0.22, 0.39, 0.425]} rotation={[0, 0.12, 0.26]} material={darkSeamMat}>
        <boxGeometry args={[0.012, 0.17, 0.02]} />
      </mesh>
      <mesh position={[0.22, 0.39, 0.425]} rotation={[0, -0.12, -0.26]} material={darkSeamMat}>
        <boxGeometry args={[0.012, 0.17, 0.02]} />
      </mesh>

      {/* Fierce Angled Brow Ridges */}
      <mesh position={[0, 0.01, 0.38]} geometry={geometries.leftBrowGeo} material={faceplateMat} />
      <mesh position={[0, 0.01, 0.38]} geometry={geometries.rightBrowGeo} material={faceplateMat} />

      {/* Nose Bridge Sculpted Armor Ridge */}
      <mesh position={[0, 0.0, 0.385]} geometry={geometries.noseGeo} material={faceplateMat} />

      {/* Angular Sculpted Cheekplates */}
      <mesh position={[0, 0, 0.365]} geometry={geometries.leftCheekGeo} material={faceplateMat} />
      <mesh position={[0, 0, 0.365]} geometry={geometries.rightCheekGeo} material={faceplateMat} />

      {/* Subtle Cheek Vent Seams */}
      <mesh position={[-0.31, -0.10, 0.43]} rotation={[0, 0.35, -0.52]} material={darkSeamMat}>
        <boxGeometry args={[0.10, 0.014, 0.03]} />
      </mesh>
      <mesh position={[0.31, -0.10, 0.43]} rotation={[0, -0.35, 0.52]} material={darkSeamMat}>
        <boxGeometry args={[0.10, 0.014, 0.03]} />
      </mesh>

      {/* ---------------- 3. ICONIC TRAPEZOIDAL GLOWING EYE SLITS ---------------- */}
      {/* Dark Recessed Eye Visor Sockets */}
      <mesh position={[0, 0.015, 0.385]} geometry={geometries.leftSocketGeo} material={darkSeamMat} />
      <mesh position={[0, 0.015, 0.385]} geometry={geometries.rightSocketGeo} material={darkSeamMat} />

      {/* Outer Glowing Colored Eye Slits */}
      <mesh position={[0, 0.015, 0.415]} geometry={geometries.leftEyeGeo} material={eyeSlitMat} />
      <mesh position={[0, 0.015, 0.415]} geometry={geometries.rightEyeGeo} material={eyeSlitMat} />

      {/* Inner White-Hot Reactor Energy Core */}
      <mesh position={[0, 0.025, 0.425]} scale={[1, 1, 1]} geometry={geometries.leftEyeCoreGeo} material={eyeCoreMat} />
      <mesh position={[0, 0.025, 0.425]} scale={[1, 1, 1]} geometry={geometries.rightEyeCoreGeo} material={eyeCoreMat} />

      {/* ---------------- 4. ARTICULATED JAW, MOUTH SLIT & CHIN GUARD ---------------- */}
      <group ref={jawRef} position={[0, 0, 0]}>
        {/* Sculpted Chin Plate */}
        <mesh position={[0, -0.02, 0.30]} geometry={geometries.chinGeo} material={faceplateMat} />
        {/* Crisp Horizontal Mouth Slit */}
        <mesh position={[0, -0.205, 0.445]} material={darkSeamMat}>
          <boxGeometry args={[0.25, 0.024, 0.04]} />
        </mesh>
        {/* Angled Corner Mouth Frown Lines */}
        <mesh position={[-0.145, -0.228, 0.435]} rotation={[0, 0.25, 0.45]} material={darkSeamMat}>
          <boxGeometry args={[0.075, 0.018, 0.04]} />
        </mesh>
        <mesh position={[0.145, -0.228, 0.435]} rotation={[0, -0.25, -0.45]} material={darkSeamMat}>
          <boxGeometry args={[0.075, 0.018, 0.04]} />
        </mesh>
        {/* Lower Chin Armor Accent Strip */}
        <mesh position={[0, -0.355, 0.42]} material={armorShellMat}>
          <boxGeometry args={[0.20, 0.055, 0.07]} />
        </mesh>
      </group>

      {/* ---------------- 5. ARMORED NECK COLLAR & ARC THROAT RING ---------------- */}
      <mesh position={[0, -0.50, -0.10]} material={darkSeamMat}>
        <cylinderGeometry args={[0.34, 0.46, 0.28, 28]} />
      </mesh>
      <mesh position={[0, -0.43, -0.08]} rotation={[Math.PI / 2, 0, 0]} material={armorShellMat}>
        <torusGeometry args={[0.38, 0.028, 12, 48]} />
      </mesh>
      <mesh position={[0, -0.54, -0.08]} rotation={[Math.PI / 2, 0, 0]} material={arcCollarMat}>
        <torusGeometry args={[0.42, 0.013, 16, 48]} />
      </mesh>

      {/* ---------------- 6. TACTICAL HUD HALO RINGS ---------------- */}
      <group ref={haloRingsRef} position={[0, 0.14, 0]}>
        <mesh rotation={[Math.PI / 2.3, 0.1, 0]}>
          <torusGeometry args={[1.28, 0.009, 16, 64]} />
          <meshBasicMaterial color={palette.faceplate} transparent opacity={0.38} />
        </mesh>
        <mesh rotation={[Math.PI / 1.7, -0.2, 0]}>
          <torusGeometry args={[1.44, 0.007, 16, 64]} />
          <meshBasicMaterial color={palette.accent} transparent opacity={0.32} />
        </mesh>
      </group>

      {/* ---------------- 7. AMBIENT SPARK PARTICLES ---------------- */}
      <points ref={sparkParticlesRef} geometry={sparksGeo} material={sparksMat} />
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
  avatarModeOverride,
}) => {
  let contextTheme: ThemeDefinition | undefined;
  try {
    const { effectiveTheme } = useTheme();
    contextTheme = effectiveTheme;
  } catch {}

  const theme = themeOverride || contextTheme || THEMES[DEFAULT_THEME_ID];
  const cfg = theme.avatar3D;

  const [avatarMode, setAvatarMode] = useState<'ironman' | 'human'>(
    () => avatarModeOverride || (localStorage.getItem('jarvis_avatar_mode') as any) || 'ironman'
  );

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
        camera={{ position: [0, 0.08, 3.25], fov: 40 }}
        gl={{ antialias: true, alpha: true }}
      >
        <color attach="background" args={[cfg.canvasBg]} />

        {/* Procedural Studio Environment Reflections (eliminates black metal & bowling-ball dots) */}
        <Environment resolution={256} frames={1}>
          <Lightformer form="rect" intensity={2.2} position={[0, 5, 4]} scale={[10, 6, 1]} color="#FFFFFF" />
          <Lightformer form="rect" intensity={2.4} position={[5, 2, 3]} scale={[6, 8, 1]} color="#FFE8B0" target={[0, 0, 0]} />
          <Lightformer form="rect" intensity={1.8} position={[-5, 1, 3]} scale={[6, 8, 1]} color="#FFD6D6" target={[0, 0, 0]} />
          <Lightformer form="ring" intensity={2.0} position={[0, 0, -5]} scale={8} color={cfg.rimLightColor || '#00E5FF'} />
          <Lightformer form="rect" intensity={0.9} position={[0, -4, 3]} scale={[10, 4, 1]} color="#FFFFFF" target={[0, 0, 0]} />
        </Environment>

        {/* Balanced Studio Lighting */}
        <hemisphereLight args={['#FFFFFF', '#1E2430', 0.85]} />
        <directionalLight position={[2.2, 3.2, 4.0]} intensity={1.35} color="#FFF8EC" />
        <directionalLight position={[-3.0, 1.5, 2.5]} intensity={0.85} color="#DCEBFF" />
        <directionalLight position={[0, -1.5, -3.0]} intensity={1.4} color={cfg.rimLightColor || '#00E5FF'} />

        {/* Head Model with Dynamic Float */}
        <Float speed={1.6} rotationIntensity={0.14} floatIntensity={0.22}>
          {avatarMode === 'human' ? (
            <HumanHeadModel state={state} audioLevel={audioLevel} theme={theme} />
          ) : (
            <IronManHelmetModel state={state} audioLevel={audioLevel} theme={theme} />
          )}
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
        className="absolute top-3 left-3 z-10 max-w-[44%] flex items-center gap-1.5 px-2.5 py-1 rounded-full border backdrop-blur-md transition-all duration-300"
        style={{
          backgroundColor: theme.colors.panelBg,
          borderColor: theme.colors.border,
        }}
      >
        <span
          className={`w-2 h-2 rounded-full shrink-0 ${
            state === 'SPEAKING'
              ? 'animate-ping'
              : state === 'LISTENING'
              ? 'animate-pulse'
              : ''
          }`}
          style={{ backgroundColor: theme.colors.accent }}
        />
        <span
          className="text-[10px] font-mono tracking-wider uppercase font-bold truncate"
          style={{ color: theme.colors.text }}
        >
          {theme.name} // {state}
        </span>
      </div>

      {/* Mode Switcher Pill in Top-Right (spaced cleanly to avoid overlap with dashboard state badge) */}
      <button
        onClick={() => {
          const next = avatarMode === 'ironman' ? 'human' : 'ironman';
          setAvatarMode(next);
          localStorage.setItem('jarvis_avatar_mode', next);
        }}
        title="Toggle Avatar Face Identity"
        className="absolute top-3 right-24 sm:right-28 z-10 flex items-center gap-1.5 px-2.5 py-1 rounded-full border backdrop-blur-md transition-all duration-300 hover:scale-105 cursor-pointer text-[9px] font-mono tracking-wider uppercase font-bold whitespace-nowrap"
        style={{
          backgroundColor: theme.colors.panelBg,
          borderColor: theme.colors.border,
          color: theme.colors.text,
        }}
      >
        <span>{avatarMode === 'ironman' ? '⚡ IRON MAN MK VII' : '👤 HUMAN'}</span>
      </button>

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
