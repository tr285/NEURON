import { useRef } from "react";
import { useFrame } from "@react-three/fiber";
import { Html } from "@react-three/drei";
import * as THREE from "three";
import type { CompanyDashboard } from "../../lib/api";
import { HQ_FLOOR_HEIGHT } from "./hqGeometry";

export interface HQTechLabsProps {
  animateEnvironment: boolean;
  reducedMotion: boolean;
  dashboard: CompanyDashboard | null;
  activeZone: string | null;
  onFocusZone: (zone: "ai_lab" | "robotics_lab" | "innovation" | "exec_boardroom" | "ops_center") => void;
}

/**
 * Five Specialized Futuristic Technology Environments Integrated into NEURON's Real 11-Floor Structure:
 * - Floor 8 (AI Research): Interactive neural-network hologram table + data visualization walls
 * - Floor 9 (Engineering East): Prototype articulated robotic arm workbench (explicitly visual prototype)
 * - Floor 6 (Product & Design): Open Innovation Center with presentation screen & interactive table
 * - Floor 10 (Executive HQ): Panoramic Executive Boardroom with monumental oak table & chairs
 * - Floor 5 (Operations): Digital Operations Center with live backend status wall
 */
export function HQTechLabs({
  animateEnvironment,
  reducedMotion,
  dashboard,
  activeZone,
  onFocusZone,
}: HQTechLabsProps) {
  const aiHoloRef = useRef<THREE.Mesh>(null);
  const robotUpperRef = useRef<THREE.Group>(null);
  const robotForearmRef = useRef<THREE.Group>(null);

  useFrame((state, delta) => {
    if (!animateEnvironment || reducedMotion) return;
    const t = state.clock.elapsedTime;
    const dt = Math.min(delta, 0.05);

    if (aiHoloRef.current) {
      aiHoloRef.current.rotation.y += dt * 0.45;
    }
    if (robotUpperRef.current && robotForearmRef.current) {
      robotUpperRef.current.rotation.y = Math.sin(t * 0.55) * 0.65;
      robotForearmRef.current.rotation.z = -0.35 + Math.sin(t * 0.85) * 0.25;
    }
  });

  const yOps = 5 * HQ_FLOOR_HEIGHT + 0.28;
  const yInnov = 6 * HQ_FLOOR_HEIGHT + 0.28;
  const yAi = 8 * HQ_FLOOR_HEIGHT + 0.28;
  const yRobot = 9 * HQ_FLOOR_HEIGHT + 0.28;
  const yExec = 10 * HQ_FLOOR_HEIGHT + 0.28;

  return (
    <group>
      {/* A. AI RESEARCH LABORATORY (Floor 8 — North Spine) */}
      <group position={[0, yAi, -14.2]}>
        {/* Interactive Neural Table */}
        <mesh position={[0, 0.45, 0]}>
          <cylinderGeometry args={[2.2, 2.5, 0.9, 24]} />
          <meshStandardMaterial color="#172230" roughness={0.3} metalness={0.65} />
        </mesh>
        <mesh ref={aiHoloRef} position={[0, 1.75, 0]}>
          <icosahedronGeometry args={[0.82, 1]} />
          <meshStandardMaterial color="#48DDF5" emissive="#3987FF" emissiveIntensity={1.2} wireframe />
        </mesh>
        {/* Twin Data Visualization Walls */}
        {[-4.2, 4.2].map((dx, i) => (
          <mesh key={i} position={[dx, 1.9, -2.4]}>
            <boxGeometry args={[3.4, 2.2, 0.12]} />
            <meshStandardMaterial color="#0f1d33" emissive="#3987FF" emissiveIntensity={0.42} roughness={0.2} />
          </mesh>
        ))}
        {activeZone === "ai_lab" && (
          <Html position={[0, 3.2, 0]} center distanceFactor={36}>
            <div className="rounded-md border border-cyan-400/50 bg-[#080B12]/90 px-2.5 py-1 font-mono text-[10px] text-cyan-200">
              F8 · AI RESEARCH LAB · HUGGING FACE &amp; MODEL ROUTING
            </div>
          </Html>
        )}
      </group>

      {/* B. ROBOTICS LABORATORY (Floor 9 — East Wing Prototype Zone) */}
      <group position={[22.5, yRobot, 10.5]}>
        {/* Precision Test Workbench */}
        <mesh position={[0, 0.45, 0]}>
          <boxGeometry args={[4.4, 0.9, 2.6]} />
          <meshStandardMaterial color="#cbd5e1" roughness={0.35} metalness={0.55} />
        </mesh>
        {/* Articulated Prototype Robotic Arm */}
        <group position={[0, 0.92, 0]}>
          <mesh position={[0, 0.2, 0]}>
            <cylinderGeometry args={[0.38, 0.48, 0.4, 16]} />
            <meshStandardMaterial color="#334155" roughness={0.35} metalness={0.75} />
          </mesh>
          <group ref={robotUpperRef} position={[0, 0.4, 0]}>
            <mesh position={[0, 0.65, 0]} rotation={[0, 0, 0.25]}>
              <boxGeometry args={[0.24, 1.35, 0.24]} />
              <meshStandardMaterial color="#f59e0b" roughness={0.35} metalness={0.45} />
            </mesh>
            <group ref={robotForearmRef} position={[-0.28, 1.25, 0]}>
              <mesh position={[0.45, 0.25, 0]} rotation={[0, 0, -1.1]}>
                <boxGeometry args={[0.18, 1.15, 0.18]} />
                <meshStandardMaterial color="#e2e8f0" roughness={0.3} metalness={0.7} />
              </mesh>
              <mesh position={[0.98, 0.48, 0]}>
                <sphereGeometry args={[0.12, 10, 10]} />
                <meshStandardMaterial color="#48DDF5" emissive="#48DDF5" emissiveIntensity={1.1} />
              </mesh>
            </group>
          </group>
        </group>
        {/* Safety Glass Enclosure */}
        <mesh position={[0, 1.8, 0]}>
          <boxGeometry args={[6.4, 3.6, 4.8]} />
          <meshPhysicalMaterial color="#e6f5ff" transparent opacity={0.14} roughness={0.05} depthWrite={false} />
        </mesh>
        {activeZone === "robotics_lab" && (
          <Html position={[0, 3.5, 0]} center distanceFactor={36}>
            <div className="rounded-md border border-amber-400/50 bg-[#080B12]/90 px-2.5 py-1 font-mono text-[10px] text-amber-200">
              F9 · ROBOTICS PROTOTYPE LAB (SIMULATED ARM)
            </div>
          </Html>
        )}
      </group>

      {/* C. INNOVATION CENTER (Floor 6 — West Wing) */}
      <group position={[-22.5, yInnov, 10.5]}>
        {/* Interactive Presentation Wall */}
        <mesh position={[-3.2, 1.9, 0]} rotation={[0, Math.PI / 2, 0]}>
          <boxGeometry args={[5.4, 2.6, 0.14]} />
          <meshStandardMaterial color="#101c30" emissive="#48DDF5" emissiveIntensity={0.32} roughness={0.22} />
        </mesh>
        {/* Collaborative Oval Brainstorming Table */}
        <mesh position={[0.4, 0.78, 0]} scale={[1.1, 1, 1.6]}>
          <cylinderGeometry args={[1.5, 1.5, 0.09, 24]} />
          <meshStandardMaterial color="#c89460" roughness={0.45} />
        </mesh>
        <mesh position={[0.4, 0.39, 0]}>
          <cylinderGeometry args={[0.32, 0.5, 0.76, 12]} />
          <meshStandardMaterial color="#cbd5e1" roughness={0.3} metalness={0.7} />
        </mesh>
        {activeZone === "innovation" && (
          <Html position={[0, 3.5, 0]} center distanceFactor={36}>
            <div className="rounded-md border border-cyan-400/50 bg-[#080B12]/90 px-2.5 py-1 font-mono text-[10px] text-cyan-200">
              F6 · INNOVATION CENTER · PRODUCT &amp; UX STUDIO
            </div>
          </Html>
        )}
      </group>

      {/* D. EXECUTIVE BOARDROOM (Floor 10 — South Sky-Bridge Pavilion) */}
      <group position={[0, yExec, 12.2]}>
        {/* Monumental Oak & Stone Executive Table */}
        <mesh position={[0, 0.82, 0]}>
          <boxGeometry args={[9.4, 0.1, 3.0]} />
          <meshStandardMaterial color="#b98452" roughness={0.42} metalness={0.08} />
        </mesh>
        {[-3.2, 3.2].map((px, i) => (
          <mesh key={i} position={[px, 0.4, 0]}>
            <boxGeometry args={[0.7, 0.8, 1.8]} />
            <meshStandardMaterial color="#1e293b" roughness={0.4} metalness={0.5} />
          </mesh>
        ))}
        {/* Executive Presentation Display */}
        <mesh position={[0, 2.0, -3.2]}>
          <boxGeometry args={[6.4, 2.2, 0.12]} />
          <meshStandardMaterial color="#0b1526" emissive="#3987FF" emissiveIntensity={0.35} />
        </mesh>
        {activeZone === "exec_boardroom" && (
          <Html position={[0, 3.5, 0]} center distanceFactor={40}>
            <button
              type="button"
              onClick={() => onFocusZone("exec_boardroom")}
              className="rounded-md border border-amber-400/60 bg-[#080B12]/92 px-2.5 py-1 font-mono text-[10px] text-amber-200"
            >
              F10 · EXECUTIVE BOARDROOM · CEO &amp; GOVERNANCE
            </button>
          </Html>
        )}
      </group>

      {/* E. DIGITAL OPERATIONS CENTER (Floor 5 — North Spine) */}
      <group position={[0, yOps, -14.2]}>
        {/* Curved Multi-Screen Infrastructure Monitoring Wall */}
        {[-4.0, 0, 4.0].map((ox, i) => (
          <mesh key={i} position={[ox, 1.95, -2.2]} rotation={[0, i === 0 ? 0.18 : i === 2 ? -0.18 : 0, 0]}>
            <boxGeometry args={[3.5, 2.3, 0.12]} />
            <meshStandardMaterial
              color="#0d1a2d"
              emissive={i === 1 ? "#48DDF5" : "#3987FF"}
              emissiveIntensity={0.45}
              roughness={0.2}
            />
          </mesh>
        ))}
        {activeZone === "ops_center" && (
          <Html position={[0, 3.4, 0]} center distanceFactor={36}>
            <div className="rounded-md border border-emerald-400/50 bg-[#080B12]/92 px-2.5 py-1 font-mono text-[10px] text-emerald-200">
              F5 · DIGITAL OPS CENTER · LIVE: {dashboard?.employees?.total ?? 120} STAFF · {dashboard?.tasks?.completed ?? 0} TASKS DONE
            </div>
          </Html>
        )}
      </group>
    </group>
  );
}
