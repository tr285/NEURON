import * as THREE from "three";

export interface RigRestFrame {
  bone: THREE.Object3D;
  normalizedName: string;
  localRest: THREE.Quaternion;
  parentWorldRest: THREE.Quaternion;
  worldRest: THREE.Quaternion;
  /** Normalized rest direction toward primary child bone in root-relative world space (if any). */
  limbDirWorld: THREE.Vector3 | null;
}

const ALIGNABLE_LIMBS = new Set([
  "LeftShoulder",
  "RightShoulder",
  "LeftArm",
  "RightArm",
  "LeftForeArm",
  "RightForeArm",
  "LeftUpLeg",
  "RightUpLeg",
  "LeftLeg",
  "RightLeg",
]);

export function normalizeBoneName(name: string): string {
  return name.replace(/^mixamorig[:_]?/i, "");
}

/**
 * Find a bone in a cloned rig regardless of whether GLTFLoader sanitized `mixamorig:` colons.
 */
export function findRigBone(
  root: THREE.Object3D,
  baseName: string
): THREE.Object3D | null {
  return (
    root.getObjectByName(baseName) ??
    root.getObjectByName(`mixamorig${baseName}`) ??
    root.getObjectByName(`mixamorig:${baseName}`) ??
    root.getObjectByName(`mixamorig_${baseName}`) ??
    null
  );
}

/**
 * Capture every bone's bind-pose local, parent-world, and world orientations
 * relative to `root` so retargeting & procedural character-space rotations work
 * cleanly across heterogeneous rigs (Xbot T-pose, ReadyPlayerMe A-pose, Michelle).
 */
export function captureRigRestFrames(root: THREE.Object3D): Map<string, RigRestFrame> {
  root.updateMatrixWorld(true);
  const rootWorldQ = new THREE.Quaternion();
  root.getWorldQuaternion(rootWorldQ);
  const rootInvQ = rootWorldQ.clone().invert();

  const frames = new Map<string, RigRestFrame>();
  const worldPos = new THREE.Vector3();
  const childPos = new THREE.Vector3();

  root.traverse((obj) => {
    if (!obj.name) return;
    const norm = normalizeBoneName(obj.name);
    if (frames.has(norm)) return;

    const worldQ = new THREE.Quaternion();
    obj.getWorldQuaternion(worldQ);
    worldQ.premultiply(rootInvQ);

    const parentWorldQ = new THREE.Quaternion();
    if (obj.parent && obj !== root) {
      obj.parent.getWorldQuaternion(parentWorldQ);
      parentWorldQ.premultiply(rootInvQ);
    }

    let limbDirWorld: THREE.Vector3 | null = null;
    if (ALIGNABLE_LIMBS.has(norm) && obj.children.length > 0) {
      const child = obj.children.find((c) => c.name && !c.name.includes("Mesh")) ?? obj.children[0];
      if (child) {
        obj.getWorldPosition(worldPos);
        child.getWorldPosition(childPos);
        const diff = childPos.sub(worldPos).applyQuaternion(rootInvQ);
        if (diff.lengthSq() > 1e-6) {
          limbDirWorld = diff.normalize();
        }
      }
    }

    frames.set(norm, {
      bone: obj,
      normalizedName: norm,
      localRest: obj.quaternion.clone(),
      parentWorldRest: parentWorldQ,
      worldRest: worldQ,
      limbDirWorld,
    });
  });

  return frames;
}

/**
 * Rest-pose-aware quaternion retargeting from `sourceRoot` (e.g. Xbot.glb) to `targetRoot`
 * (e.g. ReadyPlayerMe or Michelle).
 *
 * Key invariants:
 * - Never copies `.position` or `.scale` tracks (prevents cm/0.01 scale explosions & floating/sinking).
 * - Skips root `Hips` track so every character keeps its native upright bind orientation.
 * - Converts source local keyframes -> world delta -> aligned target limb space -> target local quaternion.
 */
