import React, { useMemo, useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { ContactShadows, Clone, useAnimations, useGLTF } from "@react-three/drei";
import { useEffect } from "react";
import * as THREE from "three";

const C = {
  cyan: "#20dcff", blue: "#167cff", violet: "#9164ff",
  gold: "#ffd36a", white: "#f1f7ff", ice: "#a8eaff",
  navy: "#07162f", black: "#020919", orange: "#ff792e"
};

function useLogoTexture() {
  return useMemo(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 512; canvas.height = 256;
    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, 512, 256);
    ctx.font = "900 190px Arial";
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.shadowColor = "#31dcff"; ctx.shadowBlur = 28;
    ctx.fillStyle = "#eafcff"; ctx.fillText("JP", 256, 128);
    const texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;
    return texture;
  }, []);
}

function Badge({ texture, position = [0, 0, 0], scale = 1 }) {
  return (
    <group position={position} scale={scale}>
      <mesh position={[0, 0, -0.015]}>
        <cylinderGeometry args={[0.19, 0.19, 0.045, 48]} />
        <meshStandardMaterial color="#102a53" metalness={0.92} roughness={0.16} emissive="#0a6eff" emissiveIntensity={0.5}/>
      </mesh>
      <mesh position={[0, 0, 0.014]}>
        <planeGeometry args={[0.29, 0.145]}/>
        <meshBasicMaterial map={texture} transparent toneMapped={false}/>
      </mesh>
    </group>
  );
}

function Orb({ position, scale = 1, color = C.cyan, emissive = color, roughness = 0.22, metalness = 0.65 }) {
  return (
    <mesh position={position} scale={scale} castShadow>
      <sphereGeometry args={[1, 32, 24]}/>
      <meshStandardMaterial color={color} emissive={emissive} emissiveIntensity={0.26} roughness={roughness} metalness={metalness}/>
    </mesh>
  );
}

function Feather({ position, rotation = [0, 0, 0], color = "#4d9dff", length = 0.5, width = 0.12 }) {
  return (
    <group position={position} rotation={rotation}>
      <mesh scale={[width, length, 0.07]} castShadow>
        <sphereGeometry args={[1, 24, 18]}/>
        <meshPhysicalMaterial color={color} metalness={0.58} roughness={0.24} clearcoat={0.8} emissive="#1c8fff" emissiveIntensity={0.22}/>
      </mesh>
      <mesh position={[0, 0, 0.071]} scale={[0.012, length * 0.82, 0.009]}>
        <boxGeometry args={[1, 1, 1]}/>
        <meshBasicMaterial color="#b5f5ff" toneMapped={false}/>
      </mesh>
    </group>
  );
}

function Stage({ avatar }) {
  const ring1 = useRef(), ring2 = useRef(), ring3 = useRef();
  const color = avatar === "owl" ? C.violet : avatar === "robot" ? C.cyan : avatar === "fox" ? C.blue : C.cyan;
  useFrame((_, dt) => {
    if (ring1.current) ring1.current.rotation.z += dt * 0.24;
    if (ring2.current) ring2.current.rotation.z -= dt * 0.18;
    if (ring3.current) ring3.current.rotation.y += dt * 0.35;
  });
  return (
    <group position={[0, -1.18, 0]}>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.10, 0]} receiveShadow>
        <circleGeometry args={[2.05, 128]}/>
        <meshPhysicalMaterial color="#061a42" metalness={0.9} roughness={0.18} clearcoat={1} clearcoatRoughness={0.08}/>
      </mesh>
      <mesh position={[0, -0.015, 0]}>
        <cylinderGeometry args={[0.96, 1.08, 0.15, 96]}/>
        <meshStandardMaterial color="#132d5b" metalness={0.94} roughness={0.18}/>
      </mesh>
      <mesh position={[0, 0.065, 0]}>
        <cylinderGeometry args={[0.88, 0.88, 0.018, 96]}/>
        <meshBasicMaterial color={color} toneMapped={false}/>
      </mesh>
      <mesh ref={ring1} rotation={[Math.PI / 2, 0, 0]} position={[0, 0.09, 0]}>
        <torusGeometry args={[1.17, 0.018, 12, 128]}/>
        <meshStandardMaterial color={C.cyan} emissive={C.cyan} emissiveIntensity={2.4} metalness={0.7} roughness={0.15}/>
      </mesh>
      <mesh ref={ring2} rotation={[Math.PI / 2, 0.3, 0]} position={[0, 0.12, 0]}>
        <torusGeometry args={[1.29, 0.009, 10, 128]}/>
        <meshStandardMaterial color={C.violet} emissive={C.violet} emissiveIntensity={2} metalness={0.65} roughness={0.18}/>
      </mesh>
      <mesh ref={ring3} rotation={[Math.PI / 2, 0.6, 0]} position={[0, 0.15, 0]}>
        <torusGeometry args={[0.8, 0.008, 8, 96]}/>
        <meshBasicMaterial color="#9defff" toneMapped={false}/>
      </mesh>
      <pointLight position={[0, 0.35, 0]} color={color} intensity={2.2} distance={3.4}/>
    </group>
  );
}

