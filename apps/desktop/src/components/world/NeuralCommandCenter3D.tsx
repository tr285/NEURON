import { useEffect, useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import { Line } from "@react-three/drei";
import * as THREE from "three";
import type { CompanyDashboard, CompanyDepartment } from "../../lib/api";

export type CommandModuleId =
  | "orchestrator"
  | "coordination"
  | "workflows"
  | "departments"
  | "comms"
  | "health"
  | "governance"
  | "voice"
  | "memory"
  | "analytics";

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

const ROOM_RADIUS = 22;
const ROOM_HEIGHT = 12;

export const COMMAND_SCREENS: Array<{
  id: CommandModuleId;
  title: string;
  subtitle: string;
  accent: string;
}> = [
  { id: "orchestrator", title: "SELF-THINKING ORCHESTRATOR", subtitle: "CEO DAG · Hugging Face & Multi-Provider", accent: "#48DDF5" },
  { id: "coordination", title: "AGENT COORDINATION", subtitle: "120-Employee Registry · Live Dispatch", accent: "#3987FF" },
  { id: "workflows", title: "WORKFLOW MONITORING", subtitle: "Active Pipelines & Approval Gates", accent: "#55D69E" },
  { id: "departments", title: "DEPARTMENT PERFORMANCE", subtitle: "12 Operational Divisions · Floors 0–10", accent: "#48DDF5" },
  { id: "comms", title: "LIVE COMMUNICATIONS", subtitle: "Controlled Channels & Executive Sync", accent: "#38bdf8" },
  { id: "health", title: "SYSTEM HEALTH", subtitle: "FastAPI · SQLite WAL · WebSocket", accent: "#55D69E" },
  { id: "governance", title: "GOVERNANCE & SECURITY", subtitle: "Super Admin · RBAC · Audit Trail", accent: "#F2A65A" },
  { id: "voice", title: "PRIORITY VOICE SCHEDULER", subtitle: "25 Neural Voices · Interrupt Queue", accent: "#3987FF" },
  { id: "memory", title: "MEMORY & SELF-LEARNING", subtitle: "8-Stage Pipeline · Frontier Playbooks", accent: "#48DDF5" },
  { id: "analytics", title: "COMPANY ANALYTICS", subtitle: "Mastery Tiers · Throughput Metrics", accent: "#38bdf8" },
];

function buildScreenTexture(
  title: string,
  subtitle: string,
  accent: string,
  metricPrimary: string,
  metricSecondary: string,
  selected: boolean
): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 256;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    // Deep architectural obsidian screen backing
    const bg = ctx.createLinearGradient(0, 0, 512, 256);
    bg.addColorStop(0, selected ? "#0d233d" : "#081426");
    bg.addColorStop(1, "#060c17");
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, 512, 256);

    // Subtle telemetry grid
    ctx.strokeStyle = "rgba(72, 221, 245, 0.08)";
    ctx.lineWidth = 1;
    for (let x = 32; x < 512; x += 32) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, 256);
      ctx.stroke();
    }
    for (let y = 32; y < 256; y += 32) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(512, y);
      ctx.stroke();
    }

    // Top accent bar
    ctx.fillStyle = accent;
    ctx.fillRect(0, 0, 512, 6);

    // Header title
    ctx.fillStyle = accent;
    ctx.font = "bold 20px monospace";
    ctx.fillText(title, 24, 42);

    ctx.fillStyle = "#8A97A8";
    ctx.font = "14px sans-serif";
    ctx.fillText(subtitle, 24, 66);

    // Live Metric Cards
    ctx.fillStyle = "rgba(16, 23, 34, 0.9)";
    ctx.fillRect(24, 88, 220, 74);
    ctx.strokeStyle = "rgba(72, 221, 245, 0.35)";
    ctx.strokeRect(24, 88, 220, 74);

    ctx.fillStyle = "#F4F7FB";
    ctx.font = "bold 26px monospace";
    ctx.fillText(metricPrimary, 38, 128);
    ctx.fillStyle = "#8A97A8";
    ctx.font = "12px monospace";
    ctx.fillText("LIVE BACKEND METRIC", 38, 150);

    ctx.fillStyle = "rgba(16, 23, 34, 0.9)";
    ctx.fillRect(264, 88, 224, 74);
    ctx.strokeRect(264, 88, 224, 74);

    ctx.fillStyle = accent;
    ctx.font = "bold 22px monospace";
    ctx.fillText(metricSecondary, 278, 128);
    ctx.fillStyle = "#8A97A8";
    ctx.font = "12px monospace";
    ctx.fillText("OPERATIONAL STATUS", 278, 150);

    // Data Visualization Bar Chart Strip
    const bars = [0.45, 0.72, 0.58, 0.88, 0.64, 0.92, 0.76, 0.84, 0.68, 0.95, 0.81, 0.74];
    bars.forEach((h, i) => {
      const bx = 28 + i * 38;
      const bh = Math.round(h * 52);
      ctx.fillStyle = i % 3 === 0 ? accent : "rgba(57, 135, 255, 0.7)";
      ctx.fillRect(bx, 236 - bh, 24, bh);
    });
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

