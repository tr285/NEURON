import * as THREE from "three";
import { applyCharacterSpaceRotation, type RigRestFrame } from "./animationRetarget";
import type { CharacterAnimationName } from "./characterController";
import {
  clampAngle,
  computeFacialTargets,
  type FacialExpression,
  JOINT_CONSTRAINTS,
} from "./characterIntelligence";

const X_AXIS = new THREE.Vector3(1, 0, 0);
const Y_AXIS = new THREE.Vector3(0, 1, 0);
const Z_AXIS = new THREE.Vector3(0, 0, 1);

export interface RigBonesCache {
  hips: THREE.Object3D | null;
  neck: THREE.Object3D | null;
  head: THREE.Object3D | null;
  spine: THREE.Object3D | null;
  spine2: THREE.Object3D | null;
  leftArm: THREE.Object3D | null;
  rightArm: THREE.Object3D | null;
  leftForeArm: THREE.Object3D | null;
  rightForeArm: THREE.Object3D | null;
  leftHand: THREE.Object3D | null;
  rightHand: THREE.Object3D | null;
  leftUpLeg: THREE.Object3D | null;
  rightUpLeg: THREE.Object3D | null;
  leftLeg: THREE.Object3D | null;
  rightLeg: THREE.Object3D | null;
  leftFoot: THREE.Object3D | null;
  rightFoot: THREE.Object3D | null;
  leftEye: THREE.Object3D | null;
  rightEye: THREE.Object3D | null;
}

export interface ProceduralPoseParams {
  animation: CharacterAnimationName;
  expression: FacialExpression;
  sitBlend: number;
  elapsed: number;
  seedOffset: number;
  isSoldier: boolean;
  /** Desired head yaw toward world look target in character local space (-0.7..0.7 rad). */
  lookYawOffset?: number;
  lookPitchOffset?: number;
}

/**
 * Resets animated bones back to their captured rest pose before applying a static or
 * paused pose, preventing incremental quaternion drift frame-over-frame.
 */
export function resetBonesToRest(
  bones: RigBonesCache,
  frames: Map<string, RigRestFrame>
): void {
  const keys = [
    ["hips", "Hips"],
    ["spine", "Spine1"],
    ["spine2", "Spine2"],
    ["neck", "Neck"],
    ["head", "Head"],
    ["leftArm", "LeftArm"],
    ["rightArm", "RightArm"],
    ["leftForeArm", "LeftForeArm"],
    ["rightForeArm", "RightForeArm"],
    ["leftHand", "LeftHand"],
    ["rightHand", "RightHand"],
    ["leftUpLeg", "LeftUpLeg"],
    ["rightUpLeg", "RightUpLeg"],
    ["leftLeg", "LeftLeg"],
    ["rightLeg", "RightLeg"],
    ["leftFoot", "LeftFoot"],
    ["rightFoot", "RightFoot"],
    ["leftEye", "LeftEye"],
    ["rightEye", "RightEye"],
  ] as const;

  for (const [prop, norm] of keys) {
    const bone = bones[prop];
    const frame = frames.get(norm);
    if (bone && frame) {
      bone.quaternion.copy(frame.localRest);
    }
  }
}

/**
 * Applies character-space articulated posture on top of the active clip pose:
 * - Anatomically grounded seated leg/hip posture (even for Soldier.glb)
 * - 19 expressive task/interaction animations (typing, mouse, pointing, celebrating, alert, etc.)
 * - Breathing spine motion, head/eye tracking, and clamped joint angles
 */
