import { useRef } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import * as THREE from "three";
import type { WorldAgent, WorldLocation } from "../../lib/types";

export type CameraMode =
  | "exterior_building"
  | "overview"
  | "top_down"
  | "cinematic"
  | "third_person"
  | "third_person_visitor"
  | "first_person_visitor"
  | "character_focus"
  | "full_body"
  | "face_closeup"
  | "front_portrait"
  | "three_quarter_portrait"
  | "side_portrait"
  | "eye_level"
  | "follow"
  | "workstation"
  | "desk"
  | "meeting"
  | "neural_core"
  | "district"
  | "free";

interface AABB {
  minX: number;
  maxX: number;
  minY: number;
  maxY: number;
  minZ: number;
  maxZ: number;
}

function getAgentWorldPos(
  agent: WorldAgent,
  locations: WorldLocation[],
  agentPositionsRef: React.MutableRefObject<Record<string, THREE.Vector3>>
): THREE.Vector3 {
  const livePos = agentPositionsRef.current[agent.id];
  if (livePos) return livePos.clone();
  const loc = locations.find((l) => l.id === agent.current_location_id);
  return new THREE.Vector3((loc?.pos_x ?? 0) * 1.8, 0.305, (loc?.pos_z ?? 0) * 1.8);
}

/**
 * Collision resolver keeping the camera inside the architectural perimeter and outside
 * monitor/desk/Neural Core geometry.
 */
function resolveCameraCollisions(
  camPos: THREE.Vector3,
  lookPos: THREE.Vector3,
  locations: WorldLocation[]
): void {
  // Perimeter walls & atrium ceiling (strictly below y=14.0 ceiling beams)
  camPos.x = THREE.MathUtils.clamp(camPos.x, -31.5, 31.5);
  camPos.y = THREE.MathUtils.clamp(camPos.y, 0.65, 13.6);
  camPos.z = THREE.MathUtils.clamp(camPos.z, -30.5, 32.0);

  // Keep outside central Neural Core sphere/pedestal (r < 3.6, y < 4.5)
  const coreDistXZ = Math.hypot(camPos.x, camPos.z);
  if (coreDistXZ < 3.6 && camPos.y < 4.6) {
    const pushAngle = Math.atan2(camPos.z, camPos.x);
    camPos.x = Math.cos(pushAngle) * 3.75;
    camPos.z = Math.sin(pushAngle) * 3.75;
  }

  // Push clear of workstation desk & monitor AABBs
  for (const loc of locations) {
    if (loc.district_type === "core" || loc.district_type === "collaboration") continue;
    const lx = loc.pos_x * 1.8;
    const lz = loc.pos_z * 1.8;
    const box: AABB = {
      minX: lx - 1.38,
      maxX: lx + 1.38,
      minY: 0.3,
      maxY: 2.15,
      minZ: lz - 2.15,
      maxZ: lz - 0.95,
    };
    const inBox =
      camPos.x >= box.minX &&
      camPos.x <= box.maxX &&
      camPos.y >= box.minY &&
      camPos.y <= box.maxY &&
      camPos.z >= box.minZ &&
      camPos.z <= box.maxZ;
    if (inBox) {
      // Push laterally/upward clear of monitor toward camera sightline side
      const side = lookPos.x >= lx ? 1.55 : -1.55;
      camPos.x = lx + side;
      camPos.z = Math.max(camPos.z, box.maxZ + 0.35);
    }
  }
}

export interface WorldCameraRigProps {
  mode: CameraMode;
  selectedAgent: WorldAgent | null;
  selectedDistrict: WorldLocation | null;
  locations: WorldLocation[];
  agentPositionsRef: React.MutableRefObject<Record<string, THREE.Vector3>>;
  agentYawsRef: React.MutableRefObject<Record<string, number>>;
  controlsRef: React.RefObject<OrbitControlsImpl | null>;
  distanceScale?: number;
  fov?: number;
  smoothing?: number;
  visitorPosRef?: React.MutableRefObject<THREE.Vector3>;
  visitorYawRef?: React.MutableRefObject<number>;
  isExterior?: boolean;
}