export function retargetClipForRig(
  sourceClip: THREE.AnimationClip,
  sourceRoot: THREE.Object3D,
  targetRoot: THREE.Object3D,
  clipNameOverride?: string
): THREE.AnimationClip {
  const sourceFrames = captureRigRestFrames(sourceRoot);
  const targetFrames = captureRigRestFrames(targetRoot);

  const tracks: THREE.KeyframeTrack[] = [];
  const qSrc = new THREE.Quaternion();
  const invSrcRest = new THREE.Quaternion();
  const invSrcParent = new THREE.Quaternion();
  const invTgtParent = new THREE.Quaternion();
  const deltaLocal = new THREE.Quaternion();
  const deltaWorld = new THREE.Quaternion();
  const qAlign = new THREE.Quaternion();
  const qTarget = new THREE.Quaternion();

  for (const track of sourceClip.tracks) {
    const dotIdx = track.name.indexOf(".");
    if (dotIdx === -1) continue;

    const rawBone = track.name.slice(0, dotIdx);
    const prop = track.name.slice(dotIdx);

    // Strip all position & scale tracks so disparate Armature scales/root heights never distort meshes.
    if (prop !== ".quaternion") {
      continue;
    }

    const norm = normalizeBoneName(rawBone);
    // Preserve native root Hips upright orientation & let locomotion control root translation/yaw.
    if (norm.toLowerCase() === "hips") {
      continue;
    }

    const sFrame = sourceFrames.get(norm);
    const tFrame = targetFrames.get(norm);
    if (!sFrame || !tFrame) continue;

    invSrcRest.copy(sFrame.localRest).invert();
    invSrcParent.copy(sFrame.parentWorldRest).invert();
    invTgtParent.copy(tFrame.parentWorldRest).invert();

    // Align T-pose -> A-pose (or asymmetric bind directions) on major limbs when directional
    // difference exceeds ~12 degrees (e.g. Xbot T-pose UpperArm -> RPM/Michelle A-pose UpperArm).
    qAlign.identity();
    if (sFrame.limbDirWorld && tFrame.limbDirWorld) {
      const dot = THREE.MathUtils.clamp(tFrame.limbDirWorld.dot(sFrame.limbDirWorld), -1, 1);
      if (dot < 0.978) {
        qAlign.setFromUnitVectors(tFrame.limbDirWorld, sFrame.limbDirWorld);
      }
    }

    const srcValues = track.values;
    const outValues = new Float32Array(srcValues.length);
    for (let i = 0; i < srcValues.length; i += 4) {
      qSrc.set(srcValues[i], srcValues[i + 1], srcValues[i + 2], srcValues[i + 3]).normalize();
      deltaLocal.copy(qSrc).multiply(invSrcRest);
      deltaWorld.copy(sFrame.parentWorldRest).multiply(deltaLocal).multiply(invSrcParent);
      if (qAlign.w < 0.99999) {
        deltaWorld.multiply(qAlign);
      }
      qTarget
        .copy(invTgtParent)
        .multiply(deltaWorld)
        .multiply(tFrame.parentWorldRest)
        .multiply(tFrame.localRest)
        .normalize();

      outValues[i] = qTarget.x;
      outValues[i + 1] = qTarget.y;
      outValues[i + 2] = qTarget.z;
      outValues[i + 3] = qTarget.w;
    }

    tracks.push(
      new THREE.QuaternionKeyframeTrack(
        `${tFrame.bone.name}.quaternion`,
        Float32Array.from(track.times),
        outValues
      )
    );
  }

  return new THREE.AnimationClip(
    clipNameOverride ?? sourceClip.name,
    sourceClip.duration,
    tracks
  );
}

const _rotWorldQ = new THREE.Quaternion();
const _rotParentInv = new THREE.Quaternion();
const _rotLocalDelta = new THREE.Quaternion();

/**
 * Apply a character-space rotation (around character +X/+Y/+Z) cleanly on top of a bone's
 * current quaternion, independent of the rig's bind-pose bone roll (such as 180-deg RPM legs
 * or Z-up Mixamo hips).
 */
export function applyCharacterSpaceRotation(
  bone: THREE.Object3D | null | undefined,
  frame: RigRestFrame | undefined,
  charAxis: THREE.Vector3,
  angleRad: number
): void {
  if (!bone || Math.abs(angleRad) < 1e-5) return;
  _rotWorldQ.setFromAxisAngle(charAxis, angleRad);
  if (!frame) {
    bone.quaternion.premultiply(_rotWorldQ);
    return;
  }
  _rotParentInv.copy(frame.parentWorldRest).invert();
  _rotLocalDelta
    .copy(_rotParentInv)
    .multiply(_rotWorldQ)
    .multiply(frame.parentWorldRest);
  bone.quaternion.premultiply(_rotLocalDelta);
}
