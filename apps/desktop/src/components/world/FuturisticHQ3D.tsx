import { useEffect, useMemo, useRef } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import { Html } from "@react-three/drei";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import * as THREE from "three";
import type { CompanyEmployee, CompanyFloor } from "../../lib/api";
import type { WorldQuality } from "./AgentCharacter3D";
import {
  buildOrganicFloorGeometry,
  computeWorkstationTransform,
  HQ_FLOOR_HEIGHT,
  HQ_TOTAL_FLOORS,
} from "./hqGeometry";
import { HQOfficeFurnishing } from "./hqOfficeFurnishing";

export type HQCameraPreset = "hq_overview" | "atrium" | "floor" | "employee";

export interface FuturisticHQ3DProps {
  quality: WorldQuality | "ultra";
  timeOfDay: number;
  animateEnvironment: boolean;
  reducedMotion: boolean;
  cutaway: boolean;
  activeFloor: number;
  cameraPreset: HQCameraPreset;
  cameraTransitionNonce: number;
  controlsRef: React.RefObject<OrbitControlsImpl | null>;
  floors: CompanyFloor[];
  employees: CompanyEmployee[];
  selectedEmployee: CompanyEmployee | null;
  onSelectFloor: (floorNumber: number) => void;
  onEnterFloor: (floorNumber: number) => void;
  onSelectEmployee: (emp: CompanyEmployee) => void;
  onOpenCommandCenter: () => void;
}

/**
 * Bright Daylight / Twilight Architectural Sky Dome (eliminates any empty black void).
 */
function ArchitecturalSkyDome({ isNight }: { isNight: boolean }) {
  const skyTexture = useMemo(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 32;
    canvas.height = 256;
    const ctx = canvas.getContext("2d");
    if (ctx) {
      const grad = ctx.createLinearGradient(0, 0, 0, 256);
      if (isNight) {
        grad.addColorStop(0.0, "#0b1426");
        grad.addColorStop(0.45, "#152542");
        grad.addColorStop(0.72, "#1f3456");
        grad.addColorStop(1.0, "#111b2e");
      } else {
        grad.addColorStop(0.0, "#6fb3e8");
        grad.addColorStop(0.38, "#b7dcf8");
        grad.addColorStop(0.62, "#eef6fc");
        grad.addColorStop(0.76, "#e4ecf2");
        grad.addColorStop(1.0, "#cdd8df");
      }
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, 32, 256);
    }
    const tex = new THREE.CanvasTexture(canvas);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }, [isNight]);

  useEffect(() => () => skyTexture.dispose(), [skyTexture]);

  return (
    <mesh scale={[-1, 1, 1]}>
      <sphereGeometry args={[230, 32, 24]} />
      <meshBasicMaterial map={skyTexture} side={THREE.BackSide} depthWrite={false} fog={false} />
    </mesh>
  );
}

/**
 * One-shot smooth camera preset transitioner that automatically hands control back
 * to OrbitControls so users can freely rotate, zoom, and pan without fighting the camera.
 */
function HQCameraTransitioner({
  preset,
  nonce,
  activeFloor,
  selectedEmployee,
  employees,
  reducedMotion,
  controlsRef,
}: {
  preset: HQCameraPreset;
  nonce: number;
  activeFloor: number;
  selectedEmployee: CompanyEmployee | null;
  employees: CompanyEmployee[];
  reducedMotion: boolean;
  controlsRef: React.RefObject<OrbitControlsImpl | null>;
}) {
  const { camera } = useThree();
  const desiredPos = useRef(new THREE.Vector3(44, 29, 58));
  const desiredTarget = useRef(new THREE.Vector3(0, 22, 0));
  const transitioning = useRef(true);

  useEffect(() => {
    const floorY = activeFloor * HQ_FLOOR_HEIGHT + 2.2;
    if (preset === "hq_overview") {
      desiredPos.current.set(44, 29, 58);
      desiredTarget.current.set(0, 22, 0);
    } else if (preset === "atrium") {
      desiredPos.current.set(0, 14, 34);
      desiredTarget.current.set(0, 23, -4);
    } else if (preset === "floor") {
      desiredPos.current.set(22, floorY + 7.5, 36);
      desiredTarget.current.set(0, floorY, 0);
    } else if (preset === "employee" && selectedEmployee) {
      const sameFloor = employees.filter((e) => e.floor_number === selectedEmployee.floor_number);
      const idx = Math.max(
        0,
        sameFloor.findIndex((e) => e.id === selectedEmployee.id)
      );
      const tf = computeWorkstationTransform(selectedEmployee.floor_number, idx, sameFloor.length);
      desiredTarget.current.set(tf.x, tf.y + 1.0, tf.z);
      desiredPos.current.set(tf.x * 1.45 + 4, tf.y + 4.8, tf.z * 1.45 + 6);
    }
    transitioning.current = true;
  }, [preset, nonce, activeFloor, selectedEmployee, employees]);

  useFrame((_, delta) => {
    if (!transitioning.current) return;
    const t = reducedMotion ? 1 : Math.min(1, delta * 3.8);
    camera.position.lerp(desiredPos.current, t);
    if (controlsRef.current) {
      controlsRef.current.target.lerp(desiredTarget.current, t);
      controlsRef.current.update();
    }
    if (
      camera.position.distanceTo(desiredPos.current) < 0.25 &&
      (!controlsRef.current || controlsRef.current.target.distanceTo(desiredTarget.current) < 0.25)
    ) {
      transitioning.current = false;
    }
  });

  return null;
}