export function WorldCameraRig({
  mode,
  selectedAgent,
  selectedDistrict,
  locations,
  agentPositionsRef,
  agentYawsRef,
  controlsRef,
  distanceScale = 1.0,
  fov = 44,
  smoothing = 0.12,
  visitorPosRef,
  visitorYawRef,
  isExterior = false,
}: WorldCameraRigProps) {
  const { camera } = useThree();
  const targetVec = useRef(new THREE.Vector3(0, 17, 26));
  const lookVec = useRef(new THREE.Vector3(0, 1.2, 1.5));

  useFrame((state, delta) => {
    // Update FOV smoothly when adjusted by user
    if (camera instanceof THREE.PerspectiveCamera && Math.abs(camera.fov - fov) > 0.05) {
      camera.fov = THREE.MathUtils.lerp(camera.fov, fov, Math.min(1, delta * 6));
      camera.updateProjectionMatrix();
    }

    if (mode === "free") return;

    const dScale = THREE.MathUtils.clamp(distanceScale, 0.55, 2.0);
    const agent = selectedAgent;
    const isAtWorkstation = agent
      ? locations.find((l) => l.id === agent.current_location_id)?.district_type !== "collaboration"
      : false;

    if (mode === "exterior_building") {
      targetVec.current.set(34 * dScale, 28 * dScale, 58 * dScale);
      lookVec.current.set(0, 18, -2);
    } else if (mode === "third_person_visitor" && visitorPosRef && visitorYawRef) {
      const vp = visitorPosRef.current;
      const yaw = visitorYawRef.current;
      const fx = -Math.sin(yaw);
      const fz = -Math.cos(yaw);
      targetVec.current.set(vp.x - fx * 3.8 * dScale, vp.y + 2.1, vp.z - fz * 3.8 * dScale);
      lookVec.current.set(vp.x + fx * 2.5, vp.y + 1.35, vp.z + fz * 2.5);
    } else if (mode === "first_person_visitor" && visitorPosRef && visitorYawRef) {
      const vp = visitorPosRef.current;
      const yaw = visitorYawRef.current;
      const fx = -Math.sin(yaw);
      const fz = -Math.cos(yaw);
      targetVec.current.set(vp.x, vp.y + 1.62, vp.z);
      lookVec.current.set(vp.x + fx * 6.0, vp.y + 1.55, vp.z + fz * 6.0);
    } else if (mode === "overview") {
      targetVec.current.set(0, 11.4 * dScale, 24.5 * dScale);
      lookVec.current.set(0, 1.2, 1.5);
    } else if (mode === "top_down") {
      targetVec.current.set(0, 13.4 * dScale, 6.0 * dScale);
      lookVec.current.set(0, 0.5, 0);
    } else if (mode === "cinematic") {
      const a = state.clock.elapsedTime * 0.14;
      targetVec.current.set(Math.sin(a) * 21 * dScale, 7.8, Math.cos(a) * 21 * dScale);
      lookVec.current.set(0, 1.4, 0);
    } else if (mode === "eye_level") {
      targetVec.current.set(0, 1.75, 14.5 * dScale);
      lookVec.current.set(0, 1.5, 0);
    } else if (mode === "meeting") {
      targetVec.current.set(3.8 * dScale, 4.4, 22.8);
      lookVec.current.set(0, 1.1, 18);
    } else if (mode === "neural_core") {
      targetVec.current.set(4.8 * dScale, 4.6, 6.5 * dScale);
      lookVec.current.set(0, 2.5, 0);
    } else if ((mode === "desk" || mode === "workstation") && agent) {
      const loc = locations.find((l) => l.id === agent.current_location_id) ??
        locations.find((l) => l.id === agent.home_location_id);
      const x = (loc?.pos_x ?? 0) * 1.8;
      const z = (loc?.pos_z ?? 0) * 1.8;
      // Over-the-shoulder view clearly framing both character & screen
      targetVec.current.set(x + 1.55 * dScale, 2.1, z + 1.55 * dScale);
      lookVec.current.set(x, 1.25, z - 1.35);
    } else if ((mode === "third_person" || mode === "follow") && agent) {
      const p = getAgentWorldPos(agent, locations, agentPositionsRef);
      const yaw = agentYawsRef.current[agent.id] ?? Math.PI;
      const fx = Math.sin(yaw);
      const fz = Math.cos(yaw);
      const rx = Math.cos(yaw);
      const rz = -Math.sin(yaw);
      // Third-person rear-right shoulder follow
      targetVec.current.set(
        p.x - fx * 2.4 * dScale + rx * 0.75,
        p.y + 1.85,
        p.z - fz * 2.4 * dScale + rz * 0.75
      );
      lookVec.current.set(p.x, p.y + 1.15, p.z);
    } else if ((mode === "full_body" || mode === "character_focus") && agent) {
      const p = getAgentWorldPos(agent, locations, agentPositionsRef);
      const yaw = agentYawsRef.current[agent.id] ?? Math.PI;
      const fx = Math.sin(yaw);
      const fz = Math.cos(yaw);
      const rx = Math.cos(yaw);
      const rz = -Math.sin(yaw);
      if (isAtWorkstation) {
        // Seated at workstation (-Z): unobstructed 3/4 side-front angle clear of monitor!
        targetVec.current.set(p.x + 1.75 * dScale, p.y + 1.35, p.z + 1.25 * dScale);
      } else {
        targetVec.current.set(
          p.x + fx * 2.2 * dScale + rx * 0.95,
          p.y + 1.2,
          p.z + fz * 2.2 * dScale + rz * 0.95
        );
      }
      lookVec.current.set(p.x, p.y + 0.85, p.z);
    } else if (
      (mode === "face_closeup" ||
        mode === "front_portrait" ||
        mode === "three_quarter_portrait" ||
        mode === "side_portrait") &&
      agent
    ) {
      const p = getAgentWorldPos(agent, locations, agentPositionsRef);
      const yaw = agentYawsRef.current[agent.id] ?? Math.PI;
      const fx = Math.sin(yaw);
      const fz = Math.cos(yaw);
      const rx = Math.cos(yaw);
      const rz = -Math.sin(yaw);
      const isClose = mode === "face_closeup";
      const fDist = (isClose ? 0.85 : 1.15) * dScale;
      const headH = p.y + (isClose ? 1.18 : 1.12);

      if (mode === "side_portrait") {
        targetVec.current.set(p.x + rx * 1.45 * dScale, headH + 0.06, p.z + rz * 1.45 * dScale);
      } else if (isAtWorkstation) {
        // Unobstructed 3/4 front-right view beside monitor (-0.65 Z in workstation coords is right in front of desk edge!)
        targetVec.current.set(
          p.x + (isClose ? 0.68 : 0.92) * dScale,
          headH + 0.08,
          p.z - (isClose ? 0.48 : 0.35) * dScale
        );
      } else if (mode === "three_quarter_portrait") {
        targetVec.current.set(
          p.x + fx * 0.85 * dScale + rx * 0.65 * dScale,
          headH + 0.08,
          p.z + fz * 0.85 * dScale + rz * 0.65 * dScale
        );
      } else {
        targetVec.current.set(p.x + fx * fDist, headH + 0.06, p.z + fz * fDist);
      }
      lookVec.current.set(p.x, headH, p.z);
    } else if (mode === "district" && selectedDistrict) {
      const sx = selectedDistrict.pos_x * 1.8;
      const sz = selectedDistrict.pos_z * 1.8;
      targetVec.current.set(sx + 4.5 * dScale, 5.8, sz + 7.0 * dScale);
      lookVec.current.set(sx, 1.0, sz);
    } else {
      return;
    }

    if (!isExterior && mode !== "exterior_building") {
      resolveCameraCollisions(targetVec.current, lookVec.current, locations);
    }

    const smooth = Math.min(1, delta * (3.5 + smoothing * 25));
    camera.position.lerp(targetVec.current, smooth);
    if (controlsRef.current) {
      controlsRef.current.target.lerp(lookVec.current, smooth);
      controlsRef.current.update();
    } else {
      camera.lookAt(lookVec.current);
    }
  });

  return null;
}
