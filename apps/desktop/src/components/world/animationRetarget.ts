import * as THREE from "three";

/**
 * Retarget a Three.js AnimationClip from a Mixamo-prefixed rig (e.g. Xbot.glb)
 * to a target skeleton that may or may not use the `mixamorig:` prefix
 * (e.g. Ready Player Me / Wolf3D uses `Hips`, `Spine`, `LeftArm`, etc.).
 *
 * Also strips root Hips `.position` tracks so world-space locomotion is driven
 * cleanly by the parent group without double-translation or sinking.
 */
export function retargetClipForRig(
  sourceClip: THREE.AnimationClip,
  targetRoot: THREE.Object3D,
  clipNameOverride?: string
): THREE.AnimationClip {
  const boneNames = new Set<string>();
  targetRoot.traverse((obj) => {
    if (obj.name) {
      boneNames.add(obj.name);
    }
  });

  const tracks: THREE.KeyframeTrack[] = [];
  for (const track of sourceClip.tracks) {
    const dotIdx = track.name.indexOf(".");
    if (dotIdx === -1) continue;

    const rawBone = track.name.slice(0, dotIdx);
    const prop = track.name.slice(dotIdx); // e.g. ".quaternion" or ".position"

    // Skip root Hips position and quaternion tracks so each model preserves its own
    // upright bind-pose orientation and world locomotion is driven by parent group.
    if (rawBone.toLowerCase().includes("hips")) {
      continue;
    }

    const strippedBone = rawBone.replace(/^mixamorig:/, "");
    let resolvedBone: string | null = null;

    if (boneNames.has(rawBone)) {
      resolvedBone = rawBone;
    } else if (boneNames.has(strippedBone)) {
      resolvedBone = strippedBone;
    } else if (boneNames.has(`mixamorig:${strippedBone}`)) {
      resolvedBone = `mixamorig:${strippedBone}`;
    }

    if (!resolvedBone) continue;

    const cloned = track.clone();
    cloned.name = `${resolvedBone}${prop}`;
    tracks.push(cloned);
  }

  return new THREE.AnimationClip(
    clipNameOverride ?? sourceClip.name,
    sourceClip.duration,
    tracks
  );
}

/**
 * Find a bone in a cloned rig regardless of whether it has a `mixamorig:` prefix.
 */
export function findRigBone(
  root: THREE.Object3D,
  baseName: string
): THREE.Object3D | null {
  return (
    root.getObjectByName(baseName) ??
    root.getObjectByName(`mixamorig:${baseName}`) ??
    null
  );
}