/**
 * NEURON TITAN X — V5 Architectural Neural Command Center.
 * - Zero floating HTML text clutter!
 * - 10 real curved architectural display screens rendered with crisp CanvasTexture live telemetry
 * - Dark reflective marble floor, acoustic wall ribs, panoramic night-skyline windows, glass entry doors
 * - Circular illuminated ceiling dome with 12 radiating light spokes
 * - Monumental circular executive conference ring with 12 modern ergonomic chairs
 * - Clean central 3D neural core driven by all 12 real registered departments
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
  const skylineRef = useRef<THREE.InstancedMesh>(null);

  const totalStaff = dashboard?.employees?.total ?? 120;
  const activeCount = dashboard?.employees?.active ?? 0;
  const completedTasks = dashboard?.tasks?.completed ?? 0;
  const pendingGates = dashboard?.tasks?.pending_approvals ?? 0;
  const projectsTotal = dashboard?.projects_total ?? 0;
  const messagesTotal = dashboard?.messages_total ?? 0;
  const lessonsTotal = dashboard?.learning_records_total ?? 0;

  // Build crisp CanvasTexture displays for all 10 architectural command screens
  const screenTextures = useMemo(() => {
    const metrics: Record<CommandModuleId, [string, string]> = {
      orchestrator: [`${projectsTotal} Projects`, "HF + Multi-LLM"],
      coordination: [`${totalStaff} Staff`, `${activeCount} Active Now`],
      workflows: [`${completedTasks} Done`, `${pendingGates} Approval Gates`],
      departments: [`${departments.length || 12} Depts`, "Floors 0–10 Synced"],
      comms: [`${messagesTotal} Msgs`, "Channels Online"],
      health: ["HEALTHY", "SQLite WAL v16"],
      governance: ["ENFORCED", "RBAC + Audit"],
      voice: ["25 Voices", "Priority Queue"],
      memory: [`${lessonsTotal} Lessons`, "8-Stage Verified"],
      analytics: ["LIVE", "120 Digital Twins"],
    };

    return COMMAND_SCREENS.map((s) => {
      const [m1, m2] = metrics[s.id];
      return buildScreenTexture(s.title, s.subtitle, s.accent, m1, m2, activeModule === s.id);
    });
  }, [
    totalStaff,
    activeCount,
    completedTasks,
    pendingGates,
    projectsTotal,
    messagesTotal,
    lessonsTotal,
    departments.length,
    activeModule,
  ]);

  useEffect(() => {
    return () => {
      screenTextures.forEach((t) => t.dispose());
    };
  }, [screenTextures]);

  // Populate instanced distant night city skyline outside panoramic windows (1 draw call)
  useEffect(() => {
    if (!skylineRef.current) return;
    const dummy = new THREE.Object3D();
    for (let i = 0; i < 32; i++) {
      const a = (i / 32) * Math.PI * 2;
      const dist = 38 + (i % 4) * 8;
      const h = 14 + ((i * 19) % 30);
      const w = 3.5 + (i % 3) * 1.8;
      dummy.position.set(Math.cos(a) * dist, h / 2 - 8, Math.sin(a) * dist);
      dummy.rotation.set(0, 0, 0);
      dummy.scale.set(w, h, w);
      dummy.updateMatrix();
      skylineRef.current.setMatrixAt(i, dummy.matrix);
    }
    skylineRef.current.count = 32;
    skylineRef.current.instanceMatrix.needsUpdate = true;
  }, []);

  // 12 Real Department orbital crystal nodes
  const deptNodes = useMemo(() => {
    return departments.map((dept, idx) => {
      const a = (idx / Math.max(departments.length, 1)) * Math.PI * 2;
      const r = 4.2 + (idx % 2) * 0.9;
      const y = 3.6 + Math.sin(idx * 1.35) * 0.95;
      return {
        dept,
        pos: [Math.cos(a) * r, y, Math.sin(a) * r] as [number, number, number],
      };
    });
  }, [departments]);

  useFrame((state, delta) => {
    if (!animateEnvironment || reducedMotion) return;
    const t = state.clock.elapsedTime;
    const dt = Math.min(delta, 0.05);
    if (coreGroupRef.current) {
      coreGroupRef.current.rotation.y += dt * 0.16;
    }
    if (pulseRingRef.current) {
      const s = 1 + Math.sin(t * 1.6) * 0.05;
      pulseRingRef.current.scale.set(s, s, 1);
    }
  });

  return (
    <group>
      {/* Dedicated Cool-Blue & Architectural Command Room Lighting */}
      <pointLight position={[0, ROOM_HEIGHT - 1.2, 0]} intensity={2.2} color="#8fd8ff" distance={48} />
      <pointLight position={[0, 4.0, 0]} intensity={1.8} color="#48DDF5" distance={26} />

      {/* Dark Polished Obsidian Circular Floor */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]} receiveShadow>
        <circleGeometry args={[ROOM_RADIUS, 64]} />
        <meshStandardMaterial color="#070b12" roughness={0.16} metalness={0.58} />
      </mesh>
      {[5.0, 10.6, 17.5].map((r, i) => (
        <mesh key={i} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 0]}>
          <ringGeometry args={[r, r + 0.12, 64]} />
          <meshBasicMaterial color={i === 0 ? "#48DDF5" : "#3987FF"} transparent opacity={i === 0 ? 0.8 : 0.35} />
        </mesh>
      ))}

      {/* Curved Dark Acoustic Lower Wall Bulkhead */}
      <mesh position={[0, 1.35, 0]}>
        <cylinderGeometry args={[ROOM_RADIUS, ROOM_RADIUS, 2.7, 64, 1, true]} />
        <meshStandardMaterial color="#0f1724" roughness={0.48} metalness={0.35} side={THREE.BackSide} />
      </mesh>

      {/* Panoramic Floor-to-Ceiling Glass Windows */}
      <mesh position={[0, 6.4, 0]}>
        <cylinderGeometry args={[ROOM_RADIUS, ROOM_RADIUS, 7.6, 64, 1, true]} />
        <meshPhysicalMaterial
          color="#0a1c36"
          transparent
          opacity={0.26}
          roughness={0.07}
          metalness={0.15}
          side={THREE.DoubleSide}
          depthWrite={false}
        />
      </mesh>

      {/* 12 Acoustic Brushed-Metal Structural Wall Ribs */}
      {Array.from({ length: 12 }).map((_, i) => {
        const a = (i / 12) * Math.PI * 2;
        return (
          <mesh
            key={`rib-${i}`}
            position={[Math.cos(a) * (ROOM_RADIUS - 0.15), ROOM_HEIGHT / 2, Math.sin(a) * (ROOM_RADIUS - 0.15)]}
            rotation={[0, -a, 0]}
          >
            <boxGeometry args={[0.45, ROOM_HEIGHT, 0.4]} />
            <meshStandardMaterial color="#182334" roughness={0.34} metalness={0.72} />
          </mesh>
        );
      })}

      {/* Illuminated Circular Ceiling Structure with Concentric Halos & 12 Radial Spokes */}
      <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, ROOM_HEIGHT, 0]}>
        <circleGeometry args={[ROOM_RADIUS + 0.4, 64]} />
        <meshStandardMaterial color="#090f1a" roughness={0.5} metalness={0.3} />
      </mesh>
      {[4.6, 9.6, 15.2].map((r, i) => (
        <mesh key={`chalo-${i}`} rotation={[Math.PI / 2, 0, 0]} position={[0, ROOM_HEIGHT - 0.14 - i * 0.06, 0]}>
          <torusGeometry args={[r, i === 1 ? 0.16 : 0.1, 10, 64]} />
          <meshStandardMaterial
            color={i === 1 ? "#48DDF5" : "#3987FF"}
            emissive={i === 1 ? "#48DDF5" : "#3987FF"}
            emissiveIntensity={i === 1 ? 1.7 : 1.0}
          />
        </mesh>
      ))}
      {Array.from({ length: 12 }).map((_, i) => {
        const a = (i / 12) * Math.PI * 2;
        return (
          <mesh
            key={`spoke-${i}`}
            position={[Math.cos(a) * 11, ROOM_HEIGHT - 0.18, Math.sin(a) * 11]}
            rotation={[0, -a, 0]}
          >
            <boxGeometry args={[12.5, 0.12, 0.18]} />
            <meshStandardMaterial color="#1e2d44" emissive="#3987FF" emissiveIntensity={0.35} />
          </mesh>
        );
      })}

      {/* Distant Night Skyline Outside Windows (1 instanced draw call) */}
      <instancedMesh ref={skylineRef} args={[undefined, undefined, 32]}>
        <boxGeometry args={[1, 1, 1]} />
        <meshStandardMaterial color="#0b1424" emissive="#3987FF" emissiveIntensity={0.08} roughness={0.6} />
      </instancedMesh>

      {/* Ten Real Curved Architectural Display Walls (Zero Floating HTML Clutter!) */}
      {COMMAND_SCREENS.map((screen, idx) => {
        // Arrange 10 curved screens cleanly along a 290° panoramic arc (leaving South glass entry doors open)
        const startAngle = -Math.PI * 0.5 - Math.PI * 0.78;
        const angle = startAngle + (idx / (COMMAND_SCREENS.length - 1)) * (Math.PI * 1.56);
        const r = 17.8;
        const x = Math.cos(angle) * r;
        const z = Math.sin(angle) * r;
        const isSelected = activeModule === screen.id;
        return (
          <group
            key={screen.id}
            position={[x, 4.4, z]}
            rotation={[0, -angle - Math.PI / 2, 0]}
          >
            {/* Dark Brushed-Metal Architectural Screen Bezel */}
            <mesh position={[0, 0, -0.1]}>
              <boxGeometry args={[6.9, 3.65, 0.16]} />
              <meshStandardMaterial
                color={isSelected ? "#1d3b5c" : "#121b2b"}
                emissive={isSelected ? screen.accent : "#000000"}
                emissiveIntensity={isSelected ? 0.45 : 0}
                roughness={0.3}
                metalness={0.75}
              />
            </mesh>
            {/* High-Resolution Procedural Live Telemetry Display Surface */}
            <mesh
              onClick={(e) => {
                e.stopPropagation();
                onSelectModule(screen.id);
              }}
            >
              <planeGeometry args={[6.5, 3.25]} />
              <meshStandardMaterial
                map={screenTextures[idx]}
                emissiveMap={screenTextures[idx]}
                emissive="#ffffff"
                emissiveIntensity={isSelected ? 1.15 : 0.82}
                roughness={0.18}
                metalness={0.1}
              />
            </mesh>
            {/* Structural Floor Support Pylon */}
            <mesh position={[0, -3.1, -0.12]}>
              <boxGeometry args={[0.42, 2.6, 0.22]} />
              <meshStandardMaterial color="#182334" roughness={0.35} metalness={0.7} />
            </mesh>
          </group>
        );
      })}

      {/* Architectural Glass Double Entry Doors at South Wall (Click to Return to Sunlit HQ) */}
      <group
        position={[0, 2.2, ROOM_RADIUS - 0.5]}
        onClick={(e) => {
          e.stopPropagation();
          onReturnToHQ();
        }}
      >
        <mesh>
          <boxGeometry args={[5.8, 4.4, 0.25]} />
          <meshStandardMaterial color="#1a273b" roughness={0.3} metalness={0.75} />
        </mesh>
        <mesh position={[0, 0, -0.15]}>
          <planeGeometry args={[5.1, 3.9]} />
          <meshPhysicalMaterial color="#48DDF5" transparent opacity={0.22} roughness={0.08} />
        </mesh>
      </group>

      {/* Monumental Circular Executive Conference Ring Table & 12 Ergonomic Chairs */}
      <group position={[0, 0, 0]}>
        <mesh position={[0, 0.82, 0]} rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[8.4, 0.95, 12, 48]} />
          <meshStandardMaterial color="#152030" roughness={0.28} metalness={0.55} />
        </mesh>
        <mesh position={[0, 0.86, 0]} rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[7.45, 0.05, 8, 48]} />
          <meshBasicMaterial color="#48DDF5" />
        </mesh>
        {Array.from({ length: 12 }).map((_, i) => {
          const a = (i / 12) * Math.PI * 2;
          const r = 10.2;
          return (
            <group key={`chair-${i}`} position={[Math.cos(a) * r, 0.5, Math.sin(a) * r]} rotation={[0, -a - Math.PI / 2, 0]}>
              <mesh>
                <boxGeometry args={[0.62, 0.1, 0.58]} />
                <meshStandardMaterial color="#1f2937" roughness={0.68} />
              </mesh>
              <mesh position={[0, 0.44, 0.26]} rotation={[-0.1, 0, 0]}>
                <boxGeometry args={[0.56, 0.74, 0.09]} />
                <meshStandardMaterial color="#273449" roughness={0.62} />
              </mesh>
              <mesh position={[0, -0.25, 0]}>
                <cylinderGeometry args={[0.05, 0.05, 0.5, 8]} />
                <meshStandardMaterial color="#64748b" metalness={0.8} roughness={0.25} />
              </mesh>
            </group>
          );
        })}
      </group>

      {/* Central Pedestal & 3D Neural Network Core (12 Real Departments) */}
      <mesh position={[0, 0.48, 0]}>
        <cylinderGeometry args={[2.9, 3.4, 0.96, 32]} />
        <meshStandardMaterial color="#101722" roughness={0.26} metalness={0.68} />
      </mesh>
      <mesh ref={pulseRingRef} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.98, 0]}>
        <ringGeometry args={[2.4, 2.85, 48]} />
        <meshBasicMaterial color="#48DDF5" transparent opacity={0.85} />
      </mesh>

      <group ref={coreGroupRef}>
        <mesh position={[0, 3.8, 0]}>
          <icosahedronGeometry args={[1.15, 2]} />
          <meshStandardMaterial color="#48DDF5" emissive="#3987FF" emissiveIntensity={1.45} wireframe />
        </mesh>
        <mesh position={[0, 3.8, 0]}>
          <sphereGeometry args={[0.65, 24, 24]} />
          <meshStandardMaterial color="#e0f7ff" emissive="#48DDF5" emissiveIntensity={1.8} />
        </mesh>
        {deptNodes.map(({ dept, pos }) => {
          const isActive = (dept.active_count ?? 0) > 0;
          const nodeColor = isActive ? "#48DDF5" : dept.accent_color || "#3987FF";
          return (
            <group key={dept.id}>
              <Line
                points={[[0, 3.8, 0], pos]}
                color={isActive ? "#48DDF5" : "#3987FF"}
                lineWidth={isActive ? 2.2 : 1.1}
                transparent
                opacity={isActive ? 0.9 : 0.45}
              />
              <mesh
                position={pos}
                onClick={(e) => {
                  e.stopPropagation();
                  onSelectDepartment(dept);
                }}
              >
                <octahedronGeometry args={[isActive ? 0.42 : 0.28, 0]} />
                <meshStandardMaterial
                  color={nodeColor}
                  emissive={nodeColor}
                  emissiveIntensity={isActive ? 1.8 : 0.85}
                />
              </mesh>
            </group>
          );
        })}
      </group>
    </group>
  );
}