function Fox({ refs, texture }) {
  return (
    <group>
      {/* armored body */}
      <mesh position={[0, -0.15, 0]} scale={[0.46, 0.59, 0.32]} castShadow>
        <sphereGeometry args={[1, 40, 32]}/>
        <meshPhysicalMaterial color="#0b1830" metalness={0.9} roughness={0.2} clearcoat={1} clearcoatRoughness={0.12}/>
      </mesh>
      <mesh position={[0, 0.02, 0.28]} scale={[0.38, 0.33, 0.13]}>
        <sphereGeometry args={[1, 32, 24]}/>
        <meshStandardMaterial color="#102c54" metalness={0.9} roughness={0.19} emissive="#087dff" emissiveIntensity={0.22}/>
      </mesh>
      <mesh position={[0, -0.1, 0.39]} scale={[0.27, 0.12, 0.025]}>
        <boxGeometry args={[1, 1, 1]}/>
        <meshBasicMaterial color="#153d71"/>
      </mesh>
      <Badge texture={texture} position={[0, -0.02, 0.43]} scale={0.76}/>
      {[-1, 1].map(s => <group key={s}>
        <mesh position={[s * 0.37, 0.22, 0]} rotation={[0, 0, -s * 0.38]}>
          <sphereGeometry args={[0.19, 24, 20]}/>
          <meshStandardMaterial color="#152a4b" metalness={0.9} roughness={0.18} emissive={C.cyan} emissiveIntensity={0.22}/>
        </mesh>
        <mesh position={[s * 0.34, -0.75, 0.04]} scale={[0.18, 0.34, 0.19]}>
          <capsuleGeometry args={[0.22, 0.55, 5, 12]}/>
          <meshStandardMaterial color="#09162d" metalness={0.82} roughness={0.24}/>
        </mesh>
        <mesh position={[s * 0.34, -1.02, 0.16]} scale={[0.2, 0.12, 0.3]}>
          <boxGeometry args={[1, 1, 1]}/>
          <meshStandardMaterial color="#102c55" metalness={0.88} roughness={0.18}/>
        </mesh>
        <mesh position={[s * 0.34, -1.055, 0.3]} scale={[0.16, 0.018, 0.015]}>
          <boxGeometry args={[1, 1, 1]}/>
          <meshBasicMaterial color={C.cyan} toneMapped={false}/>
        </mesh>
      </group>)}
      {/* head and fur */}
      <group ref={refs.head} position={[0, 0.72, 0.06]}>
        <mesh scale={[0.5, 0.46, 0.42]} castShadow>
          <sphereGeometry args={[1, 48, 36]}/>
          <meshPhysicalMaterial color="#ff8738" metalness={0.22} roughness={0.34} clearcoat={0.65}/>
        </mesh>
        {[-1, 1].map(s => <group key={s}>
          <mesh position={[s * 0.31, 0.42, -0.01]} rotation={[0, 0, -s * 0.18]}>
            <coneGeometry args={[0.19, 0.62, 6]}/>
            <meshStandardMaterial color="#ff8b3c" roughness={0.42}/>
          </mesh>
          <mesh position={[s * 0.31, 0.42, 0.12]} rotation={[0, 0, -s * 0.18]} scale={[0.62, 0.78, 0.55]}>
            <coneGeometry args={[0.13, 0.48, 6]}/>
            <meshStandardMaterial color="#e8d9e8" roughness={0.48}/>
          </mesh>
          <mesh position={[s * 0.19, 0.015, 0.365]} scale={[0.18, 0.205, 0.09]}>
            <sphereGeometry args={[1, 32, 24]}/>
            <meshStandardMaterial color="#f8fbff" roughness={0.32}/>
          </mesh>
          <mesh position={[s * 0.18, 0.075, 0.43]} scale={[0.105, 0.12, 0.06]}>
            <sphereGeometry args={[1, 32, 24]}/>
            <meshStandardMaterial color="#f4fbff" roughness={0.16}/>
          </mesh>
          <mesh position={[s * 0.18, 0.075, 0.48]} scale={[0.067, 0.085, 0.035]}>
            <sphereGeometry args={[1, 24, 20]}/>
            <meshStandardMaterial color="#11aaff" emissive="#087aff" emissiveIntensity={0.34} roughness={0.12}/>
          </mesh>
          <mesh position={[s * 0.18, 0.075, 0.51]} scale={[0.032, 0.05, 0.02]}>
            <sphereGeometry args={[1, 20, 16]}/>
            <meshBasicMaterial color="#020b1d"/>
          </mesh>
          <Orb position={[s * 0.20 - 0.028, 0.112, 0.53]} scale={0.018} color="#ffffff" emissive="#ffffff" metalness={0.05}/>
        </group>)}
        {/* cheek tufts, muzzle and nose */}
        {[-1, 1].map(s => <mesh key={s} position={[s * 0.32, -0.15, 0.30]} rotation={[0, 0, s * -0.18]} scale={[0.22, 0.15, 0.12]}>
          <sphereGeometry args={[1, 24, 18]}/>
          <meshStandardMaterial color="#fff0e5" roughness={0.52}/>
        </mesh>)}
        <mesh position={[0, -0.18, 0.42]} scale={[0.27, 0.16, 0.15]}>
          <sphereGeometry args={[1, 32, 22]}/>
          <meshStandardMaterial color="#fff5ed" roughness={0.45}/>
        </mesh>
        <mesh position={[0, -0.105, 0.55]} scale={[0.065, 0.045, 0.04]}>
          <sphereGeometry args={[1, 20, 16]}/>
          <meshStandardMaterial color="#111727" roughness={0.22}/>
        </mesh>
        {/* luminous visor */}
        <mesh position={[0, 0.065, 0.415]} scale={[0.45, 0.19, 0.035]}>
          <sphereGeometry args={[1, 40, 24]}/>
          <meshPhysicalMaterial color="#1688ff" transparent opacity={0.26} metalness={0.6} roughness={0.08} transmission={0.28} clearcoat={1}/>
        </mesh>
        <mesh position={[0, 0.065, 0.43]} scale={[0.48, 0.205, 0.018]}>
          <torusGeometry args={[0.78, 0.023, 10, 64]}/>
          <meshStandardMaterial color="#47dfff" emissive="#17bcff" emissiveIntensity={1.6} metalness={0.8} roughness={0.17}/>
        </mesh>
      </group>
      {/* articulated arms */}
      <group ref={refs.leftArm} position={[-0.47, 0.25, 0]}>
        <mesh position={[-0.13, -0.24, 0]} rotation={[0, 0, 0.22]}>
          <capsuleGeometry args={[0.105, 0.36, 6, 16]}/>
          <meshStandardMaterial color="#11274b" metalness={0.92} roughness={0.2}/>
        </mesh>
        <mesh position={[-0.17, -0.47, 0.08]} scale={[0.14, 0.14, 0.14]}>
          <sphereGeometry args={[1, 24, 20]}/>
          <meshStandardMaterial color="#a8dfff" metalness={0.86} roughness={0.19}/>
        </mesh>
        <mesh position={[-0.18, -0.61, 0.12]} scale={[0.12, 0.14, 0.14]}>
          <sphereGeometry args={[1, 24, 20]}/>
          <meshStandardMaterial color="#091b39" metalness={0.8} roughness={0.24}/>
        </mesh>
      </group>
      <group ref={refs.rightArm} position={[0.47, 0.25, 0]}>
        <mesh position={[0.13, -0.24, 0]} rotation={[0, 0, -0.22]}>
          <capsuleGeometry args={[0.105, 0.36, 6, 16]}/>
          <meshStandardMaterial color="#11274b" metalness={0.92} roughness={0.2}/>
        </mesh>
        <mesh position={[0.17, -0.47, 0.08]} scale={[0.14, 0.14, 0.14]}>
          <sphereGeometry args={[1, 24, 20]}/>
          <meshStandardMaterial color="#a8dfff" metalness={0.86} roughness={0.19}/>
        </mesh>
        <mesh position={[0.18, -0.61, 0.12]} scale={[0.12, 0.14, 0.14]}>
          <sphereGeometry args={[1, 24, 20]}/>
          <meshStandardMaterial color="#091b39" metalness={0.8} roughness={0.24}/>
        </mesh>
      </group>
      {/* large orange tail with white tip */}
      <group ref={refs.tail} position={[0.34, -0.34, -0.22]} rotation={[0.3, 0, -0.55]}>
        <mesh scale={[0.22, 0.56, 0.2]} rotation={[0, 0, 0.26]}>
          <capsuleGeometry args={[0.22, 0.8, 8, 18]}/>
          <meshPhysicalMaterial color="#ff8437" roughness={0.42} clearcoat={0.55}/>
        </mesh>
        <mesh position={[0.10, -0.55, 0]} scale={[0.19, 0.25, 0.18]} rotation={[0, 0, 0.3]}>
          <coneGeometry args={[0.28, 0.45, 9]}/>
          <meshStandardMaterial color="#fff1e9" roughness={0.55}/>
        </mesh>
      </group>
      {/* cyan armor seams */}
      <mesh position={[0, -0.34, 0.35]} scale={[0.34, 0.012, 0.012]}>
        <boxGeometry args={[1, 1, 1]}/>
        <meshBasicMaterial color={C.cyan} toneMapped={false}/>
      </mesh>
    </group>
  );
}

