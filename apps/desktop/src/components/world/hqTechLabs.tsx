import { useEffect, useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import { Html } from "@react-three/drei";
import * as THREE from "three";
import type { ActiveCompanyMeeting, CompanyDashboard } from "../../lib/api";
import { computeMeetingSeat } from "./hqFloorNavigation";
import { HQ_FLOOR_HEIGHT } from "./hqGeometry";

export interface HQTechLabsProps {
  animateEnvironment: boolean;
  reducedMotion: boolean;
  dashboard: CompanyDashboard | null;
  activeMeetings?: ActiveCompanyMeeting[];
  activeZone: string | null;
  onFocusZone: (zone: "ai_lab" | "robotics_lab" | "innovation" | "exec_boardroom" | "ops_center" | "security_soc" | "data_vault" | "design_studio" | "qa_lab" | "marketing_warroom" | "finance_terminal" | "hr_collab") => void;
}

/**
 * Twelve Specialized Department Technology Environments Integrated into NEURON's Real 11-Floor Structure:
 * - Floor 10 (Executive HQ): Panoramic Executive Boardroom + CEO Suite
 * - Floor 9 (Engineering): Robotics Prototype Lab + Server Infrastructure
 * - Floor 8 (AI Research): Neural Network Hologram Table + Model Training Viz
 * - Floor 7 (Data Engineering): Data Vault + ETL Pipeline Walls
 * - Floor 6 (Product & Design): Innovation Center + 3D Design Studio
 * - Floor 5 (Operations): Digital Operations Center + Live Monitoring
 * - Floor 4 (QA): Device Farm + Automated Test Infrastructure
 * - Floor 3 (Marketing & Sales): Campaign War Room + Analytics Walls
 * - Floor 2 (Finance): Bloomberg Terminal Suite + Financial Displays
 * - Floor 1 (HR & Support): Collaboration Pods + Training Center
 * - Floor 0 (Lobby): Reception + Digital Directory + Security
 */
export function HQTechLabs({
  animateEnvironment,
  reducedMotion,
  dashboard,
  activeMeetings = [],
  activeZone,
  onFocusZone,
}: HQTechLabsProps) {
  const aiHoloRef = useRef<THREE.Mesh>(null);
  const robotUpperRef = useRef<THREE.Group>(null);
  const robotForearmRef = useRef<THREE.Group>(null);
  const boardChairSeatRef = useRef<THREE.InstancedMesh>(null);
  const boardChairBackRef = useRef<THREE.InstancedMesh>(null);

  const execMeeting = useMemo(
    () => activeMeetings.find((m) => m.floor_number === 10 || m.room_type === "exec_boardroom") ?? null,
    [activeMeetings]
  );

  useEffect(() => {
    const dummy = new THREE.Object3D();
    for (let i = 0; i < 14; i++) {
      const seat = computeMeetingSeat(10, i, 14, "exec_boardroom");
      const localX = seat.x;
      const localZ = seat.z - 12.2;
      const sinY = Math.sin(seat.yaw);
      const cosY = Math.cos(seat.yaw);
      if (boardChairSeatRef.current && boardChairBackRef.current) {
        dummy.position.set(localX, 0.48, localZ);
        dummy.rotation.set(0, seat.yaw, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        boardChairSeatRef.current.setMatrixAt(i, dummy.matrix);

        dummy.position.set(localX - sinY * 0.3, 0.88, localZ - cosY * 0.3);
        dummy.rotation.set(-0.06, seat.yaw, 0);
        dummy.updateMatrix();
        boardChairBackRef.current.setMatrixAt(i, dummy.matrix);
      }
    }
    if (boardChairSeatRef.current) boardChairSeatRef.current.instanceMatrix.needsUpdate = true;
    if (boardChairBackRef.current) boardChairBackRef.current.instanceMatrix.needsUpdate = true;
  }, []);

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
        {/* Model Training Monitors */}
        {[-3.0, 3.0].map((dx, i) => (
          <mesh key={`aimon-${i}`} position={[dx, 1.2, 2.5]} rotation={[0, Math.PI, 0]}>
            <boxGeometry args={[2.0, 1.2, 0.08]} />
            <meshStandardMaterial color="#0a1528" emissive="#48DDF5" emissiveIntensity={0.5} roughness={0.15} />
          </mesh>
        ))}
        {/* GPU Cluster Racks */}
        {[-5.5, 5.5].map((dx, i) => (
          <group key={`gpu-${i}`} position={[dx, 0, 2.8]}>
            <mesh position={[0, 1.1, 0]}>
              <boxGeometry args={[1.2, 2.2, 0.8]} />
              <meshStandardMaterial color="#0f172a" roughness={0.25} metalness={0.8} />
            </mesh>
            <mesh position={[0, 1.3, 0.42]}>
              <planeGeometry args={[0.9, 1.8]} />
              <meshStandardMaterial color="#05121f" emissive="#38bdf8" emissiveIntensity={0.6} />
            </mesh>
          </group>
        ))}
        {activeZone === "ai_lab" && (
          <Html position={[0, 3.2, 0]} center>
            <div style={{ backgroundColor: "rgba(8, 11, 18, 0.94)" }} className="whitespace-nowrap rounded-md border border-cyan-400/60 px-2.5 py-1 font-mono text-[10px] font-semibold text-cyan-200 shadow-lg">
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
        {/* Engineering Server Racks */}
        {[-6.5, -4.5, 4.5, 6.5].map((dx, i) => (
          <group key={`engrack-${i}`} position={[dx, 0, -3]}>
            <mesh position={[0, 1.15, 0]}>
              <boxGeometry args={[1.0, 2.3, 0.9]} />
              <meshStandardMaterial color="#1e293b" roughness={0.3} metalness={0.75} />
            </mesh>
            <mesh position={[0, 1.3, 0.47]}>
              <planeGeometry args={[0.7, 1.4]} />
              <meshStandardMaterial color="#0a1520" emissive="#34d399" emissiveIntensity={0.45} />
            </mesh>
          </group>
        ))}
        {/* CAD Workstation Monitors */}
        {[-2.5, 2.5].map((dx, i) => (
          <mesh key={`cad-${i}`} position={[dx, 1.5, -2.8]} rotation={[0, Math.PI, 0]}>
            <boxGeometry args={[1.8, 1.0, 0.06]} />
            <meshStandardMaterial color="#0a1520" emissive="#fbbf24" emissiveIntensity={0.4} roughness={0.2} />
          </mesh>
        ))}
        {activeZone === "robotics_lab" && (
          <Html position={[0, 3.5, 0]} center>
            <div style={{ backgroundColor: "rgba(8, 11, 18, 0.94)" }} className="whitespace-nowrap rounded-md border border-amber-400/60 px-2.5 py-1 font-mono text-[10px] font-semibold text-amber-200 shadow-lg">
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
        {/* 3D Printers */}
        {[-2.5, 2.5].map((dx, i) => (
          <group key={`printer-${i}`} position={[dx, 0, 3]}>
            <mesh position={[0, 0.8, 0]}>
              <boxGeometry args={[1.0, 1.6, 0.8]} />
              <meshStandardMaterial color="#cbd5e1" roughness={0.35} metalness={0.5} />
            </mesh>
            <mesh position={[0, 1.5, 0]}>
              <cylinderGeometry args={[0.25, 0.25, 0.4, 16]} />
              <meshStandardMaterial color="#48DDF5" emissive="#48DDF5" emissiveIntensity={0.8} />
            </mesh>
          </group>
        ))}
        {/* Material Library Wall */}
        <mesh position={[0, 1.2, -2.5]}>
          <boxGeometry args={[4.0, 1.8, 0.1]} />
          <meshStandardMaterial color="#1e293b" roughness={0.4} metalness={0.3} />
        </mesh>
        {activeZone === "innovation" && (
          <Html position={[0, 3.5, 0]} center>
            <div style={{ backgroundColor: "rgba(8, 11, 18, 0.94)" }} className="whitespace-nowrap rounded-md border border-cyan-400/60 px-2.5 py-1 font-mono text-[10px] font-semibold text-cyan-200 shadow-lg">
              F6 · INNOVATION CENTER · PRODUCT &amp; UX STUDIO
            </div>
          </Html>
        )}
      </group>

      {/* D. EXECUTIVE HEADQUARTERS & GRAND BOARDROOM (Floor 10 — South Sky-Bridge Pavilion) */}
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
        {/* 14 Executive Leather Boardroom Chairs */}
        <instancedMesh ref={boardChairSeatRef} args={[undefined, undefined, 14]}>
          <boxGeometry args={[0.6, 0.09, 0.6]} />
          <meshStandardMaterial color="#1f2937" roughness={0.55} />
        </instancedMesh>
        <instancedMesh ref={boardChairBackRef} args={[undefined, undefined, 14]}>
          <boxGeometry args={[0.58, 0.78, 0.09]} />
          <meshStandardMaterial color="#111827" roughness={0.58} />
        </instancedMesh>
        {/* Executive Presentation Display */}
        <mesh position={[0, 2.0, -3.2]}>
          <boxGeometry args={[6.4, 2.2, 0.12]} />
          <meshStandardMaterial
            color="#0b1526"
            emissive={execMeeting ? "#34d399" : "#3987FF"}
            emissiveIntensity={execMeeting ? 0.75 : 0.35}
          />
        </mesh>
        {/* CEO Corner Suite Desk & Strategy Credenza (West Executive Overlook) */}
        <group position={[-17.5, 0, -1.8]} rotation={[0, 0.35, 0]}>
          <mesh position={[0, 0.78, 0]}>
            <boxGeometry args={[2.8, 0.09, 1.15]} />
            <meshStandardMaterial color="#8b5a34" roughness={0.36} metalness={0.12} />
          </mesh>
          <mesh position={[0, 0.39, 0]}>
            <boxGeometry args={[2.5, 0.76, 0.95]} />
            <meshStandardMaterial color="#1e293b" roughness={0.38} metalness={0.55} />
          </mesh>
          <mesh position={[0, 1.18, -0.25]}>
            <boxGeometry args={[1.35, 0.56, 0.05]} />
            <meshStandardMaterial color="#0f172a" emissive="#48DDF5" emissiveIntensity={0.55} />
          </mesh>
        </group>
        {/* CTO Suite (East Overlook) */}
        <group position={[17.5, 0, -1.8]} rotation={[0, -0.35, 0]}>
          <mesh position={[0, 0.78, 0]}>
            <boxGeometry args={[2.8, 0.09, 1.15]} />
            <meshStandardMaterial color="#8b5a34" roughness={0.36} metalness={0.12} />
          </mesh>
          <mesh position={[0, 0.39, 0]}>
            <boxGeometry args={[2.5, 0.76, 0.95]} />
            <meshStandardMaterial color="#1e293b" roughness={0.38} metalness={0.55} />
          </mesh>
          <mesh position={[0, 1.18, -0.25]}>
            <boxGeometry args={[1.35, 0.56, 0.05]} />
            <meshStandardMaterial color="#0f172a" emissive="#34d399" emissiveIntensity={0.55} />
          </mesh>
        </group>
        {/* Executive Art Pieces */}
        {[-1, 1].map((sx, i) => (
          <mesh key={`execart-${i}`} position={[sx * 8, 1.8, 2.5]} rotation={[0, Math.PI / 2, 0]}>
            <boxGeometry args={[2.0, 1.2, 0.05]} />
            <meshStandardMaterial color="#d6b376" roughness={0.25} metalness={0.8} emissive="#d6b376" emissiveIntensity={0.2} />
          </mesh>
        ))}
        {(activeZone === "exec_boardroom" || execMeeting) && (
          <Html position={[0, 2.9, 0]} center>
            <button
              type="button"
              onClick={() => onFocusZone("exec_boardroom")}
              style={{ backgroundColor: "rgba(6, 14, 24, 0.95)" }}
              className={`whitespace-nowrap rounded-md border px-2.5 py-1 font-mono text-[10px] font-semibold shadow-xl ${
                execMeeting
                  ? "border-emerald-400 text-emerald-200"
                  : "border-amber-400/70 text-amber-200"
              }`}
            >
              {execMeeting
                ? `● LIVE ALL-HANDS · F10 BOARDROOM · ${execMeeting.title} (${execMeeting.participant_ids.length} LEADS)`
                : "F10 · EXECUTIVE BOARDROOM · CEO & GOVERNANCE"}
            </button>
          </Html>
        )}
      </group>

      {/* E. DATA & STORAGE INFRASTRUCTURE VAULT (Floor 7 — North Spine) */}
      <group position={[0, 7 * HQ_FLOOR_HEIGHT + 0.28, -14.8]}>
        {/* Server Rack Row */}
        {[-5.0, -3.0, -1.0, 1.0, 3.0, 5.0].map((rx, idx) => (
          <group key={`rack-${idx}`} position={[rx, 0, 0]}>
            <mesh position={[0, 1.15, 0]}>
              <boxGeometry args={[1.1, 2.3, 1.05]} />
              <meshStandardMaterial color="#0f172a" roughness={0.28} metalness={0.72} />
            </mesh>
            <mesh position={[0, 1.35, 0.54]}>
              <planeGeometry args={[0.78, 1.4]} />
              <meshStandardMaterial
                color="#09192b"
                emissive={idx % 2 === 0 ? "#38bdf8" : "#a78bfa"}
                emissiveIntensity={0.48}
              />
            </mesh>
          </group>
        ))}
        {/* Data Pipeline Visualization Wall */}
        <mesh position={[0, 1.9, -2.5]} rotation={[0, 0, 0]}>
          <boxGeometry args={[8.0, 2.5, 0.12]} />
          <meshStandardMaterial color="#08121e" emissive="#a78bfa" emissiveIntensity={0.4} roughness={0.18} />
        </mesh>
        {/* Network Topology Display */}
        <mesh position={[0, 0.9, 2.5]} rotation={[0, Math.PI, 0]}>
          <boxGeometry args={[3.0, 1.5, 0.08]} />
          <meshStandardMaterial color="#08121e" emissive="#38bdf8" emissiveIntensity={0.5} roughness={0.2} />
        </mesh>
        {activeZone === "data_vault" && (
          <Html position={[0, 3.4, 0]} center>
            <div style={{ backgroundColor: "rgba(8, 11, 18, 0.94)" }} className="whitespace-nowrap rounded-md border border-violet-400/60 px-2.5 py-1 font-mono text-[10px] font-semibold text-violet-200 shadow-lg">
              F7 · DATA ENGINEERING VAULT · PIPELINES &amp; WAREHOUSE
            </div>
          </Html>
        )}
      </group>

      {/* F. DIGITAL OPERATIONS CENTER (Floor 5 — North Spine) */}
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
        {/* Incident Response Table */}
        <mesh position={[0, 0.75, 1.5]}>
          <cylinderGeometry args={[1.8, 1.8, 0.08, 24]} />
          <meshStandardMaterial color="#c89460" roughness={0.4} />
        </mesh>
        <mesh position={[0, 0.39, 1.5]}>
          <cylinderGeometry args={[0.3, 0.45, 0.7, 12]} />
          <meshStandardMaterial color="#cbd5e1" roughness={0.3} metalness={0.7} />
        </mesh>
        {/* Status LED Wall */}
        <mesh position={[0, 0.8, 3.5]} rotation={[0, Math.PI, 0]}>
          <boxGeometry args={[6.0, 0.6, 0.1]} />
          <meshStandardMaterial color="#05121f" emissive="#10b981" emissiveIntensity={0.8} />
        </mesh>
        {activeZone === "ops_center" && (
          <Html position={[0, 3.4, 0]} center>
            <div style={{ backgroundColor: "rgba(8, 11, 18, 0.94)" }} className="whitespace-nowrap rounded-md border border-emerald-400/60 px-2.5 py-1 font-mono text-[10px] font-semibold text-emerald-200 shadow-lg">
              F5 · DIGITAL OPS CENTER · LIVE: {dashboard?.employees?.total ?? 120} STAFF · {dashboard?.tasks?.completed ?? 0} TASKS DONE
            </div>
          </Html>
        )}
      </group>

      {/* G. CYBERSECURITY SOC (Floor 6 — Security Wing) */}
      <group position={[-22.5, 6 * HQ_FLOOR_HEIGHT + 0.28, -10.5]}>
        {/* Threat Map Wall */}
        {[-3.5, 0, 3.5].map((ox, i) => (
          <mesh key={i} position={[ox, 1.9, 0]}>
            <boxGeometry args={[3.0, 2.0, 0.12]} />
            <meshStandardMaterial
              color="#0d1525"
              emissive={i === 1 ? "#ef4444" : "#fbbf24"}
              emissiveIntensity={0.5}
              roughness={0.2}
            />
          </mesh>
        ))}
        {/* SOC Analyst Stations */}
        {[-4.0, -2.0, 0, 2.0, 4.0].map((dx, i) => (
          <group key={`soc-${i}`} position={[dx, 0, 2.5]} rotation={[0, Math.PI, 0]}>
            <mesh position={[0, 1.1, 0]}>
              <boxGeometry args={[1.6, 0.06, 0.8]} />
              <meshStandardMaterial color="#c89662" roughness={0.46} />
            </mesh>
            <mesh position={[0, 1.4, -0.2]}>
              <boxGeometry args={[1.4, 0.8, 0.05]} />
              <meshStandardMaterial color="#0a1520" emissive="#fbbf24" emissiveIntensity={0.6} roughness={0.15} />
            </mesh>
          </group>
        ))}
        {/* Red/Blue Team Arena */}
        <mesh position={[0, 0.02, -2]}>
          <boxGeometry args={[6.0, 0.04, 3.0]} />
          <meshStandardMaterial color="#1e293b" roughness={0.35} metalness={0.4} />
        </mesh>
        {activeZone === "security_soc" && (
          <Html position={[0, 3.2, 0]} center>
            <div style={{ backgroundColor: "rgba(8, 11, 18, 0.94)" }} className="whitespace-nowrap rounded-md border border-red-400/60 px-2.5 py-1 font-mono text-[10px] font-semibold text-red-200 shadow-lg">
              F6 · CYBERSECURITY SOC · THREAT INTEL &amp; INCIDENT RESPONSE
            </div>
          </Html>
        )}
      </group>

      {/* H. QA DEVICE FARM & TEST LAB (Floor 4 — West Wing) */}
      <group position={[-22.5, 4 * HQ_FLOOR_HEIGHT + 0.28, -10.5]}>
        {/* Mobile Device Racks */}
        {[-3.5, -1.5, 0.5, 2.5].map((dx, i) => (
          <group key={`qa-${i}`} position={[dx, 0, 0]}>
            <mesh position={[0, 1.2, 0]}>
              <boxGeometry args={[1.0, 2.4, 0.8]} />
              <meshStandardMaterial color="#1e293b" roughness={0.3} metalness={0.65} />
            </mesh>
            {[-0.3, 0.3].map((sx, j) => (
              <mesh key={j} position={[sx, 1.5, 0.4]}>
                <boxGeometry args={[0.5, 0.8, 0.1]} />
                <meshStandardMaterial color="#0f172a" emissive="#2dd4bf" emissiveIntensity={0.5} roughness={0.2} />
              </mesh>
            ))}
          </group>
        ))}
        {/* Automation Test Runners */}
        {[-2.5, 2.5].map((dx, i) => (
          <mesh key={`auto-${i}`} position={[dx, 1.3, 2.2]} rotation={[0, Math.PI, 0]}>
            <boxGeometry args={[2.0, 1.2, 0.08]} />
            <meshStandardMaterial color="#0a1520" emissive="#2dd4bf" emissiveIntensity={0.45} roughness={0.18} />
          </mesh>
        ))}
        {/* Bug Triage Board */}
        <mesh position={[0, 1.8, -2.5]}>
          <boxGeometry args={[4.5, 2.0, 0.12]} />
          <meshStandardMaterial color="#0d1525" emissive="#fbbf24" emissiveIntensity={0.4} roughness={0.22} />
        </mesh>
        {activeZone === "qa_lab" && (
          <Html position={[0, 3.2, 0]} center>
            <div style={{ backgroundColor: "rgba(8, 11, 18, 0.94)" }} className="whitespace-nowrap rounded-md border border-teal-400/60 px-2.5 py-1 font-mono text-[10px] font-semibold text-teal-200 shadow-lg">
              F4 · QA DEVICE FARM · AUTOMATED TEST INFRASTRUCTURE
            </div>
          </Html>
        )}
      </group>

      {/* I. MARKETING & SALES WAR ROOM (Floor 3 — East Wing) */}
      <group position={[22.5, 3 * HQ_FLOOR_HEIGHT + 0.28, -10.5]}>
        {/* Campaign Analytics Walls */}
        {[-3.5, 3.5].map((dx, i) => (
          <mesh key={i} position={[dx, 1.9, 0]}>
            <boxGeometry args={[3.5, 2.2, 0.12]} />
            <meshStandardMaterial color="#0d1525" emissive="#fb7185" emissiveIntensity={0.45} roughness={0.2} />
          </mesh>
        ))}
        {/* Strategy Table */}
        <mesh position={[0, 0.75, 1.5]}>
          <cylinderGeometry args={[1.6, 1.6, 0.08, 24]} />
          <meshStandardMaterial color="#c89460" roughness={0.42} />
        </mesh>
        <mesh position={[0, 0.39, 1.5]}>
          <cylinderGeometry args={[0.28, 0.42, 0.65, 12]} />
          <meshStandardMaterial color="#cbd5e1" roughness={0.3} metalness={0.7} />
        </mesh>
        {/* Creative Display Wall */}
        <mesh position={[0, 1.8, -2.5]}>
          <boxGeometry args={[5.0, 2.5, 0.1]} />
          <meshStandardMaterial color="#1e293b" roughness={0.35} metalness={0.25} />
        </mesh>
        {/* Live Metrics Ticker */}
        <mesh position={[0, 0.5, 3.5]} rotation={[0, Math.PI, 0]}>
          <boxGeometry args={[6.0, 0.5, 0.08]} />
          <meshStandardMaterial color="#05121f" emissive="#f472b6" emissiveIntensity={0.7} />
        </mesh>
        {activeZone === "marketing_warroom" && (
          <Html position={[0, 3.2, 0]} center>
            <div style={{ backgroundColor: "rgba(8, 11, 18, 0.94)" }} className="whitespace-nowrap rounded-md border border-rose-400/60 px-2.5 py-1 font-mono text-[10px] font-semibold text-rose-200 shadow-lg">
              F3 · MARKETING WAR ROOM · CAMPAIGN ANALYTICS &amp; GROWTH
            </div>
          </Html>
        )}
      </group>

      {/* J. FINANCE BLOOMBERG TERMINAL SUITE (Floor 2 — West Wing) */}
      <group position={[-22.5, 2 * HQ_FLOOR_HEIGHT + 0.28, -10.5]}>
        {/* Bloomberg Terminals */}
        {[-2.5, 0, 2.5].map((dx, i) => (
          <group key={`bbg-${i}`} position={[dx, 0, 0]} rotation={[0, Math.PI, 0]}>
            <mesh position={[0, 1.1, 0]}>
              <boxGeometry args={[1.8, 0.06, 1.0]} />
              <meshStandardMaterial color="#c89662" roughness={0.46} />
            </mesh>
            <mesh position={[0, 1.35, -0.25]}>
              <boxGeometry args={[1.6, 1.0, 0.05]} />
              <meshStandardMaterial color="#05121f" emissive="#3b82f6" emissiveIntensity={0.55} roughness={0.15} />
            </mesh>
            <mesh position={[0.75, 1.35, -0.3]}>
              <boxGeometry args={[0.5, 0.5, 0.05]} />
              <meshStandardMaterial color="#05121f" emissive="#fbbf24" emissiveIntensity={0.6} roughness={0.15} />
            </mesh>
          </group>
        ))}
        {/* Financial Data Wall */}
        <mesh position={[0, 1.9, -2.5]}>
          <boxGeometry args={[5.5, 2.2, 0.12]} />
          <meshStandardMaterial color="#08121e" emissive="#3b82f6" emissiveIntensity={0.45} roughness={0.2} />
        </mesh>
        {/* Trading Desk */}
        <mesh position={[0, 0.75, 1.8]}>
          <boxGeometry args={[4.0, 0.08, 1.6]} />
          <meshStandardMaterial color="#4b3621" roughness={0.38} metalness={0.1} />
        </mesh>
        {activeZone === "finance_terminal" && (
          <Html position={[0, 3.2, 0]} center>
            <div style={{ backgroundColor: "rgba(8, 11, 18, 0.94)" }} className="whitespace-nowrap rounded-md border border-blue-400/60 px-2.5 py-1 font-mono text-[10px] font-semibold text-blue-200 shadow-lg">
              F2 · FINANCE SUITE · BLOOMBERG TERMINALS &amp; RISK MODELS
            </div>
          </Html>
        )}
      </group>

      {/* K. HR & SUPPORT COLLABORATION CENTER (Floor 1 — East Wing) */}
      <group position={[22.5, 1 * HQ_FLOOR_HEIGHT + 0.28, -10.5]}>
        {/* Collaboration Pods */}
        {[-3.0, 3.0].map((dx, i) => (
          <group key={`pod-${i}`} position={[dx, 0, 0]}>
            <mesh position={[0, 0.4, 0]}>
              <cylinderGeometry args={[2.0, 2.0, 0.06, 24]} />
              <meshStandardMaterial color="#c89460" roughness={0.4} />
            </mesh>
            <mesh position={[0, 0.23, 0]}>
              <cylinderGeometry args={[0.35, 0.5, 0.46, 12]} />
              <meshStandardMaterial color="#1e293b" roughness={0.4} metalness={0.5} />
            </mesh>
            {[-1.2, 0, 1.2].map((sx, j) => (
              <mesh key={j} position={[sx, 0.5, 0]}>
                <boxGeometry args={[0.5, 0.6, 0.5]} />
                <meshStandardMaterial color="#334155" roughness={0.75} />
              </mesh>
            ))}
            <mesh position={[0, 1.0, 0]}>
              <cylinderGeometry args={[0.1, 0.1, 1.0, 8]} />
              <meshStandardMaterial color="#22d3ee" emissive="#22d3ee" emissiveIntensity={0.6} />
            </mesh>
          </group>
        ))}
        {/* Training Screen */}
        <mesh position={[0, 1.9, -2.5]}>
          <boxGeometry args={[4.0, 2.2, 0.12]} />
          <meshStandardMaterial color="#0d1525" emissive="#22d3ee" emissiveIntensity={0.4} roughness={0.22} />
        </mesh>
        {/* Wellness / Quiet Zone */}
        <mesh position={[0, 0.02, 2.5]}>
          <boxGeometry args={[5.0, 0.04, 3.0]} />
          <meshStandardMaterial color="#0f172a" emissive="#22d3ee" emissiveIntensity={0.15} roughness={0.3} />
        </mesh>
        {activeZone === "hr_collab" && (
          <Html position={[0, 3.2, 0]} center>
            <div style={{ backgroundColor: "rgba(8, 11, 18, 0.94)" }} className="whitespace-nowrap rounded-md border border-cyan-400/60 px-2.5 py-1 font-mono text-[10px] font-semibold text-cyan-200 shadow-lg">
              F1 · HR &amp; SUPPORT · COLLABORATION &amp; WELLNESS CENTER
            </div>
          </Html>
        )}
      </group>

      {/* L. LOBBY RECEPTION & SECURITY (Floor 0 — Ground) */}
      <group position={[0, 0.28, 12.5]}>
        {/* Reception Desk */}
        <mesh position={[0, 0.55, 0]}>
          <boxGeometry args={[3.5, 1.1, 1.2]} />
          <meshStandardMaterial color="#8b5a34" roughness={0.38} metalness={0.1} />
        </mesh>
        <mesh position={[0, 1.15, -0.3]}>
          <boxGeometry args={[2.8, 0.6, 0.08]} />
          <meshStandardMaterial color="#0f172a" emissive="#48DDF5" emissiveIntensity={0.45} roughness={0.2} />
        </mesh>
        {/* NEURON Logo Wall */}
        <mesh position={[0, 2.2, -3.5]}>
          <boxGeometry args={[4.0, 2.0, 0.1]} />
          <meshStandardMaterial color="#0a1520" emissive="#48DDF5" emissiveIntensity={0.6} roughness={0.15} />
        </mesh>
        {/* Seating Area */}
        {[-2.5, 2.5].map((dx, i) => (
          <group key={`lobbyseat-${i}`} position={[dx, 0, -1.5]}>
            <mesh position={[0, 0.3, 0]}>
              <boxGeometry args={[1.2, 0.4, 0.8]} />
              <meshStandardMaterial color="#1e293b" roughness={0.65} metalness={0.1} />
            </mesh>
            <mesh position={[0, 0.6, -0.2]}>
              <boxGeometry args={[1.0, 0.5, 0.05]} />
              <meshStandardMaterial color="#334155" roughness={0.7} />
            </mesh>
          </group>
        ))}
        {/* Digital Directory Totem */}
        <mesh position={[-5.5, 1.15, 0]}>
          <boxGeometry args={[0.6, 2.3, 0.12]} />
          <meshStandardMaterial color="#0f172a" roughness={0.25} metalness={0.7} />
        </mesh>
        <mesh position={[-5.5, 1.22, 0.07]}>
          <planeGeometry args={[0.45, 1.7]} />
          <meshStandardMaterial color="#0c2238" emissive="#38bdf8" emissiveIntensity={0.55} />
        </mesh>
      </group>
    </group>
  );
}