export function applyProceduralCharacterPosture(
  bones: RigBonesCache,
  frames: Map<string, RigRestFrame>,
  params: ProceduralPoseParams
): void {
  const { animation, sitBlend, elapsed, seedOffset, isSoldier } = params;
  const f = (norm: string) => frames.get(norm);

  // Subtle idle breathing cycle on chest/spine
  const breath = Math.sin(elapsed * 2.1 + seedOffset) * 0.025;
  applyCharacterSpaceRotation(bones.spine2 ?? bones.spine, f(bones.spine2 ? "Spine2" : "Spine1"), X_AXIS, breath);

  // Seated hip/knee/ankle articulation in character space (never backwards!)
  if (sitBlend > 0.02) {
    const hipBend = clampAngle(-1.38 * sitBlend, JOINT_CONSTRAINTS.upLeg.minX, JOINT_CONSTRAINTS.upLeg.maxX);
    const kneeBend = clampAngle(1.38 * sitBlend, JOINT_CONSTRAINTS.leg.minX, JOINT_CONSTRAINTS.leg.maxX);
    const anklePitch = clampAngle(-0.04 * sitBlend, JOINT_CONSTRAINTS.foot.minX, JOINT_CONSTRAINTS.foot.maxX);

    // Legs hip pitch: +X positive tilts +Z forward leg? Note: character faces +Z in local rig space,
    // hanging down -Y. Rotating (0,-1,0) by -1.38 rad around +X maps it to (0, -0.19, +0.98) -> FORWARD toward monitor!
    applyCharacterSpaceRotation(bones.leftUpLeg, f("LeftUpLeg"), X_AXIS, hipBend);
    applyCharacterSpaceRotation(bones.rightUpLeg, f("RightUpLeg"), X_AXIS, hipBend);
    applyCharacterSpaceRotation(bones.leftLeg, f("LeftLeg"), X_AXIS, kneeBend);
    applyCharacterSpaceRotation(bones.rightLeg, f("RightLeg"), X_AXIS, kneeBend);
    applyCharacterSpaceRotation(bones.leftFoot, f("LeftFoot"), X_AXIS, anklePitch);
    applyCharacterSpaceRotation(bones.rightFoot, f("RightFoot"), X_AXIS, anklePitch);

    // Slight natural knee splay so thighs do not interpenetrate
    applyCharacterSpaceRotation(bones.leftUpLeg, f("LeftUpLeg"), Y_AXIS, 0.05 * sitBlend);
    applyCharacterSpaceRotation(bones.rightUpLeg, f("RightUpLeg"), Y_AXIS, -0.05 * sitBlend);
  }

  // Action-specific upper body & arm articulation
  const rotArm = (
    side: "left" | "right",
    pitchX: number,
    yawY = 0,
    rollZ = 0,
    forePitchX = 0,
    foreYawY = 0,
    handPitchX = 0
  ) => {
    const armBone = side === "left" ? bones.leftArm : bones.rightArm;
    const armFrame = f(side === "left" ? "LeftArm" : "RightArm");
    const foreBone = side === "left" ? bones.leftForeArm : bones.rightForeArm;
    const foreFrame = f(side === "left" ? "LeftForeArm" : "RightForeArm");
    const handBone = side === "left" ? bones.leftHand : bones.rightHand;
    const handFrame = f(side === "left" ? "LeftHand" : "RightHand");

    const xMul = isSoldier ? 0.85 : 1.0;
    applyCharacterSpaceRotation(armBone, armFrame, X_AXIS, clampAngle(pitchX * xMul, -1.35, 1.45));
    if (yawY) applyCharacterSpaceRotation(armBone, armFrame, Y_AXIS, clampAngle(yawY, -0.7, 0.7));
    if (rollZ) applyCharacterSpaceRotation(armBone, armFrame, Z_AXIS, clampAngle(rollZ, -1.1, 1.1));

    // Forearm flex forward/up in character space
    applyCharacterSpaceRotation(foreBone, foreFrame, X_AXIS, clampAngle(forePitchX * xMul, -1.55, 0.4));
    if (foreYawY) applyCharacterSpaceRotation(foreBone, foreFrame, Y_AXIS, clampAngle(foreYawY, -0.5, 0.5));
    if (handPitchX) applyCharacterSpaceRotation(handBone, handFrame, X_AXIS, clampAngle(handPitchX, -0.45, 0.45));
  };

  if (animation === "work") {
    applyCharacterSpaceRotation(bones.spine, f("Spine1"), X_AXIS, 0.08);
    rotArm("left", -0.52, 0.14, 0, -0.75 + Math.sin(elapsed * 11) * 0.06, 0, Math.sin(elapsed * 15) * 0.09);
    rotArm("right", -0.52, -0.14, 0, -0.75 + Math.cos(elapsed * 11) * 0.06, 0, Math.cos(elapsed * 15) * 0.09);
  } else if (animation === "interact") {
    applyCharacterSpaceRotation(bones.spine, f("Spine1"), X_AXIS, 0.06);
    rotArm("left", -0.25, 0.1, 0, -0.45, 0, 0);
    rotArm("right", -0.55, -0.18 + Math.sin(elapsed * 2.5) * 0.06, 0, -0.72, -0.12, 0);
  } else if (animation === "think") {
    rotArm("left", -0.25, 0.08, 0, -0.4, 0, 0);
    rotArm("right", -0.68, -0.22, 0, -1.25, 0, 0);
  } else if (animation === "point") {
    rotArm("left", -0.18, 0.05, 0, -0.32, 0, 0);
    rotArm("right", -0.95 + Math.sin(elapsed * 2.5) * 0.04, -0.12, 0, -0.2, 0, 0);
  } else if (animation === "talk" || animation === "gesture") {
    const g = Math.sin(elapsed * 4.2 + seedOffset) * 0.12;
    const g2 = Math.cos(elapsed * 3.7 + seedOffset) * 0.1;
    rotArm("left", -0.38 + g, 0.16, 0, -0.68 + g2, 0, 0);
    rotArm("right", -0.42 - g, -0.16, 0, -0.72 - g2, 0, 0);
  } else if (animation === "listen") {
    rotArm("left", -0.24, 0.1, 0, -0.42, 0, 0);
    rotArm("right", -0.24, -0.1, 0, -0.42, 0, 0);
  } else if (animation === "celebrate") {
    const wave = Math.sin(elapsed * 6.5) * 0.16;
    rotArm("left", -1.1 + wave, 0.2, 0.45, -0.45, 0, 0);
    rotArm("right", -1.1 - wave, -0.2, -0.45, -0.45, 0, 0);
  } else if (animation === "alert_error" || animation === "react") {
    applyCharacterSpaceRotation(bones.spine, f("Spine1"), X_AXIS, -0.06);
    rotArm("left", -0.58, 0.18, 0.15, -0.82, 0, 0);
    rotArm("right", -0.58, -0.18, -0.15, -0.82, 0, 0);
  } else if (animation === "sit" || (sitBlend > 0.25 && animation === "idle")) {
    // Relaxed hands near lap/armrests — ZERO shoulder twisting
    rotArm("left", -0.26, 0.1, 0, -0.42, 0, 0);
    rotArm("right", -0.26, -0.1, 0, -0.42, 0, 0);
  } else if (animation === "stand_up") {
    rotArm("left", -0.12, 0, 0, -0.22, 0, 0);
    rotArm("right", -0.12, 0, 0, -0.22, 0, 0);
  }

  // Head & eye tracking + expressive facial orientation
  const face = computeFacialTargets(params.expression, elapsed, seedOffset);
  let extraYaw = face.headYaw + (params.lookYawOffset ?? 0);
  let extraPitch = face.headPitch + (params.lookPitchOffset ?? 0);
  if (animation === "look_around") {
    extraYaw += Math.sin(elapsed * 1.4 + seedOffset) * 0.42;
  } else if (animation === "listen") {
    extraPitch += Math.sin(elapsed * 2.8) * 0.06;
  }
  const headFrame = f("Head");
  const neckFrame = f("Neck");
  const clampedYaw = clampAngle(extraYaw, -0.65, 0.65);
  const clampedPitch = clampAngle(extraPitch, -0.32, 0.32);

  applyCharacterSpaceRotation(bones.neck, neckFrame, Y_AXIS, clampedYaw * 0.35);
  applyCharacterSpaceRotation(bones.head, headFrame, Y_AXIS, clampedYaw * 0.65);
  applyCharacterSpaceRotation(bones.head, headFrame, X_AXIS, clampedPitch);

  // Subtle realistic eye saccades (LeftEye / RightEye)
  const saccadeYaw = clampAngle(Math.sin(elapsed * 2.3 + seedOffset * 2.1) * 0.08 + clampedYaw * 0.15, -0.18, 0.18);
  applyCharacterSpaceRotation(bones.leftEye, f("LeftEye"), Y_AXIS, saccadeYaw);
  applyCharacterSpaceRotation(bones.rightEye, f("RightEye"), Y_AXIS, saccadeYaw);
}

