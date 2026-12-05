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

export interface ClothingFitAdjustment {
  /** Shoulder seam position offset on spine2. */
  shoulderOffset: [number, number, number];
  /** Lapel/vest width multiplier. */
  torsoWidth: number;
  /** Waist suppression for fitted clothing. */
  waistSuppression: number;
  /** Hem length adjustment. */
  hemLength: number;
  /** Sleeve length adjustment. */
  sleeveLength: number;
  /** Collar/neckline height. */
  collarHeight: number;
}

export interface FacialStructureProfile {
  /** Jaw width multiplier. */
  jawWidth: number;
  /** Cheekbone prominence. */
  cheekProminence: number;
  /** Brow ridge prominence. */
  browProminence: number;
  /** Chin projection. */
  chinProjection: number;
  /** Face width/height ratio. */
  faceRatio: number;
}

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
  /** Non-uniform mesh scale [X, Y, Z] for additional silhouette variation beyond bone scaling. */
  meshScale: [number, number, number];
  /** Clothing fit adjustments for procedural overlays. */
  clothingFit: ClothingFitAdjustment;
  /** Facial structure variation for morph targets or procedural adjustment. */
  facialStructure: FacialStructureProfile;
}

export const BODY_PROFILES: Record<string, BodyProfile> = {
  // 6 Masculine Body Profiles
  masc_slim: {
    id: "masc_slim",
    label: "Masculine Slim",
    presentation: "masculine",
    build: "slim",
    targetHeight: 1.77,
    shoulderWidth: 0.92,
    chestDepth: 0.88,
    waistWidth: 0.82,
    hipWidth: 0.86,
    limbThickness: 0.85,
    headScale: [0.94, 0.98, 0.95],
    meshScale: [0.92, 1.0, 0.9],
    clothingFit: {
      shoulderOffset: [-0.015, 0, 0],
      torsoWidth: 0.88,
      waistSuppression: 0.82,
      hemLength: -0.02,
      sleeveLength: -0.015,
      collarHeight: 0.98,
    },
    facialStructure: {
      jawWidth: 0.9,
      cheekProminence: 0.85,
      browProminence: 0.9,
      chinProjection: 0.95,
      faceRatio: 0.88,
    },
  },
  masc_average: {
    id: "masc_average",
    label: "Masculine Average",
    presentation: "masculine",
    build: "average",
    targetHeight: 1.79,
    shoulderWidth: 1.0,
    chestDepth: 1.0,
    waistWidth: 0.96,
    hipWidth: 0.96,
    limbThickness: 1.0,
    headScale: [1.0, 1.0, 1.0],
    meshScale: [1.0, 1.0, 1.0],
    clothingFit: {
      shoulderOffset: [0, 0, 0],
      torsoWidth: 1.0,
      waistSuppression: 0.96,
      hemLength: 0,
      sleeveLength: 0,
      collarHeight: 1.0,
    },
    facialStructure: {
      jawWidth: 1.0,
      cheekProminence: 1.0,
      browProminence: 1.0,
      chinProjection: 1.0,
      faceRatio: 1.0,
    },
  },
  masc_athletic: {
    id: "masc_athletic",
    label: "Masculine Athletic",
    presentation: "masculine",
    build: "athletic",
    targetHeight: 1.82,
    shoulderWidth: 1.12,
    chestDepth: 1.08,
    waistWidth: 0.88,
    hipWidth: 0.92,
    limbThickness: 1.1,
    headScale: [1.02, 1.0, 1.0],
    meshScale: [1.08, 1.02, 1.0],
    clothingFit: {
      shoulderOffset: [0.01, 0, 0],
      torsoWidth: 1.08,
      waistSuppression: 0.88,
      hemLength: 0.01,
      sleeveLength: 0.01,
      collarHeight: 1.02,
    },
    facialStructure: {
      jawWidth: 1.1,
      cheekProminence: 1.05,
      browProminence: 1.05,
      chinProjection: 1.05,
      faceRatio: 1.05,
    },
  },
  masc_broad: {
    id: "masc_broad",
    label: "Masculine Broad-Shouldered",
    presentation: "masculine",
    build: "broad_shouldered",
    targetHeight: 1.84,
    shoulderWidth: 1.2,
    chestDepth: 1.15,
    waistWidth: 1.05,
    hipWidth: 0.98,
    limbThickness: 1.12,
    headScale: [1.05, 1.02, 1.03],
    meshScale: [1.15, 1.0, 1.05],
    clothingFit: {
      shoulderOffset: [0.025, 0, 0],
      torsoWidth: 1.18,
      waistSuppression: 1.02,
      hemLength: 0.02,
      sleeveLength: 0.02,
      collarHeight: 1.05,
    },
    facialStructure: {
      jawWidth: 1.15,
      cheekProminence: 1.1,
      browProminence: 1.1,
      chinProjection: 1.1,
      faceRatio: 1.12,
    },
  },
  masc_tall: {
    id: "masc_tall",
    label: "Masculine Tall",
    presentation: "masculine",
    build: "tall",
    targetHeight: 1.91,
    shoulderWidth: 1.02,
    chestDepth: 0.98,
    waistWidth: 0.92,
    hipWidth: 0.94,
    limbThickness: 0.95,
    headScale: [0.96, 1.04, 0.97],
    meshScale: [0.95, 1.08, 0.95],
    clothingFit: {
      shoulderOffset: [0, 0.01, 0],
      torsoWidth: 0.96,
      waistSuppression: 0.92,
      hemLength: 0.04,
      sleeveLength: 0.05,
      collarHeight: 0.98,
    },
    facialStructure: {
      jawWidth: 0.95,
      cheekProminence: 0.95,
      browProminence: 0.98,
      chinProjection: 0.98,
      faceRatio: 0.95,
    },
  },
  masc_short: {
    id: "masc_short",
    label: "Masculine Shorter Stature",
    presentation: "masculine",
    build: "shorter_stature",
    targetHeight: 1.68,
    shoulderWidth: 1.03,
    chestDepth: 1.02,
    waistWidth: 1.0,
    hipWidth: 0.98,
    limbThickness: 1.0,
    headScale: [1.02, 0.97, 1.0],
    meshScale: [1.05, 0.94, 1.02],
    clothingFit: {
      shoulderOffset: [0, -0.01, 0],
      torsoWidth: 1.05,
      waistSuppression: 1.0,
      hemLength: -0.03,
      sleeveLength: -0.04,
      collarHeight: 1.03,
    },
    facialStructure: {
      jawWidth: 1.02,
      cheekProminence: 1.02,
      browProminence: 1.0,
      chinProjection: 1.0,
      faceRatio: 1.02,
    },
  },

  // 6 Feminine Body Profiles
  fem_slim: {
    id: "fem_slim",
    label: "Feminine Slim",
    presentation: "feminine",
    build: "slim",
    targetHeight: 1.65,
    shoulderWidth: 0.84,
    chestDepth: 0.86,
    waistWidth: 0.76,
    hipWidth: 0.92,
    limbThickness: 0.82,
    headScale: [0.92, 0.95, 0.93],
    meshScale: [0.88, 0.98, 0.86],
    clothingFit: {
      shoulderOffset: [-0.02, 0, 0],
      torsoWidth: 0.84,
      waistSuppression: 0.74,
      hemLength: -0.02,
      sleeveLength: -0.02,
      collarHeight: 0.95,
    },
    facialStructure: {
      jawWidth: 0.85,
      cheekProminence: 0.9,
      browProminence: 0.85,
      chinProjection: 0.9,
      faceRatio: 0.85,
    },
  },
  fem_average: {
    id: "fem_average",
    label: "Feminine Average",
    presentation: "feminine",
    build: "average",
    targetHeight: 1.67,
    shoulderWidth: 0.9,
    chestDepth: 0.94,
    waistWidth: 0.82,
    hipWidth: 1.0,
    limbThickness: 0.92,
    headScale: [0.95, 0.97, 0.95],
    meshScale: [0.95, 1.0, 0.95],
    clothingFit: {
      shoulderOffset: [0, 0, 0],
      torsoWidth: 0.95,
      waistSuppression: 0.82,
      hemLength: 0,
      sleeveLength: 0,
      collarHeight: 1.0,
    },
    facialStructure: {
      jawWidth: 0.95,
      cheekProminence: 1.0,
      browProminence: 0.95,
      chinProjection: 0.95,
      faceRatio: 0.95,
    },
  },
  fem_athletic: {
    id: "fem_athletic",
    label: "Feminine Athletic",
    presentation: "feminine",
    build: "athletic",
    targetHeight: 1.71,
    shoulderWidth: 0.95,
    chestDepth: 0.96,
    waistWidth: 0.8,
    hipWidth: 0.98,
    limbThickness: 0.98,
    headScale: [0.95, 0.98, 0.95],
    meshScale: [0.98, 1.02, 0.95],
    clothingFit: {
      shoulderOffset: [0.005, 0, 0],
      torsoWidth: 0.96,
      waistSuppression: 0.78,
      hemLength: 0.01,
      sleeveLength: 0.01,
      collarHeight: 1.0,
    },
    facialStructure: {
      jawWidth: 0.98,
      cheekProminence: 1.02,
      browProminence: 1.0,
      chinProjection: 0.98,
      faceRatio: 0.98,
    },
  },
  fem_curvier: {
    id: "fem_curvier",
    label: "Feminine Curvier",
    presentation: "feminine",
    build: "curvier",
    targetHeight: 1.66,
    shoulderWidth: 0.88,
    chestDepth: 1.08,
    waistWidth: 0.78,
    hipWidth: 1.18,
    limbThickness: 1.0,
    headScale: [0.95, 0.97, 0.96],
    meshScale: [0.95, 1.0, 1.08],
    clothingFit: {
      shoulderOffset: [-0.01, 0, 0],
      torsoWidth: 1.05,
      waistSuppression: 0.75,
      hemLength: 0.02,
      sleeveLength: 0,
      collarHeight: 1.0,
    },
    facialStructure: {
      jawWidth: 0.92,
      cheekProminence: 1.08,
      browProminence: 0.9,
      chinProjection: 0.92,
      faceRatio: 0.92,
    },
  },
  fem_tall: {
    id: "fem_tall",
    label: "Feminine Tall",
    presentation: "feminine",
    build: "tall",
    targetHeight: 1.79,
    shoulderWidth: 0.9,
    chestDepth: 0.9,
    waistWidth: 0.78,
    hipWidth: 0.98,
    limbThickness: 0.88,
    headScale: [0.93, 1.02, 0.94],
    meshScale: [0.9, 1.07, 0.9],
    clothingFit: {
      shoulderOffset: [0, 0.015, 0],
      torsoWidth: 0.9,
      waistSuppression: 0.78,
      hemLength: 0.05,
      sleeveLength: 0.05,
      collarHeight: 0.96,
    },
    facialStructure: {
      jawWidth: 0.9,
      cheekProminence: 0.95,
      browProminence: 0.95,
      chinProjection: 0.95,
      faceRatio: 0.9,
    },
  },
  fem_short: {
    id: "fem_short",
    label: "Feminine Shorter Stature",
    presentation: "feminine",
    build: "shorter_stature",
    targetHeight: 1.58,
    shoulderWidth: 0.88,
    chestDepth: 0.96,
    waistWidth: 0.82,
    hipWidth: 1.02,
    limbThickness: 0.9,
    headScale: [0.97, 0.95, 0.96],
    meshScale: [1.0, 0.92, 1.0],
    clothingFit: {
      shoulderOffset: [0, -0.015, 0],
      torsoWidth: 1.0,
      waistSuppression: 0.82,
      hemLength: -0.04,
      sleeveLength: -0.05,
      collarHeight: 1.03,
    },
    facialStructure: {
      jawWidth: 0.98,
      cheekProminence: 1.02,
      browProminence: 0.98,
      chinProjection: 0.98,
      faceRatio: 0.98,
    },
  },

  // 4 Androgynous Body Profiles
  andro_slim: {
    id: "andro_slim",
    label: "Androgynous Slim",
    presentation: "androgynous",
    build: "slim",
    targetHeight: 1.71,
    shoulderWidth: 0.9,
    chestDepth: 0.88,
    waistWidth: 0.82,
    hipWidth: 0.9,
    limbThickness: 0.86,
    headScale: [0.94, 0.97, 0.94],
    meshScale: [0.9, 1.0, 0.88],
    clothingFit: {
      shoulderOffset: [-0.01, 0, 0],
      torsoWidth: 0.9,
      waistSuppression: 0.8,
      hemLength: -0.015,
      sleeveLength: -0.015,
      collarHeight: 0.98,
    },
    facialStructure: {
      jawWidth: 0.92,
      cheekProminence: 0.92,
      browProminence: 0.92,
      chinProjection: 0.94,
      faceRatio: 0.92,
    },
  },
  andro_average: {
    id: "andro_average",
    label: "Androgynous Average",
    presentation: "androgynous",
    build: "average",
    targetHeight: 1.73,
    shoulderWidth: 0.96,
    chestDepth: 0.96,
    waistWidth: 0.9,
    hipWidth: 0.98,
    limbThickness: 0.94,
    headScale: [0.97, 0.99, 0.97],
    meshScale: [0.98, 1.0, 0.98],
    clothingFit: {
      shoulderOffset: [0, 0, 0],
      torsoWidth: 0.98,
      waistSuppression: 0.9,
      hemLength: 0,
      sleeveLength: 0,
      collarHeight: 1.0,
    },
    facialStructure: {
      jawWidth: 0.98,
      cheekProminence: 0.98,
      browProminence: 0.98,
      chinProjection: 0.98,
      faceRatio: 0.98,
    },
  },
  andro_athletic: {
    id: "andro_athletic",
    label: "Androgynous Athletic",
    presentation: "androgynous",
    build: "athletic",
    targetHeight: 1.75,
    shoulderWidth: 1.02,
    chestDepth: 1.0,
    waistWidth: 0.86,
    hipWidth: 0.96,
    limbThickness: 1.0,
    headScale: [0.98, 1.0, 0.98],
    meshScale: [1.02, 1.02, 0.98],
    clothingFit: {
      shoulderOffset: [0.005, 0, 0],
      torsoWidth: 1.0,
      waistSuppression: 0.86,
      hemLength: 0.01,
      sleeveLength: 0.01,
      collarHeight: 1.0,
    },
    facialStructure: {
      jawWidth: 1.0,
      cheekProminence: 1.0,
      browProminence: 1.0,
      chinProjection: 1.0,
      faceRatio: 1.0,
    },
  },
  andro_balanced: {
    id: "andro_balanced",
    label: "Androgynous Balanced",
    presentation: "androgynous",
    build: "balanced",
    targetHeight: 1.72,
    shoulderWidth: 0.95,
    chestDepth: 0.94,
    waistWidth: 0.88,
    hipWidth: 0.98,
    limbThickness: 0.93,
    headScale: [0.96, 0.98, 0.96],
    meshScale: [0.97, 1.0, 0.97],
    clothingFit: {
      shoulderOffset: [0, 0, 0],
      torsoWidth: 0.97,
      waistSuppression: 0.88,
      hemLength: 0,
      sleeveLength: 0,
      collarHeight: 1.0,
    },
    facialStructure: {
      jawWidth: 0.96,
      cheekProminence: 0.96,
      browProminence: 0.96,
      chinProjection: 0.96,
      faceRatio: 0.96,
    },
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

  // Apply facial structure adjustments if bones exist
  applyFacialStructureToSkeleton(root, body.facialStructure);
}

/**
 * Applies facial structure variations to skull/jaw bones if available.
 * Works with morph targets or direct bone manipulation.
 */
export function applyFacialStructureToSkeleton(
  root: THREE.Object3D,
  facial: FacialStructureProfile
): void {
  const jaw = findRigBone(root, "Jaw") ?? findRigBone(root, "jaw");
  const leftCheek = findRigBone(root, "LeftCheek") ?? findRigBone(root, "LeftZygomatic");
  const rightCheek = findRigBone(root, "RightCheek") ?? findRigBone(root, "RightZygomatic");
  const leftBrow = findRigBone(root, "LeftBrow") ?? findRigBone(root, "LeftFrontalis");
  const rightBrow = findRigBone(root, "RightBrow") ?? findRigBone(root, "RightFrontalis");

  // Apply jaw width
  if (jaw) {
    jaw.scale.set(facial.jawWidth, 1.0, facial.chinProjection);
  }
  // Apply cheek prominence
  if (leftCheek) leftCheek.scale.setScalar(facial.cheekProminence);
  if (rightCheek) rightCheek.scale.setScalar(facial.cheekProminence);
  // Apply brow prominence
  if (leftBrow) leftBrow.scale.setScalar(facial.browProminence);
  if (rightBrow) rightBrow.scale.setScalar(facial.browProminence);
  // Chin projection handled via jaw Z scale above
}

/**
 * Returns clothing fit adjustment for a body profile.
 * Used by procedural clothing generation to adapt fit.
 */
export function getClothingFit(body: BodyProfile): ClothingFitAdjustment {
  return body.clothingFit;
}

/**
 * Returns the proportion scale [X, Y, Z] for the body profile's mesh.
 * This replaces the static [1,1,1] in CharacterProfile.
 */
export function getBodyMeshScale(body: BodyProfile): [number, number, number] {
  return body.meshScale;
}
