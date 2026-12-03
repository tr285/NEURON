import assert from "node:assert/strict";
import * as THREE from "three";
import {
  applyCharacterSpaceRotation,
  captureRigRestFrames,
  findRigBone,
  normalizeBoneName,
  retargetClipForRig,
} from "./animationRetarget.ts";

// Build synthetic source rig (Xbot-style: T-pose, identity legs, cm-scaled Armature + position/scale tracks)
function buildSourceRig() {
  const root = new THREE.Group();
  const armature = new THREE.Group();
  armature.name = "Armature";
  armature.scale.set(0.01, 0.01, 0.01);
  root.add(armature);

  const hips = new THREE.Bone();
  hips.name = "mixamorig:Hips";
  hips.position.set(0, 100, 0);
  armature.add(hips);

  const leftUpLeg = new THREE.Bone();
  leftUpLeg.name = "mixamorig:LeftUpLeg";
  leftUpLeg.position.set(10, 0, 0);
  hips.add(leftUpLeg);

  const leftLeg = new THREE.Bone();
  leftLeg.name = "mixamorig:LeftLeg";
  leftLeg.position.set(0, -45, 0);
  leftUpLeg.add(leftLeg);

  const leftArm = new THREE.Bone();
  leftArm.name = "mixamorig:LeftArm";
  leftArm.position.set(18, 40, 0);
  hips.add(leftArm);

  const leftForeArm = new THREE.Bone();
  leftForeArm.name = "mixamorig:LeftForeArm";
  leftForeArm.position.set(28, 0, 0); // T-pose pointing +X
  leftArm.add(leftForeArm);

  root.updateMatrixWorld(true);
  return root;
}

// Build synthetic target rig (ReadyPlayerMe-style: A-pose arms, 180-deg Z-flipped legs, meter scale)
function buildRpmTargetRig() {
  const root = new THREE.Group();
  const armature = new THREE.Group();
  armature.name = "Armature";
  root.add(armature);

  const hips = new THREE.Bone();
  hips.name = "Hips";
  hips.position.set(0, 1.01, 0);
  armature.add(hips);

  const leftUpLeg = new THREE.Bone();
  leftUpLeg.name = "LeftUpLeg";
  leftUpLeg.position.set(0.095, 0, 0);
  leftUpLeg.quaternion.setFromAxisAngle(new THREE.Vector3(0, 0, 1), Math.PI); // 180 deg Z roll (thigh +Y points down!)
  hips.add(leftUpLeg);

  const leftLeg = new THREE.Bone();
  leftLeg.name = "LeftLeg";
  leftLeg.position.set(0, 0.458, 0); // points DOWN in world because LeftUpLeg is 180-deg Z
  leftUpLeg.add(leftLeg);

  const leftArm = new THREE.Bone();
  leftArm.name = "LeftArm";
  leftArm.position.set(0.18, 0.42, 0);
  // A-pose: angled 55 deg downward toward -Y
  leftArm.quaternion.setFromAxisAngle(new THREE.Vector3(0, 0, 1), -0.95);
  hips.add(leftArm);

  const leftForeArm = new THREE.Bone();
  leftForeArm.name = "LeftForeArm";
  leftForeArm.position.set(0.28, 0, 0);
  leftArm.add(leftForeArm);

  root.updateMatrixWorld(true);
  return root;
}

const sourceRoot = buildSourceRig();
const targetRoot = buildRpmTargetRig();
const targetFrames = captureRigRestFrames(targetRoot);

// Create a clip with dangerous .position (100cm), .scale, Hips rotation, and leg/arm quaternion keyframes
const qWalkThigh = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -0.5);
const qArmIdle = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), -0.95);
const sourceClip = new THREE.AnimationClip("walk", 1.0, [
  new THREE.VectorKeyframeTrack("mixamorig:Hips.position", [0, 1], [0, 100, 0, 0, 102, 0]),
  new THREE.VectorKeyframeTrack("mixamorig:LeftUpLeg.position", [0, 1], [10, 0, 0, 10, 0, 0]),
  new THREE.VectorKeyframeTrack("mixamorig:LeftUpLeg.scale", [0, 1], [1, 1, 1, 1, 1, 1]),
  new THREE.QuaternionKeyframeTrack(
    "mixamorig:Hips.quaternion",
    [0, 1],
    [0, 0.707, 0, 0.707, 0, 0.707, 0, 0.707]
  ),
  new THREE.QuaternionKeyframeTrack(
    "mixamorig:LeftUpLeg.quaternion",
    [0, 1],
    [qWalkThigh.x, qWalkThigh.y, qWalkThigh.z, qWalkThigh.w, qWalkThigh.x, qWalkThigh.y, qWalkThigh.z, qWalkThigh.w]
  ),
  new THREE.QuaternionKeyframeTrack(
    "mixamorig:LeftArm.quaternion",
    [0, 1],
    [qArmIdle.x, qArmIdle.y, qArmIdle.z, qArmIdle.w, qArmIdle.x, qArmIdle.y, qArmIdle.z, qArmIdle.w]
  ),
]);