function Owl({ refs, texture }) {
  return (
    <group>
      <mesh position={[0, -0.19, 0]} scale={[0.48, 0.61, 0.34]}>
        <sphereGeometry args={[1, 40, 32]}/>
        <meshPhysicalMaterial color="#183969" metalness={0.78} roughness={0.22} clearcoat={0.9}/>
      </mesh>
      <mesh position={[0, -0.17, 0.29]} scale={[0.39, 0.42, 0.13]}>
        <sphereGeometry args={[1, 36, 28]}/>
        <meshPhysicalMaterial color="#a6eaff" metalness={0.42} roughness={0.24} emissive="#168fff" emissiveIntensity={0.34}/>
      </mesh>
      <Badge texture={texture} position={[0, -0.16, 0.43]} scale={0.7}/>
      <group ref={refs.head} position={[0, 0.68, 0.05]}>
        <mesh scale={[0.53, 0.48, 0.41]}>
          <sphereGeometry args={[1, 48, 36]}/>
          <meshPhysicalMaterial color="#d9f4ff" metalness={0.3} roughness={0.27} clearcoat={0.9}/>
        </mesh>
        {[-1,1].map(s=><group key={s}>
          <mesh position={[s*0.31,0.37,0]} rotation={[0,0,-s*0.4]}>
            <coneGeometry args={[0.15,0.42,6]}/>
            <meshStandardMaterial color="#8ac9ff" metalness={0.5} roughness={0.27}/>
          </mesh>
          <mesh position={[s*0.19,0.015,0.35]} scale={[0.205,0.225,0.10]}>
            <sphereGeometry args={[1,32,24]}/>
            <meshStandardMaterial color="#f7fdff" roughness={0.14}/>
          </mesh>
          <mesh position={[s*0.19,0.015,0.435]} scale={[0.14,0.15,0.065]}>
            <sphereGeometry args={[1,28,22]}/>
            <meshStandardMaterial color="#178cff" emissive="#056bff" emissiveIntensity={0.5} roughness={0.12}/>
          </mesh>
          <mesh position={[s*0.19,0.015,0.484]} scale={[0.068,0.09,0.03]}>
            <sphereGeometry args={[1,24,18]}/>
            <meshBasicMaterial color="#04142b"/>
          </mesh>
          <Orb position={[s*0.19-0.035,0.058,0.51]} scale={0.021} color="#ffffff" emissive="#ffffff" metalness={0.05}/>
        </group>)}
        <mesh position={[0,-0.16,0.39]} rotation={[0.08,0,0]}>
          <coneGeometry args={[0.13,0.28,5]}/>
          <meshStandardMaterial color="#f6bd48" metalness={0.75} roughness={0.2}/>
        </mesh>
        <mesh position={[0,0.05,0.415]} scale={[0.49,0.23,0.018]}>
          <torusGeometry args={[0.78,0.018,10,64]}/>
          <meshStandardMaterial color="#52eaff" emissive="#25baff" emissiveIntensity={1.4} metalness={0.7}/>
        </mesh>
      </group>
      {/* layered wings */}
      <group ref={refs.leftWing} position={[-0.43,0.15,0.02]}>
        <mesh position={[-0.10,-0.22,0]} rotation={[0,0,0.28]} scale={[0.17,0.42,0.12]}>
          <capsuleGeometry args={[0.15,0.7,6,16]}/>
          <meshStandardMaterial color="#316fc1" metalness={0.65} roughness={0.22} emissive="#157eff" emissiveIntensity={0.28}/>
        </mesh>
        {Array.from({length:5},(_,i)=><Feather key={i} position={[-0.12-i*0.055,-0.16-i*0.13,0.06+i*0.006]} rotation={[0,0,0.28+i*0.12]} color={i%2?"#8e85ff":"#5bc9ff"} length={0.48-i*0.025} width={0.105}/>)}
      </group>
      <group ref={refs.rightWing} position={[0.43,0.15,0.02]}>
        <mesh position={[0.10,-0.22,0]} rotation={[0,0,-0.28]} scale={[0.17,0.42,0.12]}>
          <capsuleGeometry args={[0.15,0.7,6,16]}/>
          <meshStandardMaterial color="#316fc1" metalness={0.65} roughness={0.22} emissive="#157eff" emissiveIntensity={0.28}/>
        </mesh>
        {Array.from({length:5},(_,i)=><Feather key={i} position={[0.12+i*0.055,-0.16-i*0.13,0.06+i*0.006]} rotation={[0,0,-0.28-i*0.12]} color={i%2?"#8e85ff":"#5bc9ff"} length={0.48-i*0.025} width={0.105}/>)}
      </group>
      {[-1,1].map(s=><group key={s} position={[s*0.19,-0.82,0.04]}>
        <mesh scale={[0.07,0.19,0.07]}><cylinderGeometry args={[0.09,0.08,0.34,16]}/><meshStandardMaterial color="#e6bc64" metalness={0.75}/></mesh>
        {[-1,0,1].map(k=><mesh key={k} position={[k*0.055,-0.12,0.05]} rotation={[0.25,0,k*0.3]}><coneGeometry args={[0.035,0.15,5]}/><meshStandardMaterial color="#f7cf78" metalness={0.72}/></mesh>)}
      </group>)}
      <pointLight position={[0,0.55,0.8]} color="#52dfff" intensity={1.25} distance={2.5}/>
    </group>
  );
}

