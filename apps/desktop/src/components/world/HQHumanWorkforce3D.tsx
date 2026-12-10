import { Suspense, useEffect, useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import { Html, useGLTF } from "@react-three/drei";
import * as THREE from "three";
import type { ActiveCompanyMeeting, CompanyEmployee } from "../../lib/api";
import { cloneAndStyleCharacter, type WorldQuality } from "./AgentCharacter3D";
import { captureRigRestFrames, findRigBone, retargetClipForRig } from "./animationRetarget";
import {
  applyFacialMorphTargets,
  applyProceduralCharacterPosture,
  resetBonesToRest,
  type RigBonesCache,
} from "./characterAnimator";
import { resolveCharacterProfile } from "./characterCatalog120";
import { HQ_FLOOR_HEIGHT } from "./hqGeometry";
import {
  computeHQFloorPath,
  computeLoungeWaypoint,
  computeMeetingSeat,
  computeWingWorkstation,
  resolveFloorCollision,
} from "./hqFloorNavigation";

export interface HQHumanWorkforce3DProps {
  employees: CompanyEmployee[];
  activeMeetings: ActiveCompanyMeeting[];
  activeFloor: number;
  selectedEmployeeId: string | null;
  quality: WorldQuality | "ultra";
  animateEnvironment: boolean;
  reducedMotion: boolean;
  onSelectEmployee: (emp: CompanyEmployee) => void;
}

export interface EmployeeSpatialAssignment {
  emp: CompanyEmployee;
  slotIndex: number;
  homeFloor: number;
  targetFloor: number;
  deskX: number;
  deskY: number;
  deskZ: number;
  deskYaw: number;
  goalX: number;
  goalY: number;
  goalZ: number;
  goalYaw: number;
  activityMode: "working" | "meeting" | "waiting_approval" | "paused" | "idle_seated" | "idle_lounge";
  meetingTitle?: string;
  meetingSeatIdx?: number;
  statusColor: string;
}

const STATUS_COLORS: Record<string, string> = {
  working: "#48DDF5",
  running: "#48DDF5",
  executing: "#48DDF5",
  communicating: "#38bdf8",
  meeting: "#38bdf8",
  waiting_approval: "#F2A65A",
  blocked: "#F2A65A",
  failed: "#FF5C69",
  paused: "#94a3b8",
  idle: "#55D69E",
};

function lerpAngle(current: number, target: number, t: number): number {
  let diff = ((target - current + Math.PI) % (Math.PI * 2)) - Math.PI;
  if (diff < -Math.PI) diff += Math.PI * 2;
  return current + diff * t;
}

const SEATED_HIP_DROP_Y = -0.39;

function HQRiggedEmployee({
  assignment,
  isSelected,
  isFocusedFloor,
  quality,
  animateEnvironment,
  reducedMotion,
  sharedPositionsRef,
  onSelect,
}: {
  assignment: EmployeeSpatialAssignment;
  isSelected: boolean;
  isFocusedFloor: boolean;
  quality: WorldQuality | "ultra";
  animateEnvironment: boolean;
  reducedMotion: boolean;
  sharedPositionsRef: React.MutableRefObject<Record<string, THREE.Vector3>>;
  onSelect: (emp: CompanyEmployee) => void;
}) {
  const { emp } = assignment;
  const profile = useMemo(
    () => resolveCharacterProfile(emp.id, emp.name, emp.role),
    [emp.id, emp.name, emp.role]
  );

  const characterGltf = useGLTF(profile.modelPath);
  const animGltf = useGLTF("/models/agents/Xbot.glb");

  const { cloned, normalizedScale, yOffset, ownedGeoms, ownedMats } = useMemo(
    () => cloneAndStyleCharacter(characterGltf.scene, profile, emp.name),
    [characterGltf.scene, profile, emp.name]
  );

  useEffect(() => {
    return () => {
      for (const m of ownedMats) m.dispose();
      for (const g of ownedGeoms) g.dispose();
    };
  }, [ownedGeoms, ownedMats]);

  useEffect(() => {
    const cast = quality !== "low" && isFocusedFloor;
    cloned.traverse((obj) => {
      if ((obj as THREE.Mesh).isMesh) {
        (obj as THREE.Mesh).castShadow = cast;
      }
    });
  }, [cloned, quality, isFocusedFloor]);

  const restFrames = useMemo(() => captureRigRestFrames(cloned), [cloned]);
  const mixer = useMemo(() => new THREE.AnimationMixer(cloned), [cloned]);

  const actions = useMemo(() => {
    const map: Record<string, THREE.AnimationAction> = {};
    const nativeNames = new Set(characterGltf.animations.map((c) => c.name.toLowerCase()));
    const hasNativeLocomotion = nativeNames.has("idle") && nativeNames.has("walk");
    const sourceClips = hasNativeLocomotion ? characterGltf.animations : animGltf.animations;

    for (const clip of sourceClips) {
      const key = clip.name.toLowerCase();
      if (["idle", "walk", "run"].includes(key)) {
        const retargeted = hasNativeLocomotion
          ? retargetClipForRig(clip, characterGltf.scene, cloned, key)
          : retargetClipForRig(clip, animGltf.scene, cloned, key);
        if (retargeted.tracks.length > 0) {
          map[key] = mixer.clipAction(retargeted);
        }
      }
    }
    return map;
  }, [animGltf.animations, animGltf.scene, characterGltf.animations, characterGltf.scene, cloned, mixer]);

  const activeActionRef = useRef<THREE.AnimationAction | null>(null);
  const activeClipKeyRef = useRef<string>("");

  useEffect(() => {
    const idleAction = actions["idle"];
    if (idleAction) {
      idleAction.reset().play();
      mixer.update(0.016);
      activeActionRef.current = idleAction;
      activeClipKeyRef.current = "idle";
    }
    return () => {
      mixer.stopAllAction();
    };
  }, [actions, mixer]);

  const bones: RigBonesCache = useMemo(
    () => ({
      hips: findRigBone(cloned, "Hips"),
      neck: findRigBone(cloned, "Neck"),
      head: findRigBone(cloned, "Head"),
      spine: findRigBone(cloned, "Spine1"),
      spine2: findRigBone(cloned, "Spine2"),
      leftArm: findRigBone(cloned, "LeftArm"),
      rightArm: findRigBone(cloned, "RightArm"),
      leftForeArm: findRigBone(cloned, "LeftForeArm"),
      rightForeArm: findRigBone(cloned, "RightForeArm"),
      leftHand: findRigBone(cloned, "LeftHand"),
      rightHand: findRigBone(cloned, "RightHand"),
      leftUpLeg: findRigBone(cloned, "LeftUpLeg"),
      rightUpLeg: findRigBone(cloned, "RightUpLeg"),
      leftLeg: findRigBone(cloned, "LeftLeg"),
      rightLeg: findRigBone(cloned, "RightLeg"),
      leftFoot: findRigBone(cloned, "LeftFoot"),
      rightFoot: findRigBone(cloned, "RightFoot"),
      leftEye: findRigBone(cloned, "LeftEye"),
      rightEye: findRigBone(cloned, "RightEye"),
    }),
    [cloned]
  );

  const morphMeshes = useMemo(() => {
    const list: THREE.Mesh[] = [];
    cloned.traverse((obj) => {
      if ((obj as THREE.Mesh).isMesh) {
        const mesh = obj as THREE.Mesh;
        if (mesh.morphTargetDictionary && mesh.morphTargetInfluences) {
          list.push(mesh);
        }
      }
    });
    return list;
  }, [cloned]);

  const rootRef = useRef<THREE.Group>(null);
  const modelGroupRef = useRef<THREE.Group>(null);
  const currentFloorRef = useRef<number>(assignment.homeFloor);
  const elevatorPhaseRef = useRef<"none" | "to_elev" | "riding" | "from_elev">("none");
  const waypointsRef = useRef<Array<{ x: number; z: number }>>([]);
  const lastGoalKeyRef = useRef<string>("");
  const sitBlendRef = useRef<number>(assignment.activityMode === "idle_lounge" ? 0 : 1);
  const frameCounterRef = useRef<number>(assignment.slotIndex);

  const switchClip = (clipKey: string, timeScale = 1.0) => {
    const next = actions[clipKey] ?? actions["idle"];
    if (!next) return;
    next.timeScale = timeScale;
    if (activeClipKeyRef.current === clipKey) return;
    const prev = activeActionRef.current;
    next.reset().setEffectiveTimeScale(timeScale).setEffectiveWeight(1).play();
    if (prev && prev !== next) {
      prev.crossFadeTo(next, 0.25, true);
    }
    activeActionRef.current = next;
    activeClipKeyRef.current = clipKey;
  };

  useFrame((state, delta) => {
    if (!rootRef.current) return;
    const dt = Math.min(delta, 0.05);
    const pos = rootRef.current.position;
    const t = state.clock.elapsedTime;
    frameCounterRef.current += 1;

    sharedPositionsRef.current[emp.id] = pos;

    // Periodic patrol toggle for idle employees so corridors & skybridges have natural corporate life
    let effGoalX = assignment.goalX;
    let effGoalZ = assignment.goalZ;
    let effGoalYaw = assignment.goalYaw;
    let effShouldSit = assignment.activityMode !== "idle_lounge";

    if (
      assignment.activityMode === "idle_seated" &&
      animateEnvironment &&
      !reducedMotion &&
      assignment.slotIndex % 4 === 1
    ) {
      const cycle = Math.floor((t + assignment.slotIndex * 9.3) / 24) % 2;
      if (cycle === 1) {
        const lounge = computeLoungeWaypoint(assignment.targetFloor, assignment.slotIndex);
        effGoalX = lounge.x;
        effGoalZ = lounge.z;
        effGoalYaw = lounge.yaw;
        effShouldSit = false;
      }
    }

    // Check cross-floor elevator transition (e.g., Department Lead riding glass elevator to Floor 10 All-Hands)
    const elevX = assignment.slotIndex % 2 === 0 ? -4.2 : 4.2;
    const elevLobbyZ = -12.3;
    if (currentFloorRef.current !== assignment.targetFloor && elevatorPhaseRef.current === "none") {
      elevatorPhaseRef.current = "to_elev";
      lastGoalKeyRef.current = "";
    }

    let stepTargetX = effGoalX;
    let stepTargetZ = effGoalZ;
    const targetFloorY = assignment.targetFloor * HQ_FLOOR_HEIGHT + 0.28;

    if (elevatorPhaseRef.current === "to_elev") {
      stepTargetX = elevX;
      stepTargetZ = elevLobbyZ;
      if (Math.hypot(pos.x - elevX, pos.z - elevLobbyZ) < 0.45) {
        elevatorPhaseRef.current = "riding";
      }
    } else if (elevatorPhaseRef.current === "riding") {
      pos.x = THREE.MathUtils.lerp(pos.x, elevX, dt * 6);
      pos.z = THREE.MathUtils.lerp(pos.z, -14.2, dt * 6);
      const yDiff = targetFloorY - pos.y;
      const climbStep = Math.sign(yDiff) * Math.min(Math.abs(yDiff), dt * 9.5);
      pos.y += climbStep;
      rootRef.current.rotation.y = lerpAngle(rootRef.current.rotation.y, 0, dt * 8);
      sitBlendRef.current = THREE.MathUtils.lerp(sitBlendRef.current, 0, dt * 8);
      if (modelGroupRef.current) {
        modelGroupRef.current.position.y = SEATED_HIP_DROP_Y * sitBlendRef.current;
      }
      switchClip("idle", 1.0);
      mixer.update(dt);
      if (Math.abs(targetFloorY - pos.y) < 0.06) {
        pos.y = targetFloorY;
        currentFloorRef.current = assignment.targetFloor;
        elevatorPhaseRef.current = "from_elev";
        pos.z = elevLobbyZ;
        lastGoalKeyRef.current = "";
      }
      return;
    } else if (elevatorPhaseRef.current === "from_elev") {
      elevatorPhaseRef.current = "none";
      lastGoalKeyRef.current = "";
    }

    pos.y = THREE.MathUtils.lerp(pos.y, currentFloorRef.current * HQ_FLOOR_HEIGHT + 0.28, dt * 10);

    const goalKey = `${currentFloorRef.current}:${stepTargetX.toFixed(2)}:${stepTargetZ.toFixed(2)}`;
    if (goalKey !== lastGoalKeyRef.current) {
      lastGoalKeyRef.current = goalKey;
      waypointsRef.current = computeHQFloorPath(
        currentFloorRef.current,
        pos.x,
        pos.z,
        stepTargetX,
        stepTargetZ
      );
    }

    const activeWp = waypointsRef.current[0] ?? { x: stepTargetX, z: stepTargetZ };
    const distToWp = Math.hypot(activeWp.x - pos.x, activeWp.z - pos.z);
    const distToFinal = Math.hypot(stepTargetX - pos.x, stepTargetZ - pos.z);

    if (waypointsRef.current.length > 1 && distToWp < 0.38) {
      waypointsRef.current.shift();
    }

    const isMoving =
      animateEnvironment &&
      !reducedMotion &&
      assignment.activityMode !== "paused" &&
      distToFinal > 0.22;

    if (isMoving) {
      const wp = waypointsRef.current[0] ?? { x: stepTargetX, z: stepTargetZ };
      const dx = wp.x - pos.x;
      const dz = wp.z - pos.z;
      const segLen = Math.hypot(dx, dz) || 1;
      const walkSpeed = 2.15;
      const step = Math.min(segLen, walkSpeed * dt);

      // Gentle personal-space repulsion from nearby rigged colleagues on the same floor
      let sepX = 0;
      let sepZ = 0;
      for (const [otherId, otherPos] of Object.entries(sharedPositionsRef.current)) {
        if (otherId === emp.id || Math.abs(otherPos.y - pos.y) > 1.0) continue;
        const odx = pos.x - otherPos.x;
        const odz = pos.z - otherPos.z;
        const od2 = odx * odx + odz * odz;
        if (od2 > 0.001 && od2 < 0.68 * 0.68) {
          const od = Math.sqrt(od2);
          const push = (0.68 - od) * 1.1 * dt;
          sepX += (odx / od) * push;
          sepZ += (odz / od) * push;
        }
      }

      const candidateX = pos.x + (dx / segLen) * step + sepX;
      const candidateZ = pos.z + (dz / segLen) * step + sepZ;
      const resolved = resolveFloorCollision(currentFloorRef.current, pos.x, pos.z, candidateX, candidateZ, false);
      pos.x = resolved.x;
      pos.z = resolved.z;

      const travelYaw = Math.atan2(dx, dz);
      rootRef.current.rotation.y = lerpAngle(rootRef.current.rotation.y, travelYaw, Math.min(1, dt * 8.5));
      sitBlendRef.current = THREE.MathUtils.lerp(sitBlendRef.current, 0, Math.min(1, dt * 9));
      switchClip("walk", 1.02);
    } else {
      rootRef.current.rotation.y = lerpAngle(rootRef.current.rotation.y, effGoalYaw, Math.min(1, dt * 7));
      const targetSit = effShouldSit ? 1 : 0;
      sitBlendRef.current = THREE.MathUtils.lerp(sitBlendRef.current, targetSit, Math.min(1, dt * 7));
      switchClip("idle", 1.0);
    }

    if (modelGroupRef.current) {
      modelGroupRef.current.position.y = SEATED_HIP_DROP_Y * sitBlendRef.current;
    }

    // M1 8GB Optimization: stride animation skinning updates on non-focused floors
    const stride = isFocusedFloor || isSelected || isMoving ? 1 : 2;
    if (frameCounterRef.current % stride !== 0) return;

    resetBonesToRest(bones, restFrames);
    if (animateEnvironment && !reducedMotion && assignment.activityMode !== "paused") {
      mixer.update(dt * stride);
    }

    let postureAnim: "idle" | "walk" | "sit" | "work" | "talk" | "listen" | "gesture" = "idle";
    let expression: "neutral" | "smile" | "concentrate" = "neutral";

    if (isMoving) {
      postureAnim = "walk";
    } else if (assignment.activityMode === "meeting") {
      const speakerSlot = Math.floor(t / 3.4) % 4;
      const isSpeaking = (assignment.meetingSeatIdx ?? 0) % 4 === speakerSlot;
      postureAnim = isSpeaking ? "talk" : "listen";
      expression = isSpeaking ? "smile" : "concentrate";
    } else if (assignment.activityMode === "working") {
      postureAnim = "work";
      expression = "concentrate";
    } else if (assignment.activityMode === "waiting_approval") {
      postureAnim = "gesture";
      expression = "concentrate";
    } else if (sitBlendRef.current > 0.45) {
      postureAnim = "sit";
    }

    applyProceduralCharacterPosture(bones, restFrames, {
      animation: postureAnim,
      expression,
      sitBlend: sitBlendRef.current,
      elapsed: animateEnvironment && !reducedMotion ? t : 0,
      seedOffset: assignment.slotIndex,
      isSoldier: false,
    });
    if (morphMeshes.length > 0 && isFocusedFloor) {
      applyFacialMorphTargets(morphMeshes, expression, t, assignment.slotIndex);
    }
  });

  return (
    <group
      ref={rootRef}
      position={[assignment.deskX, assignment.deskY, assignment.deskZ]}
      rotation={[0, assignment.deskYaw, 0]}
      onClick={(e) => {
        e.stopPropagation();
        onSelect(emp);
      }}
    >
      {/* Subtle grounded status halo */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 0]}>
        <ringGeometry args={[isSelected ? 0.34 : 0.24, isSelected ? 0.46 : 0.31, 20]} />
        <meshBasicMaterial
          color={isSelected ? "#48DDF5" : assignment.statusColor}
          transparent
          opacity={isSelected ? 0.95 : 0.65}
          side={THREE.DoubleSide}
        />
      </mesh>

      <group ref={modelGroupRef}>
        <primitive
          object={cloned}
          scale={[
            normalizedScale * profile.proportionScale[0],
            normalizedScale * profile.proportionScale[1],
            normalizedScale * profile.proportionScale[2],
          ]}
          position={[0, yOffset, 0]}
        />
      </group>

      {/* Clean floating badge ONLY when selected, actively working on a task, or waiting approval on focused floor */}
      {(isSelected ||
        (isFocusedFloor &&
          (assignment.activityMode === "working" || assignment.activityMode === "waiting_approval"))) && (
        <Html position={[0, profile.targetHeight + 0.26, 0]} center>
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              onSelect(emp);
            }}
            style={{ backgroundColor: "rgba(7, 15, 26, 0.95)" }}
            className={`whitespace-nowrap rounded-md border px-2 py-0.5 font-mono text-[9px] font-semibold shadow-lg ${
              assignment.activityMode === "working"
                ? "border-cyan-400 text-cyan-200"
                : assignment.activityMode === "waiting_approval"
                ? "border-amber-400 text-amber-200"
                : "border-slate-500 text-slate-100"
            }`}
          >
            {emp.name} ·{" "}
            {assignment.activityMode === "working"
              ? "LIVE WORKING"
              : assignment.activityMode === "waiting_approval"
              ? "APPROVAL NEEDED"
              : assignment.activityMode === "meeting"
              ? "IN MEETING"
              : emp.role}
          </button>
        </Html>
      )}
    </group>
  );
}

