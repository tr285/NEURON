import { useEffect, useMemo, useRef } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import { Html } from "@react-three/drei";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import * as THREE from "three";
import type { CompanyEmployee, CompanyFloor } from "../../lib/api";
import type { WorldQuality } from "./AgentCharacter3D";
import {
  buildWingFloorPlan,
  computeWingWorkstation,
  HQ_FLOOR_HEIGHT,
  HQ_TOTAL_FLOORS,
} from "./hqGeometry";
import { HQOfficeFurnishing } from "./hqOfficeFurnishing";

export type HQCameraPreset = "hq_overview" | "atrium" | "floor" | "exterior_campus" | "employee";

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
 * Bright Daylight / Twilight Architectural Sky Dome (eliminates any empty dark void).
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
        grad.addColorStop(0.75, "#1f3456");
        grad.addColorStop(1.0, "#111b2e");
      } else {
        grad.addColorStop(0.0, "#66ace6");
        grad.addColorStop(0.36, "#b4dbf8");
        grad.addColorStop(0.62, "#eef6fc");
        grad.addColorStop(0.76, "#e3ebf2");
        grad.addColorStop(1.0, "#ccd7df");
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
      <sphereGeometry args={[260, 32, 24]} />
      <meshBasicMaterial map={skyTexture} side={THREE.BackSide} depthWrite={false} fog={false} />
    </mesh>
  );
}