function Core({ refs, texture }) {
  return (
    <group>
      <mesh scale={[0.61,0.61,0.61]}>
        <sphereGeometry args={[1,64,48]}/>
        <meshPhysicalMaterial color="#8cecff" emissive="#148dff" emissiveIntensity={1.45} metalness={0.34} roughness={0.08} transmission={0.16} thickness={0.8} clearcoat={1}/>
      </mesh>
      <mesh scale={[0.42,0.42,0.42]}>
        <sphereGeometry args={[1,48,36]}/>
        <meshBasicMaterial color="#d9fbff" toneMapped={false}/>
      </mesh>
      {[0,1,2,3,4].map(i=><mesh key={i} ref={el=>refs.rings.current[i]=el} rotation={[i*0.58,i*0.44,i*0.73]}>
        <torusGeometry args={[0.83+(i%2)*0.22, i===0?0.035:0.016, 14, 128]}/>
        <meshStandardMaterial color={i%2?C.violet:C.cyan} emissive={i%2?C.violet:C.cyan} emissiveIntensity={2.1} metalness={0.84} roughness={0.15}/>
      </mesh>)}
      {[0,1,2,3,4,5,6,7,8,9].map(i=>{
        const a=i*Math.PI/5;
        return <group key={i} position={[Math.cos(a)*1.12,Math.sin(a)*0.78,Math.sin(a*1.7)*0.2]}>
          <mesh><sphereGeometry args={[0.055,24,18]}/><meshStandardMaterial color={i%2?C.gold:C.cyan} emissive={i%2?C.gold:C.cyan} emissiveIntensity={1.4}/></mesh>
          <mesh position={[0,0,-0.05]}><cylinderGeometry args={[0.014,0.014,0.17,10]}/><meshBasicMaterial color="#94eaff"/></mesh>
        </group>;
      })}
      <mesh position={[0,0,0.64]} scale={[0.82,0.82,0.12]}>
        <sphereGeometry args={[0.38,36,28]}/>
        <meshStandardMaterial color="#08285e" metalness={0.92} roughness={0.15} emissive="#087dff" emissiveIntensity={0.62}/>
      </mesh>
      <mesh position={[0,0,0.72]}>
        <planeGeometry args={[0.56,0.28]}/>
        <meshBasicMaterial map={texture} transparent toneMapped={false}/>
      </mesh>
      <pointLight position={[0,0,0.8]} color="#31dcff" intensity={2.4} distance={3.4}/>
      <pointLight position={[-0.5,0.3,-0.4]} color="#9463ff" intensity={1.5} distance={3}/>
    </group>
  );
}

