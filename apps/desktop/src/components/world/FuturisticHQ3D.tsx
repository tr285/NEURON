import { useEffect, useMemo, useRef, useState } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import { Html } from "@react-three/drei";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import * as THREE from "three";
import type { ActiveCompanyMeeting, CompanyDashboard, CompanyEmployee, CompanyFloor } from "../../lib/api";
import type { WorldQuality } from "./AgentCharacter3D";
import {
  buildWingFloorPlan,
  computeWingWorkstation,
  HQ_FLOOR_HEIGHT,
  HQ_TOTAL_FLOORS,
} from "./hqGeometry";
import { HQHumanWorkforce3D } from "./HQHumanWorkforce3D";
import { HQLandscaping } from "./hqLandscaping";
import { createArchitecturalTextures, createPBRMaterials } from "./hqMaterials";
import { HQOfficeFurnishing } from "./hqOfficeFurnishing";
import { HQTechLabs } from "./hqTechLabs";
import { WorkActivityVisual } from "./WorkActivityVisual";

export type HQCameraPreset =
  | "full_overview"
  | "three_quarter"
  | "atrium"
  | "upper_floor"
  | "exterior_campus"
  | "employee"
  | "ai_lab"
  | "robotics_lab"
  | "innovation"
  | "exec_boardroom"
  | "ops_center"
  | "security_soc"
  | "data_vault"
  | "design_studio"
  | "qa_lab"
  | "marketing_warroom"
  | "finance_terminal"
  | "hr_collab";

export interface FuturisticHQ3DProps {
  quality: WorldQuality | "ultra";
  timeOfDay: number;
  animateEnvironment: boolean;
  reducedMotion: boolean;
  cutaway: boolean;
  activeFloor: number;
  cameraPreset: HQCameraPreset;
  cameraTransitionNonce: number;
  visitorActive?: boolean;
  controlsRef: React.RefObject<OrbitControlsImpl | null>;
  dashboard: CompanyDashboard | null;
  activeMeetings?: ActiveCompanyMeeting[];
  floors: CompanyFloor[];
  employees: CompanyEmployee[];
  selectedEmployee: CompanyEmployee | null;
  onSelectFloor: (floorNumber: number) => void;
  onEnterFloor: (floorNumber: number) => void;
  onSelectEmployee: (emp: CompanyEmployee) => void;
  onFocusPreset: (preset: HQCameraPreset, floor?: number) => void;
  onOpenCommandCenter: () => void;
  // Building view modes
  buildingViewMode?: "entire" | "exploded" | "transparent" | "floors" | "interior";
  explodedOffset?: number;
  floorFocus?: number | null;
}

function ArchitecturalSkyDome({ isNight }: { isNight: boolean }) {
  const skyTexture = useMemo(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 512;
    canvas.height = 512;
    const ctx = canvas.getContext("2d");
    if (ctx) {
      const grad = ctx.createLinearGradient(0, 0, 0, 512);
      if (isNight) {
        grad.addColorStop(0.0, "#050812");
        grad.addColorStop(0.15, "#0a1224");
        grad.addColorStop(0.35, "#111d35");
        grad.addColorStop(0.55, "#182848");
        grad.addColorStop(0.75, "#1e325a");
        grad.addColorStop(1.0, "#223a6e");
      } else {
        grad.addColorStop(0.0, "#4a8fc7");
        grad.addColorStop(0.25, "#6db3e8");
        grad.addColorStop(0.5, "#9fd3f5");
        grad.addColorStop(0.7, "#c8e6f8");
        grad.addColorStop(0.85, "#e8f4fc");
        grad.addColorStop(1.0, "#f0f8ff");
      }
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, 512, 512);

      // Subtle atmospheric haze band
      const haze = ctx.createLinearGradient(0, 380, 0, 512);
      haze.addColorStop(0, "rgba(255,255,255,0)");
      haze.addColorStop(1, isNight ? "rgba(30,50,90,0.15)" : "rgba(200,230,255,0.25)");
      ctx.fillStyle = haze;
      ctx.fillRect(0, 380, 512, 132);
    }
    const tex = new THREE.CanvasTexture(canvas);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.wrapS = tex.wrapT = THREE.ClampToEdgeWrapping;
    return tex;
  }, [isNight]);

  useEffect(() => () => skyTexture.dispose(), [skyTexture]);

  return (
    <mesh scale={[-1, 1, 1]}>
      <sphereGeometry args={[300, 32, 24]} />
      <meshBasicMaterial map={skyTexture} side={THREE.BackSide} depthWrite={false} fog={false} />
    </mesh>
  );
}