/**
 * GPU-Instanced Distant-Floor Human Cohort (for floors outside the active GLB budget).
 * Uses each employee's exact `resolveCharacterProfile()` height, skin tone, hair color,
 * top/bottom attire, and live meeting/workstation seat coordinates in < 8 draw calls.
 */
function HQDistantFloorCohort({
  assignments,
  selectedEmployeeId,
  animateEnvironment,
  reducedMotion,
  castShadow,
  onSelect,
}: {
  assignments: EmployeeSpatialAssignment[];
  selectedEmployeeId: string | null;
  animateEnvironment: boolean;
  reducedMotion: boolean;
  castShadow: boolean;
  onSelect: (emp: CompanyEmployee) => void;
}) {
  const leftLegRef = useRef<THREE.InstancedMesh>(null);
  const rightLegRef = useRef<THREE.InstancedMesh>(null);
  const pelvisRef = useRef<THREE.InstancedMesh>(null);
  const torsoRef = useRef<THREE.InstancedMesh>(null);
  const leftArmRef = useRef<THREE.InstancedMesh>(null);
  const rightArmRef = useRef<THREE.InstancedMesh>(null);
  const headRef = useRef<THREE.InstancedMesh>(null);
  const hairRef = useRef<THREE.InstancedMesh>(null);
  const statusRingRef = useRef<THREE.InstancedMesh>(null);

  const profiles = useMemo(
    () => assignments.map((a) => resolveCharacterProfile(a.emp.id, a.emp.name, a.emp.role)),
    [assignments]
  );

  const updateInstances = (elapsed: number) => {
    const count = assignments.length;
    if (count === 0) return;
    const dummy = new THREE.Object3D();
    const color = new THREE.Color();
    const forward = new THREE.Vector3();
    const right = new THREE.Vector3();

    for (let idx = 0; idx < count; idx++) {
      const a = assignments[idx];
      const prof = profiles[idx];
      const isSelected = a.emp.id === selectedEmployeeId;
      const seated = a.activityMode !== "idle_lounge";
      const s = prof.targetHeight / 1.74;
      const torsoW = prof.bodyPresentation === "feminine" ? 0.92 : prof.bodyPresentation === "masculine" ? 1.06 : 0.98;
      const hipW = prof.bodyPresentation === "feminine" ? 1.04 : 0.96;

      const yaw = a.goalYaw;
      const sinY = Math.sin(yaw);
      const cosY = Math.cos(yaw);
      forward.set(sinY, 0, cosY);
      right.set(cosY, 0, -sinY);

      const breathe = animateEnvironment && !reducedMotion ? Math.sin(elapsed * 1.9 + idx * 1.3) * 0.012 : 0;
      const typeL =
        a.activityMode === "working" && animateEnvironment && !reducedMotion
          ? Math.sin(elapsed * 7.5 + idx) * 0.08
          : 0;
      const typeR =
        a.activityMode === "working" && animateEnvironment && !reducedMotion
          ? Math.cos(elapsed * 7.5 + idx) * 0.08
          : 0;

      const px = seated ? a.goalX : a.goalX - forward.x * 0.45;
      const pz = seated ? a.goalZ : a.goalZ - forward.z * 0.45;
      const hipY = seated ? a.goalY + 0.56 : a.goalY + 0.92 * s;

      if (leftLegRef.current && rightLegRef.current) {
        const legY = seated ? a.goalY + 0.34 : a.goalY + 0.46 * s;
        const legPitch = seated ? 0.66 : 0;
        const legScaleY = seated ? 0.68 * s : s;

        dummy.position.set(px - right.x * 0.11, legY, pz - right.z * 0.11);
        dummy.rotation.set(legPitch, yaw, 0);
        dummy.scale.set(1, legScaleY, 1);
        dummy.updateMatrix();
        leftLegRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(prof.bottomColor);
        leftLegRef.current.setColorAt(idx, color);

        dummy.position.set(px + right.x * 0.11, legY, pz + right.z * 0.11);
        dummy.updateMatrix();
        rightLegRef.current.setMatrixAt(idx, dummy.matrix);
        rightLegRef.current.setColorAt(idx, color);
      }

      if (pelvisRef.current) {
        dummy.position.set(px, hipY + 0.04, pz);
        dummy.rotation.set(0, yaw, 0);
        dummy.scale.set(hipW, 0.95 * s, 0.95);
        dummy.updateMatrix();
        pelvisRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(prof.bottomColor);
        pelvisRef.current.setColorAt(idx, color);
      }

      if (torsoRef.current) {
        dummy.position.set(px, hipY + 0.36 * s + breathe, pz);
        dummy.rotation.set(seated ? 0.05 : 0, yaw, 0);
        dummy.scale.set(torsoW * (isSelected ? 1.1 : 1.0), s, 0.96);
        dummy.updateMatrix();
        torsoRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(isSelected ? "#48DDF5" : prof.topColor);
        torsoRef.current.setColorAt(idx, color);
      }

      if (leftArmRef.current && rightArmRef.current) {
        const armY = hipY + 0.34 * s + breathe;
        const armPitch = seated ? -0.9 : 0.06;
        const armFwd = seated ? 0.19 : 0;
        dummy.position.set(
          px - right.x * 0.26 * torsoW + forward.x * armFwd,
          armY,
          pz - right.z * 0.26 * torsoW + forward.z * armFwd
        );
        dummy.rotation.set(armPitch + typeL, yaw, 0.08);
        dummy.scale.set(0.95, s, 0.95);
        dummy.updateMatrix();
        leftArmRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(prof.topColor);
        leftArmRef.current.setColorAt(idx, color);

        dummy.position.set(
          px + right.x * 0.26 * torsoW + forward.x * armFwd,
          armY,
          pz + right.z * 0.26 * torsoW + forward.z * armFwd
        );
        dummy.rotation.set(armPitch + typeR, yaw, -0.08);
        dummy.updateMatrix();
        rightArmRef.current.setMatrixAt(idx, dummy.matrix);
        rightArmRef.current.setColorAt(idx, color);
      }

      const headY = hipY + 0.78 * s + breathe;
      if (headRef.current) {
        const hs = prof.headScale ?? [1, 1, 1];
        dummy.position.set(px, headY, pz);
        dummy.rotation.set(0, yaw, 0);
        dummy.scale.set(s * hs[0], s * hs[1], s * hs[2]);
        dummy.updateMatrix();
        headRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(prof.skinTint ?? "#e0b393");
        headRef.current.setColorAt(idx, color);
      }

      if (hairRef.current) {
        const isLongHair = prof.hairStyle === "bob" || prof.hairStyle === "ponytail";
        dummy.position.set(px - forward.x * 0.014, headY + (isLongHair ? 0.02 : 0.055) * s, pz - forward.z * 0.014);
        dummy.rotation.set(0, yaw, 0);
        dummy.scale.set(s * 1.03, s * (isLongHair ? 1.15 : 0.72), s * 1.05);
        dummy.updateMatrix();
        hairRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(prof.hairColor);
        hairRef.current.setColorAt(idx, color);
      }

      if (statusRingRef.current) {
        dummy.position.set(px, a.goalY + 0.02, pz);
        dummy.rotation.set(-Math.PI / 2, 0, 0);
        dummy.scale.set(isSelected ? 1.45 : 1, isSelected ? 1.45 : 1, 1);
        dummy.updateMatrix();
        statusRingRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(isSelected ? "#48DDF5" : a.statusColor);
        statusRingRef.current.setColorAt(idx, color);
      }
    }

    for (const ref of [
      leftLegRef,
      rightLegRef,
      pelvisRef,
      torsoRef,
      leftArmRef,
      rightArmRef,
      headRef,
      hairRef,
      statusRingRef,
    ]) {
      if (ref.current) {
        ref.current.instanceMatrix.needsUpdate = true;
        if (ref.current.instanceColor) ref.current.instanceColor.needsUpdate = true;
      }
    }
  };

  useEffect(() => {
    updateInstances(0);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [assignments, selectedEmployeeId]);

  const tickAccumRef = useRef(0);
  useFrame((state, delta) => {
    if (!animateEnvironment || reducedMotion || assignments.length === 0) return;
    tickAccumRef.current += delta;
    if (tickAccumRef.current < 0.075) return;
    tickAccumRef.current = 0;
    updateInstances(state.clock.elapsedTime);
  });

  const count = Math.max(assignments.length, 1);
  const handlePick = (instanceId: number | undefined) => {
    if (instanceId !== undefined && assignments[instanceId]) {
      onSelect(assignments[instanceId].emp);
    }
  };

  if (assignments.length === 0) return null;

  return (
    <group>
      <instancedMesh ref={leftLegRef} args={[undefined, undefined, count]} frustumCulled={false}>
        <capsuleGeometry args={[0.078, 0.56, 4, 8]} />
        <meshStandardMaterial roughness={0.76} />
      </instancedMesh>
      <instancedMesh ref={rightLegRef} args={[undefined, undefined, count]} frustumCulled={false}>
        <capsuleGeometry args={[0.078, 0.56, 4, 8]} />
        <meshStandardMaterial roughness={0.76} />
      </instancedMesh>
      <instancedMesh ref={pelvisRef} args={[undefined, undefined, count]} frustumCulled={false}>
        <capsuleGeometry args={[0.145, 0.14, 4, 10]} />
        <meshStandardMaterial roughness={0.74} />
      </instancedMesh>
      <instancedMesh
        ref={torsoRef}
        args={[undefined, undefined, count]}
        castShadow={castShadow}
        frustumCulled={false}
        onClick={(e) => {
          e.stopPropagation();
          handlePick(e.instanceId);
        }}
      >
        <capsuleGeometry args={[0.175, 0.36, 5, 12]} />
        <meshStandardMaterial roughness={0.65} />
      </instancedMesh>
      <instancedMesh ref={leftArmRef} args={[undefined, undefined, count]} frustumCulled={false}>
        <capsuleGeometry args={[0.058, 0.42, 4, 8]} />
        <meshStandardMaterial roughness={0.68} />
      </instancedMesh>
      <instancedMesh ref={rightArmRef} args={[undefined, undefined, count]} frustumCulled={false}>
        <capsuleGeometry args={[0.058, 0.42, 4, 8]} />
        <meshStandardMaterial roughness={0.68} />
      </instancedMesh>
      <instancedMesh
        ref={headRef}
        args={[undefined, undefined, count]}
        frustumCulled={false}
        onClick={(e) => {
          e.stopPropagation();
          handlePick(e.instanceId);
        }}
      >
        <sphereGeometry args={[0.135, 14, 12]} />
        <meshStandardMaterial roughness={0.54} />
      </instancedMesh>
      <instancedMesh ref={hairRef} args={[undefined, undefined, count]} frustumCulled={false}>
        <sphereGeometry args={[0.14, 12, 10]} />
        <meshStandardMaterial roughness={0.74} />
      </instancedMesh>
      <instancedMesh ref={statusRingRef} args={[undefined, undefined, count]} frustumCulled={false}>
        <ringGeometry args={[0.24, 0.32, 16]} />
        <meshBasicMaterial side={THREE.DoubleSide} />
      </instancedMesh>
    </group>
  );
}

export function HQHumanWorkforce3D({
  employees,
  activeMeetings,
  activeFloor,
  selectedEmployeeId,
  quality,
  animateEnvironment,
  reducedMotion,
  onSelectEmployee,
}: HQHumanWorkforce3DProps) {
  const sharedPositionsRef = useRef<Record<string, THREE.Vector3>>({});

  // Map every active meeting participant -> meeting room seat
  const meetingByEmpId = useMemo(() => {
    const map = new Map<
      string,
      { meeting: ActiveCompanyMeeting; seatIdx: number; total: number }
    >();
    for (const m of activeMeetings) {
      const pids = m.participant_ids ?? [];
      pids.forEach((pid, idx) => {
        map.set(pid, { meeting: m, seatIdx: idx, total: pids.length });
      });
    }
    return map;
  }, [activeMeetings]);

  const assignments = useMemo<EmployeeSpatialAssignment[]>(() => {
    const byFloor = new Map<number, CompanyEmployee[]>();
    for (const emp of employees) {
      const fl = Number(emp.floor_number ?? 0);
      const list = byFloor.get(fl) ?? [];
      list.push(emp);
      byFloor.set(fl, list);
    }

    const out: EmployeeSpatialAssignment[] = [];
    for (const [fl, list] of byFloor.entries()) {
      list.forEach((emp, idx) => {
        const ws = computeWingWorkstation(fl, idx, list.length);
        const meetInfo = meetingByEmpId.get(emp.id);
        const rawStatus = emp.is_paused ? "paused" : (emp.status || "idle").toLowerCase();

        let targetFloor = fl;
        let goalX = ws.x;
        let goalY = ws.y;
        let goalZ = ws.z;
        let goalYaw = ws.yaw;
        let activityMode: EmployeeSpatialAssignment["activityMode"] = "idle_seated";

        if (emp.is_paused) {
          activityMode = "paused";
        } else if (rawStatus === "working" || rawStatus === "running" || rawStatus === "executing") {
          activityMode = "working";
        } else if (rawStatus === "waiting_approval" || rawStatus === "blocked") {
          activityMode = "waiting_approval";
        } else if (meetInfo) {
          const seat = computeMeetingSeat(
            meetInfo.meeting.floor_number,
            meetInfo.seatIdx,
            meetInfo.total,
            meetInfo.meeting.room_type
          );
          targetFloor = meetInfo.meeting.floor_number;
          goalX = seat.x;
          goalY = seat.y;
          goalZ = seat.z;
          goalYaw = seat.yaw;
          activityMode = "meeting";
        } else if (idx % 6 === 5) {
          const lounge = computeLoungeWaypoint(fl, idx);
          goalX = lounge.x;
          goalY = lounge.y;
          goalZ = lounge.z;
          goalYaw = lounge.yaw;
          activityMode = "idle_lounge";
        }

        out.push({
          emp,
          slotIndex: idx,
          homeFloor: fl,
          targetFloor,
          deskX: ws.x,
          deskY: ws.y,
          deskZ: ws.z,
          deskYaw: ws.yaw,
          goalX,
          goalY,
          goalZ,
          goalYaw,
          activityMode,
          meetingTitle: meetInfo?.meeting.title,
          meetingSeatIdx: meetInfo?.seatIdx,
          statusColor:
            STATUS_COLORS[activityMode === "meeting" ? "meeting" : rawStatus] ?? "#55D69E",
        });
      });
    }
    return out;
  }, [employees, meetingByEmpId]);

  // Split 120 employees into M1-8GB-safe Skeletal Rigged GLB Tier vs Distant Floor Cohort Tier
  const { riggedTier, distantTier } = useMemo(() => {
    const budget =
      quality === "low" ? 8 : quality === "medium" ? 13 : quality === "high" ? 18 : 26;

    const scored = assignments.map((a) => {
      let priority = 0;
      if (a.emp.id === selectedEmployeeId) priority += 1000;
      if (a.activityMode === "working" || a.activityMode === "waiting_approval") priority += 500;
      if (a.activityMode === "meeting") priority += 400;
      if (a.targetFloor === activeFloor || a.homeFloor === activeFloor) priority += 300;
      if (Math.abs(a.targetFloor - activeFloor) === 1) priority += 80;
      if (a.homeFloor === 0 || a.homeFloor === 10) priority += 40;
      if (a.slotIndex === 0) priority += 20; // Department lead
      return { a, priority };
    });

    scored.sort((x, y) => y.priority - x.priority);
    const riggedIds = new Set(scored.slice(0, budget).map((s) => s.a.emp.id));

    return {
      riggedTier: assignments.filter((a) => riggedIds.has(a.emp.id)),
      distantTier: assignments.filter((a) => !riggedIds.has(a.emp.id)),
    };
  }, [assignments, activeFloor, quality, selectedEmployeeId]);

  return (
    <group>
      <Suspense fallback={null}>
        {riggedTier.map((a) => (
          <HQRiggedEmployee
            key={a.emp.id}
            assignment={a}
            isSelected={a.emp.id === selectedEmployeeId}
            isFocusedFloor={a.targetFloor === activeFloor || a.homeFloor === activeFloor}
            quality={quality}
            animateEnvironment={animateEnvironment}
            reducedMotion={reducedMotion}
            sharedPositionsRef={sharedPositionsRef}
            onSelect={onSelectEmployee}
          />
        ))}
      </Suspense>

      <HQDistantFloorCohort
        assignments={distantTier}
        selectedEmployeeId={selectedEmployeeId}
        animateEnvironment={animateEnvironment}
        reducedMotion={reducedMotion}
        castShadow={quality === "high" || quality === "cinematic" || quality === "ultra"}
        onSelect={onSelectEmployee}
      />
    </group>
  );
}