/**
 * One-shot smooth camera preset transitioner that frames the entire building cleanly
 * and yields back to OrbitControls for free user exploration.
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
  const desiredPos = useRef(new THREE.Vector3(52, 34, 72));
  const desiredTarget = useRef(new THREE.Vector3(0, 22, 0));
  const transitioning = useRef(true);

  useEffect(() => {
    const floorY = activeFloor * HQ_FLOOR_HEIGHT + 2.2;
    if (preset === "hq_overview") {
      desiredPos.current.set(52, 34, 72);
      desiredTarget.current.set(0, 22, 0);
    } else if (preset === "atrium") {
      desiredPos.current.set(0, 13, 44);
      desiredTarget.current.set(0, 22, -8);
    } else if (preset === "exterior_campus") {
      desiredPos.current.set(76, 30, 90);
      desiredTarget.current.set(0, 18, 0);
    } else if (preset === "floor") {
      desiredPos.current.set(20, floorY + 7.5, 42);
      desiredTarget.current.set(0, floorY, -2);
    } else if (preset === "employee" && selectedEmployee) {
      const sameFloor = employees.filter((e) => e.floor_number === selectedEmployee.floor_number);
      const idx = Math.max(0, sameFloor.findIndex((e) => e.id === selectedEmployee.id));
      const tf = computeWingWorkstation(selectedEmployee.floor_number, idx, sameFloor.length);
      desiredTarget.current.set(tf.x, tf.y + 1.1, tf.z);
      desiredPos.current.set(tf.x + (tf.x < 0 ? 11 : -11), tf.y + 5.2, tf.z + 12);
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
 * NEURON TITAN X — Non-Cylindrical Three-Wing Sculptural Atrium Headquarters ("The NEURON Canyon").
 * - Asymmetric West Wing + East Wing + North Spine framing an enormous open sunlit cathedral atrium
 * - Unique floor-by-floor sculpted silhouettes, warm oak ceilings, clear glass balustrades
 * - Planar architectural glass curtain walls with ultra-thin metallic mullions (ZERO blue cylinder!)
 * - Parabolic arched glass-and-aluminum skylight barrel vault spanning both wings
 * - Grand atrium staircase, 3 diagonal skybridges, dual panoramic glass elevators
 * - Sunlit landscaped campus park, reflecting pools, trees, and distant architectural skyline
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
  const southGlassRef = useRef<THREE.Mesh>(null);
  const foliageRef = useRef<THREE.Group>(null);

  const isNight = timeOfDay < 0.26 || timeOfDay > 0.85;
  const castShadow = quality !== "low";
  const roofY = HQ_TOTAL_FLOORS * HQ_FLOOR_HEIGHT;

  // Build 11 unique non-cylindrical multi-wing sculptural floor plans
  const floorPlans = useMemo(
    () => Array.from({ length: HQ_TOTAL_FLOORS }, (_, idx) => buildWingFloorPlan(idx)),
    []
  );

  // Parabolic skylight vault geometry spanning East-West across the canyon roof
  const skylightArchGeo = useMemo(() => {
    const curve = new THREE.QuadraticBezierCurve3(
      new THREE.Vector3(-33, 0, 0),
      new THREE.Vector3(0, 11.5, 0),
      new THREE.Vector3(33, 0, 0)
    );
    return new THREE.TubeGeometry(curve, 32, 0.24, 8, false);
  }, []);

  useEffect(() => {
    return () => {
      for (const fp of floorPlans) {
        fp.slabGeo.dispose();
        fp.woodCeilingGeo.dispose();
        fp.balustradeGeo.dispose();
      }
      skylightArchGeo.dispose();
    };
  }, [floorPlans, skylightArchGeo]);

  const floorByNum = useMemo(() => {
    const m = new Map<number, CompanyFloor>();
    for (const f of floors) m.set(f.floor_number, f);
    return m;
  }, [floors]);

  // Lush campus park trees framing the plaza & walkways
  const campusTrees = useMemo<Array<[number, number, number, number]>>(
    () => [
      [-48, 0, 26, 1.4],
      [-40, 0, 36, 1.2],
      [-22, 0, 44, 1.25],
      [22, 0, 44, 1.3],
      [40, 0, 36, 1.15],
      [48, 0, 26, 1.35],
      [-52, 0, 2, 1.45],
      [52, 0, 2, 1.4],
      [-46, 0, -22, 1.3],
      [46, 0, -22, 1.35],
      [-26, 0, -38, 1.25],
      [26, 0, -38, 1.3],
    ],
    []
  );

  // Monumental indoor atrium trees rising in the sunlit central canyon on Ground Floor
  const atriumTrees = useMemo<Array<[number, number, number, number]>>(
    () => [
      [-6.8, 0.48, 6.5, 1.3],
      [6.8, 0.48, 6.5, 1.35],
      [-6.2, 0.48, -2.5, 1.25],
      [6.2, 0.48, -2.5, 1.3],
      [-3.5, 0.48, -9.5, 1.4],
      [3.5, 0.48, -9.5, 1.4],
    ],
    []
  );

  // Surrounding modern architectural campus buildings (grounded skyline, no black void)
  const surroundingCampus = useMemo(() => {
    const out: Array<{ pos: [number, number, number]; size: [number, number, number] }> = [];
    for (let i = 0; i < 24; i++) {
      const a = (i / 24) * Math.PI * 2 + 0.12;
      const dist = 122 + (i % 3) * 24;
      const h = 14 + ((i * 17) % 28);
      const w = 12 + (i % 4) * 5;
      const d = 10 + ((i + 1) % 3) * 5;
      out.push({ pos: [Math.cos(a) * dist, h / 2 - 0.5, Math.sin(a) * dist], size: [w, h, d] });
    }
    return out;
  }, []);

  useFrame((state, delta) => {
    const dt = Math.min(delta, 0.05);
    if (southGlassRef.current) {
      const targetOpacity = cutaway ? 0.0 : isNight ? 0.22 : 0.15;
      const mat = southGlassRef.current.material as THREE.MeshPhysicalMaterial;
      mat.opacity = THREE.MathUtils.lerp(mat.opacity, targetOpacity, reducedMotion ? 1 : dt * 5);
      southGlassRef.current.visible = mat.opacity > 0.01;
    }

    if (!animateEnvironment || reducedMotion) return;
    const t = state.clock.elapsedTime;
    if (elevatorLeftRef.current) {
      elevatorLeftRef.current.position.y = 2.4 + ((Math.sin(t * 0.23) + 1) * 0.5) * (10 * HQ_FLOOR_HEIGHT - 2);
    }
    if (elevatorRightRef.current) {
      elevatorRightRef.current.position.y = 2.4 + ((Math.cos(t * 0.19 + 1.1) + 1) * 0.5) * (10 * HQ_FLOOR_HEIGHT - 2);
    }
    if (foliageRef.current) {
      foliageRef.current.children.forEach((child, idx) => {
        child.rotation.z = Math.sin(t * 0.8 + idx * 0.9) * 0.013;
      });
    }
  });

  return (
    <group>
      {/* Smooth 6-Viewpoint Camera Transitioner */}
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

      {/* Natural Photorealistic Daylight & Warm Atrium Skylight Rig */}
      <directionalLight
        position={[58, 96, 62]}
        intensity={isNight ? 0.65 : 1.85}
        color={isNight ? "#93c5fd" : "#fffaf0"}
        castShadow={castShadow}
        shadow-mapSize-width={quality === "high" || quality === "ultra" ? 2048 : 1024}
        shadow-mapSize-height={quality === "high" || quality === "ultra" ? 2048 : 1024}
        shadow-camera-left={-65}
        shadow-camera-right={65}
        shadow-camera-top={70}
        shadow-camera-bottom={-40}
        shadow-camera-near={10}
        shadow-camera-far={240}
        shadow-bias={-0.0003}
      />
      <pointLight position={[0, roofY - 1, 2]} intensity={isNight ? 1.8 : 2.6} color="#fff4de" distance={95} />
      <pointLight position={[0, 14, 8]} intensity={isNight ? 1.1 : 1.4} color="#fef3c7" distance={60} />

      {/* Sunlit Landscaped Campus Park, Travertine Plaza & Reflecting Pools */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.06, 0]} receiveShadow={castShadow}>
        <circleGeometry args={[245, 64]} />
        <meshStandardMaterial color={isNight ? "#12211a" : "#6ea066"} roughness={0.95} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, 4]} receiveShadow={castShadow}>
        <boxGeometry args={[92, 66, 0.04]} />
        <meshStandardMaterial color={isNight ? "#243040" : "#eee9e0"} roughness={0.76} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.0, 52]} receiveShadow={castShadow}>
        <planeGeometry args={[14, 52]} />
        <meshStandardMaterial color={isNight ? "#1e293b" : "#e3ddd2"} roughness={0.78} />
      </mesh>
      {[-19, 19].map((px, i) => (
        <mesh key={`pool-${i}`} rotation={[-Math.PI / 2, 0, 0]} position={[px, 0.02, 34]}>
          <planeGeometry args={[17, 8]} />
          <meshPhysicalMaterial
            color={isNight ? "#0f2e4a" : "#7dc7e2"}
            roughness={0.07}
            metalness={0.16}
            clearcoat={0.95}
          />
        </mesh>
      ))}

      {/* Distant Modern Campus Skyline */}
      {surroundingCampus.map((b, i) => (
        <mesh key={`campus-${i}`} position={b.pos}>
          <boxGeometry args={b.size} />
          <meshStandardMaterial color={isNight ? "#162033" : "#dce5ef"} roughness={0.62} metalness={0.12} />
        </mesh>
      ))}

      {/* Eleven Distinct Sculpted Multi-Wing Floors (ZERO Circular Discs!) */}
      {floorPlans.map((fp) => {
        const fl = fp.floorIndex;
        const y = fl * HQ_FLOOR_HEIGHT;
        const isSelected = fl === activeFloor;
        const info = floorByNum.get(fl);
        const accent = info?.accent_color ?? (fl === 10 ? "#F2A65A" : "#48DDF5");
        return (
          <group key={fl} position={[0, y, 0]}>
            {/* White Architectural Concrete Sculpted Multi-Wing Floor Slab */}
            <mesh
              geometry={fp.slabGeo}
              position={[0, 0.44, 0]}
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
                color={isSelected ? "#ffffff" : isNight ? "#d8e0ea" : "#f8f9fb"}
                roughness={0.3}
                metalness={0.05}
                emissive={isSelected ? accent : "#000000"}
                emissiveIntensity={isSelected ? 0.1 : 0}
              />
            </mesh>

            {/* Warm Natural Oak Ceiling Soffit Visible Beneath Every Cantilevered Balcony */}
            {fl > 0 && (
              <mesh geometry={fp.woodCeilingGeo} position={[0, -0.02, 0]} scale={[0.992, 1, 0.992]}>
                <meshStandardMaterial color="#c89460" roughness={0.56} metalness={0.04} />
              </mesh>
            )}

            {/* Floor Selector Badge on East Architectural Wing */}
            {(isSelected || fl === 0 || fl === 10 || cutaway) && (
              <Html position={[fp.eastEdgeX + 3.2, 2.0, 0]} center distanceFactor={64} zIndexRange={[10, 0]}>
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
                  F{fl} · {info?.name?.replace(/^Floor \d+\s*[—-]\s*/i, "") ?? (fl === 0 ? "Grand Lobby" : `Level ${fl}`)}
                </button>
              </Html>
            )}
          </group>
        );
      })}

      {/* Planar Architectural Glass Curtain Walls & Ultra-Thin Metallic Mullions (West, East, North) */}
      {/* West Exterior Curtain Wall */}
      <mesh position={[-35.2, roofY / 2, -1]} rotation={[0, Math.PI / 2, 0]}>
        <planeGeometry args={[42, roofY]} />
        <meshPhysicalMaterial
          color={isNight ? "#1c3b5e" : "#edf7fc"}
          transparent
          opacity={0.18}
          roughness={0.05}
          metalness={0.12}
          clearcoat={0.9}
          side={THREE.DoubleSide}
          depthWrite={false}
        />
      </mesh>
      {/* East Exterior Curtain Wall */}
      <mesh position={[35.2, roofY / 2, -1]} rotation={[0, Math.PI / 2, 0]}>
        <planeGeometry args={[42, roofY]} />
        <meshPhysicalMaterial
          color={isNight ? "#1c3b5e" : "#edf7fc"}
          transparent
          opacity={0.18}
          roughness={0.05}
          metalness={0.12}
          clearcoat={0.9}
          side={THREE.DoubleSide}
          depthWrite={false}
        />
      </mesh>
      {/* North Spine Curtain Wall */}
      <mesh position={[0, roofY / 2, -22.2]}>
        <planeGeometry args={[68, roofY]} />
        <meshPhysicalMaterial
          color={isNight ? "#1c3b5e" : "#edf7fc"}
          transparent
          opacity={0.2}
          roughness={0.05}
          metalness={0.12}
          clearcoat={0.9}
          side={THREE.DoubleSide}
          depthWrite={false}
        />
      </mesh>
      {/* South Atrium Glass Facade (glides open in Open Atrium Cutaway Mode) */}
      <mesh ref={southGlassRef} position={[0, roofY / 2, 20.5]}>
        <planeGeometry args={[66, roofY]} />
        <meshPhysicalMaterial
          color={isNight ? "#1e3a5f" : "#eef7fc"}
          transparent
          opacity={cutaway ? 0 : 0.15}
          roughness={0.05}
          metalness={0.1}
          clearcoat={0.92}
          side={THREE.DoubleSide}
          depthWrite={false}
        />
      </mesh>

      {/* Ultra-Thin Brushed-Aluminum Vertical Facade Mullions (0.10m slender architectural ribs) */}
      {[-34.8, -24, -12, 12, 24, 34.8].map((mx, i) => (
        <mesh key={`nmul-${i}`} position={[mx, roofY / 2, -22.0]}>
          <boxGeometry args={[0.14, roofY, 0.28]} />
          <meshStandardMaterial color="#d8e0ea" roughness={0.26} metalness={0.75} />
        </mesh>
      ))}
      {[-18, -9, 0, 9, 18].map((mz, i) => (
        <group key={`smul-${i}`}>
          <mesh position={[-35.0, roofY / 2, mz]}>
            <boxGeometry args={[0.26, roofY, 0.12]} />
            <meshStandardMaterial color="#d8e0ea" roughness={0.26} metalness={0.75} />
          </mesh>
          <mesh position={[35.0, roofY / 2, mz]}>
            <boxGeometry args={[0.26, roofY, 0.12]} />
            <meshStandardMaterial color="#d8e0ea" roughness={0.26} metalness={0.75} />
          </mesh>
        </group>
      ))}

      {/* Soaring Parabolic Arched Glass-and-Aluminum Skylight Barrel Vault */}
      <group position={[0, roofY, 0]}>
        {[-18, -10, -2, 6, 14].map((rz, idx) => (
          <mesh key={`arch-${idx}`} geometry={skylightArchGeo} position={[0, 0, rz]}>
            <meshStandardMaterial color="#e5ecf4" roughness={0.24} metalness={0.74} />
          </mesh>
        ))}
        {/* Transparent Vault Skylight Canopy */}
        <mesh position={[0, 5.6, -2]} rotation={[Math.PI / 2, 0, 0]} scale={[33.2, 20.5, 5.8]}>
          <cylinderGeometry args={[1, 1, 2.0, 32, 1, true, -Math.PI / 2, Math.PI]} />
          <meshPhysicalMaterial
            color={isNight ? "#1c385a" : "#eef8ff"}
            transparent
            opacity={0.26}
            roughness={0.05}
            metalness={0.08}
            side={THREE.DoubleSide}
            depthWrite={false}
          />
        </mesh>
        <Html position={[0, 12.6, 0]} center distanceFactor={66}>
          <button
            type="button"
            onClick={onOpenCommandCenter}
            className="rounded-lg border border-cyan-400/60 bg-[#080B12]/90 px-3.5 py-1.5 font-mono text-[11px] font-semibold tracking-wider text-cyan-200 shadow-xl hover:bg-cyan-500/20"
          >
            NEURON TITAN X · ENTER NEURAL COMMAND CENTER
          </button>
        </Html>
      </group>

      {/* Three Sculptural Diagonal Atrium Skybridges Connecting West & East Wings (Floors 2, 5, 8) */}
      {[2, 5, 8].map((fl, i) => (
        <group
          key={`bridge-${fl}`}
          position={[0, fl * HQ_FLOOR_HEIGHT + 0.34, i % 2 === 0 ? 4.2 : -1.2]}
          rotation={[0, i % 2 === 0 ? 0.16 : -0.16, 0]}
        >
          <mesh castShadow={castShadow} receiveShadow={castShadow}>
            <boxGeometry args={[24.5, 0.36, 3.2]} />
            <meshStandardMaterial color="#f6f8fb" roughness={0.3} metalness={0.08} />
          </mesh>
          <mesh position={[0, -0.22, 0]}>
            <boxGeometry args={[24.2, 0.14, 3.0]} />
            <meshStandardMaterial color="#c89460" roughness={0.56} />
          </mesh>
          {[-1.56, 1.56].map((rz, ri) => (
            <mesh key={ri} position={[0, 0.68, rz]}>
              <boxGeometry args={[24.2, 1.04, 0.06]} />
              <meshPhysicalMaterial color="#e6f5ff" transparent opacity={0.3} roughness={0.05} depthWrite={false} />
            </mesh>
          ))}
        </group>
      ))}

      {/* Sculptural Grand Lobby Staircase Rising from Ground Floor (F0) to Floor 1 (F1) */}
      <group position={[0, 0.45, -4.5]}>
        {Array.from({ length: 12 }).map((_, s) => (
          <mesh key={`step-${s}`} position={[0, s * 0.36 + 0.18, -s * 0.68]} castShadow={castShadow} receiveShadow={castShadow}>
            <boxGeometry args={[5.4, 0.18, 0.72]} />
            <meshStandardMaterial color={s % 2 === 0 ? "#f5f7fa" : "#e9e3d8"} roughness={0.42} />
          </mesh>
        ))}
      </group>

      {/* Dual Panoramic Glass Elevators in North Atrium Spine */}
      {[-4.2, 4.2].map((ex, i) => (
        <group key={`elev-${i}`} position={[ex, 0, -14.8]}>
          <mesh position={[0, roofY / 2, 0]}>
            <boxGeometry args={[2.6, roofY, 2.6]} />
            <meshPhysicalMaterial color="#daf1ff" transparent opacity={0.14} roughness={0.08} depthWrite={false} />
          </mesh>
          <group ref={i === 0 ? elevatorLeftRef : elevatorRightRef} position={[0, 4, 0]}>
            <mesh>
              <boxGeometry args={[2.2, 2.9, 2.2]} />
              <meshStandardMaterial color="#e6edf5" roughness={0.24} metalness={0.65} />
            </mesh>
            <mesh position={[0, 0, 1.12]}>
              <planeGeometry args={[1.65, 2.2]} />
              <meshStandardMaterial color="#48DDF5" emissive="#48DDF5" emissiveIntensity={0.7} />
            </mesh>
          </group>
        </group>
      ))}

      {/* Ground Floor Reception Pavilion & Executive Visitor Lounge */}
      <group position={[0, 0.5, 13.5]}>
        <mesh castShadow={castShadow} receiveShadow={castShadow}>
          <boxGeometry args={[10.2, 1.05, 2.1]} />
          <meshStandardMaterial color="#fafbfc" roughness={0.26} />
        </mesh>
        <mesh position={[0, 0.56, 0]}>
          <boxGeometry args={[10.4, 0.08, 2.25]} />
          <meshStandardMaterial color="#c89460" roughness={0.5} />
        </mesh>
        {[-9.5, 9.5].map((sx, idx) => (
          <group key={`lounge-${idx}`} position={[sx, 0, -1.6]}>
            <mesh position={[0, 0.28, 0]}>
              <boxGeometry args={[3.8, 0.45, 1.2]} />
              <meshStandardMaterial color="#475569" roughness={0.85} />
            </mesh>
            <mesh position={[0, 0.62, -0.48]}>
              <boxGeometry args={[3.8, 0.48, 0.24]} />
              <meshStandardMaterial color="#334155" roughness={0.85} />
            </mesh>
          </group>
        ))}
      </group>

      {/* Lush Indoor Atrium Forest & Landscaped Campus Park Trees */}
      <group ref={foliageRef}>
        {atriumTrees.map(([tx, ty, tz, s], idx) => (
          <group key={`in-tree-${idx}`} position={[tx, ty, tz]} scale={[s, s, s]}>
            <mesh position={[0, 0.36, 0]}>
              <boxGeometry args={[2.2, 0.72, 2.2]} />
              <meshStandardMaterial color="#eee9df" roughness={0.68} />
            </mesh>
            <mesh position={[0, 2.3, 0]} castShadow={castShadow}>
              <cylinderGeometry args={[0.14, 0.24, 3.6, 8]} />
              <meshStandardMaterial color="#6e5034" roughness={0.9} />
            </mesh>
            <mesh position={[0, 4.3, 0]} castShadow={castShadow}>
              <dodecahedronGeometry args={[1.7, 1]} />
              <meshStandardMaterial color="#3e8e57" roughness={0.84} />
            </mesh>
            <mesh position={[0.7, 5.2, 0.4]} castShadow={castShadow}>
              <dodecahedronGeometry args={[1.1, 1]} />
              <meshStandardMaterial color="#51a36a" roughness={0.84} />
            </mesh>
          </group>
        ))}
        {campusTrees.map(([tx, ty, tz, s], idx) => (
          <group key={`ex-tree-${idx}`} position={[tx, ty, tz]} scale={[s, s, s]}>
            <mesh position={[0, 2.5, 0]} castShadow={castShadow}>
              <cylinderGeometry args={[0.24, 0.38, 5.0, 8]} />
              <meshStandardMaterial color="#604329" roughness={0.92} />
            </mesh>
            <mesh position={[0, 5.6, 0]} castShadow={castShadow}>
              <dodecahedronGeometry args={[2.7, 1]} />
              <meshStandardMaterial color="#337e4b" roughness={0.86} />
            </mesh>
            <mesh position={[-1.1, 6.9, 0.6]} castShadow={castShadow}>
              <dodecahedronGeometry args={[1.7, 1]} />
              <meshStandardMaterial color="#46965d" roughness={0.86} />
            </mesh>
          </group>
        ))}
      </group>

      {/* Complete Wing Office Interiors & 120 Properly Scaled Articulated Human Employees */}
      <HQOfficeFurnishing
        employees={employees}
        selectedEmployeeId={selectedEmployee?.id ?? null}
        castShadow={castShadow}
        onSelectEmployee={onSelectEmployee}
      />
    </group>
  );
}