/**
 * Updates ARKit/Oculus facial morph targets cleanly without allocating objects.
 */
export function applyFacialMorphTargets(
  morphMeshes: THREE.Mesh[],
  expression: FacialExpression,
  elapsed: number,
  seedOffset: number
): void {
  if (morphMeshes.length === 0) return;
  const face = computeFacialTargets(expression, elapsed, seedOffset);
  for (let i = 0; i < morphMeshes.length; i++) {
    const mesh = morphMeshes[i];
    const dict = mesh.morphTargetDictionary;
    const inf = mesh.morphTargetInfluences;
    if (!dict || !inf) continue;

    if (dict.eyeBlinkLeft !== undefined) inf[dict.eyeBlinkLeft] = face.eyeBlinkLeft;
    if (dict.eyeBlinkRight !== undefined) inf[dict.eyeBlinkRight] = face.eyeBlinkRight;
    if (dict.browInnerUp !== undefined) inf[dict.browInnerUp] = face.browInnerUp;
    if (dict.browDownLeft !== undefined) inf[dict.browDownLeft] = face.browDownLeft;
    if (dict.browDownRight !== undefined) inf[dict.browDownRight] = face.browDownRight;
    if (dict.mouthSmileLeft !== undefined) inf[dict.mouthSmileLeft] = face.mouthSmileLeft;
    if (dict.mouthSmileRight !== undefined) inf[dict.mouthSmileRight] = face.mouthSmileRight;
    if (dict.jawOpen !== undefined) inf[dict.jawOpen] = face.jawOpen;
    if (dict.mouthFunnel !== undefined) inf[dict.mouthFunnel] = face.mouthFunnel;
  }
}