/**
 * NEURON TITAN X — Redesigned Bright Futuristic 11-Floor Organic Curved-Atrium Headquarters.
 */
export function FuturisticHQ3D({
  quality,
  timeOfDay,
  animateEnvironment,
  reducedMotion,
  cutaway,
  activeFloor,
  cameraPreset,
  cameraTransitionNonce,
  controlsRef,
  floors,
  employees,
  selectedEmployee,
  onSelectFloor,
  onEnterFloor,
  onSelectEmployee,
  onOpenCommandCenter,
}: FuturisticHQ3DProps) {
  const elevatorLeftRef = useRef<THREE.Group>(null);
  const elevatorRightRef = useRef<THREE.Group>(null);
  const frontGlassRef = useRef<THREE.Mesh>(null);
  const foliageRef = useRef<THREE.Group>(null);

  const isNight = timeOfDay < 0.26 || timeOfDay > 0.85;
  const castShadow = quality !== "low";
  const roofY = HQ_TOTAL_FLOORS * HQ_FLOOR_HEIGHT;

  // Build unique sculptural organic geometries for every single floor (0..10)
  const floorGeometries = useMemo(
    () => Array.from({ length: HQ_TOTAL_FLOORS }, (_, idx) => buildOrganicFloorGeometry(idx)),
    []
  );

  useEffect(() => {
    return () => {
      for (const fg of floorGeometries) {
        fg.slabGeo.dispose();
        fg.woodSoffitGeo.dispose();
        fg.balustradeGeo.dispose();
        fg.facadeRibbonGeo.dispose();
      }
    };
  }, [floorGeometries]);

  const floorByNum = useMemo(() => {
    const m = new Map<number, CompanyFloor>();
    for (const f of floors) m.set(f.floor_number, f);
    return m;
  }, [floors]);

  // Landscaped campus trees (lush multi-tier canopies around the sunlit park)
  const campusTrees = useMemo<Array<[number, number, number, number]>>(
    () => [
      [-38, 0, 22, 1.35],
      [-31, 0, 32, 1.15],
      [-18, 0, 38, 1.2],
      [18, 0, 38, 1.25],
      [31, 0, 32, 1.1],
      [38, 0, 22, 1.3],
      [-44, 0, 4, 1.4],
      [44, 0, 4, 1.35],
      [-40, 0, -18, 1.25],
      [40, 0, -18, 1.3],
      [-24, 0, -34, 1.2],
      [24, 0, -34, 1.25],
    ],
    []
  );

  // Indoor atrium multi-trunk trees on Ground Floor
  const atriumTrees = useMemo<Array<[number, number, number, number]>>(
    () => [
      [-7.2, 0.5, 2.5, 1.2],
      [7.2, 0.5, 2.5, 1.25],
      [-5.8, 0.5, -4.4, 1.1],
      [5.8, 0.5, -4.4, 1.15],
      [0, 0.5, -5.8, 1.45],
    ],
    []
  );

  // Subtle distant sunlit architectural campus skyline (prevents floating-in-void look)
  const distantCampus = useMemo(() => {
    const buildings: Array<{ pos: [number, number, number]; size: [number, number, number] }> = [];
    for (let i = 0; i < 22; i++) {
      const a = (i / 22) * Math.PI * 2 + 0.14;
      const dist = 108 + (i % 3) * 22;
      const h = 12 + ((i * 13) % 26);
      const w = 10 + (i % 4) * 5;
      const d = 10 + ((i + 2) % 3) * 4;
      buildings.push({ pos: [Math.cos(a) * dist, h / 2 - 0.5, Math.sin(a) * dist], size: [w, h, d] });
    }
    return buildings;
  }, []);

  useFrame((state, delta) => {
    const dt = Math.min(delta, 0.05);
    if (frontGlassRef.current) {
      const targetOpacity = cutaway ? 0.0 : isNight ? 0.24 : 0.16;
      const mat = frontGlassRef.current.material as THREE.MeshPhysicalMaterial;
      mat.opacity = THREE.MathUtils.lerp(mat.opacity, targetOpacity, reducedMotion ? 1 : dt * 5);
      frontGlassRef.current.visible = mat.opacity > 0.01;
    }

    if (!animateEnvironment || reducedMotion) return;
    const t = state.clock.elapsedTime;
    if (elevatorLeftRef.current) {
      elevatorLeftRef.current.position.y = 2.4 + ((Math.sin(t * 0.24) + 1) * 0.5) * (10 * HQ_FLOOR_HEIGHT - 2);
    }
    if (elevatorRightRef.current) {
      elevatorRightRef.current.position.y = 2.4 + ((Math.cos(t * 0.19 + 1.1) + 1) * 0.5) * (10 * HQ_FLOOR_HEIGHT - 2);
    }
    if (foliageRef.current) {
      foliageRef.current.children.forEach((child, idx) => {
        child.rotation.z = Math.sin(t * 0.85 + idx * 0.9) * 0.014;
      });
    }
  });

  return (
    <group>
      {/* Smooth 6-Viewpoint Camera Controller */}
      <HQCameraTransitioner
        preset={cameraPreset}
        nonce={cameraTransitionNonce}
        activeFloor={activeFloor}
        selectedEmployee={selectedEmployee}
        employees={employees}
        reducedMotion={reducedMotion}
        controlsRef={controlsRef}
      />

      {/* Bright Sunlit Sky Dome */}
      <ArchitecturalSkyDome isNight={isNight} />

      {/* Warm Natural Sunlight & Skylight Illumination */}
      <directionalLight
        position={[48, 86, 52]}
        intensity={isNight ? 0.65 : 1.75}
        color={isNight ? "#93c5fd" : "#fff9ed"}
        castShadow={castShadow}
        shadow-mapSize-width={quality === "high" || quality === "ultra" ? 2048 : 1024}
        shadow-mapSize-height={quality === "high" || quality === "ultra" ? 2048 : 1024}
        shadow-camera-left={-55}
        shadow-camera-right={55}
        shadow-camera-top={65}
        shadow-camera-bottom={-35}
        shadow-camera-near={10}
        shadow-camera-far={220}
        shadow-bias={-0.0003}
      />
      {/* Warm Atrium Skylight Bounce */}
      <pointLight position={[0, roofY - 2, 0]} intensity={isNight ? 1.8 : 2.4} color="#fff3dc" distance={85} />
      <pointLight position={[0, 12, 6]} intensity={isNight ? 1.0 : 1.2} color="#fef3c7" distance={55} />

      {/* Landscaped Campus Park Ground (Lush Grass + Limestone Plaza + Walkways) */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.06, 0]} receiveShadow={castShadow}>
        <circleGeometry args={[220, 64]} />
        <meshStandardMaterial color={isNight ? "#12211a" : "#6c9e64"} roughness={0.95} metalness={0.0} />
      </mesh>
      {/* Sculpted Warm Limestone Corporate Plaza */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, 4]} receiveShadow={castShadow}>
        <circleGeometry args={[42, 64]} />
        <meshStandardMaterial color={isNight ? "#243040" : "#ece7de"} roughness={0.76} metalness={0.04} />
      </mesh>
      {/* Grand Entry Promenade Walkway */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.0, 46]} receiveShadow={castShadow}>
        <planeGeometry args={[12, 48]} />
        <meshStandardMaterial color={isNight ? "#1e293b" : "#e2dcd1"} roughness={0.78} />
      </mesh>
      {/* Twin Serene Architectural Reflecting Pools */}
      {[-15.5, 15.5].map((px, i) => (
        <mesh key={`pool-${i}`} rotation={[-Math.PI / 2, 0, 0]} position={[px, 0.02, 31]}>
          <planeGeometry args={[14, 7.5]} />
          <meshPhysicalMaterial
            color={isNight ? "#0f2e4a" : "#7ec8e3"}
            roughness={0.08}
            metalness={0.18}
            clearcoat={0.95}
          />
        </mesh>
      ))}

      {/* Distant Architectural Campus Skyline */}
      {distantCampus.map((b, i) => (
        <mesh key={`dist-${i}`} position={b.pos}>
          <boxGeometry args={b.size} />
          <meshStandardMaterial
            color={isNight ? "#162033" : "#dce5ef"}
            roughness={0.65}
            metalness={0.12}
          />
        </mesh>
      ))}

      {/* Eleven Organic Sculptural Curved Floors with Open Grand Central Atrium */}
      {floorGeometries.map((fg, fl) => {
        const y = fl * HQ_FLOOR_HEIGHT;
        const isSelected = fl === activeFloor;
        const info = floorByNum.get(fl);
        const accent = info?.accent_color ?? (fl === 10 ? "#F2A65A" : "#48DDF5");
        return (
          <group key={fl} position={[0, y, 0]}>
            {/* White Architectural Concrete Sculpted Slab */}
            <mesh
              geometry={fg.slabGeo}
              position={[0, 0.46, 0]}
              castShadow={castShadow}
              receiveShadow={castShadow}
              onClick={(e) => {
                e.stopPropagation();
                onSelectFloor(fl);
              }}
              onDoubleClick={(e) => {
                e.stopPropagation();
                onEnterFloor(fl);
              }}
            >
              <meshStandardMaterial
                color={isSelected ? "#ffffff" : isNight ? "#d8e0ea" : "#f7f8fa"}
                roughness={0.32}
                metalness={0.05}
                emissive={isSelected ? accent : "#000000"}
                emissiveIntensity={isSelected ? 0.12 : 0}
              />
            </mesh>

            {/* Warm Natural Oak-Wood Balcony Soffit Accent */}
            {fl > 0 && (
              <mesh geometry={fg.woodSoffitGeo} position={[0, -0.02, 0]}>
                <meshStandardMaterial color="#c48f5c" roughness={0.58} metalness={0.04} />
              </mesh>
            )}

            {/* Clear Architectural Glass Atrium Balustrade */}
            {fl > 0 && (
              <mesh geometry={fg.balustradeGeo} position={[0, 1.08, 0]}>
                <meshPhysicalMaterial
                  color="#e0f4ff"
                  transparent
                  opacity={0.28}
                  roughness={0.06}
                  metalness={0.08}
                  depthWrite={false}
                />
              </mesh>
            )}

            {/* Sculptural White Exterior Sweeping Facade Ribbon */}
            {fl > 0 && (
              <mesh geometry={fg.facadeRibbonGeo} position={[0, 0.62, 0]} castShadow={castShadow}>
                <meshStandardMaterial
                  color={isSelected ? "#ffffff" : "#f1f4f8"}
                  roughness={0.28}
                  metalness={0.1}
                />
              </mesh>
            )}

            {/* Floor Selector Badge along Right Architectural Wing */}
            {(isSelected || fl === 0 || fl === 10 || cutaway) && (
              <Html position={[31.5, 1.9, 0]} center distanceFactor={58} zIndexRange={[10, 0]}>
                <button
                  type="button"
                  onClick={() => onSelectFloor(fl)}
                  onDoubleClick={() => onEnterFloor(fl)}
                  className={`whitespace-nowrap rounded-md border px-2 py-0.5 font-mono text-[10px] shadow-md transition ${
                    isSelected
                      ? "border-cyan-400 bg-[#080B12]/92 text-cyan-200"
                      : "border-white/20 bg-[#080B12]/72 text-slate-100 hover:border-cyan-400/70"
                  }`}
                >
                  F{fl} · {info?.name?.replace(/^Floor \d+\s*[—-]\s*/i, "") ?? (fl === 0 ? "Grand Lobby" : `Floor ${fl}`)}
                </button>
              </Html>
            )}
          </group>
        );
      })}

      {/* Sculptural Atrium Skybridges spanning across Floors 2, 5, and 8 */}
      {[2, 5, 8].map((fl, i) => (
        <group
          key={`bridge-${fl}`}
          position={[0, fl * HQ_FLOOR_HEIGHT + 0.3, i % 2 === 0 ? -1.5 : 1.5]}
          rotation={[0, i % 2 === 0 ? 0.14 : -0.14, 0]}
        >
          <mesh castShadow={castShadow} receiveShadow={castShadow}>
            <boxGeometry args={[25.5, 0.34, 2.8]} />
            <meshStandardMaterial color="#f5f7fa" roughness={0.32} metalness={0.08} />
          </mesh>
          <mesh position={[0, -0.2, 0]}>
            <boxGeometry args={[25.2, 0.12, 2.6]} />
            <meshStandardMaterial color="#c48f5c" roughness={0.58} />
          </mesh>
          {[-1.36, 1.36].map((rz, ri) => (
            <mesh key={ri} position={[0, 0.66, rz]}>
              <boxGeometry args={[25.2, 1.0, 0.06]} />
              <meshPhysicalMaterial color="#dff3ff" transparent opacity={0.32} roughness={0.06} depthWrite={false} />
            </mesh>
          ))}
        </group>
      ))}

      {/* Slender Brushed-Aluminum Exterior Structural Fins (replacing thick pillars) */}
      {Array.from({ length: 16 }).map((_, i) => {
        const angle = (i / 16) * Math.PI * 2;
        const x = Math.cos(angle) * 28.4;
        const z = Math.sin(angle) * 20.9;
        // Keep front atrium cutaway sightline completely unobstructed
        if (cutaway && z > 8.5) return null;
        return (
          <mesh key={`fin-${i}`} position={[x, roofY / 2, z]} rotation={[0, -angle, 0]}>
            <boxGeometry args={[0.16, roofY, 0.42]} />
            <meshStandardMaterial color="#d8e0ea" roughness={0.26} metalness={0.72} />
          </mesh>
        );
      })}

      {/* Crystal-Clear Panoramic Exterior Glass Curtain Wall (glides transparent in Cutaway Mode) */}
      <mesh ref={frontGlassRef} position={[0, roofY / 2, 0]} scale={[29.0, 1, 21.4]}>
        <cylinderGeometry args={[1, 1, roofY, 64, 1, true]} />
        <meshPhysicalMaterial
          color={isNight ? "#22466e" : "#d8effc"}
          transparent
          opacity={cutaway ? 0 : 0.16}
          roughness={0.06}
          metalness={0.08}
          clearcoat={0.9}
          side={THREE.DoubleSide}
          depthWrite={false}
        />
      </mesh>

      {/* Grand Arched Glass & Brushed-Aluminum Diagrid Skylight Crown */}
      <group position={[0, roofY, 0]}>
        <mesh scale={[29.2, 6.2, 21.6]}>
          <sphereGeometry args={[1, 48, 20, 0, Math.PI * 2, 0, Math.PI / 2]} />
          <meshPhysicalMaterial
            color={isNight ? "#1c385a" : "#e8f6ff"}
            transparent
            opacity={0.3}
            roughness={0.05}
            metalness={0.1}
            side={THREE.DoubleSide}
            depthWrite={false}
          />
        </mesh>
        {[0.32, 0.64, 0.94].map((r, idx) => (
          <mesh
            key={`rib-${idx}`}
            position={[0, Math.sqrt(Math.max(0, 1 - r * r)) * 6.2, 0]}
            rotation={[Math.PI / 2, 0, 0]}
            scale={[29.0 * r, 21.4 * r, 1]}
          >
            <torusGeometry args={[1, 0.012, 8, 64]} />
            <meshStandardMaterial color="#e5ecf3" roughness={0.25} metalness={0.72} />
          </mesh>
        ))}
        <Html position={[0, 7.6, 0]} center distanceFactor={62}>
          <button
            type="button"
            onClick={onOpenCommandCenter}
            className="rounded-lg border border-cyan-400/60 bg-[#080B12]/90 px-3.5 py-1.5 font-mono text-[11px] font-semibold tracking-wider text-cyan-200 shadow-xl hover:bg-cyan-500/20"
          >
            NEURON TITAN X · ENTER NEURAL COMMAND CENTER
          </button>
        </Html>
      </group>

      {/* Dual Panoramic Glass Elevators in Rear Atrium Spine */}
      {[-3.4, 3.4].map((ex, i) => (
        <group key={`elev-${i}`} position={[ex, 0, -10.8]}>
          <mesh position={[0, roofY / 2, 0]}>
            <boxGeometry args={[2.5, roofY, 2.5]} />
            <meshPhysicalMaterial color="#cfefff" transparent opacity={0.15} roughness={0.08} depthWrite={false} />
          </mesh>
          <group ref={i === 0 ? elevatorLeftRef : elevatorRightRef} position={[0, 4, 0]}>
            <mesh>
              <boxGeometry args={[2.1, 2.8, 2.1]} />
              <meshStandardMaterial color="#e6edf5" roughness={0.24} metalness={0.65} />
            </mesh>
            <mesh position={[0, 0, 1.08]}>
              <planeGeometry args={[1.6, 2.1]} />
              <meshStandardMaterial color="#48DDF5" emissive="#48DDF5" emissiveIntensity={0.75} />
            </mesh>
          </group>
        </group>
      ))}

      {/* Ground Floor Grand Reception Desk & Collaborative Lounge */}
      <group position={[0, 0.52, 9.6]}>
        <mesh castShadow={castShadow} receiveShadow={castShadow}>
          <boxGeometry args={[9.2, 1.05, 2.0]} />
          <meshStandardMaterial color="#fafbfc" roughness={0.26} metalness={0.08} />
        </mesh>
        <mesh position={[0, 0.56, 0]}>
          <boxGeometry args={[9.4, 0.08, 2.15]} />
          <meshStandardMaterial color="#c48f5c" roughness={0.52} />
        </mesh>
        {/* Reception Lounge Sofas */}
        {[-8.5, 8.5].map((sx, idx) => (
          <group key={`sofa-${idx}`} position={[sx, 0, -1.2]}>
            <mesh position={[0, 0.28, 0]}>
              <boxGeometry args={[3.4, 0.45, 1.15]} />
              <meshStandardMaterial color="#475569" roughness={0.85} />
            </mesh>
            <mesh position={[0, 0.62, -0.45]}>
              <boxGeometry args={[3.4, 0.48, 0.24]} />
              <meshStandardMaterial color="#334155" roughness={0.85} />
            </mesh>
          </group>
        ))}
      </group>

      {/* Indoor Atrium Trees & Sunlit Campus Park Trees (Multi-Tier Natural Canopies) */}
      <group ref={foliageRef}>
        {atriumTrees.map(([tx, ty, tz, s], idx) => (
          <group key={`in-tree-${idx}`} position={[tx, ty, tz]} scale={[s, s, s]}>
            <mesh position={[0, 0.35, 0]}>
              <cylinderGeometry args={[1.25, 1.05, 0.7, 16]} />
              <meshStandardMaterial color="#eee9df" roughness={0.68} />
            </mesh>
            <mesh position={[0, 2.1, 0]} castShadow={castShadow}>
              <cylinderGeometry args={[0.14, 0.24, 3.2, 8]} />
              <meshStandardMaterial color="#6e5034" roughness={0.9} />
            </mesh>
            <mesh position={[0, 3.9, 0]} castShadow={castShadow}>
              <dodecahedronGeometry args={[1.6, 1]} />
              <meshStandardMaterial color="#3e8e57" roughness={0.84} />
            </mesh>
            <mesh position={[0.65, 4.7, 0.35]} castShadow={castShadow}>
              <dodecahedronGeometry args={[1.05, 1]} />
              <meshStandardMaterial color="#51a36a" roughness={0.84} />
            </mesh>
          </group>
        ))}
        {campusTrees.map(([tx, ty, tz, s], idx) => (
          <group key={`ex-tree-${idx}`} position={[tx, ty, tz]} scale={[s, s, s]}>
            <mesh position={[0, 2.4, 0]} castShadow={castShadow}>
              <cylinderGeometry args={[0.22, 0.36, 4.8, 8]} />
              <meshStandardMaterial color="#604329" roughness={0.92} />
            </mesh>
            <mesh position={[0, 5.4, 0]} castShadow={castShadow}>
              <dodecahedronGeometry args={[2.5, 1]} />
              <meshStandardMaterial color="#337e4b" roughness={0.86} />
            </mesh>
            <mesh position={[-1.0, 6.6, 0.6]} castShadow={castShadow}>
              <dodecahedronGeometry args={[1.6, 1]} />
              <meshStandardMaterial color="#46965d" roughness={0.86} />
            </mesh>
          </group>
        ))}
      </group>

      {/* Complete Office Interiors & 120 Articulated Multi-Part Human Employees */}
      <HQOfficeFurnishing
        employees={employees}
        selectedEmployeeId={selectedEmployee?.id ?? null}
        castShadow={castShadow}
        onSelectEmployee={onSelectEmployee}
      />
    </group>
  );
}
