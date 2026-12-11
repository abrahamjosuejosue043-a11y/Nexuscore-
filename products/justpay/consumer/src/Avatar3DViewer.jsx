import React, { Suspense, useEffect, useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { ContactShadows, useAnimations, useGLTF } from "@react-three/drei";
import * as THREE from "three";

const MODEL_FILES = {
  fox: "raposa_cibernetica.glb",
  owl: "coruja_holografica.glb",
  core: "nucleo_energia_ai.glb",
  robot: "robo_assistente.glb"
};

const COLORS = {
  fox: { base: "#263d5d", light: "#4ce8ff", accent: "#9a75ff", dark: "#101a2a" },
  owl: { base: "#315461", light: "#7be5ee", accent: "#e8c36c", dark: "#142b38" },
  core: { base: "#2874b9", light: "#6bf3ff", accent: "#a17aff", dark: "#172c65" },
  robot: { base: "#d9eeee", light: "#8cf5d7", accent: "#65dfff", dark: "#172c3b" }
};

function Material({ color, emissive, metalness = 0.55, roughness = 0.28 }) {
  return <meshStandardMaterial color={color} emissive={emissive || color} emissiveIntensity={emissive ? 0.38 : 0.08} metalness={metalness} roughness={roughness} />;
}

function ProceduralAvatar({ avatar, state }) {
  const root = useRef();
  const head = useRef();
  const leftArm = useRef();
  const rightArm = useRef();
  const wingL = useRef();
  const wingR = useRef();
  const tail = useRef();
  const rings = useRef([]);
  const c = COLORS[avatar] || COLORS.core;

  useFrame(({ clock }, delta) => {
    const t = clock.getElapsedTime();
    const smooth = Math.min(delta * 3.2, 1);
    if (root.current) {
      const targetY = state === "greeting" ? 0.12 : state === "talking" || state === "expressive_cue" ? 0.045 : state === "roaming" ? 0.08 : 0;
      root.current.position.y = THREE.MathUtils.damp(root.current.position.y, targetY + Math.sin(t * 1.6) * 0.045, 5, delta);
      root.current.rotation.z = THREE.MathUtils.damp(root.current.rotation.z, state === "greeting" ? -0.07 : state === "roaming" ? Math.sin(t * 0.8) * 0.09 : Math.sin(t * 0.7) * 0.025, 4, delta);
      root.current.position.x = THREE.MathUtils.damp(root.current.position.x, state === "roaming" ? Math.sin(t * 0.55) * 0.12 : 0, 2.5, delta);
      const targetScale = state === "minimize" ? 0.05 : 1;
      root.current.scale.setScalar(THREE.MathUtils.damp(root.current.scale.x, targetScale, state === "minimize" ? 5 : 4, delta));
      if (state === "minimize") root.current.rotation.y += delta * 3.5;
    }
    if (head.current) {
      const tilt = state === "greeting" ? -0.13 : state === "expressive_cue" ? 0.16 : Math.sin(t * 0.9) * 0.035;
      head.current.rotation.z = THREE.MathUtils.damp(head.current.rotation.z, tilt, 4, delta);
      head.current.rotation.y = THREE.MathUtils.damp(head.current.rotation.y, Math.sin(t * 0.55) * 0.08, 3, delta);
    }
    const gesture = state === "greeting" ? 1 : state === "talking" || state === "expressive_cue" ? 0.65 : state === "roaming" ? 0.28 : 0.08;
    if (leftArm.current) leftArm.current.rotation.z = THREE.MathUtils.damp(leftArm.current.rotation.z, avatar === "owl" ? gesture * 0.45 : -gesture * 0.72, 5, delta);
    if (rightArm.current) rightArm.current.rotation.z = THREE.MathUtils.damp(rightArm.current.rotation.z, gesture * (state === "greeting" ? -1.05 : -0.5) + Math.sin(t * 2.1) * 0.05, 5, delta);
    if (wingL.current) wingL.current.rotation.z = THREE.MathUtils.damp(wingL.current.rotation.z, state === "greeting" || state === "talking" ? 0.35 : Math.sin(t * 1.3) * 0.06, 4, delta);
    if (wingR.current) wingR.current.rotation.z = THREE.MathUtils.damp(wingR.current.rotation.z, state === "greeting" || state === "talking" ? -0.35 : -Math.sin(t * 1.3) * 0.06, 4, delta);
    if (tail.current) tail.current.rotation.x = Math.sin(t * 1.5) * 0.22;
    rings.current.forEach((ring, i) => { if (ring) { ring.rotation.x += delta * (0.25 + i * 0.08); ring.rotation.y += delta * (i % 2 ? -0.42 : 0.34); } });
  });

  const metal = (color, emissive) => <Material color={color} emissive={emissive} />;
  const limb = (color, emissive) => <meshStandardMaterial color={color} metalness={0.72} roughness={0.22} emissive={emissive || color} emissiveIntensity={0.18} />;

  return (
    <group ref={root}>
      {avatar === "core" ? (
        <group>
          <mesh><sphereGeometry args={[0.62, 48, 48]} /><meshPhysicalMaterial color="#7ceaff" emissive="#298bff" emissiveIntensity={1.5} metalness={0.28} roughness={0.12} transmission={0.18} thickness={0.7} /></mesh>
          {[0,1,2,3].map(i => <mesh key={i} ref={el => rings.current[i] = el} rotation={[i * 0.7, i * 0.55, i * 0.8]}><torusGeometry args={[0.92 + (i%2)*0.18, 0.018, 12, 120]} /><meshStandardMaterial color={i%2 ? c.accent : c.light} emissive={i%2 ? c.accent : c.light} emissiveIntensity={2.1} metalness={0.65} roughness={0.18} /></mesh>)}
          {[0,1,2,3,4,5,6,7].map(i => <mesh key={i} position={[Math.cos(i*Math.PI/4)*1.25, Math.sin(i*Math.PI/4)*0.7, Math.sin(i*1.8)*0.28]}><sphereGeometry args={[0.035, 12, 12]} /><meshBasicMaterial color={i%2 ? "#d9baff" : "#baffff"} /></mesh>)}
        </group>
      ) : (
        <group>
          <mesh position={[0,-0.05,0]} castShadow><capsuleGeometry args={[avatar === "owl" ? 0.48 : 0.43, 0.8, 8, 20]} />{metal(c.base, c.light)}</mesh>
          <group ref={head} position={[0,0.72,0.02]}>
            <mesh castShadow><sphereGeometry args={avatar === "fox" ? [0.49,0.44,0.42] : avatar === "owl" ? [0.52,0.48,0.42] : [0.53,0.46,0.43]} />{metal(avatar === "robot" ? "#dff5f2" : c.base, c.light)}</mesh>
            {avatar === "fox" && <>
              {[-1,1].map(side => <mesh key={side} position={[side*0.3,0.47,0]} rotation={[0,0,side*-0.18]} castShadow><coneGeometry args={[0.18,0.58,5]} /><meshStandardMaterial color={c.base} metalness={0.8} roughness={0.2} emissive={c.accent} emissiveIntensity={0.42} /></mesh>)}
              <mesh position={[0,-0.15,0.36]} scale={[0.65,0.32,0.22]}><sphereGeometry args={[0.42,24,18]} /><meshStandardMaterial color="#e8edf5" roughness={0.65} /></mesh>
            </>}
            {avatar === "owl" && <>
              {[-1,1].map(side => <mesh key={side} position={[side*0.32,0.39,0]} rotation={[0,0,side*-0.45]}><coneGeometry args={[0.19,0.52,5]} />{metal(c.base,c.accent)}</mesh>)}
              <mesh position={[0,-0.18,0.4]} rotation={[Math.PI,0,0]}><coneGeometry args={[0.12,0.28,5]} />{metal(c.accent,c.accent)}</mesh>
            </>}
            {avatar === "robot" && <mesh position={[0,0.02,0.38]}><boxGeometry args={[0.76,0.42,0.09]} /><meshStandardMaterial color="#071a2a" metalness={0.6} roughness={0.15} /></mesh>}
            {[-1,1].map(side => <group key={side} position={[side*0.19,-0.02,0.39]}>
              <mesh><sphereGeometry args={[0.095,20,20]} /><meshBasicMaterial color={avatar === "owl" ? "#f1c66b" : c.light} /></mesh>
              <mesh position={[0,0,0.075]}><sphereGeometry args={[0.04,16,16]} /><meshBasicMaterial color="#ffffff" /></mesh>
            </group>)}
            <mesh position={[0,-0.25,0.38]} scale={[0.16,0.045,0.025]}><sphereGeometry args={[1,20,12]} /><meshBasicMaterial color={avatar === "robot" ? "#83f5d9" : "#1a0d24"} /></mesh>
          </group>
          {avatar === "owl" ? <>
            <group ref={wingL} position={[-0.42,0.18,0]}><mesh rotation={[0,0,0.3]}><capsuleGeometry args={[0.16,0.72,6,12]} />{metal(c.base,c.light)}</mesh>{[0,1,2].map(i=><mesh key={i} position={[-0.08,-0.12-i*0.13,0.05]} rotation={[0,0,0.42]}><capsuleGeometry args={[0.07,0.48,4,8]} />{metal("#759eaa",c.light)}</mesh>)}</group>
            <group ref={wingR} position={[0.42,0.18,0]}><mesh rotation={[0,0,-0.3]}><capsuleGeometry args={[0.16,0.72,6,12]} />{metal(c.base,c.light)}</mesh>{[0,1,2].map(i=><mesh key={i} position={[0.08,-0.12-i*0.13,0.05]} rotation={[0,0,-0.42]}><capsuleGeometry args={[0.07,0.48,4,8]} />{metal("#759eaa",c.light)}</mesh>)}</group>
          </> : <>
            <group ref={leftArm} position={[-0.48,0.22,0]}><mesh position={[-0.13,-0.3,0]} rotation={[0,0,0.3]}><capsuleGeometry args={[0.13,0.52,6,12]} />{metal(c.base,c.light)}</mesh><mesh position={[-0.2,-0.62,0.04]}><sphereGeometry args={[0.16,18,18]} />{metal(c.base,c.accent)}</mesh></group>
            <group ref={rightArm} position={[0.48,0.22,0]}><mesh position={[0.13,-0.3,0]} rotation={[0,0,-0.3]}><capsuleGeometry args={[0.13,0.52,6,12]} />{metal(c.base,c.light)}</mesh><mesh position={[0.2,-0.62,0.04]}><sphereGeometry args={[0.16,18,18]} />{metal(c.base,c.accent)}</mesh></group>
          </>}
          {avatar === "fox" && <group ref={tail} position={[0.25,-0.28,-0.24]}><mesh rotation={[0.4,0,0.7]}><capsuleGeometry args={[0.14,0.8,6,12]} />{metal(c.base,c.accent)}</mesh><mesh position={[0.22,-0.35,0]}><coneGeometry args={[0.2,0.34,7]} />{metal("#a9c4dc",c.light)}</mesh></group>}
          {avatar === "robot" && <mesh position={[0,1.25,0]}><cylinderGeometry args={[0.025,0.025,0.22,12]} /><meshBasicMaterial color={c.light} /></mesh>}
        </group>
      )}
      <pointLight position={[1.4,1.6,2]} color={c.light} intensity={1.8} distance={4} />
      <pointLight position={[-1.4,0.1,-1]} color={c.accent} intensity={1.2} distance={3.5} />
    </group>
  );
}

function AnimatedGLB({ url, state }) {
  const gltf = useGLTF(url);
  const animatedRoot = useRef();
  const { actions } = useAnimations(gltf.animations, gltf.scene);
  const fitScale = useRef(1);
  useEffect(() => {
    const bounds = new THREE.Box3().setFromObject(gltf.scene);
    const size = bounds.getSize(new THREE.Vector3());
    const center = bounds.getCenter(new THREE.Vector3());
    fitScale.current = size.y > 0 ? 2.15 / size.y : 1;
    gltf.scene.position.sub(center);
    gltf.scene.traverse(object => {
      if (!object.isMesh) return;
      object.castShadow = true;
      object.receiveShadow = true;
      const materials = Array.isArray(object.material) ? object.material : [object.material];
      materials.forEach(material => {
        if (!material) return;
        if ("envMapIntensity" in material) material.envMapIntensity = 1.35;
        if (material.emissive && material.emissive.getHex() !== 0) material.emissiveIntensity = Math.max(material.emissiveIntensity || 1, 1.22);
        if ("roughness" in material) material.roughness = Math.min(material.roughness ?? 0.3, 0.24);
        if ("metalness" in material) material.metalness = Math.max(material.metalness ?? 0, 0.62);
        material.needsUpdate = true;
      });
    });
    if (animatedRoot.current) animatedRoot.current.scale.setScalar(fitScale.current);
  }, [gltf]);
  useEffect(() => {
    const clipByState = { idle: "idle", greeting: "greeting", talking: "talking", expressive_cue: "talking", roaming: "roaming", minimize: "minimize" };
    const chosen = clipByState[state] || "idle";
    Object.entries(actions).forEach(([name, action]) => {
      if (!action) return;
      if (name === chosen) {
        action.reset();
        action.setLoop(chosen === "greeting" || chosen === "minimize" ? THREE.LoopOnce : THREE.LoopRepeat, chosen === "greeting" || chosen === "minimize" ? 1 : Infinity);
        action.clampWhenFinished = chosen === "greeting" || chosen === "minimize";
        action.fadeIn(0.25).play();
      } else action.fadeOut(0.18);
    });
    return () => Object.values(actions).forEach(action => action?.fadeOut(0.12));
  }, [actions, state]);
  useFrame((_, delta) => { if (animatedRoot.current) { const target = fitScale.current * (state === "minimize" ? 0.045 : 1); const next = THREE.MathUtils.damp(animatedRoot.current.scale.x, target, state === "minimize" ? 5 : 4, delta); animatedRoot.current.scale.setScalar(next); if (state === "roaming") animatedRoot.current.position.x = THREE.MathUtils.damp(animatedRoot.current.position.x, Math.sin(performance.now() * 0.00045) * 0.075, 2.4, delta); else animatedRoot.current.position.x = THREE.MathUtils.damp(animatedRoot.current.position.x, 0, 3.2, delta); if (state === "minimize") animatedRoot.current.rotation.y += delta * 3.2; } });
  return <group ref={animatedRoot}><primitive object={gltf.scene} /></group>;
}

class ModelErrorBoundary extends React.Component {
  constructor(props) { super(props); this.state = { failed: false }; }
  static getDerivedStateFromError() { return { failed: true }; }
  componentDidCatch() { this.props.onError?.(); }
  render() { return this.state.failed ? null : this.props.children; }
}

function Scene({ avatar, state, modelUrl, onModelError }) {
  return (
    <>
      <color attach="background" args={["#071321"]} />
      <ambientLight intensity={0.72} />
      <hemisphereLight args={["#dff8ff", "#10152c", 1.42]} />
      <directionalLight position={[2.8,4.5,4.5]} intensity={2.65} color="#f3fbff" castShadow shadow-mapSize-width={768} shadow-mapSize-height={768} />
      <directionalLight position={[-3.5,2.2,-2.5]} intensity={2.05} color="#527dff" />
      <pointLight position={[0,1.8,2.4]} intensity={1.25} distance={5} color="#62eaff" />
      <pointLight position={[2.2,-0.4,-1.8]} intensity={1.15} distance={4} color="#a77aff" />
      <pointLight position={[-2,0.2,1.5]} intensity={0.7} distance={3.5} color="#ffca72" />
      <Suspense fallback={<ProceduralAvatar avatar={avatar} state={state} />}>
        {modelUrl ? <ModelErrorBoundary onError={onModelError}><AnimatedGLB url={modelUrl} state={state} /></ModelErrorBoundary> : <ProceduralAvatar avatar={avatar} state={state} />}
      </Suspense>
      <ContactShadows position={[0,-1.2,0]} opacity={0.32} scale={3.6} blur={2.5} far={2.5} />
    </>
  );
}

export default function Avatar3DViewer({ avatar = "core", state = "idle", className = "", style = {} }) {
  const [modelUrl, setModelUrl] = useState(null);
  const [modelFailed, setModelFailed] = useState(false);
  const [checked, setChecked] = useState(false);
  const file = MODEL_FILES[avatar];
  const url = `${import.meta.env.BASE_URL}models/${file}`;

  useEffect(() => {
    let alive = true;
    setChecked(false);
    setModelFailed(false);
    setModelUrl(null);
    fetch(url, { method: "HEAD" }).then(response => {
      if (!response.ok) throw new Error("Modelo GLB ainda não disponível");
      return response.arrayBuffer();
    }).then(buffer => {
      if (alive) { setModelUrl(url); setChecked(true); }
    }).catch(() => { if (alive) { setModelUrl(null); setModelFailed(true); setChecked(true); } });
    return () => { alive = false; };
  }, [url]);

  const onModelError = () => { setModelFailed(true); setModelUrl(null); };

  return (
    <div className={`jp-avatar jp-avatar-3d jp-avatar-${avatar} jp-avatar-${state} ${className}`} style={{ width: "100%", height: "100%", minWidth: 1, minHeight: 1, ...style }}>
      <span className="jp-avatar-aura" />
      <Canvas dpr={[1,1.35]} gl={{ antialias: true, alpha: true, powerPreference: "low-power", preserveDrawingBuffer: false }} camera={{ position: [0,0.12,4.15], fov: 34 }} onCreated={({ gl }) => { gl.setClearColor("#071321", 0); gl.toneMapping = THREE.ACESFilmicToneMapping; gl.outputColorSpace = THREE.SRGBColorSpace; }}>
        <Scene avatar={avatar} state={state} modelUrl={checked && !modelFailed ? modelUrl : null} onModelError={onModelError} />
      </Canvas>
      {modelFailed && <span className="jp-3d-fallback-label" aria-hidden="true">3D procedural</span>}
    </div>
  );
}