function Robot({ refs, texture }) {
  return (
    <group>
      {/* torso shell */}
      <mesh position={[0,-0.16,0]} scale={[0.48,0.54,0.34]} castShadow>
        <sphereGeometry args={[1,48,36]}/>
        <meshPhysicalMaterial color="#eaf5ff" metalness={0.72} roughness={0.2} clearcoat={1}/>
      </mesh>
      <mesh position={[0,-0.22,0.30]} scale={[0.35,0.35,0.13]}>
        <sphereGeometry args={[1,36,26]}/>
        <meshStandardMaterial color="#b5d7ee" metalness={0.85} roughness={0.18}/>
      </mesh>
      <Badge texture={texture} position={[0,-0.18,0.43]} scale={0.85}/>
      <mesh position={[0,-0.53,0.05]} scale={[0.27,0.09,0.22]}>
        <sphereGeometry args={[1,28,20]}/>
        <meshStandardMaterial color="#17345d" metalness={0.88} roughness={0.18}/>
      </mesh>
      <group ref={refs.head} position={[0,0.68,0.06]}>
        <mesh scale={[0.54,0.43,0.38]} castShadow>
          <boxGeometry args={[1,0.84,0.72,8,8,6]}/>
          <meshPhysicalMaterial color="#edf8ff" metalness={0.82} roughness={0.17} clearcoat={1}/>
        </mesh>
        <mesh position={[0,0,0.32]} scale={[0.87,0.72,0.08]}>
          <boxGeometry args={[0.95,0.68,0.14,8,8,4]}/>
          <meshPhysicalMaterial color="#06182d" metalness={0.62} roughness={0.12} clearcoat={1}/>
        </mesh>
        {[-1,1].map(s=><group key={s}>
          <mesh position={[s*0.19,0.055,0.405]} scale={[0.09,0.12,0.035]}>
            <sphereGeometry args={[1,24,18]}/>
            <meshBasicMaterial color="#19e5ff" toneMapped={false}/>
          </mesh>
          <mesh position={[s*0.19,0.078,0.44]} scale={[0.025,0.035,0.012]}>
            <sphereGeometry args={[1,16,12]}/>
            <meshBasicMaterial color="#ffffff" toneMapped={false}/>
          </mesh>
        </group>)}
        <mesh position={[0,-0.14,0.415]} rotation={[Math.PI,0,0]}>
          <torusGeometry args={[0.10,0.018,8,32,Math.PI]}/>
          <meshBasicMaterial color="#32e6ff" toneMapped={false}/>
        </mesh>
        <mesh position={[-0.65,-0.02,0]} scale={[0.23,0.26,0.24]}>
          <sphereGeometry args={[1,32,24]}/>
          <meshStandardMaterial color="#1d8cff" metalness={0.78} roughness={0.16} emissive="#178cff" emissiveIntensity={0.4}/>
        </mesh>
        <mesh position={[0.65,-0.02,0]} scale={[0.23,0.26,0.24]}>
          <sphereGeometry args={[1,32,24]}/>
          <meshStandardMaterial color="#1d8cff" metalness={0.78} roughness={0.16} emissive="#178cff" emissiveIntensity={0.4}/>
        </mesh>
        {[-1,1].map(s=><group key={s} position={[s*0.28,0.5,0]}>
          <mesh><cylinderGeometry args={[0.025,0.04,0.22,16]}/><meshStandardMaterial color="#b5d9ee" metalness={0.85}/></mesh>
          <Orb position={[0,0.13,0]} scale={0.055} color={C.cyan} emissive={C.cyan}/>
        </group>)}
      </group>
      {/* shoulder pivots and articulated arms */}
      <group ref={refs.leftArm} position={[-0.48,0.24,0]}>
        <Orb position={[-0.08,-0.02,0]} scale={0.18} color="#dff5ff"/>
        <mesh position={[-0.12,-0.28,0]} rotation={[0,0,0.2]}><capsuleGeometry args={[0.11,0.34,6,16]}/><meshStandardMaterial color="#c3e3f5" metalness={0.82} roughness={0.18}/></mesh>
        <Orb position={[-0.16,-0.49,0.04]} scale={0.13} color="#eef8ff"/>
        <mesh position={[-0.18,-0.62,0.09]} scale={[0.13,0.14,0.13]}><sphereGeometry args={[1,24,18]}/><meshStandardMaterial color="#9dd7f5" metalness={0.78}/></mesh>
        {[-1,0,1].map(k=><mesh key={k} position={[-0.18+k*0.055,-0.74,0.12]}><capsuleGeometry args={[0.025,0.12,4,10]}/><meshStandardMaterial color="#eaf7ff" metalness={0.6}/></mesh>)}
      </group>
      <group ref={refs.rightArm} position={[0.48,0.24,0]}>
        <Orb position={[0.08,-0.02,0]} scale={0.18} color="#dff5ff"/>
        <mesh position={[0.12,-0.28,0]} rotation={[0,0,-0.2]}><capsuleGeometry args={[0.11,0.34,6,16]}/><meshStandardMaterial color="#c3e3f5" metalness={0.82} roughness={0.18}/></mesh>
        <Orb position={[0.16,-0.49,0.04]} scale={0.13} color="#eef8ff"/>
        <mesh position={[0.18,-0.62,0.09]} scale={[0.13,0.14,0.13]}><sphereGeometry args={[1,24,18]}/><meshStandardMaterial color="#9dd7f5" metalness={0.78}/></mesh>
        {[-1,0,1].map(k=><mesh key={k} position={[0.18+k*0.055,-0.74,0.12]}><capsuleGeometry args={[0.025,0.12,4,10]}/><meshStandardMaterial color="#eaf7ff" metalness={0.6}/></mesh>)}
      </group>
      {[-1,1].map(s=><group key={s}>
        <mesh position={[s*0.22,-0.75,0.02]} scale={[0.16,0.31,0.17]}>
          <capsuleGeometry args={[0.13,0.35,6,16]}/>
          <meshStandardMaterial color="#d8edf8" metalness={0.86} roughness={0.18}/>
        </mesh>
        <mesh position={[s*0.22,-1.02,0.14]} scale={[0.2,0.13,0.27]}>
          <boxGeometry args={[1,1,1]}/>
          <meshStandardMaterial color="#f1f9ff" metalness={0.78} roughness={0.17}/>
        </mesh>
        <mesh position={[s*0.22,-1.055,0.29]} scale={[0.15,0.018,0.014]}>
          <boxGeometry args={[1,1,1]}/>
          <meshBasicMaterial color={C.cyan} toneMapped={false}/>
        </mesh>
      </group>)}
      <pointLight position={[0,0.6,0.8]} color={C.cyan} intensity={1.4} distance={3}/>
    </group>
  );
}

