import { useEffect, useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";
import type { WorldQuality } from "./AgentCharacter3D";
import {
  getFloorPbrTextures,
  getMetalPbrTextures,
  getWallPbrTextures,
} from "./pbrTextures";

interface LabEnvironment3DProps {
  quality: WorldQuality;
  paused: boolean;
  timeOfDay?: number;
  floorNumber?: number;
  onExitToExterior?: () => void;
  onOpenElevator?: () => void;
}

const PILLAR_TRANSFORM_LIST: Array<{ pos: [number, number, number]; rotY: number }> = (() => {
  const out: Array<{ pos: [number, number, number]; rotY: number }> = [];
  const xs = [-24, -12, 0, 12, 24];
  for (const px of xs) {
    out.push({ pos: [px, 7.25, -33], rotY: 0 });
    out.push({ pos: [px, 7.25, 35], rotY: 0 });
    out.push({ pos: [-34, 7.25, px + 1], rotY: Math.PI / 2 });
    out.push({ pos: [34, 7.25, px + 1], rotY: Math.PI / 2 });
  }
  return out;
})();

const RACK_X_POSITIONS = [-14, -10, -6, 6, 10, 14];
const BEAM_Z_POSITIONS = [-18, -6, 6, 18];
const PLANTER_POSITIONS: Array<[number, number, number]> = [
  [-26, 0.35, -24],
  [26, 0.35, -24],
  [-26, 0.35, 26],
  [26, 0.35, 26],
  [-26, 0.35, 1],
  [26, 0.35, 1],
];

/**
 * Architectural Research Laboratory Environment with:
 * - Procedural PBR honed basalt floor, acoustic wall paneling & brushed aluminum
 * - GPU-instanced structural pillars, server racks, LED arrays, ceiling beams & foliage planters
 * - Restrained skylight volumetric cones on High / Cinematic tiers
 * - Clean resource disposal on unmount
 */
export function LabEnvironment3D({
  quality,
  paused,
  timeOfDay = 0.5,
  floorNumber = 10,
  onExitToExterior,
  onOpenElevator,
}: LabEnvironment3DProps) {
  const particleRef = useRef<THREE.Points>(null);
  const pillarsRef = useRef<THREE.InstancedMesh>(null);
  const racksRef = useRef<THREE.InstancedMesh>(null);
  const ledsRef = useRef<THREE.InstancedMesh>(null);
  const beamsRef = useRef<THREE.InstancedMesh>(null);
  const diffusersRef = useRef<THREE.InstancedMesh>(null);
  const potsRef = useRef<THREE.InstancedMesh>(null);
  const foliageRef = useRef<THREE.InstancedMesh>(null);

  const floorTex = useMemo(() => getFloorPbrTextures(), []);
  const wallTex = useMemo(() => getWallPbrTextures(), []);
  const metalTex = useMemo(() => getMetalPbrTextures(), []);

  //Populate static InstancedMeshes once
  useEffect(() => {
    const dummy = new THREE.Object3D();

    if (pillarsRef.current) {
      PILLAR_TRANSFORM_LIST.forEach((p, idx) => {
        dummy.position.set(...p.pos);
        dummy.rotation.set(0, p.rotY, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        pillarsRef.current!.setMatrixAt(idx, dummy.matrix);
      });
      pillarsRef.current.instanceMatrix.needsUpdate = true;
    }

    if (racksRef.current && ledsRef.current) {
      let ledIdx = 0;
      const cyan = new THREE.Color("#38bdf8");
      const emerald = new THREE.Color("#34d399");
      RACK_X_POSITIONS.forEach((xPos, idx) => {
        dummy.position.set(xPos, 1.55, -31.2);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        racksRef.current!.setMatrixAt(idx, dummy.matrix);

        for (let j = 0; j < 4; j++) {
          const yLed = 1.55 + (0.9 - j * 0.5);
          dummy.position.set(xPos, yLed, -30.66);
          dummy.updateMatrix();
          ledsRef.current!.setMatrixAt(ledIdx, dummy.matrix);
          ledsRef.current!.setColorAt(ledIdx, j % 2 === 0 ? cyan : emerald);
          ledIdx += 1;
        }
      });
      racksRef.current.instanceMatrix.needsUpdate = true;
      ledsRef.current.instanceMatrix.needsUpdate = true;
      if (ledsRef.current.instanceColor) ledsRef.current.instanceColor.needsUpdate = true;
    }

    if (beamsRef.current && diffusersRef.current) {
      BEAM_Z_POSITIONS.forEach((zPos, i) => {
        dummy.position.set(0, 14.2, zPos);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        beamsRef.current!.setMatrixAt(i, dummy.matrix);

        dummy.position.set(0, 14.0, zPos);
        dummy.updateMatrix();
        diffusersRef.current!.setMatrixAt(i, dummy.matrix);
      });
      beamsRef.current.instanceMatrix.needsUpdate = true;
      diffusersRef.current.instanceMatrix.needsUpdate = true;
    }

    if (potsRef.current && foliageRef.current) {
      PLANTER_POSITIONS.forEach((p, idx) => {
        dummy.position.set(p[0], p[1], p[2]);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        potsRef.current!.setMatrixAt(idx, dummy.matrix);

        dummy.position.set(p[0], p[1] + 0.72, p[2]);
        dummy.updateMatrix();
        foliageRef.current!.setMatrixAt(idx, dummy.matrix);
      });
      potsRef.current.instanceMatrix.needsUpdate = true;
      foliageRef.current.instanceMatrix.needsUpdate = true;
    }
  }, []);

  const particlePositions = useMemo(() => {
    const count = 160;
    const arr = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      arr[i * 3] = ((i * 73) % 60) - 30;
      arr[i * 3 + 1] = 0.8 + ((i * 37) % 75) / 10;
      arr[i * 3 + 2] = ((i * 97) % 62) - 31;
    }
    return arr;
  }, []);

  useFrame((_, delta) => {
    if (paused || !particleRef.current || quality === "low") return;
    particleRef.current.rotation.y += Math.min(delta, 0.05) * 0.012;
  });

  const isNight = timeOfDay < 0.25 || timeOfDay > 0.8;
  const wallTint = isNight ? "#151c28" : "#252f40";
  const glassOpacity = quality === "low" ? 0.08 : 0.16;
  const beamGlow = isNight ? 0.45 : 0.28;
  const castEnvShadow = quality !== "low";

  return (
    <group>
      {/* Honed Basalt Tile Architectural Floor */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.01, 0]} receiveShadow>
        <planeGeometry args={[72, 72]} />
        <meshStandardMaterial
          map={floorTex.map}
          bumpMap={floorTex.bumpMap}
          bumpScale={0.015}
          roughnessMap={floorTex.roughnessMap}
          roughness={0.58}
          metalness={0.22}
        />
      </mesh>

      {/* Subtle Brushed Steel Central Hub Walkway Ring */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.006, 0]} receiveShadow>
        <ringGeometry args={[4.4, 5.2, 64]} />
        <meshStandardMaterial
          color="#232e42"
          bumpMap={metalTex.bumpMap}
          bumpScale={0.008}
          roughnessMap={metalTex.roughnessMap}
          metalness={0.62}
          roughness={0.36}
        />
      </mesh>

      {/* Perimeter Walls & Acoustic Glass Band (14.5m Architectural Atrium) */}
      {[
        { pos: [0, 7.25, -33] as [number, number, number], rotY: 0, len: 68 },
        { pos: [0, 7.25, 35] as [number, number, number], rotY: 0, len: 68 },
        { pos: [-34, 7.25, 1] as [number, number, number], rotY: Math.PI / 2, len: 68 },
        { pos: [34, 7.25, 1] as [number, number, number], rotY: Math.PI / 2, len: 68 },
      ].map((w, idx) => (
        <group key={idx} position={w.pos} rotation={[0, w.rotY, 0]}>
          <mesh position={[0, -6.0, 0]} receiveShadow>
            <boxGeometry args={[w.len, 2.5, 0.35]} />
            <meshStandardMaterial
              color={wallTint}
              map={wallTex.map}
              bumpMap={wallTex.bumpMap}
              bumpScale={0.012}
              roughnessMap={wallTex.roughnessMap}
              metalness={0.22}
              roughness={0.72}
            />
          </mesh>
          <mesh position={[0, 6.25, 0]}>
            <boxGeometry args={[w.len, 2.0, 0.35]} />
            <meshStandardMaterial
              color={wallTint}
              bumpMap={wallTex.bumpMap}
              bumpScale={0.01}
              metalness={0.25}
              roughness={0.7}
            />
          </mesh>
          <mesh position={[0, 0.25, 0]}>
            <boxGeometry args={[w.len, 10.0, 0.08]} />
            <meshPhysicalMaterial
              color={isNight ? "#1e3a5f" : "#93c5fd"}
              transparent
              opacity={glassOpacity}
              roughness={0.14}
              metalness={0.1}
            />
          </mesh>
        </group>
      ))}

      {/* Instanced Structural Wall Pillars (1 draw call instead of 20) */}
      <instancedMesh
        ref={pillarsRef}
        args={[undefined, undefined, PILLAR_TRANSFORM_LIST.length]}
        castShadow={castEnvShadow}
        receiveShadow
      >
        <boxGeometry args={[0.7, 14.5, 0.65]} />
        <meshStandardMaterial
          color="#1e293b"
          bumpMap={metalTex.bumpMap}
          bumpScale={0.01}
          roughnessMap={metalTex.roughnessMap}
          metalness={0.55}
          roughness={0.42}
        />
      </instancedMesh>

      {/* Architectural Ceiling */}
      <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, 14.6, 1]}>
        <planeGeometry args={[68, 68]} />
        <meshStandardMaterial color="#0b1120" metalness={0.3} roughness={0.78} />
      </mesh>

      {/* Instanced Ceiling Beams & Soft Diffused Fixtures */}
      <instancedMesh ref={beamsRef} args={[undefined, undefined, BEAM_Z_POSITIONS.length]}>
        <boxGeometry args={[64, 0.32, 0.5]} />
        <meshStandardMaterial
          color="#1e293b"
          bumpMap={metalTex.bumpMap}
          metalness={0.62}
          roughness={0.38}
        />
      </instancedMesh>
      <instancedMesh ref={diffusersRef} args={[undefined, undefined, BEAM_Z_POSITIONS.length]}>
        <boxGeometry args={[52, 0.08, 0.24]} />
        <meshStandardMaterial
          color="#f8fafc"
          emissive={isNight ? "#93c5fd" : "#fef3c7"}
          emissiveIntensity={beamGlow}
        />
      </instancedMesh>

      {/* Instanced Server Racks + Status Strips (2 draw calls total) */}
      <instancedMesh
        ref={racksRef}
        args={[undefined, undefined, RACK_X_POSITIONS.length]}
        castShadow={castEnvShadow}
      >
        <boxGeometry args={[1.45, 3.1, 1.05]} />
        <meshStandardMaterial
          color="#111827"
          bumpMap={metalTex.bumpMap}
          roughnessMap={metalTex.roughnessMap}
          metalness={0.72}
          roughness={0.34}
        />
      </instancedMesh>
      <instancedMesh ref={ledsRef} args={[undefined, undefined, RACK_X_POSITIONS.length * 4]}>
        <boxGeometry args={[1.05, 0.04, 0.02]} />
        <meshBasicMaterial />
      </instancedMesh>

      {/* Instanced Architectural Studio Planters (subtle natural environmental detail) */}
      <instancedMesh
        ref={potsRef}
        args={[undefined, undefined, PLANTER_POSITIONS.length]}
        castShadow={castEnvShadow}
        receiveShadow
      >
        <cylinderGeometry args={[0.45, 0.36, 0.7, 16]} />
        <meshStandardMaterial color="#273244" roughness={0.62} metalness={0.18} />
      </instancedMesh>
      <instancedMesh
        ref={foliageRef}
        args={[undefined, undefined, PLANTER_POSITIONS.length]}
        castShadow={castEnvShadow}
      >
        <dodecahedronGeometry args={[0.56, 1]} />
        <meshStandardMaterial color="#2d5a42" roughness={0.82} metalness={0.02} />
      </instancedMesh>

      {/* Subtle Volumetric Light Shafts on High / Cinematic Tiers */}
      {(quality === "high" || quality === "cinematic") && (
        <group>
          {[-12, 0, 12].map((lx, i) => (
            <mesh key={i} position={[lx, 4.6, 0]} rotation={[0, 0, -0.14]}>
              <coneGeometry args={[3.2, 8.8, 20, 1, true]} />
              <meshBasicMaterial
                color={isNight ? "#7dd3fc" : "#fef3c7"}
                transparent
                opacity={quality === "cinematic" ? 0.032 : 0.02}
                side={THREE.DoubleSide}
                depthWrite={false}
              />
            </mesh>
          ))}
        </group>
      )}

      {/* Working Elevator Core & Stairwell Shaft (North-West Wing, connects Ground to Floor 10) */}
      <group position={[-28, 0, -28]}>
        <mesh position={[0, 3.6, 0]} receiveShadow>
          <boxGeometry args={[4.6, 7.2, 4.2]} />
          <meshStandardMaterial color="#1e293b" metalness={0.55} roughness={0.35} />
        </mesh>
        {/* Brushed Steel Elevator Doors */}
        <mesh
          position={[-0.7, 1.5, 2.15]}
          onClick={(e) => {
            e.stopPropagation();
            onOpenElevator?.();
          }}
        >
          <boxGeometry args={[1.25, 2.8, 0.08]} />
          <meshStandardMaterial color="#64748b" metalness={0.82} roughness={0.22} />
        </mesh>
        <mesh
          position={[0.7, 1.5, 2.15]}
          onClick={(e) => {
            e.stopPropagation();
            onOpenElevator?.();
          }}
        >
          <boxGeometry args={[1.25, 2.8, 0.08]} />
          <meshStandardMaterial color="#64748b" metalness={0.82} roughness={0.22} />
        </mesh>
        {/* Floor Call Indicator Light */}
        <mesh position={[0, 3.25, 2.16]}>
          <boxGeometry args={[0.9, 0.28, 0.05]} />
          <meshBasicMaterial color={floorNumber === 10 ? "#fbbf24" : floorNumber === 0 ? "#34d399" : "#38bdf8"} />
        </mesh>
        {/* Stairwell Glass Balustrade */}
        <mesh position={[4.2, 1.1, 0]}>
          <boxGeometry args={[3.2, 2.2, 0.12]} />
          <meshStandardMaterial color="#38bdf8" transparent opacity={0.18} metalness={0.4} roughness={0.15} />
        </mesh>
      </group>

      {/* Floor-Specific Accent Strip & Glass Partitions (Makes every floor 0-10 distinct) */}
      <mesh position={[0, 0.14, -32.6]}>
        <boxGeometry args={[62, 0.24, 0.2]} />
        <meshBasicMaterial
          color={
            floorNumber === 10
              ? "#fbbf24"
              : floorNumber === 9
              ? "#34d399"
              : floorNumber === 8
              ? "#38bdf8"
              : floorNumber === 7
              ? "#a78bfa"
              : floorNumber === 6
              ? "#f59e0b"
              : floorNumber === 5
              ? "#f472b6"
              : floorNumber === 4
              ? "#2dd4bf"
              : floorNumber === 3
              ? "#fb7185"
              : floorNumber === 2
              ? "#60a5fa"
              : floorNumber === 1
              ? "#22d3ee"
              : "#94a3b8"
          }
        />
      </mesh>
      {floorNumber >= 1 && floorNumber <= 9 && (
        <group>
          {/* Department Glass Meeting Partition (West & East Wings) */}
          <mesh position={[-16, 1.5, 10]}>
            <boxGeometry args={[0.12, 3.0, 12]} />
            <meshPhysicalMaterial color="#bae6fd" transparent opacity={0.16} roughness={0.1} metalness={0.3} />
          </mesh>
          <mesh position={[16, 1.5, 10]}>
            <boxGeometry args={[0.12, 3.0, 12]} />
            <meshPhysicalMaterial color="#bae6fd" transparent opacity={0.16} roughness={0.1} metalness={0.3} />
          </mesh>
        </group>
      )}

      {/* Floor 10 Executive Headquarters: Panoramic Boardroom & CEO Suite */}
      {floorNumber === 10 && (
        <group>
          {/* Executive Boardroom Table (East Wing) + Chairs */}
          <group position={[18, 0, -14]}>
            <mesh position={[0, 0.78, 0]} castShadow={castEnvShadow} receiveShadow>
              <boxGeometry args={[7.4, 0.14, 3.2]} />
              <meshStandardMaterial color="#3b2618" metalness={0.25} roughness={0.32} />
            </mesh>
            <mesh position={[-2.2, 0.38, 0]}>
              <boxGeometry args={[0.45, 0.76, 1.4]} />
              <meshStandardMaterial color="#1e293b" metalness={0.7} roughness={0.3} />
            </mesh>
            <mesh position={[2.2, 0.38, 0]}>
              <boxGeometry args={[0.45, 0.76, 1.4]} />
              <meshStandardMaterial color="#1e293b" metalness={0.7} roughness={0.3} />
            </mesh>
            {[-2.4, -0.8, 0.8, 2.4].map((cx, ci) => (
              <group key={ci}>
                <mesh position={[cx, 0.48, -2.05]} castShadow={castEnvShadow}>
                  <boxGeometry args={[0.62, 0.92, 0.58]} />
                  <meshStandardMaterial color="#111827" roughness={0.55} />
                </mesh>
                <mesh position={[cx, 0.48, 2.05]} castShadow={castEnvShadow}>
                  <boxGeometry args={[0.62, 0.92, 0.58]} />
                  <meshStandardMaterial color="#111827" roughness={0.55} />
                </mesh>
              </group>
            ))}
          </group>
          {/* CEO Private Glass Office Enclosure (North-East) */}
          <mesh position={[22, 1.6, 14]}>
            <boxGeometry args={[10, 3.2, 0.12]} />
            <meshStandardMaterial color="#bae6fd" transparent opacity={0.14} metalness={0.5} roughness={0.1} />
          </mesh>
        </group>
      )}

      {/* Ground Floor Reception Desk, Security Turnstiles & Main Exit Doors */}
      {floorNumber === 0 && (
        <group position={[0, 0, 18]}>
          <mesh position={[0, 0.62, 0]} castShadow={castEnvShadow} receiveShadow>
            <boxGeometry args={[8.4, 1.24, 1.6]} />
            <meshStandardMaterial color="#334155" metalness={0.45} roughness={0.35} />
          </mesh>
          <mesh position={[0, 1.28, 0]}>
            <boxGeometry args={[8.5, 0.08, 1.7]} />
            <meshStandardMaterial color="#e2e8f0" metalness={0.2} roughness={0.25} />
          </mesh>
          {/* Security Turnstiles */}
          {[-3.2, -1.6, 1.6, 3.2].map((tx, ti) => (
            <mesh key={ti} position={[tx, 0.52, 4.2]} castShadow={castEnvShadow}>
              <boxGeometry args={[0.24, 1.04, 1.4]} />
              <meshStandardMaterial color="#64748b" metalness={0.8} roughness={0.25} />
            </mesh>
          ))}
          {/* South Glass Exit to Building Exterior Plaza */}
          <mesh
            position={[0, 1.8, 15.2]}
            onClick={(e) => {
              e.stopPropagation();
              onExitToExterior?.();
            }}
          >
            <boxGeometry args={[5.4, 3.6, 0.16]} />
            <meshPhysicalMaterial color="#bae6fd" transparent opacity={0.45} roughness={0.1} />
          </mesh>
        </group>
      )}

      {/* Subtle Ambient Dust */}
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
          <pointsMaterial color="#cbd5e1" size={0.05} transparent opacity={0.22} />
        </points>
      )}
    </group>
  );
}