function HQCameraTransitioner({
  preset,
  nonce,
  activeFloor,
  selectedEmployee,
  employees,
  reducedMotion,
  visitorActive,
  controlsRef,
}: {
  preset: HQCameraPreset;
  nonce: number;
  activeFloor: number;
  selectedEmployee: CompanyEmployee | null;
  employees: CompanyEmployee[];
  reducedMotion: boolean;
  visitorActive?: boolean;
  controlsRef: React.RefObject<OrbitControlsImpl | null>;
}) {
  const { camera } = useThree();
  const desiredPos = useRef(new THREE.Vector3(68, 42, 102));
  const desiredTarget = useRef(new THREE.Vector3(0, 24, 0));
  const transitioning = useRef(true);

  useEffect(() => {
    const floorY = activeFloor * HQ_FLOOR_HEIGHT + 2.2;
    if (preset === "full_overview") {
      desiredPos.current.set(68, 42, 102);
      desiredTarget.current.set(0, 24, 0);
    } else if (preset === "three_quarter") {
      desiredPos.current.set(52, 34, 72);
      desiredTarget.current.set(0, 24, -2);
    } else if (preset === "atrium") {
      desiredPos.current.set(0, 16, 52);
      desiredTarget.current.set(0, 22, -6);
    } else if (preset === "exterior_campus") {
      desiredPos.current.set(94, 36, 112);
      desiredTarget.current.set(0, 18, 0);
    } else if (preset === "upper_floor") {
      desiredPos.current.set(22, floorY + 8, 46);
      desiredTarget.current.set(0, floorY, -2);
    } else if (preset === "ai_lab") {
      const y = 8 * HQ_FLOOR_HEIGHT + 2.2;
      desiredPos.current.set(14, y + 4, -6);
      desiredTarget.current.set(0, y, -15);
    } else if (preset === "robotics_lab") {
      const y = 9 * HQ_FLOOR_HEIGHT + 2.2;
      desiredPos.current.set(12, y + 5, 24);
      desiredTarget.current.set(24, y, 12);
    } else if (preset === "innovation") {
      const y = 6 * HQ_FLOOR_HEIGHT + 2.2;
      desiredPos.current.set(-12, y + 5, 24);
      desiredTarget.current.set(-24, y, 12);
    } else if (preset === "exec_boardroom") {
      const y = 10 * HQ_FLOOR_HEIGHT + 2.2;
      desiredPos.current.set(0, y + 6, 32);
      desiredTarget.current.set(0, y, 14);
    } else if (preset === "ops_center") {
      const y = 5 * HQ_FLOOR_HEIGHT + 2.2;
      desiredPos.current.set(14, y + 4, -6);
      desiredTarget.current.set(0, y, -15);
    } else if (preset === "employee" && selectedEmployee) {
      const sameFloor = employees.filter((e) => e.floor_number === selectedEmployee.floor_number);
      const idx = Math.max(0, sameFloor.findIndex((e) => e.id === selectedEmployee.id));
      const tf = computeWingWorkstation(selectedEmployee.floor_number, idx, sameFloor.length);
      const camOffsetX = tf.x < -4 ? 5.2 : tf.x > 4 ? -5.2 : 3.6;
      desiredTarget.current.set(tf.x, tf.y + 1.1, tf.z);
      desiredPos.current.set(tf.x + camOffsetX, tf.y + 2.0, tf.z + 4.2);
    }
    transitioning.current = true;
  }, [preset, nonce, activeFloor, selectedEmployee, employees]);

  useFrame((_, delta) => {
    if (visitorActive || !transitioning.current) return;
    const t = reducedMotion ? 1 : Math.min(1, delta * 4.2);
    camera.position.lerp(desiredPos.current, t);
    if (controlsRef.current) {
      controlsRef.current.target.lerp(desiredTarget.current, t);
      controlsRef.current.update();
    }
    if (
      camera.position.distanceTo(desiredPos.current) < 0.2 &&
      (!controlsRef.current || controlsRef.current.target.distanceTo(desiredTarget.current) < 0.2)
    ) {
      transitioning.current = false;
    }
  });

  return null;
}