function AvatarModel({ avatar, state, texture }) {
  const root = useRef(), head = useRef(), leftArm = useRef(), rightArm = useRef();
  const leftWing = useRef(), rightWing = useRef(), tail = useRef(), rings = useRef([]);
  const refs = { head, leftArm, rightArm, leftWing, rightWing, tail, rings };
  useFrame(({ clock }, dt) => {
    const t = clock.getElapsedTime();
    if (root.current) {
      const bounce = state === "greeting" ? 0.12 : state === "talking" ? 0.055 : 0.025;
      root.current.position.y = THREE.MathUtils.damp(root.current.position.y, Math.sin(t*1.7)*bounce, 5, dt);
      root.current.rotation.z = THREE.MathUtils.damp(root.current.rotation.z, state === "greeting" ? -0.045 : Math.sin(t*0.65)*0.018, 4, dt);
      root.current.position.x = THREE.MathUtils.damp(root.current.position.x, state === "roaming" ? Math.sin(t*.55)*.12 : 0, 3, dt);
      const scale = state === "minimize" ? .06 : 1;
      root.current.scale.setScalar(THREE.MathUtils.damp(root.current.scale.x, scale, 4.5, dt));
    }
    if (head.current) {
      const tilt = state === "greeting" ? -.15 : state === "expressive_cue" ? .16 : Math.sin(t*.82)*.035;
      head.current.rotation.z = THREE.MathUtils.damp(head.current.rotation.z, tilt, 4, dt);
      head.current.rotation.y = THREE.MathUtils.damp(head.current.rotation.y, Math.sin(t*.58)*.07, 3, dt);
    }
    const gesture = state === "greeting" ? 1 : state === "talking" || state === "expressive_cue" ? .72 : state === "roaming" ? .35 : .08;
    if (leftArm.current) leftArm.current.rotation.z = THREE.MathUtils.damp(leftArm.current.rotation.z, avatar === "fox" ? gesture*.7 : gesture*.35, 5, dt);
    if (rightArm.current) rightArm.current.rotation.z = THREE.MathUtils.damp(rightArm.current.rotation.z, state === "greeting" ? -1.08 : -gesture*.48 + Math.sin(t*2.1)*.04, 5, dt);
    if (leftWing.current) leftWing.current.rotation.z = THREE.MathUtils.damp(leftWing.current.rotation.z, state === "greeting" || state === "talking" ? .32 : Math.sin(t*1.2)*.035, 4, dt);
    if (rightWing.current) rightWing.current.rotation.z = THREE.MathUtils.damp(rightWing.current.rotation.z, state === "greeting" || state === "talking" ? -.32 : -Math.sin(t*1.2)*.035, 4, dt);
    if (tail.current) tail.current.rotation.x = Math.sin(t*1.5)*.18;
    rings.current.forEach((ring,i)=>{ if(ring){ring.rotation.x += dt*(.24+i*.07);ring.rotation.y += dt*(i%2?-.38:.3);} });
  });
  return (
    <group ref={root}>
      {avatar === "fox" && <Fox refs={refs} texture={texture}/>}
      {avatar === "owl" && <Owl refs={refs} texture={texture}/>}
      {avatar === "core" && <Core refs={refs} texture={texture}/>}
      {avatar === "robot" && <Robot refs={refs} texture={texture}/>}
      <pointLight position={[1.4,1.5,2]} color={avatar==="owl"?C.violet:C.cyan} intensity={1.25} distance={4}/>
      <pointLight position={[-1.2,.2,-1]} color={C.violet} intensity={.9} distance={3.5}/>
    </group>
  );
}


