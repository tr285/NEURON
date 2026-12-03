import { useEffect, useMemo } from "react";
import { Html, Line } from "@react-three/drei";
import * as THREE from "three";
import type { WorldLocation, WorkstationSession } from "../../lib/types";
import type { WorldQuality } from "./AgentCharacter3D";
import { getWorkstationMonitorTexture } from "./monitorTexture";
import {
  getFabricPbrTextures,
  getMetalPbrTextures,
  getWoodPbrTextures,
} from "./pbrTextures";

interface WorldDistricts3DProps {
  locations: WorldLocation[];
  workstations?: WorkstationSession[];
  quality: WorldQuality;
  showLabels: boolean;
  onSelectDistrict?: (loc: WorldLocation) => void;
  onSelectWorkstation?: (loc: WorldLocation, ws?: WorkstationSession) => void;
}

/**
 * Renders the 14 workstation & conference districts using shared memoized geometries
 * and procedural walnut/metal/fabric PBR textures with zero per-frame allocation.
 */
export function WorldDistricts3D({
  locations,
  workstations = [],
  quality,
  showLabels,
  onSelectDistrict,
  onSelectWorkstation,
}: WorldDistricts3DProps) {
  const wsByLoc = new Map<string, WorkstationSession>();
  for (const w of workstations) {
    wsByLoc.set(w.location_id, w);
  }

  const woodTex = useMemo(() => getWoodPbrTextures(), []);
  const metalTex = useMemo(() => getMetalPbrTextures(), []);
  const fabricTex = useMemo(() => getFabricPbrTextures(), []);

  // Shared geometry & base material instances across all 14 districts (huge draw/memory win)
  const shared = useMemo(() => {
    const geoms = {
      baseHex: new THREE.CylinderGeometry(3.4, 3.8, 0.2, 6),
      topHex: new THREE.CylinderGeometry(3.0, 3.1, 0.08, 6),
      rimRing: new THREE.RingGeometry(2.86, 2.98, 6),
      column: new THREE.BoxGeometry(0.2, 2.2, 0.2),
      deskSurface: new THREE.BoxGeometry(2.5, 0.07, 1.05),
      deskLeg: new THREE.BoxGeometry(0.08, 0.68, 0.85),
      monStand: new THREE.BoxGeometry(0.14, 0.3, 0.1),
      keyboard: new THREE.BoxGeometry(0.62, 0.025, 0.22),
      mouse: new THREE.BoxGeometry(0.09, 0.025, 0.13),
      lampStem: new THREE.CylinderGeometry(0.02, 0.03, 0.44, 8),
      lampShade: new THREE.BoxGeometry(0.2, 0.04, 0.1),
      chairStem: new THREE.CylinderGeometry(0.04, 0.22, 0.42, 12),
      chairSeat: new THREE.BoxGeometry(0.5, 0.08, 0.48),
      chairBack: new THREE.BoxGeometry(0.46, 0.62, 0.07),
      chairArm: new THREE.BoxGeometry(0.05, 0.04, 0.34),
      tableTop: new THREE.CylinderGeometry(1.48, 1.44, 0.09, 32),
      tablePedestal: new THREE.CylinderGeometry(0.42, 0.62, 0.64, 20),
      tableInlay: new THREE.RingGeometry(0.52, 0.58, 32),
    };

    const mats = {
      plinthOuter: new THREE.MeshStandardMaterial({
        color: "#111827",
        bumpMap: metalTex.bumpMap,
        roughnessMap: metalTex.roughnessMap,
        metalness: 0.52,
        roughness: 0.42,
      }),
      plinthDeck: new THREE.MeshStandardMaterial({
        color: "#1a2333",
        bumpMap: metalTex.bumpMap,
        roughnessMap: metalTex.roughnessMap,
        metalness: 0.38,
        roughness: 0.48,
      }),
      column: new THREE.MeshStandardMaterial({
        color: "#1e293b",
        bumpMap: metalTex.bumpMap,
        metalness: 0.58,
        roughness: 0.38,
      }),
      woodSurface: new THREE.MeshStandardMaterial({
        map: woodTex.map,
        bumpMap: woodTex.bumpMap,
        bumpScale: 0.01,
        roughnessMap: woodTex.roughnessMap,
        roughness: 0.46,
        metalness: 0.08,
      }),
      darkMetal: new THREE.MeshStandardMaterial({
        color: "#0f172a",
        bumpMap: metalTex.bumpMap,
        metalness: 0.72,
        roughness: 0.34,
      }),
      steel: new THREE.MeshStandardMaterial({
        color: "#334155",
        metalness: 0.78,
        roughness: 0.28,
      }),
      upholstery: new THREE.MeshStandardMaterial({
        color: "#1e2430",
        bumpMap: fabricTex.bumpMap,
        bumpScale: 0.008,
        roughnessMap: fabricTex.roughnessMap,
        roughness: 0.78,
        metalness: 0.04,
      }),
      lampLight: new THREE.MeshStandardMaterial({
        color: "#fef08a",
        emissive: "#fde047",
        emissiveIntensity: 0.55,
      }),
    };

    return { geoms, mats };
  }, [fabricTex, metalTex, woodTex]);

  useEffect(() => {
    return () => {
      Object.values(shared.geoms).forEach((g) => g.dispose());
      Object.values(shared.mats).forEach((m) => m.dispose());
    };
  }, [shared]);

  const castShadow = quality !== "low";

  return (
    <group>
      {locations
        .filter((loc) => loc.id !== "neural_core")
        .map((loc) => {
          const sx = loc.pos_x * 1.8;
          const sz = loc.pos_z * 1.8;
          const ws = wsByLoc.get(loc.id);
          const isActive =
            ws &&
            (ws.state === "Working" ||
              ws.state === "Researching" ||
              ws.state === "Reviewing" ||
              ws.state === "Collaborating");
          const screenTex = getWorkstationMonitorTexture(
            ws?.agent_name ?? loc.name.split(" ")[0].toUpperCase(),
            loc.accent_color,
            ws
          );

          return (
            <group
              key={loc.id}
              position={[sx, loc.pos_y, sz]}
              onClick={(e) => {
                e.stopPropagation();
                onSelectDistrict?.(loc);
              }}
            >
              {/* Subtle Floor Signal Pathway */}
              <Line
                points={[
                  [0, 0.04, 0],
                  [-sx, 0.04, -sz],
                ]}
                color={loc.accent_color}
                lineWidth={1.1}
                transparent
                opacity={isActive ? 0.48 : 0.16}
              />

              {/* Honed Basalt Multi-Tier Platform (replaced flat neon pad) */}
              <mesh
                geometry={shared.geoms.baseHex}
                material={shared.mats.plinthOuter}
                position={[0, 0.1, 0]}
                receiveShadow
                castShadow={castShadow}
              />
              <mesh
                geometry={shared.geoms.topHex}
                material={shared.mats.plinthDeck}
                position={[0, 0.24, 0]}
                receiveShadow
              />
              {/* Restrained Architectural Rim Strip */}
              <mesh
                geometry={shared.geoms.rimRing}
                position={[0, 0.295, 0]}
                rotation={[-Math.PI / 2, 0, Math.PI / 6]}
              >
                <meshStandardMaterial
                  color={loc.accent_color}
                  emissive={loc.accent_color}
                  emissiveIntensity={isActive ? 0.55 : 0.2}
                />
              </mesh>

              {/* Architectural Columns */}
              {[-2.1, 2.1].map((cx, i) => (
                <mesh
                  key={i}
                  geometry={shared.geoms.column}
                  material={shared.mats.column}
                  position={[cx, 1.35, -1.8]}
                  castShadow={castShadow}
                />
              ))}

              {/* District-Specific Equipment: Conference Room vs Agent Workstation */}
              {loc.district_type === "collaboration" ? (
                <group>
                  <mesh
                    geometry={shared.geoms.tableTop}
                    material={shared.mats.woodSurface}
                    position={[0, 0.96, 0]}
                    castShadow={castShadow}
                    receiveShadow
                  />
                  <mesh
                    geometry={shared.geoms.tablePedestal}
                    material={shared.mats.darkMetal}
                    position={[0, 0.62, 0]}
                    castShadow={castShadow}
                  />
                  <mesh
                    geometry={shared.geoms.tableInlay}
                    position={[0, 1.01, 0]}
                    rotation={[-Math.PI / 2, 0, 0]}
                  >
                    <meshBasicMaterial color={loc.accent_color} transparent opacity={0.35} />
                  </mesh>

                  {/* 6 Contoured Conference Chairs */}
                  {[0, 1, 2, 3, 4, 5].map((ci) => {
                    const ang = (ci / 6) * Math.PI * 2;
                    return (
                      <group
                        key={ci}
                        position={[Math.cos(ang) * 1.95, 0.3, Math.sin(ang) * 1.95]}
                        rotation={[0, Math.atan2(-Math.cos(ang), -Math.sin(ang)), 0]}
                      >
                        <mesh
                          geometry={shared.geoms.chairStem}
                          material={shared.mats.darkMetal}
                          position={[0, 0.22, 0]}
                        />
                        <mesh
                          geometry={shared.geoms.chairSeat}
                          material={shared.mats.upholstery}
                          position={[0, 0.45, 0]}
                          castShadow={castShadow}
                        />
                        <mesh
                          geometry={shared.geoms.chairBack}
                          material={shared.mats.upholstery}
                          position={[0, 0.78, -0.21]}
                          castShadow={castShadow}
                        />
                      </group>
                    );
                  })}

                  {/* Collaboration Room Presentation Wall Display */}
                  <group position={[0, 1.88, -2.55]}>
                    <mesh castShadow={castShadow}>
                      <boxGeometry args={[3.4, 1.5, 0.1]} />
                      <meshStandardMaterial color="#0b1120" metalness={0.7} roughness={0.3} />
                    </mesh>
                    <mesh position={[0, 0, 0.06]}>
                      <planeGeometry args={[3.18, 1.32]} />
                      <meshStandardMaterial
                        color="#111827"
                        emissive="#f59e0b"
                        emissiveIntensity={0.18}
                        roughness={0.25}
                      />
                    </mesh>
                  </group>
                </group>
              ) : (
                <group
                  onClick={(e) => {
                    e.stopPropagation();
                    onSelectWorkstation?.(loc, ws);
                  }}
                >
                  {/* Smoked Walnut & Anodized Metal Desk */}
                  <mesh
                    geometry={shared.geoms.deskSurface}
                    material={shared.mats.woodSurface}
                    position={[0, 0.98, -1.55]}
                    castShadow={castShadow}
                    receiveShadow
                  />
                  {[-1.12, 1.12].map((lx, li) => (
                    <mesh
                      key={li}
                      geometry={shared.geoms.deskLeg}
                      material={shared.mats.darkMetal}
                      position={[lx, 0.64, -1.55]}
                      castShadow={castShadow}
                    />
                  ))}

                  {/* Monitor Stand + Chassis + Live Workstation Display */}
                  <mesh
                    geometry={shared.geoms.monStand}
                    material={shared.mats.steel}
                    position={[0, 1.15, -1.78]}
                  />
                  <mesh position={[0, 1.54, -1.76]} castShadow={castShadow}>
                    <boxGeometry
                      args={[
                        loc.id === "exec_office" ? 2.25 : 1.65,
                        loc.id === "exec_office" ? 0.92 : 0.78,
                        0.06,
                      ]}
                    />
                    <meshStandardMaterial color="#0b1120" metalness={0.68} roughness={0.28} />
                  </mesh>
                  <mesh position={[0, 1.54, -1.72]}>
                    <planeGeometry
                      args={[
                        loc.id === "exec_office" ? 2.12 : 1.54,
                        loc.id === "exec_office" ? 0.84 : 0.72,
                      ]}
                    />
                    <meshBasicMaterial map={screenTex} toneMapped={false} />
                  </mesh>

                  {/* Input Peripherals & Desk Lamp */}
                  <mesh
                    geometry={shared.geoms.keyboard}
                    material={shared.mats.steel}
                    position={[-0.1, 1.03, -1.32]}
                  />
                  <mesh
                    geometry={shared.geoms.mouse}
                    material={shared.mats.steel}
                    position={[0.38, 1.03, -1.32]}
                  />
                  <group position={[-0.95, 1.02, -1.68]}>
                    <mesh
                      geometry={shared.geoms.lampStem}
                      material={shared.mats.steel}
                      position={[0, 0.22, 0]}
                    />
                    <mesh
                      geometry={shared.geoms.lampShade}
                      material={shared.mats.lampLight}
                      position={[0.08, 0.44, 0.06]}
                    />
                  </group>

                  {/* Contoured Ergonomic Desk Chair */}
                  <group position={[0, 0.31, -0.78]}>
                    <mesh
                      geometry={shared.geoms.chairStem}
                      material={shared.mats.darkMetal}
                      position={[0, 0.24, 0]}
                    />
                    <mesh
                      geometry={shared.geoms.chairSeat}
                      material={shared.mats.upholstery}
                      position={[0, 0.48, 0]}
                      castShadow={castShadow}
                    />
                    <mesh
                      geometry={shared.geoms.chairBack}
                      material={shared.mats.upholstery}
                      position={[0, 0.82, 0.2]}
                      castShadow={castShadow}
                    />
                    <mesh
                      geometry={shared.geoms.chairArm}
                      material={shared.mats.darkMetal}
                      position={[-0.25, 0.62, 0.02]}
                    />
                    <mesh
                      geometry={shared.geoms.chairArm}
                      material={shared.mats.darkMetal}
                      position={[0.25, 0.62, 0.02]}
                    />
                  </group>
                </group>
              )}

              {showLabels && (
                <Html position={[0, 2.85, 0]} center>
                  <div className="pointer-events-none whitespace-nowrap rounded-md border border-zinc-800/90 bg-obsidian-950/90 px-2.5 py-1 font-mono text-[10px] font-medium text-zinc-200 shadow">
                    {loc.name}
                  </div>
                </Html>
              )}
            </group>
          );
        })}
    </group>
  );
}
