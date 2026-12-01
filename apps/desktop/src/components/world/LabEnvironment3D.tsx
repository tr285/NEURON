import { useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";

interface LabEnvironment3DProps {
  quality: "low" | "balanced" | "high";
  paused: boolean;
}

/**
 * Enclosed Cinematic Science-Fiction Research Laboratory:
 * - Polished slate-metallic floor with inset corridor walkways
 * - Architectural perimeter walls, recessed glass windows, structural pillars & doors
 * - Full ceiling beam grid with warm/cool architectural lighting fixtures
 * - Server room rack bank & restrained ambient dust particles
 */
export function LabEnvironment3D({ quality, paused }: LabEnvironment3DProps) {
  const particleRef = useRef<THREE.Points>(null);

  const particlePositions = useMemo(() => {
    const count = quality === "low" ? 60 : quality === "balanced" ? 140 : 240;
    const arr = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      arr[i * 3] = ((i * 73) % 60) - 30;
      arr[i * 3 + 1] = 0.6 + ((i * 37) % 80) / 10;
      arr[i * 3 + 2] = ((i * 97) % 62) - 31;
    }
    return arr;
  }, [quality]);

  useFrame((_, delta) => {
    if (paused || !particleRef.current) return;
    particleRef.current.rotation.y += delta * 0.015;
  });

  const wallMatColor = "#162033";
  const pillarColor = "#1e293b";
  const glassOpacity = quality === "low" ? 0.1 : 0.18;

  return (
    <group>
      {/* Polished Architectural Laboratory Floor */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, 0]} receiveShadow>
        <planeGeometry args={[72, 72]} />
        <meshStandardMaterial color="#0f172a" metalness={0.38} roughness={0.48} />
      </mesh>
      <gridHelper args={[70, 35, "#263449", "#162033"]} position={[0, 0.005, 0]} />

      {/* Inset Architectural Corridor Walkways */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.01, 0]} receiveShadow>
        <ringGeometry args={[4.4, 5.2, 48]} />
        <meshStandardMaterial color="#1e293b" metalness={0.5} roughness={0.4} />
      </mesh>

      {/* Enclosed Perimeter Walls with Windows & Structural Pillars */}
      {[
        { pos: [0, 4.75, -33] as [number, number, number], rotY: 0, len: 68 },
        { pos: [0, 4.75, 35] as [number, number, number], rotY: 0, len: 68 },
        { pos: [-34, 4.75, 1] as [number, number, number], rotY: Math.PI / 2, len: 68 },
        { pos: [34, 4.75, 1] as [number, number, number], rotY: Math.PI / 2, len: 68 },
      ].map((w, idx) => (
        <group key={idx} position={w.pos} rotation={[0, w.rotY, 0]}>
          {/* Lower Matte Wall Dado */}
          <mesh position={[0, -3.5, 0]} receiveShadow>
            <boxGeometry args={[w.len, 2.5, 0.35]} />
            <meshStandardMaterial color={wallMatColor} metalness={0.4} roughness={0.6} />
          </mesh>
          {/* Upper Ceiling Fascia */}
          <mesh position={[0, 3.8, 0]}>
            <boxGeometry args={[w.len, 1.9, 0.35]} />
            <meshStandardMaterial color={wallMatColor} metalness={0.4} roughness={0.6} />
          </mesh>
          {/* Recessed Glass Window Band */}
          <mesh position={[0, 0.3, 0]}>
            <boxGeometry args={[w.len, 5.1, 0.1]} />
            <meshPhysicalMaterial
              color="#7dd3fc"
              transparent
              opacity={glassOpacity}
              roughness={0.12}
              metalness={0.15}
            />
          </mesh>
          {/* Structural Wall Pillars */}
          {[-24, -12, 0, 12, 24].map((px, pi) => (
            <mesh key={pi} position={[px, 0, 0]} castShadow={quality !== "low"}>
              <boxGeometry args={[0.7, 9.5, 0.65]} />
              <meshStandardMaterial color={pillarColor} metalness={0.55} roughness={0.4} />
            </mesh>
          ))}
        </group>
      ))}

      {/* Architectural Ceiling Beams & Light Fixtures */}
      <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, 9.6, 1]}>
        <planeGeometry args={[68, 68]} />
        <meshStandardMaterial color="#0b1120" metalness={0.4} roughness={0.7} />
      </mesh>
      {[-18, -6, 6, 18].map((zPos, i) => (
        <group key={i} position={[0, 9.25, zPos]}>
          <mesh>
            <boxGeometry args={[64, 0.32, 0.5]} />
            <meshStandardMaterial color="#1e293b" metalness={0.65} roughness={0.35} />
          </mesh>
          <mesh position={[0, -0.2, 0]}>
            <boxGeometry args={[52, 0.08, 0.24]} />
            <meshStandardMaterial color="#e0f2fe" emissive="#38bdf8" emissiveIntensity={0.65} />
          </mesh>
        </group>
      ))}

      {/* Server Room Rack Bank along North Wall */}
      {[-14, -10, -6, 6, 10, 14].map((xPos, idx) => (
        <group key={idx} position={[xPos, 1.55, -31.2]}>
          <mesh castShadow={quality !== "low"}>
            <boxGeometry args={[1.45, 3.1, 1.05]} />
            <meshStandardMaterial color="#0f172a" metalness={0.7} roughness={0.35} />
          </mesh>
          {[0.9, 0.4, -0.1, -0.6].map((yLed, j) => (
            <mesh key={j} position={[0, yLed, 0.54]}>
              <boxGeometry args={[1.05, 0.05, 0.02]} />
              <meshBasicMaterial color={j % 2 === 0 ? "#38bdf8" : "#34d399"} />
            </mesh>
          ))}
        </group>
      ))}

      {/* Restrained Ambient Dust Particles */}
      {quality !== "low" && (
        <points ref={particleRef}>
          <bufferGeometry>
            <bufferAttribute
              attach="attributes-position"
              count={particlePositions.length / 3}
              array={particlePositions}
              itemSize={3}
            />
          </bufferGeometry>
          <pointsMaterial color="#bae6fd" size={0.07} transparent opacity={0.35} />
        </points>
      )}
    </group>
  );
}