// Resolve bundled GLBs against the actual WebView document origin.
 // Vite's base is "./", so leading-slash paths incorrectly escape the local
 // app asset directory in Capacitor/WebView (causing GLTFLoader Failed to fetch).
const modelAssetUrl = (filename) =>
  new URL(`${import.meta.env.BASE_URL}models/${filename}`, document.baseURI).href;

const MODEL_URLS = {
  fox: modelAssetUrl("raposa_cibernetica.glb"),
  owl: modelAssetUrl("coruja_holografica.glb"),
  core: modelAssetUrl("nucleo_energia_ai.glb"),
  robot: modelAssetUrl("robo_assistente.glb")
};

const AFK_AVATAR_CLIPS = {
  fox: { idle: "Idle", greeting: "Play_Bow", talking: "Bark", roaming: "Walk", minimize: "Lie_Down" },
  owl: { idle: "Idle", greeting: "Flap", talking: "Sing", roaming: "Glide", minimize: "Sleep" },
  robot: { idle: "Idle_Subtle", greeting: "Greeting", talking: "Idle_Talking", roaming: "Walk", minimize: "Sleeping" }
};
function GLBAvatar({ avatar, state }) {
  const root = useRef();
  const url = MODEL_URLS[avatar] || MODEL_URLS.core;
  const { scene, animations } = useGLTF(url);
  const { actions, names } = useAnimations(animations, root);
  const fit = useMemo(() => {
    const bounds = new THREE.Box3().setFromObject(scene);
    const size = bounds.getSize(new THREE.Vector3());
    const center = bounds.getCenter(new THREE.Vector3());
    const scale = 2.18 / Math.max(size.y, 0.01);
    return { scale, x: -center.x * scale, y: -1.105 - bounds.min.y * scale, z: -center.z * scale };
  }, [scene]);

  useEffect(() => {
    scene.traverse(node => {
      if (!node.isMesh) return;
      node.castShadow = true;
      node.receiveShadow = true;
      const materials = Array.isArray(node.material) ? node.material : [node.material];
      materials.forEach(material => {
        if (!material) return;
        if (material.isMeshStandardMaterial || material.isMeshPhysicalMaterial) {
          material.envMapIntensity = 1.35;
          material.emissiveIntensity = Math.max(material.emissiveIntensity || 1, 1.35);
          if (material.metalness > 0.55) material.roughness = Math.min(material.roughness, 0.26);
          material.needsUpdate = true;
        }
      });
    });
  }, [scene]);

  useEffect(() => {
    const requestedState = state === "expressive_cue" ? "talking" : state;
    const clipName = AFK_AVATAR_CLIPS[avatar]?.[requestedState] || requestedState;
    const action = actions[clipName] || actions.idle || Object.values(actions)[0];
    if (!action) return;
    Object.values(actions).forEach(item => item?.fadeOut(0.16));
    action.reset().fadeIn(0.2).play();
    return () => action.fadeOut(0.12);
  }, [actions, state]);

  useFrame((_, dt) => {
    if (!root.current) return;
    const minimized = state === "minimize";
    const targetScale = fit.scale * (minimized ? 0.055 : 1);
    const current = root.current.scale.x;
    const next = THREE.MathUtils.damp(current, targetScale, 4.5, dt);
    root.current.scale.setScalar(next);
    root.current.position.x = THREE.MathUtils.damp(root.current.position.x, minimized ? 0.82 : fit.x, 4, dt);
    root.current.position.y = THREE.MathUtils.damp(root.current.position.y, minimized ? -0.78 : fit.y + (state === "greeting" ? 0.045 : 0), 4, dt);
    root.current.position.z = fit.z;
  });

  return (
    <group ref={root} scale={fit.scale} position={[fit.x, fit.y, fit.z]}>
      <Clone object={scene} deep />
    </group>
  );
}

