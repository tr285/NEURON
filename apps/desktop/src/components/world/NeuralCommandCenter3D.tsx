import { useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import { Html, Line } from "@react-three/drei";
import * as THREE from "three";
import type { CompanyDashboard, CompanyDepartment } from "../../lib/api";

export type CommandModuleId =
  | "orchestrator"
  | "workforce"
  | "workflows"
  | "comms"
  | "governance"
  | "health";

export interface NeuralCommandCenter3DProps {
  animateEnvironment: boolean;
  reducedMotion: boolean;
  dashboard: CompanyDashboard | null;
  departments: CompanyDepartment[];
  activeModule: CommandModuleId;
  onSelectModule: (mod: CommandModuleId) => void;
  onSelectDepartment: (dept: CompanyDepartment) => void;
  onReturnToHQ: () => void;
}

const ROOM_RADIUS = 21;
const ROOM_HEIGHT = 11.5;

const HOLO_PANELS: Array<{
  id: CommandModuleId;
  label: string;
  angle: number;
  subtitle: string;
}> = [
  { id: "orchestrator", label: "SELF-THINKING ORCHESTRATOR", angle: -Math.PI * 0.5, subtitle: "CEO DAG & Hugging Face Routing" },
  { id: "workforce", label: "120-AGENT WORKFORCE", angle: -Math.PI * 0.17, subtitle: "12 Departments · Live Status" },
  { id: "workflows", label: "WORKFLOWS & APPROVALS", angle: Math.PI * 0.17, subtitle: "Active Projects & Gates" },
  { id: "comms", label: "AGENT COMMUNICATIONS", angle: Math.PI * 0.5, subtitle: "Controlled Channels & All-Hands" },
  { id: "governance", label: "GOVERNANCE & LEARNING", angle: Math.PI * 0.83, subtitle: "Training Academy & Audit" },
  { id: "health", label: "SYSTEM HEALTH & VOICE", angle: -Math.PI * 0.83, subtitle: "Backend · SQLite · Priority Voice" },
];

/**
 * NEURON TITAN X — Dark Futuristic Circular Neural Command Center (Reference B).
 * - Circular obsidian operations room with panoramic night-skyline windows
 * - Illuminated multi-ring circular ceiling halo
 * - Six curved electric-cyan / neural-blue holographic displays (clickable)
 * - Central 3D neural network visualization mapping all 12 real departments
 * - Executive curved command table & workstations
 */
export function NeuralCommandCenter3D({
  animateEnvironment,
  reducedMotion,
  dashboard,
  departments,
  activeModule,
  onSelectModule,
  onSelectDepartment,
  onReturnToHQ,
}: NeuralCommandCenter3DProps) {
  const coreGroupRef = useRef<THREE.Group>(null);
  const pulseRingRef = useRef<THREE.Mesh>(null);

  // Compute deterministic 3D orbital nodes for the 12 registered departments
  const deptNodes = useMemo(() => {
    const list = departments.length > 0 ? departments : [];
    return list.map((dept, idx) => {
      const angle = (idx / Math.max(list.length, 1)) * Math.PI * 2;
      const r = 4.6 + (idx % 2) * 1.15;
      const y = 3.2 + Math.sin(idx * 1.4) * 1.1;
      return {
        dept,
        pos: [Math.cos(angle) * r, y, Math.sin(angle) * r] as [number, number, number],
      };
    });
  }, [departments]);

  // Procedural city skyline towers outside panoramic windows
  const skylineTowers = useMemo(() => {
    const out: Array<{ pos: [number, number, number]; size: [number, number, number]; glow: string }> = [];
    for (let i = 0; i < 28; i++) {
      const a = (i / 28) * Math.PI * 2;
      const dist = 36 + (i % 4) * 7;
      const h = 14 + ((i * 17) % 28);
      const w = 3.2 + (i % 3) * 1.6;
      out.push({
        pos: [Math.cos(a) * dist, h / 2 - 8, Math.sin(a) * dist],
        size: [w, h, w],
        glow: i % 3 === 0 ? "#3987FF" : "#48DDF5",
      });
    }
    return out;
  }, []);

  useFrame((state, delta) => {
    if (!animateEnvironment || reducedMotion) return;
    const t = state.clock.elapsedTime;
    const dt = Math.min(delta, 0.05);
    if (coreGroupRef.current) {
      coreGroupRef.current.rotation.y += dt * 0.18;
    }
    if (pulseRingRef.current) {
      const s = 1 + Math.sin(t * 1.8) * 0.06;
      pulseRingRef.current.scale.set(s, s, 1);
    }
  });

  const activeCount = dashboard?.employees?.active ?? 0;
  const totalStaff = dashboard?.employees?.total ?? 120;
  const completedTasks = dashboard?.tasks?.completed ?? 0;
  const pendingApprovals = dashboard?.tasks?.pending_approvals ?? 0;

  return (
    <group>
      {/* Dark Polished Obsidian Circular Floor */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]} receiveShadow>
        <circleGeometry args={[ROOM_RADIUS, 64]} />
        <meshStandardMaterial color="#080B12" roughness={0.18} metalness={0.55} />
      </mesh>

      {/* Recessed Floor Light Rings */}
      {[5.2, 11.4, 17.8].map((r, i) => (
        <mesh key={i} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 0]}>
          <ringGeometry args={[r, r + 0.14, 64]} />
          <meshBasicMaterial color={i === 0 ? "#48DDF5" : "#3987FF"} transparent opacity={i === 0 ? 0.85 : 0.4} />
        </mesh>
      ))}

      {/* Curved Dark Architectural Lower Bulkhead Wall */}
      <mesh position={[0, 1.35, 0]}>
        <cylinderGeometry args={[ROOM_RADIUS, ROOM_RADIUS, 2.7, 64, 1, true]} />
        <meshStandardMaterial color="#101722" roughness={0.45} metalness={0.35} side={THREE.BackSide} />
      </mesh>

      {/* Panoramic Curved Glass Windows */}
      <mesh position={[0, 6.2, 0]}>
        <cylinderGeometry args={[ROOM_RADIUS, ROOM_RADIUS, 7.2, 64, 1, true]} />
        <meshPhysicalMaterial
          color="#0c1f3a"
          transparent
          opacity={0.28}
          roughness={0.08}
          metalness={0.15}
          side={THREE.DoubleSide}
          depthWrite={false}
        />
      </mesh>

      {/* Structural Window Mullion Ribs */}
      {Array.from({ length: 12 }).map((_, i) => {
        const a = (i / 12) * Math.PI * 2;
        return (
          <mesh key={i} position={[Math.cos(a) * (ROOM_RADIUS - 0.15), ROOM_HEIGHT / 2, Math.sin(a) * (ROOM_RADIUS - 0.15)]}>
            <boxGeometry args={[0.35, ROOM_HEIGHT, 0.55]} />
            <meshStandardMaterial color="#172230" roughness={0.35} metalness={0.7} />
          </mesh>
        );
      })}

      {/* Dark Circular Ceiling Canopy & Illuminated Halo Structure */}
      <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, ROOM_HEIGHT, 0]}>
        <circleGeometry args={[ROOM_RADIUS + 0.4, 64]} />
        <meshStandardMaterial color="#0b111c" roughness={0.5} metalness={0.3} />
      </mesh>
      {[4.5, 9.2, 14.5].map((r, i) => (
        <mesh key={`ceil-${i}`} rotation={[Math.PI / 2, 0, 0]} position={[0, ROOM_HEIGHT - 0.12 - i * 0.08, 0]}>
          <torusGeometry args={[r, i === 1 ? 0.16 : 0.1, 12, 64]} />
          <meshStandardMaterial
            color={i === 1 ? "#48DDF5" : "#3987FF"}
            emissive={i === 1 ? "#48DDF5" : "#3987FF"}
            emissiveIntensity={i === 1 ? 1.8 : 1.1}
          />
        </mesh>
      ))}

      {/* Distant Night City Skyline Outside Panoramic Windows */}
      {skylineTowers.map((t, i) => (
        <mesh key={`sky-${i}`} position={t.pos}>
          <boxGeometry args={t.size} />
          <meshStandardMaterial
            color="#0b1322"
            emissive={t.glow}
            emissiveIntensity={0.09}
            roughness={0.6}
          />
        </mesh>
      ))}

      {/* Central Holographic Pedestal & Conference Ring Table */}
      <mesh position={[0, 0.45, 0]}>
        <cylinderGeometry args={[3.1, 3.6, 0.9, 32]} />
        <meshStandardMaterial color="#101722" roughness={0.28} metalness={0.65} />
      </mesh>
      <mesh ref={pulseRingRef} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.92, 0]}>
        <ringGeometry args={[2.5, 2.95, 48]} />
        <meshBasicMaterial color="#48DDF5" transparent opacity={0.85} />
      </mesh>

      {/* Curved Executive Conference Consoles & Modern Ergonomic Chairs around the Core */}
      {[0, 1, 2, 3].map((idx) => {
        const a = (idx / 4) * Math.PI * 2 + Math.PI / 4;
        return (
          <group key={`desk-${idx}`} position={[Math.cos(a) * 9.5, 0.5, Math.sin(a) * 9.5]} rotation={[0, -a + Math.PI / 2, 0]}>
            <mesh>
              <boxGeometry args={[4.6, 0.85, 1.35]} />
              <meshStandardMaterial color="#172230" roughness={0.28} metalness={0.58} />
            </mesh>
            <mesh position={[0, 0.82, 0]} rotation={[-0.25, 0, 0]}>
              <planeGeometry args={[3.6, 0.72]} />
              <meshBasicMaterial color="#48DDF5" transparent opacity={0.42} side={THREE.DoubleSide} />
            </mesh>
            {/* Three Modern Executive Chairs per Console */}
            {[-1.35, 0, 1.35].map((cx, ci) => (
              <group key={ci} position={[cx, -0.05, 1.15]}>
                <mesh position={[0, 0.05, 0]}>
                  <boxGeometry args={[0.56, 0.09, 0.54]} />
                  <meshStandardMaterial color="#1f2937" roughness={0.65} />
                </mesh>
                <mesh position={[0, 0.42, 0.24]} rotation={[-0.1, 0, 0]}>
                  <boxGeometry args={[0.52, 0.68, 0.08]} />
                  <meshStandardMaterial color="#263244" roughness={0.6} />
                </mesh>
                <mesh position={[0, -0.22, 0]}>
                  <cylinderGeometry args={[0.05, 0.05, 0.44, 8]} />
                  <meshStandardMaterial color="#64748b" metalness={0.8} roughness={0.25} />
                </mesh>
              </group>
            ))}
          </group>
        );
      })}

      {/* Central 3D Neural Network Visualization (12 Real Departments -> Executive Core) */}
      <group ref={coreGroupRef} position={[0, 0, 0]}>
        {/* Central Executive Brain Core */}
        <mesh position={[0, 3.6, 0]}>
          <icosahedronGeometry args={[1.05, 2]} />
          <meshStandardMaterial
            color="#48DDF5"
            emissive="#3987FF"
            emissiveIntensity={1.4}
            wireframe
          />
        </mesh>
        <mesh position={[0, 3.6, 0]}>
          <sphereGeometry args={[0.62, 24, 24]} />
          <meshStandardMaterial color="#e0f7ff" emissive="#48DDF5" emissiveIntensity={1.8} />
        </mesh>

        {/* 12 Real Department Orbital Nodes & Connections */}
        {deptNodes.map(({ dept, pos }) => {
          const isActive = (dept.active_count ?? 0) > 0;
          const nodeColor = isActive ? "#48DDF5" : dept.accent_color || "#3987FF";
          return (
            <group key={dept.id}>
              <Line
                points={[[0, 3.6, 0], pos]}
                color={isActive ? "#48DDF5" : "#3987FF"}
                lineWidth={isActive ? 2.2 : 1.1}
                transparent
                opacity={isActive ? 0.9 : 0.42}
              />
              <mesh
                position={pos}
                onClick={(e) => {
                  e.stopPropagation();
                  onSelectDepartment(dept);
                }}
              >
                <octahedronGeometry args={[isActive ? 0.42 : 0.3, 0]} />
                <meshStandardMaterial
                  color={nodeColor}
                  emissive={nodeColor}
                  emissiveIntensity={isActive ? 1.8 : 0.8}
                />
              </mesh>
              <Html position={[pos[0], pos[1] + 0.6, pos[2]]} center distanceFactor={24} zIndexRange={[10, 0]}>
                <button
                  type="button"
                  onClick={() => onSelectDepartment(dept)}
                  className="whitespace-nowrap rounded border border-cyan-500/35 bg-[#080B12]/85 px-1.5 py-0.5 font-mono text-[9px] text-cyan-200 hover:border-cyan-300"
                >
                  {dept.name} ({dept.employee_count ?? 10})
                </button>
              </Html>
            </group>
          );
        })}
      </group>

      {/* Six Curved Blue Holographic Operational Displays */}
      {HOLO_PANELS.map((panel) => {
        const r = 16.5;
        const x = Math.cos(panel.angle) * r;
        const z = Math.sin(panel.angle) * r;
        const isSelected = activeModule === panel.id;
        return (
          <group
            key={panel.id}
            position={[x, 4.4, z]}
            rotation={[0, -panel.angle - Math.PI / 2, 0]}
          >
            <mesh
              onClick={(e) => {
                e.stopPropagation();
                onSelectModule(panel.id);
              }}
            >
              <planeGeometry args={[7.4, 3.8]} />
              <meshStandardMaterial
                color={isSelected ? "#0e2a47" : "#0a1c33"}
                emissive={isSelected ? "#48DDF5" : "#3987FF"}
                emissiveIntensity={isSelected ? 0.55 : 0.28}
                transparent
                opacity={0.72}
                side={THREE.DoubleSide}
              />
            </mesh>
            <Html position={[0, 0, 0.12]} transform distanceFactor={14} zIndexRange={[10, 0]}>
              <button
                type="button"
                onClick={() => onSelectModule(panel.id)}
                className={`w-64 rounded-lg border p-3 text-left transition ${
                  isSelected
                    ? "border-cyan-400 bg-[#080B12]/95 text-cyan-100 shadow-lg shadow-cyan-500/20"
                    : "border-blue-500/40 bg-[#080B12]/85 text-slate-200 hover:border-cyan-400/70"
                }`}
              >
                <div className="font-mono text-[10px] font-bold tracking-wider text-cyan-300">
                  {panel.label}
                </div>
                <div className="mt-0.5 text-[10px] text-slate-400">{panel.subtitle}</div>
                <div className="mt-2 flex items-center justify-between border-t border-white/10 pt-1.5 font-mono text-[10px]">
                  {panel.id === "workforce" && (
                    <span>{totalStaff} Staff · {activeCount} Active</span>
                  )}
                  {panel.id === "workflows" && (
                    <span>{completedTasks} Done · {pendingApprovals} Gates</span>
                  )}
                  {panel.id === "orchestrator" && (
                    <span>{dashboard?.projects_total ?? 0} Projects</span>
                  )}
                  {panel.id === "comms" && (
                    <span>{dashboard?.messages_total ?? 0} Messages</span>
                  )}
                  {panel.id === "governance" && (
                    <span>{dashboard?.learning_records_total ?? 0} Lessons</span>
                  )}
                  {panel.id === "health" && (
                    <span className="text-emerald-300">Backend Connected</span>
                  )}
                  <span className="text-cyan-400">INSPECT →</span>
                </div>
              </button>
            </Html>
          </group>
        );
      })}

      {/* Return to Sunlit Headquarters Portal */}
      <Html position={[0, 1.5, 13.5]} center distanceFactor={28}>
        <button
          type="button"
          onClick={onReturnToHQ}
          className="rounded-lg border border-amber-400/50 bg-[#080B12]/90 px-3 py-1 font-mono text-[11px] font-semibold text-amber-200 hover:bg-amber-500/20"
        >
          ← RETURN TO 11-FLOOR HEADQUARTERS
        </button>
      </Html>
    </group>
  );
}
