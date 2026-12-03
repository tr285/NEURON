import * as THREE from "three";
import { findRigBone } from "./animationRetarget";

export type BodyPresentation = "masculine" | "feminine" | "androgynous";

export type BodyBuild =
  | "slim"
  | "average"
  | "athletic"
  | "broad_shouldered"
  | "curvier"
  | "tall"
  | "shorter_stature"
  | "balanced";

export interface BodyProfile {
  id: string;
  label: string;
  presentation: BodyPresentation;
  build: BodyBuild;
  targetHeight: number;
  shoulderWidth: number; // Applied to LeftShoulder/RightShoulder & Spine2 X
  chestDepth: number;    // Applied to Spine2 Z
  waistWidth: number;    // Applied to Spine1 X/Z
  hipWidth: number;      // Applied to Hips X/Z & UpLeg
  limbThickness: number; // Applied to Arm/UpLeg X/Z
  headScale: [number, number, number];
}

export const BODY_PROFILES: Record<string, BodyProfile> = {
  // 6 Masculine Body Profiles
  masc_slim: {
    id: "masc_slim",
    label: "Masculine Slim",
    presentation: "masculine",
    build: "slim",
    targetHeight: 1.77,
    shoulderWidth: 0.96,
    chestDepth: 0.93,
    waistWidth: 0.90,
    hipWidth: 0.93,
    limbThickness: 0.92,
    headScale: [0.97, 1.0, 0.98],
  },
  masc_average: {
    id: "masc_average",
    label: "Masculine Average",
    presentation: "masculine",
    build: "average",
    targetHeight: 1.79,
    shoulderWidth: 1.02,
    chestDepth: 1.0,
    waistWidth: 0.99,
    hipWidth: 0.98,
    limbThickness: 1.0,
    headScale: [1.0, 1.0, 1.0],
  },
  masc_athletic: {
    id: "masc_athletic",
    label: "Masculine Athletic",
    presentation: "masculine",
    build: "athletic",
    targetHeight: 1.82,
    shoulderWidth: 1.08,
    chestDepth: 1.05,
    waistWidth: 0.94,
    hipWidth: 0.96,
    limbThickness: 1.05,
    headScale: [1.01, 1.0, 1.0],
  },
  masc_broad: {
    id: "masc_broad",
    label: "Masculine Broad-Shouldered",
    presentation: "masculine",
    build: "broad_shouldered",
    targetHeight: 1.84,
    shoulderWidth: 1.13,
    chestDepth: 1.08,
    waistWidth: 1.02,
    hipWidth: 0.98,
    limbThickness: 1.08,
    headScale: [1.03, 1.01, 1.02],
  },
  masc_tall: {
    id: "masc_tall",
    label: "Masculine Tall",
    presentation: "masculine",
    build: "tall",
    targetHeight: 1.89,
    shoulderWidth: 1.04,
    chestDepth: 1.0,
    waistWidth: 0.96,
    hipWidth: 0.97,
    limbThickness: 0.98,
    headScale: [0.98, 1.02, 0.99],
  },
  masc_short: {
    id: "masc_short",
    label: "Masculine Shorter Stature",
    presentation: "masculine",
    build: "shorter_stature",
    targetHeight: 1.69,
    shoulderWidth: 1.01,
    chestDepth: 0.99,
    waistWidth: 0.98,
    hipWidth: 0.97,
    limbThickness: 0.99,
    headScale: [1.01, 0.99, 1.0],
  },

  // 6 Feminine Body Profiles
  fem_slim: {
    id: "fem_slim",
    label: "Feminine Slim",
    presentation: "feminine",
    build: "slim",
    targetHeight: 1.66,
    shoulderWidth: 0.89,
    chestDepth: 0.91,
    waistWidth: 0.84,
    hipWidth: 0.98,
    limbThickness: 0.88,
    headScale: [0.94, 0.97, 0.95],
  },
  fem_average: {
    id: "fem_average",
    label: "Feminine Average",
    presentation: "feminine",
    build: "average",
    targetHeight: 1.68,
    shoulderWidth: 0.92,
    chestDepth: 0.96,
    waistWidth: 0.88,
    hipWidth: 1.04,
    limbThickness: 0.94,
    headScale: [0.96, 0.98, 0.96],
  },
  fem_athletic: {
    id: "fem_athletic",
    label: "Feminine Athletic",
    presentation: "feminine",
    build: "athletic",
    targetHeight: 1.72,
    shoulderWidth: 0.96,
    chestDepth: 0.97,
    waistWidth: 0.87,
    hipWidth: 1.03,
    limbThickness: 0.97,
    headScale: [0.96, 0.99, 0.96],
  },
  fem_curvier: {
    id: "fem_curvier",
    label: "Feminine Curvier",
    presentation: "feminine",
    build: "curvier",
    targetHeight: 1.67,
    shoulderWidth: 0.91,
    chestDepth: 1.02,
    waistWidth: 0.86,
    hipWidth: 1.12,
    limbThickness: 0.98,
    headScale: [0.96, 0.98, 0.97],
  },
  fem_tall: {
    id: "fem_tall",
    label: "Feminine Tall",
    presentation: "feminine",
    build: "tall",
    targetHeight: 1.78,
    shoulderWidth: 0.93,
    chestDepth: 0.95,
    waistWidth: 0.86,
    hipWidth: 1.03,
    limbThickness: 0.92,
    headScale: [0.95, 1.0, 0.96],
  },
  fem_short: {
    id: "fem_short",
    label: "Feminine Shorter Stature",
    presentation: "feminine",
    build: "shorter_stature",
    targetHeight: 1.60,
    shoulderWidth: 0.90,
    chestDepth: 0.94,
    waistWidth: 0.86,
    hipWidth: 1.03,
    limbThickness: 0.92,
    headScale: [0.97, 0.97, 0.96],
  },

  // 4 Androgynous Body Profiles
  andro_slim: {
    id: "andro_slim",
    label: "Androgynous Slim",
    presentation: "androgynous",
    build: "slim",
    targetHeight: 1.72,
    shoulderWidth: 0.94,
    chestDepth: 0.93,
    waistWidth: 0.89,
    hipWidth: 0.96,
    limbThickness: 0.91,
    headScale: [0.96, 0.99, 0.96],
  },
  andro_average: {
    id: "andro_average",
    label: "Androgynous Average",
    presentation: "androgynous",
    build: "average",
    targetHeight: 1.74,
    shoulderWidth: 0.97,
    chestDepth: 0.96,
    waistWidth: 0.93,
    hipWidth: 0.99,
    limbThickness: 0.95,
    headScale: [0.97, 0.99, 0.97],
  },
  andro_athletic: {
    id: "andro_athletic",
    label: "Androgynous Athletic",
    presentation: "androgynous",
    build: "athletic",
    targetHeight: 1.76,
    shoulderWidth: 1.0,
    chestDepth: 0.98,
    waistWidth: 0.92,
    hipWidth: 0.99,
    limbThickness: 0.98,
    headScale: [0.98, 1.0, 0.98],
  },
  andro_balanced: {
    id: "andro_balanced",
    label: "Androgynous Balanced",
    presentation: "androgynous",
    build: "balanced",
    targetHeight: 1.73,
    shoulderWidth: 0.96,
    chestDepth: 0.95,
    waistWidth: 0.92,
    hipWidth: 1.0,
    limbThickness: 0.95,
    headScale: [0.97, 0.99, 0.97],
  },
};