function Scene({ avatar, state, texture }) {
  return (
    <>
      <color attach="background" args={["#041638"]}/>
      <fog attach="fog" args={["#061a43",5.8,13]}/>
      <ambientLight intensity={0.72}/>
      <hemisphereLight args={["#d9faff","#111943",1.45]}/>
      <directionalLight position={[2.8,4.5,4.5]} intensity={3.4} color="#f4fcff" castShadow shadow-mapSize-width={1024} shadow-mapSize-height={1024}/>
      <directionalLight position={[-3.5,2.5,-2.5]} intensity={2.6} color="#286dff"/>
      <pointLight position={[0,1.8,2.6]} intensity={2.2} distance={6} color="#20eaff"/>
      <pointLight position={[2.2,-.3,-1.8]} intensity={1.7} distance={5} color="#9357ff"/>
      <pointLight position={[-2,.3,1.5]} intensity={1.05} distance={4} color="#ffb84d"/>
      <Stage avatar={avatar}/>
      <GLBAvatar avatar={avatar} state={state}/>
      <ContactShadows position={[0,-1.22,0]} opacity={.42} scale={3.8} blur={2.4} far={2.8}/>
    </>
  );
}

export default function Avatar3DViewer({ avatar = "core", state = "idle", className = "", style = {} }) {
  const texture = useLogoTexture();
  return (
    <div className={`jp-avatar jp-avatar-3d jp-avatar-${avatar} jp-avatar-${state} ${className}`} style={{ width:"100%",height:"100%",minWidth:1,minHeight:1,...style }}>
      <span className="jp-avatar-aura"/>
      <Canvas dpr={[1,2]} shadows gl={{antialias:true,alpha:true,powerPreference:"high-performance",preserveDrawingBuffer:false,precision:"highp"}} camera={{position:[0,.14,4.65],fov:35}} onCreated={({gl})=>{gl.setClearColor("#041638",0);gl.toneMapping=THREE.ACESFilmicToneMapping;gl.outputColorSpace=THREE.SRGBColorSpace;}}>
        <Scene avatar={avatar} state={state} texture={texture}/>
      </Canvas>
    </div>
  );
}