/**
 * NEURON TITAN X — Living World V7 Photorealistic Corporate Headquarters.
 * - Premium architectural materials with PBR roughness/metalness/clearcoat
 * - Advanced multi-layer glass curtain walls with realistic reflections
 * - IBL-inspired lighting with directional sun + atmospheric fill
 * - NEURON branding integrated into architecture
 * - 11 sculptural floors, central spire, waterfalls, gold fountain, skybridges
 * - GPU-instanced mullions, stairs, trees, benches, planters, workstations
 * - 120 realistic human employees with live backend state sync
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
  visitorActive = false,
  controlsRef,
  dashboard,
  activeMeetings = [],
  floors,
  employees,
  selectedEmployee,
  onSelectFloor,
  onEnterFloor,
  onSelectEmployee,
  onFocusPreset,
  onOpenCommandCenter,
  buildingViewMode = "entire",
  explodedOffset = 0,
  floorFocus = null,
}: FuturisticHQ3DProps) {
  const elevatorLeftRef = useRef<THREE.Group>(null);
  const elevatorRightRef = useRef<THREE.Group>(null);
  const southGlassRef = useRef<THREE.Mesh>(null);
  const atriumWaterRef = useRef<THREE.Mesh>(null);
  const waterfallLeftRef = useRef<THREE.Mesh>(null);
  const waterfallRightRef = useRef<THREE.Mesh>(null);
  const fountainJetRef = useRef<THREE.Mesh>(null);
  const mullionsRef = useRef<THREE.InstancedMesh>(null);
  const stairsRef = useRef<THREE.InstancedMesh>(null);
  const neuronBrandingRef = useRef<THREE.Group>(null);
  const groundRef = useRef<THREE.Mesh>(null);
  const plazaRef = useRef<THREE.Mesh>(null);

  const isNight = timeOfDay < 0.26 || timeOfDay > 0.85;
  const isDawnDusk = (timeOfDay >= 0.26 && timeOfDay < 0.35) || (timeOfDay >= 0.76 && timeOfDay <= 0.85);
  const castShadow = quality !== "low";
  const roofY = HQ_TOTAL_FLOORS * HQ_FLOOR_HEIGHT;

  // Exploded view animation
  const [currentExplodedOffset, setCurrentExplodedOffset] = useState(0);
  useEffect(() => {
    const target = explodedOffset;
    const animate = () => {
      setCurrentExplodedOffset((prev: number) => {
        const diff = target - prev;
        if (Math.abs(diff) < 0.01) return target;
        return prev + diff * 0.1;
      });
      if (Math.abs(target - currentExplodedOffset) > 0.01) {
        requestAnimationFrame(animate);
      }
    };
    animate();
  }, [explodedOffset]);

  // Floor focus highlight
  const [focusedFloor, setFocusedFloor] = useState<number | null>(null);
  useEffect(() => {
    setFocusedFloor(floorFocus);
  }, [floorFocus]);

  // Premium PBR materials for architecture
  const archTextures = useMemo(() => createArchitecturalTextures(), []);
  const pbrMaterials = useMemo(() => createPBRMaterials(archTextures), [archTextures]);
  const floorPlans = useMemo(
    () => Array.from({ length: HQ_TOTAL_FLOORS }, (_, idx) => buildWingFloorPlan(idx)),
    []
  );
  const skylightArchGeo = useMemo(() => {
    const curve = new THREE.QuadraticBezierCurve3(
      new THREE.Vector3(-36, 0, 0),
      new THREE.Vector3(0, 12.5, 0),
      new THREE.Vector3(36, 0, 0)
    );
    return new THREE.TubeGeometry(curve, 32, 0.25, 8, false);
  }, []);

  useEffect(() => {
    return () => {
      archTextures.dispose();
      pbrMaterials.dispose();
      for (const fp of floorPlans) {
        fp.slabGeo.dispose();
        fp.woodAccentGeo.dispose();
      }
      skylightArchGeo.dispose();
    };
  }, [archTextures, pbrMaterials, floorPlans, skylightArchGeo]);

  // Populate instanced mullions (16 -> 1 draw call) and grand staircase (12 -> 1 draw call)
  useEffect(() => {
    const dummy = new THREE.Object3D();
    if (mullionsRef.current) {
      const positions: Array<[number, number, number, number]> = [
        [-36.5, roofY / 2, -23.5, 0],
        [-26, roofY / 2, -23.5, 0],
        [-14, roofY / 2, -23.5, 0],
        [14, roofY / 2, -23.5, 0],
        [26, roofY / 2, -23.5, 0],
        [36.5, roofY / 2, -23.5, 0],
        [-36.8, roofY / 2, -19, Math.PI / 2],
        [-36.8, roofY / 2, -10, Math.PI / 2],
        [-36.8, roofY / 2, 0, Math.PI / 2],
        [-36.8, roofY / 2, 10, Math.PI / 2],
        [-36.8, roofY / 2, 19, Math.PI / 2],
        [36.8, roofY / 2, -19, Math.PI / 2],
        [36.8, roofY / 2, -10, Math.PI / 2],
        [36.8, roofY / 2, 0, Math.PI / 2],
        [36.8, roofY / 2, 10, Math.PI / 2],
        [36.8, roofY / 2, 19, Math.PI / 2],
      ];
      positions.forEach(([x, y, z, ry], idx) => {
        dummy.position.set(x, y, z);
        dummy.rotation.set(0, ry, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        mullionsRef.current!.setMatrixAt(idx, dummy.matrix);
      });
      mullionsRef.current.count = positions.length;
      mullionsRef.current.instanceMatrix.needsUpdate = true;
    }

    if (stairsRef.current) {
      for (let s = 0; s < 12; s++) {
        dummy.position.set(0, 0.5 + s * 0.4, -5 - s * 0.75);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        stairsRef.current.setMatrixAt(s, dummy.matrix);
      }
      stairsRef.current.count = 12;
      stairsRef.current.instanceMatrix.needsUpdate = true;
    }
  }, [roofY]);

  const floorByNum = useMemo(() => {
    const m = new Map<number, CompanyFloor>();
    for (const f of floors) m.set(f.floor_number, f);
    return m;
  }, [floors]);

  // Animation loop for environmental effects
  useFrame((state, delta) => {
    const dt = Math.min(delta, 0.05);
    if (southGlassRef.current) {
      const targetOpacity = cutaway ? 0.0 : isNight ? 0.18 : 0.12;
      const mat = southGlassRef.current.material as THREE.MeshPhysicalMaterial;
      mat.opacity = THREE.MathUtils.lerp(mat.opacity, targetOpacity, reducedMotion ? 1 : dt * 5);
      southGlassRef.current.visible = mat.opacity > 0.01;
    }

    if (elevatorLeftRef.current) {
      const targetElevY = activeFloor * HQ_FLOOR_HEIGHT + 1.8;
      elevatorLeftRef.current.position.y = THREE.MathUtils.lerp(
        elevatorLeftRef.current.position.y,
        targetElevY,
        reducedMotion ? 1 : dt * 4.0
      );
    }

    if (!animateEnvironment || reducedMotion) return;
    const t = state.clock.elapsedTime;
    if (elevatorRightRef.current) {
      elevatorRightRef.current.position.y = 2.6 + ((Math.cos(t * 0.2 + 1.1) + 1) * 0.5) * (10 * HQ_FLOOR_HEIGHT - 2.5);
    }
    if (atriumWaterRef.current) {
      const mat = atriumWaterRef.current.material as THREE.MeshPhysicalMaterial;
      mat.roughness = 0.05 + Math.sin(t * 1.5) * 0.02;
      mat.metalness = 0.15 + Math.sin(t * 0.7) * 0.03;
    }
    if (waterfallLeftRef.current && waterfallRightRef.current) {
      const shimmer = 0.45 + Math.sin(t * 3.5) * 0.1;
      (waterfallLeftRef.current.material as THREE.MeshPhysicalMaterial).opacity = shimmer;
      (waterfallRightRef.current.material as THREE.MeshPhysicalMaterial).opacity = shimmer;
    }
    if (fountainJetRef.current) {
      fountainJetRef.current.scale.y = 0.9 + Math.sin(t * 5) * 0.18;
    }
    // NEURON logo subtle pulse
    if (neuronBrandingRef.current) {
      neuronBrandingRef.current.children.forEach((child, i) => {
        if (child instanceof THREE.Mesh && child.material && 'emissiveIntensity' in child.material) {
          (child.material as THREE.MeshStandardMaterial).emissiveIntensity = 0.6 + Math.sin(t * 2 + i) * 0.25;
        }
      });
    }
  });

  return (
    <group>
      <HQCameraTransitioner
        preset={cameraPreset}
        nonce={cameraTransitionNonce}
        activeFloor={activeFloor}
        selectedEmployee={selectedEmployee}
        employees={employees}
        reducedMotion={reducedMotion}
        visitorActive={visitorActive}
        controlsRef={controlsRef}
      />

      <ArchitecturalSkyDome isNight={isNight} />

      {/* Premium IBL-Inspired Lighting Rig */}
      <group>
        {/* Primary Sunlight - matches sky dome azimuth */}
        <directionalLight
          position={[72, 110, 76]}
          intensity={isNight ? 0.55 : isDawnDusk ? 1.4 : 2.1}
          color={isNight ? "#8ab4f8" : isDawnDusk ? "#ffd6a5" : "#fffef0"}
          castShadow={castShadow}
          shadow-mapSize-width={quality === "high" || quality === "ultra" ? 4096 : 2048}
          shadow-mapSize-height={quality === "high" || quality === "ultra" ? 4096 : 2048}
          shadow-camera-left={-72}
          shadow-camera-right={72}
          shadow-camera-top={80}
          shadow-camera-bottom={-44}
          shadow-camera-near={8}
          shadow-camera-far={280}
          shadow-bias={-0.00025}
          shadow-normalBias={0.02}
        />
        {/* Atrium Warm Bounce - simulates GI from central spire */}
        <pointLight position={[0, roofY - 1.5, 2.5]} intensity={isNight ? 2.2 : 3.0} color="#fff5dc" distance={110} decay={1.8} />
        {/* Ground Fill - soft ambient from plaza reflection */}
        <pointLight position={[0, 8, 12]} intensity={isNight ? 0.9 : 1.4} color="#fef3c7" distance={70} decay={2} />
        {/* Cool Rim - defines building silhouette against sky */}
        <directionalLight
          position={[-48, 40, -52]}
          intensity={isNight ? 0.35 : 0.55}
          color={isNight ? "#5a8fd0" : "#a8d0ff"}
          castShadow={false}
        />
      </group>

      {/* Premium Campus Ground Plane with PBR Materials */}
      <mesh ref={groundRef} rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.08, 0]} receiveShadow={castShadow}>
        <circleGeometry args={[280, 64]} />
        <meshStandardMaterial
          map={archTextures.grassMap}
          color={isNight ? "#0d1f18" : "#5a8a50"}
          roughness={0.92}
          metalness={0.0}
          normalMap={archTextures.grassNormalMap}
          normalScale={new THREE.Vector2(0.5, 0.5)}
        />
      </mesh>

      {/* Stone Plaza with Premium PBR */}
      <mesh ref={plazaRef} rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, 6]} receiveShadow={castShadow}>
        <boxGeometry args={[104, 76, 0.06]} />
        <meshStandardMaterial
          map={archTextures.stoneMap}
          color={isNight ? "#2a3548" : "#fafafa"}
          roughness={0.72}
          metalness={0.02}
          normalMap={archTextures.stoneNormalMap}
          normalScale={new THREE.Vector2(0.8, 0.8)}
          aoMap={archTextures.stoneAOMap}
          aoMapIntensity={0.6}
        />
      </mesh>

      {/* Approach Walkway */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.0, 58]} receiveShadow={castShadow}>
        <planeGeometry args={[16, 60]} />
        <meshStandardMaterial
          map={archTextures.stoneMap}
          color={isNight ? "#2d3a4f" : "#f0ebe3"}
          roughness={0.78}
          metalness={0.02}
          normalMap={archTextures.stoneNormalMap}
          normalScale={new THREE.Vector2(0.6, 0.6)}
        />
      </mesh>

      {/* Twin Reflecting Pools with Premium Water Material */}
      {[-22, 22].map((px, i) => (
        <mesh key={`pool-${i}`} rotation={[-Math.PI / 2, 0, 0]} position={[px, 0.03, 38]}>
          <planeGeometry args={[19, 9]} />
          <meshPhysicalMaterial
            color={isNight ? "#0a2438" : "#6ab8e8"}
            roughness={0.03}
            metalness={0.18}
            clearcoat={1.0}
            clearcoatRoughness={0.02}
            ior={1.33}
            transmission={0.15}
            thickness={0.5}
            attenuationColor={isNight ? "#051522" : "#4ec5e8"}
            attenuationDistance={2.0}
          />
        </mesh>
      ))}

      {/* Eleven Sculptural Floors with Premium Materials */}
      {floorPlans.map((fp) => {
        const fl = fp.floorIndex;
        const baseY = fl * HQ_FLOOR_HEIGHT;
        const isSelected = fl === activeFloor;
        const isFocused = focusedFloor !== null && fl === focusedFloor;
        const isGround = fl === 0;
        
        // Calculate exploded offset for this floor
        const floorExplodedY = buildingViewMode === "exploded" ? baseY + currentExplodedOffset * fl * 1.2 : baseY;
        
        const info = floorByNum.get(fl);
        const accent = info?.accent_color ?? (fl === 10 ? "#f59e0b" : "#48DDF5");
        const isExecutive = fl === 10;

        return (
          <group key={fl} position={[0, floorExplodedY, 0]}>
            {/* Floor Slab with Architectural Concrete PBR */}
            <mesh
              geometry={fp.slabGeo}
              position={[0, 0.28, 0]}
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
                map={isGround ? archTextures.stoneMap : archTextures.concreteMap}
                color={isSelected ? "#ffffff" : isNight ? "#d0d8e8" : "#fcfdfd"}
                roughness={isGround ? 0.42 : 0.34}
                metalness={0.03}
                normalMap={isGround ? archTextures.stoneNormalMap : archTextures.concreteNormalMap}
                normalScale={new THREE.Vector2(0.7, 0.7)}
                emissive={isSelected ? accent : "#000000"}
                emissiveIntensity={isSelected ? 0.12 : 0}
                envMapIntensity={isGround ? 0.3 : 0.5}
              />
            </mesh>

            {/* Floor Slab with Architectural Concrete PBR */}
            <mesh
              geometry={fp.slabGeo}
              position={[0, 0.28, 0]}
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
                map={isGround ? archTextures.stoneMap : archTextures.concreteMap}
                color={
                  isFocused ? accent 
                  : isSelected ? "#ffffff" 
                  : isNight ? "#d0d8e8" : "#fcfdfd"
                }
                roughness={isGround ? 0.42 : 0.34}
                metalness={0.03}
                normalMap={isGround ? archTextures.stoneNormalMap : archTextures.concreteNormalMap}
                normalScale={new THREE.Vector2(0.7, 0.7)}
                emissive={isFocused ? accent : isSelected ? accent : "#000000"}
                emissiveIntensity={isFocused ? 0.3 : isSelected ? 0.12 : 0}
                envMapIntensity={isGround ? 0.3 : 0.5}
                transparent={buildingViewMode === "transparent"}
                opacity={buildingViewMode === "transparent" ? 0.3 : 1.0}
              />
            </mesh>

            {/* Refined Warm-Oak Balcony Lip Trim */}
            {fl > 0 && fl < 10 && (
              <mesh geometry={fp.woodAccentGeo} position={[0, 0.015, 0]}>
                <meshStandardMaterial
                  map={archTextures.woodMap}
                  roughness={0.48}
                  metalness={0.02}
                  normalMap={archTextures.woodNormalMap}
                  normalScale={new THREE.Vector2(0.6, 0.6)}
                  envMapIntensity={0.4}
                  transparent={buildingViewMode === "transparent"}
                  opacity={buildingViewMode === "transparent" ? 0.3 : 1.0}
                />
              </mesh>
            )}

            {/* Executive Floor Crown Accent */}
            {isExecutive && (
              <mesh geometry={fp.woodAccentGeo} position={[0, 0.015, 0]}>
                <meshStandardMaterial
                  map={archTextures.woodMap}
                  color="#8b6d42"
                  roughness={0.42}
                  metalness={0.03}
                  normalMap={archTextures.woodNormalMap}
                  normalScale={new THREE.Vector2(0.6, 0.6)}
                  emissive="#d4a85c"
                  emissiveIntensity={isNight ? 0.15 : 0.05}
                  transparent={buildingViewMode === "transparent"}
                  opacity={buildingViewMode === "transparent" ? 0.3 : 1.0}
                />
              </mesh>
            )}

            {/* Floor Labels with NEURON Branding */}
            {(isSelected || isFocused || fl === 0 || fl === 10) && (
              <Html position={[fp.eastEdgeX + 3.6, 2.2, 0]} center zIndexRange={[10, 0]}>
                <button
                  type="button"
                  onClick={() => onSelectFloor(fl)}
                  onDoubleClick={() => onEnterFloor(fl)}
                  style={{ backgroundColor: "rgba(6, 12, 22, 0.96)" }}
                  className={`whitespace-nowrap rounded-md border px-2.5 py-0.5 font-mono text-[10px] shadow-lg transition ${
                    isFocused
                      ? "border-amber-400 text-amber-200 shadow-amber-500/30"
                      : isSelected
                      ? "border-cyan-400 text-cyan-200 shadow-cyan-500/20"
                      : "border-slate-600 text-slate-100 hover:border-cyan-400/70"
                  }`}
                >
                  {fl === 10 ? "F10 · EXECUTIVE HQ" : fl === 0 ? "G · GRAND LOBBY" : `F${fl} · ${info?.name?.replace(/^Floor \d+\s*[—-]\s*/i, "") ?? `Level ${fl}`}`}
                </button>
              </Html>
            )}
          </group>
        );
      })}

      {/* Premium Multi-Layer Glass Curtain Walls */}
      {/* West Facade */}
      <mesh position={[-36.8, roofY / 2, -1.5]} rotation={[0, Math.PI / 2, 0]}>
        <planeGeometry args={[46, roofY]} />
        <meshPhysicalMaterial
          color="#f0f7ff"
          transparent
          opacity={buildingViewMode === "transparent" ? 0.45 : 0.14}
          roughness={0.02}
          metalness={0.1}
          clearcoat={1.0}
          clearcoatRoughness={0.01}
          ior={1.52}
          transmission={0.92}
          thickness={0.024}
          attenuationColor="#c8e4ff"
          attenuationDistance={8}
          side={THREE.DoubleSide}
          depthWrite={false}
        />
      </mesh>
      {/* East Facade */}
      <mesh position={[36.8, roofY / 2, -1.5]} rotation={[0, Math.PI / 2, 0]}>
        <planeGeometry args={[46, roofY]} />
        <meshPhysicalMaterial
          color="#f0f7ff"
          transparent
          opacity={buildingViewMode === "transparent" ? 0.45 : 0.14}
          roughness={0.02}
          metalness={0.1}
          clearcoat={1.0}
          clearcoatRoughness={0.01}
          ior={1.52}
          transmission={0.92}
          thickness={0.024}
          attenuationColor="#c8e4ff"
          attenuationDistance={8}
          side={THREE.DoubleSide}
          depthWrite={false}
        />
      </mesh>
      {/* North Facade (Atrium) */}
      <mesh position={[0, roofY / 2, -23.8]}>
        <planeGeometry args={[72, roofY]} />
        <meshPhysicalMaterial
          color="#eef8ff"
          transparent
          opacity={buildingViewMode === "transparent" ? 0.5 : 0.16}
          roughness={0.02}
          metalness={0.08}
          clearcoat={1.0}
          clearcoatRoughness={0.01}
          ior={1.52}
          transmission={0.9}
          thickness={0.028}
          attenuationColor="#b8ddff"
          attenuationDistance={10}
          side={THREE.DoubleSide}
          depthWrite={false}
        />
      </mesh>
      {/* South Facade (Animated Cutaway) */}
      <mesh ref={southGlassRef} position={[0, roofY / 2, 22]}>
        <planeGeometry args={[70, roofY]} />
        <meshPhysicalMaterial
          color="#eef8ff"
          transparent
          opacity={cutaway ? 0 : (buildingViewMode === "transparent" ? 0.45 : (isNight ? 0.14 : 0.1))}
          roughness={0.02}
          metalness={0.08}
          clearcoat={1.0}
          clearcoatRoughness={0.01}
          ior={1.52}
          transmission={0.9}
          thickness={0.028}
          attenuationColor="#b8ddff"
          attenuationDistance={10}
          side={THREE.DoubleSide}
          depthWrite={false}
        />
      </mesh>

      {/* Instanced Ultra-Thin Champagne-Gold Facade Mullions (1 draw call) */}
      <instancedMesh ref={mullionsRef} args={[undefined, undefined, 16]}>
        <boxGeometry args={[0.12, roofY, 0.22]} />
        <meshStandardMaterial
          color="#c9b07a"
          roughness={0.22}
          metalness={0.82}
          envMapIntensity={0.6}
        />
      </instancedMesh>

      {/* Instanced Grand Lobby Staircase with Premium Stone (1 draw call) */}
      <instancedMesh ref={stairsRef} args={[undefined, undefined, 12]} castShadow={castShadow} receiveShadow={castShadow}>
        <boxGeometry args={[5.8, 0.18, 0.8]} />
        <meshStandardMaterial
          map={archTextures.stoneMap}
          roughness={0.42}
          normalMap={archTextures.stoneNormalMap}
          normalScale={new THREE.Vector2(0.8, 0.8)}
        />
      </instancedMesh>

      {/* Soaring Parabolic Skylight Barrel Vault with Premium Metal */}
      <group position={[0, roofY, 0]}>
        {[-20, -12, -4, 4, 12].map((rz, idx) => (
          <mesh key={`arch-${idx}`} geometry={skylightArchGeo} position={[0, 0, rz]}>
            <meshStandardMaterial
              color="#e8eef6"
              roughness={0.2}
              metalness={0.78}
              envMapIntensity={0.8}
            />
          </mesh>
        ))}
        {/* Central Skylight Aperture */}
        <mesh position={[0, 6.2, -2]} rotation={[Math.PI / 2, 0, 0]} scale={[36, 22, 6]}>
          <cylinderGeometry args={[1, 1, 2.2, 28, 1, true, -Math.PI / 2, Math.PI]} />
          <meshPhysicalMaterial
            color="#f0f8ff"
            transparent
            opacity={0.22}
            roughness={0.03}
            metalness={0.06}
            clearcoat={0.95}
            side={THREE.DoubleSide}
            depthWrite={false}
          />
        </mesh>
        {/* NEURON Command Center Portal */}
        <Html position={[0, 13.5, 0]} center>
          <button
            type="button"
            onClick={onOpenCommandCenter}
            style={{ backgroundColor: "rgba(6, 12, 22, 0.96)" }}
            className="whitespace-nowrap rounded-lg border border-cyan-400/80 px-4 py-1.5 font-mono text-[11px] font-semibold tracking-wider text-cyan-200 shadow-2xl hover:border-cyan-300 hover:shadow-cyan-500/30 transition-all"
          >
            NEURON TITAN X · ENTER NEURAL COMMAND CENTER
          </button>
        </Html>
      </group>

      {/* Three Sculptural Diagonal Atrium Skybridges with Greenery */}
      {[2, 5, 8].map((fl, i) => (
        <group
          key={`bridge-${fl}`}
          position={[0, fl * HQ_FLOOR_HEIGHT + 0.25, i % 2 === 0 ? 4.6 : -1.6]}
          rotation={[0, i % 2 === 0 ? 0.18 : -0.18, 0]}
        >
          <mesh castShadow={castShadow} receiveShadow={castShadow}>
            <boxGeometry args={[26, 0.24, 3.4]} />
            <meshStandardMaterial
              map={archTextures.concreteMap}
              roughness={0.3}
              normalMap={archTextures.concreteNormalMap}
              normalScale={new THREE.Vector2(0.7, 0.7)}
            />
          </mesh>
          <mesh position={[0, -0.15, 0]}>
            <boxGeometry args={[25.6, 0.09, 3.2]} />
            <meshStandardMaterial
              map={archTextures.woodMap}
              roughness={0.5}
              normalMap={archTextures.woodNormalMap}
              normalScale={new THREE.Vector2(0.6, 0.6)}
            />
          </mesh>
          {[-1.65, 1.65].map((rz, ri) => (
            <mesh key={ri} position={[0, 0.68, rz]}>
              <boxGeometry args={[25.6, 1.1, 0.05]} />
              <meshPhysicalMaterial
                color="#e8f5ff"
                transparent
                opacity={0.3}
                roughness={0.03}
                depthWrite={false}
              />
            </mesh>
          ))}
          {/* Hanging Atrium Greenery - Premium */}
          {[-8.2, -3.2, 3.2, 8.2].map((vx, vi) => (
            <mesh key={`vine-${vi}`} position={[vx, -0.85, i % 2 === 0 ? 1.7 : -1.7]}>
              <boxGeometry args={[1.8, 1.3, 0.2]} />
              <meshStandardMaterial
                color={vi % 2 === 0 ? "#3a7d50" : "#489660"}
                roughness={0.82}
                normalMap={archTextures.leafNormalMap}
                normalScale={new THREE.Vector2(0.4, 0.4)}
              />
            </mesh>
          ))}
        </group>
      ))}

      {/* Monumental Central Architectural Tower */}
      <group position={[0, 0.3, -10.5]}>
        {/* Tapered Sculpted Central Spire */}
        <mesh position={[0, roofY * 0.5, 0]} castShadow={castShadow} receiveShadow={castShadow}>
          <cylinderGeometry args={[2.3, 3.8, roofY * 1.0, 24]} />
          <meshStandardMaterial
            map={archTextures.concreteMap}
            color="#fcfaf6"
            roughness={0.28}
            metalness={0.05}
            normalMap={archTextures.concreteNormalMap}
            normalScale={new THREE.Vector2(0.6, 0.6)}
          />
        </mesh>
        {/* Champagne Gold Architectural Collar Rings */}
        {[2, 4, 6, 8, 10].map((fl) => {
          const r = 3.8 - (fl / 11) * 1.5;
          return (
            <mesh key={`collar-${fl}`} position={[0, fl * HQ_FLOOR_HEIGHT, 0]} rotation={[Math.PI / 2, 0, 0]}>
              <torusGeometry args={[r + 0.14, 0.16, 12, 36]} />
              <meshStandardMaterial
                color="#d8b87a"
                emissive={isNight ? "#f59e0b" : "#d8b87a"}
                emissiveIntensity={isNight ? 0.65 : 0.22}
                roughness={0.18}
                metalness={0.9}
                envMapIntensity={0.8}
              />
            </mesh>
          );
        })}
        {/* Brushed Bronze Vertical Spine Flutes */}
        {[-1, 1].map((side, i) => (
          <mesh key={`flute-${i}`} position={[side * 2.8, roofY * 0.5, 1.5]}>
            <boxGeometry args={[0.22, roofY * 0.98, 0.3]} />
            <meshStandardMaterial color="#886844" roughness={0.28} metalness={0.82} envMapIntensity={0.6} />
          </mesh>
        ))}
        {/* Twin Cascading Waterfalls */}
        <mesh ref={waterfallLeftRef} position={[-3.6, 10.2, 2.5]}>
          <planeGeometry args={[1.8, 20]} />
          <meshPhysicalMaterial
            color="#b8e8fb"
            transparent
            opacity={0.48}
            roughness={0.05}
            metalness={0.1}
            clearcoat={1.0}
            side={THREE.DoubleSide}
            depthWrite={false}
          />
        </mesh>
        <mesh ref={waterfallRightRef} position={[3.6, 10.2, 2.5]}>
          <planeGeometry args={[1.8, 20]} />
          <meshPhysicalMaterial
            color="#b8e8fb"
            transparent
            opacity={0.48}
            roughness={0.05}
            metalness={0.1}
            clearcoat={1.0}
            side={THREE.DoubleSide}
            depthWrite={false}
          />
        </mesh>
      </group>

      {/* Suspended Champagne-Gold Atrium Halo Chandeliers */}
      {[18, 31, 44].map((hy, idx) => (
        <mesh key={`halo-${idx}`} position={[0, hy, 3]} rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[6.8 - idx * 0.8, 0.12, 12, 52]} />
          <meshStandardMaterial
            color="#e4c48a"
            emissive="#fff4dc"
            emissiveIntensity={isNight ? 1.8 : 0.65}
            roughness={0.18}
            metalness={0.88}
            envMapIntensity={0.9}
          />
        </mesh>
      ))}

      {/* Central Atrium Reflecting Pool + Gold Fountain + Stepping Stones */}
      <group position={[0, 0.3, 4.5]}>
        <mesh ref={atriumWaterRef} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.03, 0]}>
          <planeGeometry args={[8.2, 15]} />
          <meshPhysicalMaterial
            color={isNight ? "#0a2840" : "#72c0e0"}
            roughness={0.04}
            metalness={0.2}
            clearcoat={1.0}
            clearcoatRoughness={0.01}
            ior={1.33}
            transmission={0.25}
            thickness={0.8}
            attenuationColor={isNight ? "#061828" : "#58b8e0"}
            attenuationDistance={3.0}
          />
        </mesh>
        {/* Multi-Tier Gold Fountain */}
        <group position={[0, 0.06, 0]}>
          <mesh position={[0, 0.28, 0]}>
            <cylinderGeometry args={[2.1, 2.4, 0.5, 28]} />
            <meshStandardMaterial
              map={archTextures.stoneMap}
              color="#f5f1e8"
              roughness={0.32}
              normalMap={archTextures.stoneNormalMap}
              normalScale={new THREE.Vector2(0.8, 0.8)}
            />
          </mesh>
          <mesh position={[0, 0.8, 0]}>
            <cylinderGeometry args={[1.2, 0.4, 0.52, 24]} />
            <meshStandardMaterial
              color="#d8b87a"
              roughness={0.18}
              metalness={0.9}
              envMapIntensity={0.9}
            />
          </mesh>
          <mesh ref={fountainJetRef} position={[0, 2.1, 0]}>
            <coneGeometry args={[0.45, 2.5, 14, 1, true]} />
            <meshPhysicalMaterial
              color="#dafbff"
              transparent
              opacity={0.6}
              roughness={0.04}
              side={THREE.DoubleSide}
              depthWrite={false}
            />
          </mesh>
        </group>
          {/* Stepping Stone Bridges */}
          {[-5, 5].map((sz, si) => (
            <mesh key={`stone-${si}`} position={[0, 0.08, sz]}>
              <boxGeometry args={[5, 0.1, 1.4]} />
              <meshStandardMaterial
                map={archTextures.stoneMap}
                roughness={0.52}
                normalMap={archTextures.stoneNormalMap}
                normalScale={new THREE.Vector2(0.8, 0.8)}
              />
            </mesh>
          ))}
        </group>

      {/* Dual Panoramic Glass Elevators with Animated Cabs */}
      {[-4.6, 4.6].map((ex, i) => (
        <group key={`elev-${i}`} position={[ex, 0, -16.2]}>
          {/* Elevator Shaft Glass */}
          <mesh position={[0, roofY / 2, 0]}>
            <boxGeometry args={[2.8, roofY, 2.8]} />
            <meshPhysicalMaterial
              color="#dff3ff"
              transparent
              opacity={0.11}
              roughness={0.04}
              clearcoat={1.0}
              depthWrite={false}
            />
          </mesh>
          {/* Elevator Cab */}
          <group ref={i === 0 ? elevatorLeftRef : elevatorRightRef} position={[0, 4.5, 0]}>
            <mesh>
              <boxGeometry args={[2.4, 3.2, 2.4]} />
              <meshStandardMaterial
                color="#e8eef5"
                roughness={0.2}
                metalness={0.7}
                envMapIntensity={0.7}
              />
            </mesh>
            <mesh position={[0, 0, 1.25]}>
              <planeGeometry args={[1.8, 2.5]} />
              <meshStandardMaterial
                color="#48DDF5"
                emissive="#48DDF5"
                emissiveIntensity={0.75}
              />
            </mesh>
            {/* NEURON Logo on Cab */}
            <Html position={[0, 1.8, 1.3]} center>
              <div className="text-cyan-400 font-mono text-[10px] font-semibold tracking-wider">NEURON</div>
            </Html>
          </group>
        </group>
      ))}

      {/* Ground Floor Reception Pavilion */}
      <group position={[0, 0.3, 15]}>
        <mesh castShadow={castShadow} receiveShadow={castShadow}>
          <boxGeometry args={[11.5, 1.1, 2.2]} />
          <meshStandardMaterial
            map={archTextures.concreteMap}
            roughness={0.24}
            normalMap={archTextures.concreteNormalMap}
            normalScale={new THREE.Vector2(0.7, 0.7)}
          />
        </mesh>
        <mesh position={[0, 0.58, 0]}>
          <boxGeometry args={[11.8, 0.08, 2.4]} />
          <meshStandardMaterial
            map={archTextures.woodMap}
            roughness={0.45}
            normalMap={archTextures.woodNormalMap}
            normalScale={new THREE.Vector2(0.6, 0.6)}
          />
        </mesh>
        {[-10.8, 10.8].map((sx, idx) => (
          <group key={`lounge-${idx}`} position={[sx, 0, -1.8]}>
            <mesh position={[0, 0.3, 0]}>
              <boxGeometry args={[4.2, 0.5, 1.3]} />
              <meshStandardMaterial color="#3d4a5c" roughness={0.82} />
            </mesh>
            <mesh position={[0, 0.68, -0.52]}>
              <boxGeometry args={[4.2, 0.52, 0.26]} />
              <meshStandardMaterial color="#2a3548" roughness={0.82} />
            </mesh>
          </group>
        ))}
        {/* Reception Desk */}
        <group position={[0, 0, 5.2]}>
          <mesh position={[0, 0.55, 0]} castShadow={castShadow}>
            <boxGeometry args={[6.5, 1.1, 0.8]} />
            <meshStandardMaterial
              map={archTextures.concreteMap}
              color="#1a2230"
              roughness={0.25}
              metalness={0.65}
            />
          </mesh>
          <Html position={[0, 1.6, 0.5]} center>
            <div className="text-center">
              <div className="font-mono text-[11px] font-semibold text-cyan-300 tracking-wider">NEURON</div>
              <div className="text-[9px] text-slate-400">TITAN X HEADQUARTERS</div>
            </div>
          </Html>
        </group>
      </group>

      {/* NEURON Branding Monument at Plaza */}
      <group ref={neuronBrandingRef} position={[0, 0.5, 48]}>
        <mesh position={[0, 3.2, 0]} castShadow={castShadow}>
          <boxGeometry args={[0.6, 6.4, 0.6]} />
          <meshStandardMaterial
            color="#0a1424"
            roughness={0.15}
            metalness={0.85}
            emissive="#48DDF5"
            emissiveIntensity={0.7}
            envMapIntensity={0.9}
          />
        </mesh>
        <mesh position={[0, 0, 0]} rotation={[0, Math.PI / 2, 0]}>
          <planeGeometry args={[4, 1.2]} />
          <meshStandardMaterial
            color="#0a1424"
            transparent
            opacity={0.9}
            emissive="#48DDF5"
            emissiveIntensity={0.5}
            side={THREE.DoubleSide}
          />
        </mesh>
        <Html position={[0, -0.8, 0]} center>
          <div className="text-center">
            <div className="font-mono text-[10px] font-bold text-cyan-300 tracking-widest">NEURON</div>
            <div className="text-[8px] text-slate-400 tracking-wide">TITAN X</div>
          </div>
        </Html>
      </group>

      {/* Five Specialized Technology Laboratories */}
      <HQTechLabs
        animateEnvironment={animateEnvironment}
        reducedMotion={reducedMotion}
        dashboard={dashboard}
        activeMeetings={activeMeetings}
        activeZone={cameraPreset}
        onFocusZone={(zone) => {
          const flMap: Record<string, number> = { ai_lab: 8, robotics_lab: 9, innovation: 6, exec_boardroom: 10, ops_center: 5, security_soc: 6, data_vault: 7, design_studio: 3, qa_lab: 4, marketing_warroom: 3, finance_terminal: 2, hr_collab: 1 };
          onFocusPreset(zone, flMap[zone] ?? 0);
        }}
      />

      {/* GPU-Instanced Campus Landscaping */}
      <HQLandscaping isNight={isNight} castShadow={castShadow} />

      {/* GPU-Instanced Wing Offices & Conference Suites */}
      <HQOfficeFurnishing
        employees={employees}
        activeMeetings={activeMeetings}
        activeFloor={activeFloor}
        selectedEmployeeId={selectedEmployee?.id ?? null}
        castShadow={castShadow}
        onSelectFloor={onSelectFloor}
      />

      {/* 120 Realistic Human Employees */}
      <HQHumanWorkforce3D
        employees={employees}
        activeMeetings={activeMeetings}
        activeFloor={activeFloor}
        selectedEmployeeId={selectedEmployee?.id ?? null}
        quality={quality}
        animateEnvironment={animateEnvironment}
        reducedMotion={reducedMotion}
        onSelectEmployee={onSelectEmployee}
      />

      {/* Real-time Work Activity Visualization */}
      <WorkActivityVisual
        activeFloor={activeFloor}
        departments={dashboard?.departments ?? []}
        employees={employees}
        animateEnvironment={animateEnvironment}
        reducedMotion={reducedMotion}
        quality={quality}
      />
    </group>
  );
}
