import { useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import { Html } from "@react-three/drei";
import * as THREE from "three";
import type { WorldQuality } from "./AgentCharacter3D";

interface BuildingExterior3DProps {
  quality: WorldQuality | "ultra";
  timeOfDay: number; // 0..1 (0.15 night, 0.35 morning, 0.65 day, 0.85 evening)
  animateEnvironment: boolean;
  doorOpenFactor?: number; // 0..1 when visitor approaches entrance
  onEnterLobby: () => void;
  onSelectFloor?: (floorNumber: number) => void;
}

const FLOOR_HEIGHT = 4.2;
const TOWER_WIDTH = 34;
const TOWER_DEPTH = 26;

export function BuildingExterior3D({
  quality,
  timeOfDay,
  animateEnvironment,
  doorOpenFactor = 0,
  onEnterLobby,
  onSelectFloor,
}: BuildingExterior3DProps) {
  const leftDoorRef = useRef<THREE.Mesh>(null);
  const rightDoorRef = useRef<THREE.Mesh>(null);
  const shuttleRef = useRef<THREE.Group>(null);
  const sedanRef = useRef<THREE.Group>(null);
  const cloudsRef = useRef<THREE.Group>(null);
  const treesRef = useRef<THREE.Group>(null);
  const pedRefs = useRef<Array<THREE.Group | null>>([]);
  const doorProgressRef = useRef(0);

  const isNight = timeOfDay < 0.32 || timeOfDay > 0.82;
  const glassColor = isNight ? "#1e3a5f" : "#6495b8";
  const glassEmissive = isNight ? "#fbbf24" : "#0ea5e9";
  const glassEmissiveIntensity = isNight ? 0.22 : 0.06;

  const floorIndices = useMemo(() => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10], []);
  const treePositions = useMemo<Array<[number, number, number]>>(
    () => [
      [-22, 0, 24],
      [-14, 0, 26],
      [14, 0, 26],
      [22, 0, 24],
      [-26, 0, 6],
      [26, 0, 6],
      [-26, 0, -12],
      [26, 0, -12],
    ],
    []
  );

  useFrame((state, delta) => {
    const t = state.clock.elapsedTime;
    const dt = Math.min(delta, 0.05);

    // Animated sliding glass entrance doors
    const targetDoor = THREE.MathUtils.clamp(doorOpenFactor, 0, 1);
    doorProgressRef.current = THREE.MathUtils.lerp(doorProgressRef.current, targetDoor, dt * 6);
    if (leftDoorRef.current && rightDoorRef.current) {
      leftDoorRef.current.position.x = -1.15 - doorProgressRef.current * 1.45;
      rightDoorRef.current.position.x = 1.15 + doorProgressRef.current * 1.45;
    }

    if (!animateEnvironment) return;

    // Subtle vehicle drop-off shuttle & sedan loop
    if (shuttleRef.current) {
      const cycle = ((t * 4.2) % 96) - 48;
      shuttleRef.current.position.x = cycle;
    }
    if (sedanRef.current) {
      const cycle = 48 - ((t * 5.8 + 24) % 96);
      sedanRef.current.position.x = cycle;
    }

    // Subtle moving clouds
    if (cloudsRef.current) {
      cloudsRef.current.position.x = Math.sin(t * 0.03) * 18;
    }

    // Gentle tree foliage sway
    if (treesRef.current) {
      treesRef.current.children.forEach((tree, idx) => {
        tree.rotation.z = Math.sin(t * 1.1 + idx * 0.8) * 0.022;
      });
    }

    // Subtle plaza pedestrian stroll
    pedRefs.current.forEach((ped, idx) => {
      if (!ped) return;
      const span = 22;
      const phase = t * (0.9 + idx * 0.15) + idx * 2.1;
      ped.position.x = Math.sin(phase * 0.25) * span;
      ped.rotation.y = Math.cos(phase * 0.25) >= 0 ? Math.PI / 2 : -Math.PI / 2;
    });
  });

  const castShadow = quality !== "low";

  return (
    <group>
      {/* Urban Ground, Plaza & Roadway */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, 0]} receiveShadow>
        <planeGeometry args={[180, 180]} />
        <meshStandardMaterial color="#1e293b" roughness={0.92} metalness={0.05} />
      </mesh>
      {/* Stone Corporate Plaza */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.01, 14]} receiveShadow>
        <planeGeometry args={[62, 34]} />
        <meshStandardMaterial color="#475569" roughness={0.78} metalness={0.08} />
      </mesh>
      {/* Drop-Off Road & Crosswalk */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 37]} receiveShadow>
        <planeGeometry args={[160, 11]} />
        <meshStandardMaterial color="#0f172a" roughness={0.88} metalness={0.04} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.03, 37]}>
        <planeGeometry args={[140, 0.22]} />
        <meshBasicMaterial color="#fbbf24" />
      </mesh>

      {/* 11-Story Modern Glass & Steel Skyscraper (Ground + Floors 1-10) */}
      <group position={[0, 0, -4]}>
        {floorIndices.map((fl) => {
          const yCenter = fl * FLOOR_HEIGHT + FLOOR_HEIGHT / 2;
          const isExec = fl === 10;
          const isGround = fl === 0;
          return (
            <group key={fl} position={[0, yCenter, 0]}>
              {/* Floor Concrete/Steel Slab Band */}
              <mesh position={[0, -FLOOR_HEIGHT / 2 + 0.16, 0]} castShadow={castShadow} receiveShadow>
                <boxGeometry args={[TOWER_WIDTH + 0.6, 0.34, TOWER_DEPTH + 0.6]} />
                <meshStandardMaterial
                  color={isExec ? "#334155" : "#1e293b"}
                  metalness={0.75}
                  roughness={0.28}
                />
              </mesh>
              {/* Reflective Glass Curtain Wall */}
              <mesh
                onClick={(e) => {
                  e.stopPropagation();
                  onSelectFloor?.(fl);
                }}
              >
                <boxGeometry args={[TOWER_WIDTH, FLOOR_HEIGHT - 0.36, TOWER_DEPTH]} />
                <meshPhysicalMaterial
                  color={isExec ? "#1e3a8a" : isGround ? "#0f172a" : glassColor}
                  metalness={0.25}
                  roughness={0.1}
                  transmission={0.22}
                  transparent
                  opacity={0.86}
                  emissive={isExec ? "#fbbf24" : glassEmissive}
                  emissiveIntensity={isExec ? 0.18 : glassEmissiveIntensity * (0.6 + ((fl * 3) % 5) * 0.12)}
                />
              </mesh>
              {/* Exterior Corner Structural Columns */}
              {[
                [-TOWER_WIDTH / 2, -TOWER_DEPTH / 2],
                [TOWER_WIDTH / 2, -TOWER_DEPTH / 2],
                [-TOWER_WIDTH / 2, TOWER_DEPTH / 2],
                [TOWER_WIDTH / 2, TOWER_DEPTH / 2],
              ].map(([cx, cz], cIdx) => (
                <mesh key={cIdx} position={[cx, 0, cz]} castShadow={castShadow}>
                  <boxGeometry args={[0.9, FLOOR_HEIGHT, 0.9]} />
                  <meshStandardMaterial color="#0f172a" metalness={0.82} roughness={0.24} />
                </mesh>
              ))}
              {/* Vertical Glass Curtain-Wall Mullions */}
              {[-11, -5.5, 0, 5.5, 11].map((mx, mi) => (
                <mesh key={mi} position={[mx, 0, TOWER_DEPTH / 2 + 0.06]}>
                  <boxGeometry args={[0.16, FLOOR_HEIGHT - 0.34, 0.12]} />
                  <meshStandardMaterial color="#334155" metalness={0.85} roughness={0.2} />
                </mesh>
              ))}
            </group>
          );
        })}

        {/* Rooftop Crown, Helipad & Spire */}
        <group position={[0, 11 * FLOOR_HEIGHT + 0.4, 0]}>
          <mesh castShadow={castShadow}>
            <boxGeometry args={[TOWER_WIDTH + 1.0, 0.9, TOWER_DEPTH + 1.0]} />
            <meshStandardMaterial color="#0f172a" metalness={0.85} roughness={0.25} />
          </mesh>
          <mesh position={[0, 0.55, 0]} rotation={[-Math.PI / 2, 0, 0]}>
            <ringGeometry args={[4.2, 4.7, 32]} />
            <meshBasicMaterial color="#fbbf24" />
          </mesh>
          <mesh position={[0, 4.5, 0]}>
            <cylinderGeometry args={[0.12, 0.35, 8.5, 12]} />
            <meshStandardMaterial color="#94a3b8" metalness={0.9} roughness={0.2} />
          </mesh>
          <mesh position={[0, 8.9, 0]}>
            <sphereGeometry args={[0.25, 12, 12]} />
            <meshBasicMaterial color="#ef4444" />
          </mesh>
        </group>

        {/* Illuminated NEURON TITAN X Facade Branding */}
        <Html position={[0, 10.6 * FLOOR_HEIGHT, TOWER_DEPTH / 2 + 0.5]} center distanceFactor={28}>
          <div className="pointer-events-none select-none rounded-md border border-amber-400/50 bg-slate-950/85 px-4 py-1.5 text-center shadow-lg">
            <div className="text-sm font-black tracking-[0.26em] text-amber-300">NEURON</div>
            <div className="text-[9px] font-mono tracking-[0.2em] text-cyan-300">TITAN X HEADQUARTERS</div>
          </div>
        </Html>

        {/* Main Glass Entrance Canopy & Animated Sliding Doors */}
        <group position={[0, 0, TOWER_DEPTH / 2 + 2.4]}>
          <mesh position={[0, 4.2, 0]} castShadow={castShadow}>
            <boxGeometry args={[11, 0.35, 5.2]} />
            <meshStandardMaterial color="#1e293b" metalness={0.85} roughness={0.2} />
          </mesh>
          {/* Left & Right Animated Glass Doors */}
          <mesh
            ref={leftDoorRef}
            position={[-1.15, 1.85, -2.1]}
            onClick={(e) => {
              e.stopPropagation();
              onEnterLobby();
            }}
          >
            <boxGeometry args={[2.2, 3.6, 0.12]} />
            <meshPhysicalMaterial color="#bae6fd" transparent opacity={0.55} roughness={0.08} metalness={0.2} />
          </mesh>
          <mesh
            ref={rightDoorRef}
            position={[1.15, 1.85, -2.1]}
            onClick={(e) => {
              e.stopPropagation();
              onEnterLobby();
            }}
          >
            <boxGeometry args={[2.2, 3.6, 0.12]} />
            <meshPhysicalMaterial color="#bae6fd" transparent opacity={0.55} roughness={0.08} metalness={0.2} />
          </mesh>
          <Html position={[0, 4.9, 1.5]} center distanceFactor={16}>
            <button
              type="button"
              onClick={onEnterLobby}
              className="rounded-full border border-cyan-400/60 bg-slate-950/90 px-3 py-1 text-[11px] font-semibold text-cyan-200 shadow-lg hover:bg-cyan-500/20"
            >
              Enter Reception Lobby (E)
            </button>
          </Html>
        </group>
      </group>

      {/* Landscaped Trees with Subtle Wind Sway */}
      <group ref={treesRef}>
        {treePositions.map(([tx, ty, tz], idx) => (
          <group key={idx} position={[tx, ty, tz]}>
            <mesh position={[0, 1.2, 0]} castShadow={castShadow}>
              <cylinderGeometry args={[0.22, 0.32, 2.4, 8]} />
              <meshStandardMaterial color="#4b3621" roughness={0.9} />
            </mesh>
            <mesh position={[0, 3.1, 0]} castShadow={castShadow}>
              <dodecahedronGeometry args={[1.45, 1]} />
              <meshStandardMaterial color="#2d5a42" roughness={0.82} />
            </mesh>
          </group>
        ))}
      </group>

      {/* Outdoor Plaza Benches & Bollard Lights */}
      {[-9, 9].map((bx, i) => (
        <group key={i} position={[bx, 0, 22]}>
          <mesh position={[0, 0.45, 0]} castShadow={castShadow}>
            <boxGeometry args={[2.8, 0.14, 0.7]} />
            <meshStandardMaterial color="#78350f" roughness={0.65} />
          </mesh>
          <mesh position={[-1.1, 0.22, 0]}>
            <boxGeometry args={[0.15, 0.44, 0.6]} />
            <meshStandardMaterial color="#334155" metalness={0.7} />
          </mesh>
          <mesh position={[1.1, 0.22, 0]}>
            <boxGeometry args={[0.15, 0.44, 0.6]} />
            <meshStandardMaterial color="#334155" metalness={0.7} />
          </mesh>
        </group>
      ))}

      {/* Animated Corporate Shuttle & Sedan on Drop-Off Lane */}
      <group ref={shuttleRef} position={[-20, 0.75, 34.5]}>
        <mesh castShadow={castShadow}>
          <boxGeometry args={[5.4, 1.5, 2.1]} />
          <meshStandardMaterial color="#0f172a" metalness={0.75} roughness={0.22} />
        </mesh>
        <mesh position={[2.6, 0.1, 0]}>
          <boxGeometry args={[0.2, 0.35, 1.7]} />
          <meshBasicMaterial color="#fef08a" />
        </mesh>
      </group>
      <group ref={sedanRef} position={[18, 0.55, 39.2]}>
        <mesh castShadow={castShadow}>
          <boxGeometry args={[4.1, 1.1, 1.8]} />
          <meshStandardMaterial color="#334155" metalness={0.8} roughness={0.2} />
        </mesh>
      </group>

      {/* Subtle Plaza Pedestrians */}
      {[0, 1, 2].map((idx) => (
        <group
          key={idx}
          ref={(el) => {
            pedRefs.current[idx] = el;
          }}
          position={[idx * 6 - 6, 0, 26 + idx * 1.4]}
        >
          <mesh position={[0, 0.9, 0]}>
            <capsuleGeometry args={[0.22, 0.95, 4, 8]} />
            <meshStandardMaterial color={idx === 0 ? "#334155" : idx === 1 ? "#1e293b" : "#475569"} roughness={0.7} />
          </mesh>
          <mesh position={[0, 1.65, 0]}>
            <sphereGeometry args={[0.16, 10, 10]} />
            <meshStandardMaterial color="#d5a07d" roughness={0.6} />
          </mesh>
        </group>
      ))}

      {/* Moving Cloud Layer (High / Ultra / Cinematic) */}
      {quality !== "low" && (
        <group ref={cloudsRef} position={[0, 62, -25]}>
          {[-28, -8, 14, 34].map((cx, i) => (
            <mesh key={i} position={[cx, (i % 2) * 3, (i % 3) * 8]}>
              <sphereGeometry args={[6.5, 12, 10]} />
              <meshBasicMaterial color={isNight ? "#1e293b" : "#e2e8f0"} transparent opacity={isNight ? 0.25 : 0.4} />
            </mesh>
          ))}
        </group>
      )}
    </group>
  );
}
