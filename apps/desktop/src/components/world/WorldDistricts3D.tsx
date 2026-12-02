import { Html, Line } from "@react-three/drei";
import type { WorldLocation, WorkstationSession } from "../../lib/types";
import { getWorkstationMonitorTexture } from "./monitorTexture";

interface WorldDistricts3DProps {
  locations: WorldLocation[];
  workstations?: WorkstationSession[];
  showLabels: boolean;
  onSelectDistrict?: (loc: WorldLocation) => void;
  onSelectWorkstation?: (loc: WorldLocation, ws?: WorkstationSession) => void;
}

export function WorldDistricts3D({
  locations,
  workstations = [],
  showLabels,
  onSelectDistrict,
  onSelectWorkstation,
}: WorldDistricts3DProps) {
  const wsByLoc = new Map<string, WorkstationSession>();
  for (const w of workstations) {
    wsByLoc.set(w.location_id, w);
  }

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
              {/* Information Pathway to Central Neural Core */}
              <Line
                points={[
                  [0, 0.06, 0],
                  [-sx, 0.06, -sz],
                ]}
                color={loc.accent_color}
                lineWidth={1.3}
                transparent
                opacity={isActive ? 0.65 : 0.28}
              />

              {/* Multi-tier Architectural Platform */}
              <mesh position={[0, 0.1, 0]} receiveShadow castShadow>
                <cylinderGeometry args={[3.4, 3.8, 0.2, 6]} />
                <meshStandardMaterial color="#0d1424" metalness={0.6} roughness={0.35} />
              </mesh>
              <mesh position={[0, 0.24, 0]} receiveShadow>
                <cylinderGeometry args={[3.0, 3.1, 0.08, 6]} />
                <meshStandardMaterial color="#131d33" metalness={0.5} roughness={0.4} />
              </mesh>
              <mesh position={[0, 0.29, 0]}>
                <cylinderGeometry args={[2.95, 2.95, 0.03, 6]} />
                <meshStandardMaterial
                  color={loc.accent_color}
                  emissive={loc.accent_color}
                  emissiveIntensity={isActive ? 0.85 : 0.4}
                />
              </mesh>

              {/* Architectural Columns */}
              {[-2.1, 2.1].map((cx, i) => (
                <mesh key={i} position={[cx, 1.35, -1.8]} castShadow>
                  <boxGeometry args={[0.22, 2.2, 0.22]} />
                  <meshStandardMaterial color="#1e293b" metalness={0.6} roughness={0.35} />
                </mesh>
              ))}

              {/* District-Specific Equipment: Meeting Room Table vs Realistic Agent Workstation */}
              {loc.district_type === "collaboration" ? (
                <group>
                  <mesh position={[0, 0.72, 0]} castShadow receiveShadow>
                    <cylinderGeometry args={[1.45, 1.2, 0.12, 24]} />
                    <meshStandardMaterial color="#1e293b" metalness={0.7} roughness={0.25} />
                  </mesh>
                  <mesh position={[0, 0.8, 0]}>
                    <cylinderGeometry args={[0.95, 0.95, 0.02, 24]} />
                    <meshBasicMaterial color={loc.accent_color} transparent opacity={0.4} />
                  </mesh>
                  {/* 6 Ergonomic Conference Chairs */}
                  {[0, 1, 2, 3, 4, 5].map((ci) => {
                    const ang = (ci / 6) * Math.PI * 2;
                    return (
                      <group key={ci} position={[Math.cos(ang) * 1.95, 0.3, Math.sin(ang) * 1.95]} rotation={[0, Math.atan2(-Math.cos(ang), -Math.sin(ang)), 0]}>
                        <mesh position={[0, 0.35, 0]}>
                          <boxGeometry args={[0.42, 0.08, 0.42]} />
                          <meshStandardMaterial color="#1e293b" />
                        </mesh>
                        <mesh position={[0, 0.65, -0.18]}>
                          <boxGeometry args={[0.4, 0.55, 0.08]} />
                          <meshStandardMaterial color="#0f172a" />
                        </mesh>
                      </group>
                    );
                  })}
                  {/* Collaboration Room Presentation Display */}
                  <group position={[0, 1.85, -2.55]}>
                    <mesh castShadow>
                      <boxGeometry args={[3.4, 1.5, 0.1]} />
                      <meshStandardMaterial color="#0b1120" metalness={0.7} roughness={0.3} />
                    </mesh>
                    <mesh position={[0, 0, 0.06]}>
                      <planeGeometry args={[3.18, 1.32]} />
                      <meshStandardMaterial color="#1e293b" emissive="#fbbf24" emissiveIntensity={0.35} />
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
                  {/* Realistic Desk Surface + Legs */}
                  <mesh position={[0, 0.98, -1.55]} castShadow receiveShadow>
                    <boxGeometry args={[2.5, 0.08, 1.05]} />
                    <meshStandardMaterial color="#1e293b" metalness={0.55} roughness={0.32} />
                  </mesh>
                  {[-1.12, 1.12].map((lx, li) => (
                    <mesh key={li} position={[lx, 0.64, -1.55]} castShadow>
                      <boxGeometry args={[0.08, 0.68, 0.85]} />
                      <meshStandardMaterial color="#0f172a" metalness={0.7} roughness={0.35} />
                    </mesh>
                  ))}

                  {/* Clickable Wide Computer Monitor + Stand (Executive curved/ultra-wide for TUKARAM) */}
                  <mesh position={[0, 1.15, -1.78]}>
                    <boxGeometry args={[0.14, 0.3, 0.1]} />
                    <meshStandardMaterial color="#334155" metalness={0.7} />
                  </mesh>
                  <mesh position={[0, 1.54, -1.76]} castShadow>
                    <boxGeometry args={[loc.id === "exec_office" ? 2.25 : 1.65, loc.id === "exec_office" ? 0.92 : 0.78, 0.07]} />
                    <meshStandardMaterial color="#0b1120" metalness={0.65} roughness={0.3} />
                  </mesh>
                  {/* Monitor Illuminated Display (Real Cached CanvasTexture) */}
                  <mesh position={[0, 1.54, -1.72]}>
                    <planeGeometry args={[loc.id === "exec_office" ? 2.12 : 1.54, loc.id === "exec_office" ? 0.84 : 0.72]} />
                    <meshBasicMaterial map={screenTex} toneMapped={false} />
                  </mesh>

                  {/* Keyboard & Mouse */}
                  <mesh position={[-0.1, 1.03, -1.32]}>
                    <boxGeometry args={[0.62, 0.03, 0.22]} />
                    <meshStandardMaterial color="#334155" />
                  </mesh>
                  <mesh position={[0.38, 1.03, -1.32]}>
                    <boxGeometry args={[0.1, 0.03, 0.14]} />
                    <meshStandardMaterial color="#475569" />
                  </mesh>
                  {/* Warm Workstation Desk Lamp */}
                  <group position={[-0.95, 1.02, -1.68]}>
                    <mesh position={[0, 0.22, 0]}>
                      <cylinderGeometry args={[0.02, 0.03, 0.44, 8]} />
                      <meshStandardMaterial color="#475569" metalness={0.8} />
                    </mesh>
                    <mesh position={[0.08, 0.44, 0.06]}>
                      <boxGeometry args={[0.2, 0.04, 0.1]} />
                      <meshStandardMaterial color="#fef08a" emissive="#fde047" emissiveIntensity={0.8} />
                    </mesh>
                  </group>

                  {/* Ergonomic Desk Chair */}
                  <group position={[0, 0.31, -0.78]}>
                    <mesh position={[0, 0.24, 0]}>
                      <cylinderGeometry args={[0.05, 0.22, 0.42, 12]} />
                      <meshStandardMaterial color="#1e293b" metalness={0.7} />
                    </mesh>
                    <mesh position={[0, 0.48, 0]}>
                      <boxGeometry args={[0.48, 0.08, 0.46]} />
                      <meshStandardMaterial color="#0f172a" />
                    </mesh>
                    <mesh position={[0, 0.82, 0.2]}>
                      <boxGeometry args={[0.44, 0.62, 0.08]} />
                      <meshStandardMaterial color="#1e293b" />
                    </mesh>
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