const retargeted = retargetClipForRig(sourceClip, sourceRoot, targetRoot, "walk");

// 1. Must strip ALL .position, .scale, and Hips tracks
assert.ok(retargeted.tracks.every((t) => t.name.endsWith(".quaternion")), "Non-quaternion track leaked");
assert.ok(!retargeted.tracks.some((t) => t.name.toLowerCase().includes("hips")), "Hips track leaked");

// 2. Verify RPM leg bends DOWN and FORWARD (+Z), NOT upside-down (-Y/+Y inverted)!
const thighTrack = retargeted.tracks.find((t) => t.name === "LeftUpLeg.quaternion");
assert.ok(thighTrack, "LeftUpLeg track missing");
const targetLeg = findRigBone(targetRoot, "LeftLeg");
const targetThigh = findRigBone(targetRoot, "LeftUpLeg");
targetThigh.quaternion.set(
  thighTrack.values[0],
  thighTrack.values[1],
  thighTrack.values[2],
  thighTrack.values[3]
);
targetRoot.updateMatrixWorld(true);
const hipPos = new THREE.Vector3();
const kneePos = new THREE.Vector3();
targetThigh.getWorldPosition(hipPos);
targetLeg.getWorldPosition(kneePos);
assert.ok(kneePos.y < hipPos.y, `Knee (${kneePos.y}) must remain below hip (${hipPos.y}), never inverted!`);
assert.ok(kneePos.z > hipPos.z, `Forward leg swing must put knee in front (+Z: ${kneePos.z} > ${hipPos.z})`);

// 3. Verify applyCharacterSpaceRotation bends RPM seated thighs forward & knees down
targetThigh.quaternion.copy(targetFrames.get("LeftUpLeg").localRest);
applyCharacterSpaceRotation(targetThigh, targetFrames.get("LeftUpLeg"), new THREE.Vector3(1, 0, 0), -1.38);
targetRoot.updateMatrixWorld(true);
targetThigh.getWorldPosition(hipPos);
targetLeg.getWorldPosition(kneePos);
assert.ok(kneePos.z > hipPos.z + 0.35, "Seated thigh must extend forward in +Z");
assert.ok(Math.abs(kneePos.y - hipPos.y) < 0.25, "Seated thigh must stay horizontal, not flipped into head");

// 4. Verify Three.js GLTFLoader sanitized names (colon stripped) normalize & retarget cleanly
assert.equal(normalizeBoneName("mixamorigLeftUpLeg"), "LeftUpLeg");
assert.equal(normalizeBoneName("mixamorig:LeftArm"), "LeftArm");
const sanitizedSource = buildSourceRig();
sanitizedSource.traverse((o) => {
  if (o.name.startsWith("mixamorig:")) o.name = o.name.replace("mixamorig:", "mixamorig");
});
const sanitizedClip = new THREE.AnimationClip("walk_sanitized", 1.0, [
  new THREE.QuaternionKeyframeTrack("mixamorigLeftUpLeg.quaternion", [0, 1], [qWalkThigh.x, qWalkThigh.y, qWalkThigh.z, qWalkThigh.w, qWalkThigh.x, qWalkThigh.y, qWalkThigh.z, qWalkThigh.w]),
  new THREE.QuaternionKeyframeTrack("mixamorigLeftArm.quaternion", [0, 1], [qArmIdle.x, qArmIdle.y, qArmIdle.z, qArmIdle.w, qArmIdle.x, qArmIdle.y, qArmIdle.z, qArmIdle.w]),
]);
const sanitizedRetargeted = retargetClipForRig(sanitizedClip, sanitizedSource, targetRoot, "walk");
assert.equal(sanitizedRetargeted.tracks.length, 2, "Sanitized Mixamo bone names must retarget all tracks");

console.log("ANIMATION_RETARGET_TESTS_PASS: all assertions passed");