export const BODY_PROFILE_LIST = Object.values(BODY_PROFILES);

export const MASCULINE_MODELS = [
  "/models/agents/readyplayer.me.glb",
  "/models/employees/tukaram.glb",
  "/models/employees/yash.glb",
  "/models/employees/harshal.glb",
] as const;

export const FEMININE_MODELS = [
  "/models/agents/Michelle.glb",
  "/models/employees/vaishu.glb",
  "/models/employees/shrushti.glb",
] as const;

export function pickBaseModelForPresentation(
  presentation: BodyPresentation,
  seedIndex: number
): string {
  if (presentation === "feminine") {
    return FEMININE_MODELS[seedIndex % FEMININE_MODELS.length];
  }
  if (presentation === "masculine") {
    return MASCULINE_MODELS[seedIndex % MASCULINE_MODELS.length];
  }
  // Androgynous alternates cleanly across both base mesh families
  const combined = [...FEMININE_MODELS, ...MASCULINE_MODELS];
  return combined[seedIndex % combined.length];
}

/**
 * Applies anatomical bone-level proportions to the cloned skeleton.
 * Because AnimationMixer drives bone quaternions (rotations), bone.scale
 * persists across idle, walk, run, sit, typing, and speaking animations.
 */
export function applyBodyProfileToSkeleton(
  root: THREE.Object3D,
  body: BodyProfile
): void {
  const hips = findRigBone(root, "Hips");
  const spine1 = findRigBone(root, "Spine1");
  const spine2 = findRigBone(root, "Spine2");
  const leftShoulder = findRigBone(root, "LeftShoulder");
  const rightShoulder = findRigBone(root, "RightShoulder");
  const leftArm = findRigBone(root, "LeftArm");
  const rightArm = findRigBone(root, "RightArm");
  const leftUpLeg = findRigBone(root, "LeftUpLeg");
  const rightUpLeg = findRigBone(root, "RightUpLeg");
  const head = findRigBone(root, "Head");

  if (hips) hips.scale.set(body.hipWidth, 1.0, body.hipWidth);
  if (spine1) spine1.scale.set(body.waistWidth, 1.0, body.waistWidth);
  if (spine2) spine2.scale.set(body.shoulderWidth, 1.0, body.chestDepth);
  if (leftShoulder) leftShoulder.scale.set(body.shoulderWidth, 1.0, 1.0);
  if (rightShoulder) rightShoulder.scale.set(body.shoulderWidth, 1.0, 1.0);
  if (leftArm) leftArm.scale.set(body.limbThickness, 1.0, body.limbThickness);
  if (rightArm) rightArm.scale.set(body.limbThickness, 1.0, body.limbThickness);
  if (leftUpLeg) leftUpLeg.scale.set(body.limbThickness, 1.0, body.limbThickness);
  if (rightUpLeg) rightUpLeg.scale.set(body.limbThickness, 1.0, body.limbThickness);
  if (head) head.scale.set(...body.headScale);
}
