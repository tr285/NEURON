import { Suspense, useEffect, useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import { Html, useGLTF } from "@react-three/drei";
import * as THREE from "three";
import * as SkeletonUtils from "three/examples/jsm/utils/SkeletonUtils.js";
import type { WorldAgent, WorldLocation } from "../../lib/types";
import {
  captureRigRestFrames,
  findRigBone,
  retargetClipForRig,
} from "./animationRetarget";
import {
  applyFacialMorphTargets,
  applyProceduralCharacterPosture,
  resetBonesToRest,
  type RigBonesCache,
} from "./characterAnimator";
import {
  CharacterBehaviourController,
  type CharacterRuntimeRecord,
} from "./characterController";
import {
  COLLAB_CHAIR_RADIUS,
  WORKSTATION_CHAIR_OFFSET_Z,
  computeAnimationLodStride,
} from "./characterIntelligence";
import {
  type CharacterProfile,
  type HairStyleVariant,
} from "./characterProfiles";
import { resolveCharacterProfile } from "./characterCatalog120";
import { BODY_PROFILES, applyBodyProfileToSkeleton, type ClothingFitAdjustment } from "./bodyProfiles";
import { getFabricPbrTextures } from "./pbrTextures";
import { findWorldPath, type Point2D, type WorldNavGrid } from "./worldNavigation";

export type WorldQuality = "low" | "medium" | "high" | "cinematic";

export function normalizeQualityTier(q: string | undefined): WorldQuality {
  if (q === "low") return "low";
  if (q === "balanced" || q === "medium") return "medium";
  if (q === "high") return "high";
  if (q === "cinematic") return "cinematic";
  return "medium";
}

export type HumanActionState =
  | "IDLE_STANDING"
  | "IDLE_SITTING"
  | "WALKING"
  | "RUNNING"
  | "WORKING_TYPING"
  | "WORKING_MOUSE"
  | "READING"
  | "SPEAKING"
  | "LISTENING"
  | "MEETING"
  | "WAITING_FOR_APPROVAL"
  | "TASK_COMPLETED"
  | "BLOCKED";

export interface AgentDiagnostic {
  agentId: string;
  agentName: string;
  backendState: string;
  visualState: HumanActionState;
  activeClip: string;
  deskAligned: boolean;
  warnings: string[];
}

const GROUNDED_SEATED_HIP_DROP_Y = -0.42;

interface AgentCharacter3DProps {
  agent: WorldAgent;
  targetLocation: WorldLocation | undefined;
  selected: boolean;
  onSelect: (agent: WorldAgent) => void;
  paused: boolean;
  speed: number;
  indexOffset: number;
  quality: WorldQuality;
  showLabels?: boolean;
  navGrid: WorldNavGrid;
  onDiagnostic?: (diag: AgentDiagnostic) => void;
  agentPositionsRef: React.MutableRefObject<Record<string, THREE.Vector3>>;
  agentYawsRef?: React.MutableRefObject<Record<string, number>>;
  controllersRef?: React.MutableRefObject<Record<string, CharacterBehaviourController>>;
  onControllerUpdate?: (records: Record<string, CharacterRuntimeRecord>) => void;
  totalAgents?: number;
}

export function preloadAgentModels() {
  useGLTF.preload("/models/agents/readyplayer.me.glb");
  useGLTF.preload("/models/agents/Michelle.glb");
  useGLTF.preload("/models/agents/Soldier.glb");
  useGLTF.preload("/models/agents/Xbot.glb");
  useGLTF.preload("/models/employees/tukaram.glb");
  useGLTF.preload("/models/employees/yash.glb");
  useGLTF.preload("/models/employees/vaishu.glb");
  useGLTF.preload("/models/employees/shrushti.glb");
  useGLTF.preload("/models/employees/harshal.glb");
}

function lerpAngle(current: number, target: number, t: number): number {
  let diff = ((target - current + Math.PI) % (Math.PI * 2)) - Math.PI;
  if (diff < -Math.PI) diff += Math.PI * 2;
  return current + diff * t;
}

function buildSculptedHair(
  style: HairStyleVariant,
  color: string,
  ownedGeoms: THREE.BufferGeometry[],
  ownedMats: THREE.Material[]
): THREE.Group | null {
  if (style === "none") return null;
  const hairMat = new THREE.MeshStandardMaterial({
    color,
    roughness: 0.72,
    metalness: 0.05,
  });
  ownedMats.push(hairMat);
  const g = new THREE.Group();

  const addPart = (
    geom: THREE.BufferGeometry,
    scale: [number, number, number],
    pos: [number, number, number],
    rot: [number, number, number] = [0, 0, 0]
  ) => {
    ownedGeoms.push(geom);
    const m = new THREE.Mesh(geom, hairMat);
    m.scale.set(...scale);
    m.position.set(...pos);
    m.rotation.set(...rot);
    g.add(m);
  };

  // Base cranial cap
  addPart(new THREE.SphereGeometry(0.105, 20, 16), [0.96, 0.86, 1.04], [0, 0.09, -0.006]);
  addPart(new THREE.SphereGeometry(0.092, 16, 14), [0.92, 0.84, 0.74], [0, 0.042, -0.046]);

  if (style === "swept_wave") {
    addPart(new THREE.SphereGeometry(0.094, 18, 14), [0.98, 0.45, 0.96], [0.012, 0.132, 0.015], [-0.08, 0.12, -0.12]);
    addPart(new THREE.SphereGeometry(0.08, 16, 12), [1.0, 0.4, 0.78], [0.008, 0.106, 0.04]);
  } else if (style === "slick_back") {
    addPart(new THREE.SphereGeometry(0.09, 18, 14), [0.94, 0.42, 1.06], [0, 0.122, -0.01], [-0.14, 0, 0]);
  } else if (style === "textured_crop") {
    addPart(new THREE.SphereGeometry(0.086, 16, 12), [1.02, 0.42, 0.88], [0, 0.124, 0.018]);
  } else if (style === "bob") {
    addPart(new THREE.SphereGeometry(0.082, 16, 12), [0.55, 1.35, 0.95], [-0.085, 0.03, -0.01]);
    addPart(new THREE.SphereGeometry(0.082, 16, 12), [0.55, 1.35, 0.95], [0.085, 0.03, -0.01]);
    addPart(new THREE.SphereGeometry(0.098, 16, 14), [1.02, 1.15, 0.82], [0, 0.015, -0.055]);
  } else if (style === "high_bun") {
    addPart(new THREE.SphereGeometry(0.058, 16, 14), [1.0, 0.95, 1.0], [0, 0.168, -0.048]);
    addPart(new THREE.SphereGeometry(0.088, 16, 12), [0.95, 0.42, 0.96], [0, 0.118, -0.008]);
  } else if (style === "ponytail") {
    addPart(new THREE.SphereGeometry(0.088, 16, 12), [0.95, 0.42, 0.96], [0, 0.118, -0.008]);
    addPart(new THREE.CylinderGeometry(0.026, 0.044, 0.17, 12), [1.0, 1.0, 0.9], [0, 0.02, -0.105], [0.35, 0, 0]);
  } else if (style === "curly_crop") {
    addPart(new THREE.DodecahedronGeometry(0.094, 1), [1.04, 0.56, 1.0], [0, 0.125, 0.004]);
    addPart(new THREE.DodecahedronGeometry(0.072, 1), [0.98, 0.5, 0.85], [0, 0.11, 0.032]);
  } else if (style === "side_sweep") {
    addPart(new THREE.SphereGeometry(0.092, 18, 14), [0.98, 0.44, 0.96], [0.022, 0.126, 0.012], [0, 0, -0.22]);
    addPart(new THREE.SphereGeometry(0.076, 14, 12), [0.65, 1.15, 0.85], [-0.078, 0.055, 0.005]);
  } else if (style === "trimmed_fade") {
    addPart(new THREE.SphereGeometry(0.084, 16, 12), [0.94, 0.34, 0.92], [0, 0.128, 0.005]);
  } else {
    // short_part
    addPart(new THREE.SphereGeometry(0.088, 16, 12), [0.96, 0.36, 0.9], [-0.008, 0.122, 0.008], [0, 0, 0.08]);
  }

  return g;
}

function attachDistinctiveAccessories(
  cloned: THREE.Object3D,
  agentName: string,
  profile: CharacterProfile,
  ownedGeoms: THREE.BufferGeometry[],
  ownedMats: THREE.Material[]
): void {
  const head = findRigBone(cloned, "Head");
  const spine2 = findRigBone(cloned, "Spine2") ?? findRigBone(cloned, "Spine1");
  const leftForeArm = findRigBone(cloned, "LeftForeArm");
  const rightForeArm = findRigBone(cloned, "RightForeArm");

  // Get clothing fit adjustments from body profile (with fallback defaults)
  const clothingFit: ClothingFitAdjustment = profile.clothingFit ?? {
    shoulderOffset: [0, 0, 0],
    torsoWidth: 1.0,
    waistSuppression: 1.0,
    hemLength: 0,
    sleeveLength: 0,
    collarHeight: 1.0,
  };

  if (head && profile.headScale) {
    head.scale.set(...profile.headScale);
  }

  if (head && profile.hairStyle !== "none") {
    const hair = buildSculptedHair(profile.hairStyle, profile.hairColor, ownedGeoms, ownedMats);
    if (hair) {
      head.add(hair);
    }
  }

  if (head && profile.facialHairStyle && profile.facialHairStyle !== "none") {
    const beardMat = new THREE.MeshStandardMaterial({ color: profile.hairColor, roughness: 0.8 });
    ownedMats.push(beardMat);
    if (profile.facialHairStyle === "full_beard") {
      const jawGeom = new THREE.SphereGeometry(0.072, 14, 12);
      ownedGeoms.push(jawGeom);
      const jaw = new THREE.Mesh(jawGeom, beardMat);
      jaw.scale.set(0.95, 0.72, 0.85);
      jaw.position.set(0, -0.048, 0.032);
      head.add(jaw);
    } else if (profile.facialHairStyle === "goatee") {
      const chinGeom = new THREE.SphereGeometry(0.032, 12, 10);
      ownedGeoms.push(chinGeom);
      const chin = new THREE.Mesh(chinGeom, beardMat);
      chin.scale.set(0.85, 1.0, 0.75);
      chin.position.set(0, -0.062, 0.068);
      head.add(chin);
    }
  }

  if (spine2 && profile.clothingSilhouette && profile.clothingSilhouette !== "standard") {
    const silMat = new THREE.MeshStandardMaterial({
      color: profile.clothingSilhouette === "lab_coat" ? "#f1f5f9" : profile.topColor,
      roughness: 0.65,
      metalness: 0.08,
    });
    const tieMat = new THREE.MeshStandardMaterial({
      color: profile.accentColor,
      roughness: 0.35,
      metalness: 0.25,
    });
    ownedMats.push(silMat, tieMat);

    // Apply clothing fit adjustments
    const torsoW = clothingFit.torsoWidth;
    const waistSup = clothingFit.waistSuppression;
    const hemAdj = clothingFit.hemLength;
    const collarAdj = clothingFit.collarHeight;
    const shoulderOff = clothingFit.shoulderOffset;

    if (profile.clothingSilhouette === "executive_suit" || profile.clothingSilhouette === "blazer") {
      const lapelGeom = new THREE.BoxGeometry(0.042 * torsoW, 0.19 * collarAdj, 0.018);
      ownedGeoms.push(lapelGeom);
      const lLapel = new THREE.Mesh(lapelGeom, silMat);
      lLapel.position.set(-0.055 * torsoW + shoulderOff[0], 0.08 * collarAdj + shoulderOff[1], 0.115 + shoulderOff[2]);
      lLapel.rotation.set(0.08, 0, -0.18);
      const rLapel = new THREE.Mesh(lapelGeom, silMat);
      rLapel.position.set(0.055 * torsoW + shoulderOff[0], 0.08 * collarAdj + shoulderOff[1], 0.115 + shoulderOff[2]);
      rLapel.rotation.set(0.08, 0, 0.18);
      spine2.add(lLapel, rLapel);

      if (profile.clothingSilhouette === "executive_suit") {
        const tieGeom = new THREE.BoxGeometry(0.026, 0.18 * collarAdj, 0.012);
        ownedGeoms.push(tieGeom);
        const tie = new THREE.Mesh(tieGeom, tieMat);
        tie.position.set(0, 0.065 * collarAdj, 0.118);
        spine2.add(tie);
      }
    } else if (profile.clothingSilhouette === "lab_coat") {
      const coatGeom = new THREE.BoxGeometry(0.055 * torsoW, 0.24 * (1 + hemAdj), 0.022 * waistSup);
      ownedGeoms.push(coatGeom);
      const lCoat = new THREE.Mesh(coatGeom, silMat);
      lCoat.position.set(-0.072 * torsoW, 0.04, 0.118);
      const rCoat = new THREE.Mesh(coatGeom, silMat);
      rCoat.position.set(0.072 * torsoW, 0.04, 0.118);
      spine2.add(lCoat, rCoat);
    } else if (profile.clothingSilhouette === "ops_vest") {
      if (profile.bodyPresentation === "masculine") {
        const vestGeom = new THREE.BoxGeometry(0.22 * torsoW, 0.2, 0.19 * waistSup);
        ownedGeoms.push(vestGeom);
        const vest = new THREE.Mesh(vestGeom, silMat);
        vest.position.set(0, 0.05, 0.01);
        spine2.add(vest);
      } else {
        // Fitted tactical collar + shoulder straps that preserve waist/hip silhouette
        const strapGeom = new THREE.BoxGeometry(0.035 * torsoW, 0.17 * collarAdj, 0.016);
        ownedGeoms.push(strapGeom);
        const lStrap = new THREE.Mesh(strapGeom, tieMat);
        lStrap.position.set(-0.06 * torsoW + shoulderOff[0], 0.07 * collarAdj + shoulderOff[1], 0.105 + shoulderOff[2]);
        const rStrap = new THREE.Mesh(strapGeom, tieMat);
        rStrap.position.set(0.06 * torsoW + shoulderOff[0], 0.07 * collarAdj + shoulderOff[1], 0.105 + shoulderOff[2]);
        spine2.add(lStrap, rStrap);
      }
    } else if (profile.clothingSilhouette === "cardigan") {
      const scarfGeom = new THREE.TorusGeometry(0.095 * torsoW, 0.022 * collarAdj, 8, 18);
      ownedGeoms.push(scarfGeom);
      const scarf = new THREE.Mesh(scarfGeom, tieMat);
      scarf.position.set(0, 0.17 * collarAdj, 0.02);
      scarf.rotation.set(Math.PI * 0.45, 0, 0);
      spine2.add(scarf);
    }
  }

  if (head && (profile.accessory === "titanium_glasses" || profile.accessory === "round_glasses" || profile.accessory === "sunglasses" || profile.accessory === "ar_glasses")) {
    const glasses = new THREE.Group();
    const isSunglass = profile.accessory === "sunglasses";
    const isAr = profile.accessory === "ar_glasses";
    const frameMat = new THREE.MeshStandardMaterial({
      color: isAr ? "#0f172a" : "#cbd5e1",
      metalness: 0.85,
      roughness: 0.22,
    });
    const lensMat = new THREE.MeshPhysicalMaterial({
      color: isSunglass ? "#0f172a" : isAr ? "#38bdf8" : "#e0f2fe",
      metalness: isSunglass ? 0.6 : 0.1,
      roughness: 0.12,
      transparent: true,
      opacity: isSunglass ? 0.88 : isAr ? 0.48 : 0.28,
    });
    ownedMats.push(frameMat, lensMat);

    const lensGeom =
      profile.accessory === "round_glasses"
        ? new THREE.CylinderGeometry(0.022, 0.022, 0.006, 16)
        : new THREE.BoxGeometry(0.048, 0.026, 0.006);
    const bridgeGeom = new THREE.BoxGeometry(0.022, 0.005, 0.006);
    const templeGeom = new THREE.BoxGeometry(0.005, 0.005, 0.095);
    ownedGeoms.push(lensGeom, bridgeGeom, templeGeom);

    const leftLens = new THREE.Mesh(lensGeom, lensMat);
    const rightLens = new THREE.Mesh(lensGeom, lensMat);
    if (profile.accessory === "round_glasses") {
      leftLens.rotation.x = Math.PI / 2;
      rightLens.rotation.x = Math.PI / 2;
    }
    leftLens.position.set(-0.034, 0.024, 0.106);
    rightLens.position.set(0.034, 0.024, 0.106);

    const bridge = new THREE.Mesh(bridgeGeom, frameMat);
    bridge.position.set(0, 0.028, 0.107);
    const tLeft = new THREE.Mesh(templeGeom, frameMat);
    tLeft.position.set(-0.06, 0.028, 0.06);
    const tRight = new THREE.Mesh(templeGeom, frameMat);
    tRight.position.set(0.06, 0.028, 0.06);

    glasses.add(leftLens, rightLens, bridge, tLeft, tRight);
    head.add(glasses);
  }

  if (head && profile.accessory === "earpiece") {
    const earMat = new THREE.MeshStandardMaterial({
      color: "#1e293b",
      metalness: 0.8,
      roughness: 0.25,
    });
    const ledMat = new THREE.MeshStandardMaterial({
      color: profile.accentColor,
      emissive: profile.accentColor,
      emissiveIntensity: 0.65,
    });
    const podGeom = new THREE.BoxGeometry(0.012, 0.026, 0.018);
    const micGeom = new THREE.CylinderGeometry(0.0025, 0.0025, 0.045, 8);
    ownedMats.push(earMat, ledMat);
    ownedGeoms.push(podGeom, micGeom);

    const pod = new THREE.Mesh(podGeom, earMat);
    pod.position.set(0.085, 0.01, 0.01);
    const led = new THREE.Mesh(micGeom, ledMat);
    led.rotation.x = Math.PI / 2.2;
    led.position.set(0.082, -0.002, 0.035);
    head.add(pod, led);
  }

  if (spine2 && (profile.accessory === "lanyard" || agentName === "ORION" || agentName === "ATLAS")) {
    const strapMat = new THREE.MeshStandardMaterial({
      color: agentName === "TUKARAM" ? "#1d4ed8" : "#1e293b",
      roughness: 0.68,
    });
    const cardMat = new THREE.MeshStandardMaterial({
      color: profile.accentColor,
      roughness: 0.35,
      metalness: 0.2,
    });
    const strapGeom = new THREE.TorusGeometry(0.112, 0.008, 8, 22, Math.PI * 1.15);
    const tagGeom = new THREE.BoxGeometry(0.034, 0.052, 0.007);
    ownedMats.push(strapMat, cardMat);
    ownedGeoms.push(strapGeom, tagGeom);

    const strap = new THREE.Mesh(strapGeom, strapMat);
    strap.position.set(0, 0.16, 0.035);
    strap.rotation.set(Math.PI * 0.42, 0, Math.PI * 0.92);
    const tag = new THREE.Mesh(tagGeom, cardMat);
    tag.position.set(0.048, 0.06, 0.118);
    spine2.add(strap, tag);
  }

  if (leftForeArm && (profile.accessory === "watch" || agentName === "HARSHAL" || agentName === "TUKARAM")) {
    const strapMat = new THREE.MeshStandardMaterial({ color: "#111827", roughness: 0.7 });
    const dialMat = new THREE.MeshStandardMaterial({ color: "#1e293b", metalness: 0.75, roughness: 0.22 });
    const strapGeom = new THREE.TorusGeometry(0.028, 0.0055, 8, 16);
    const dialGeom = new THREE.CylinderGeometry(0.017, 0.017, 0.007, 16);
    ownedMats.push(strapMat, dialMat);
    ownedGeoms.push(strapGeom, dialGeom);

    const watchGroup = new THREE.Group();
    const strap = new THREE.Mesh(strapGeom, strapMat);
    strap.rotation.x = Math.PI / 2;
    const dial = new THREE.Mesh(dialGeom, dialMat);
    dial.position.set(0, 0, 0.028);
    dial.rotation.x = Math.PI / 2;
    watchGroup.add(strap, dial);
    watchGroup.position.set(0, 0.21, 0);
    leftForeArm.add(watchGroup);
  }

  if (rightForeArm && agentName === "HARSHAL") {
    const bandMat = new THREE.MeshStandardMaterial({ color: "#e2e8f0", metalness: 0.88, roughness: 0.2 });
    const bandGeom = new THREE.TorusGeometry(0.027, 0.003, 8, 16);
    ownedMats.push(bandMat);
    ownedGeoms.push(bandGeom);
    const band = new THREE.Mesh(bandGeom, bandMat);
    band.rotation.x = Math.PI / 2;
    band.position.set(0, 0.21, 0);
    rightForeArm.add(band);
  }
}

export function cloneAndStyleCharacter(
  sourceScene: THREE.Object3D,
  profile: CharacterProfile,
  agentName: string
): {
  cloned: THREE.Object3D;
  normalizedScale: number;
  yOffset: number;
  ownedGeoms: THREE.BufferGeometry[];
  ownedMats: THREE.Material[];
} {
  const cloned = SkeletonUtils.clone(sourceScene);
  const ownedGeoms: THREE.BufferGeometry[] = [];
  const ownedMats: THREE.Material[] = [];
  const fabricTex = getFabricPbrTextures();

  cloned.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    if (!mesh.isMesh) return;

    mesh.receiveShadow = true;
    mesh.frustumCulled = true;

    const lowerName = mesh.name.toLowerCase();
    if (!profile.showBeard && lowerName.includes("beard")) {
      mesh.visible = false;
    }
    if (!profile.showHeadwear && lowerName.includes("headwear")) {
      mesh.visible = false;
    }
    if (lowerName.includes("hair") && profile.hairStyle !== "none") {
      mesh.visible = false;
    }

    if (profile.preserveNativeTextures) {
      // Preserve authentic pre-baked textures (Harshal / Vaishu / Shrushti) without face/skin bleed
      return;
    }

    const materials = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    const updated = materials.map((mat) => {
      if (!mat) return mat;
      const clonedMat = mat.clone() as THREE.MeshStandardMaterial;
      ownedMats.push(clonedMat);
      const mName = (clonedMat.name || "").toLowerCase();

      if (mName.includes("outfit_top")) {
        clonedMat.color = new THREE.Color(profile.topColor);
        clonedMat.bumpMap = fabricTex.bumpMap;
        clonedMat.bumpScale = 0.008;
        clonedMat.roughnessMap = fabricTex.roughnessMap;
        clonedMat.roughness = 0.72;
        clonedMat.metalness = 0.05;
      } else if (mName.includes("outfit_bottom")) {
        clonedMat.color = new THREE.Color(profile.bottomColor);
        clonedMat.bumpMap = fabricTex.bumpMap;
        clonedMat.bumpScale = 0.007;
        clonedMat.roughness = 0.76;
        clonedMat.metalness = 0.04;
      } else if (mName.includes("outfit_footwear")) {
        clonedMat.color = new THREE.Color(profile.footwearColor);
        clonedMat.roughness = 0.42;
        clonedMat.metalness = 0.12;
      } else if (mName.includes("skin")) {
        if (profile.skinTint) {
          clonedMat.color = new THREE.Color(profile.skinTint);
        }
        clonedMat.roughness = 0.56;
        clonedMat.metalness = 0.02;
      } else if (mName.includes("eye")) {
        clonedMat.roughness = 0.14;
        clonedMat.metalness = 0.05;
      } else if (mName.includes("visor")) {
        clonedMat.color = new THREE.Color(profile.accentColor);
        clonedMat.emissive = new THREE.Color(profile.accentColor);
        clonedMat.emissiveIntensity = 0.42;
        clonedMat.metalness = 0.82;
        clonedMat.roughness = 0.16;
      } else if (mName.includes("vanguardbodymat")) {
        clonedMat.color = clonedMat.color.clone().lerp(new THREE.Color(profile.topColor), 0.45);
        clonedMat.metalness = 0.48;
        clonedMat.roughness = 0.42;
      } else if (mName.includes("ch03_body")) {
        clonedMat.color = new THREE.Color("#ffffff").lerp(new THREE.Color(profile.topColor), 0.48);
        clonedMat.roughness = 0.68;
        clonedMat.metalness = 0.06;
      }
      return clonedMat;
    });

    mesh.material = Array.isArray(mesh.material) ? updated : updated[0];
  });

  if (profile.bodyProfileId && BODY_PROFILES[profile.bodyProfileId]) {
    applyBodyProfileToSkeleton(cloned, BODY_PROFILES[profile.bodyProfileId]);
  }
  attachDistinctiveAccessories(cloned, agentName, profile, ownedGeoms, ownedMats);

  cloned.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(cloned);
  const size = new THREE.Vector3();
  box.getSize(size);
  const rawHeight = size.y > 0.01 ? size.y : 1.75;
  const normalizedScale = profile.targetHeight / rawHeight;
  const yOffset = -box.min.y * normalizedScale;

  return { cloned, normalizedScale, yOffset, ownedGeoms, ownedMats };
}

function RiggedHumanMesh({
  agent,
  targetLocation,
  selected,
  onSelect,
  paused,
  speed,
  indexOffset,
  quality,
  showLabels = true,
  navGrid,
  onDiagnostic,
  agentPositionsRef,
  agentYawsRef,
  controllersRef,
  totalAgents = 11,
}: AgentCharacter3DProps) {
  const profile = resolveCharacterProfile(agent.id, agent.name, agent.role);
  const isSoldier = profile.modelPath.includes("Soldier.glb");

  const characterGltf = useGLTF(profile.modelPath);
  const animGltf = useGLTF("/models/agents/Xbot.glb");

  // CRITICAL: Do NOT include `quality` or `castShadow` in clone dependencies — prevents GPU leak!
  const { cloned, normalizedScale, yOffset, ownedGeoms, ownedMats } = useMemo(
    () => cloneAndStyleCharacter(characterGltf.scene, profile, agent.name),
    [characterGltf.scene, profile, agent.name]
  );

  // Dispose cloned materials & procedural accessories only on unmount
  useEffect(() => {
    return () => {
      for (const m of ownedMats) m.dispose();
      for (const g of ownedGeoms) g.dispose();
    };
  }, [ownedGeoms, ownedMats]);

  // Toggle castShadow cleanly without re-cloning geometries or materials
  useEffect(() => {
    const cast = quality !== "low";
    cloned.traverse((obj) => {
      if ((obj as THREE.Mesh).isMesh) {
        (obj as THREE.Mesh).castShadow = cast;
      }
    });
  }, [cloned, quality]);

  const restFrames = useMemo(() => captureRigRestFrames(cloned), [cloned]);

  const mixer = useMemo(() => new THREE.AnimationMixer(cloned), [cloned]);
  const actions = useMemo(() => {
    const map: Record<string, THREE.AnimationAction> = {};
    const nativeNames = new Set(
      characterGltf.animations.map((c) => c.name.toLowerCase())
    );
    const hasNativeLocomotion = nativeNames.has("idle") && nativeNames.has("walk");
    const sourceClips = hasNativeLocomotion
      ? characterGltf.animations
      : animGltf.animations;

    for (const clip of sourceClips) {
      const key = clip.name.toLowerCase();
      if (["idle", "walk", "run", "agree", "headshake"].includes(key)) {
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

  const angleOffset = (indexOffset / Math.max(1, totalAgents)) * Math.PI * 2;
  const isCollab = targetLocation?.district_type === "collaboration";
  const locX = (targetLocation?.pos_x ?? 0) * 1.8;
  const locZ = (targetLocation?.pos_z ?? 0) * 1.8;
  const stationX = isCollab ? locX + Math.cos(angleOffset) * COLLAB_CHAIR_RADIUS : locX;
  const stationZ = isCollab ? locZ + Math.sin(angleOffset) * COLLAB_CHAIR_RADIUS : locZ + WORKSTATION_CHAIR_OFFSET_Z;

  const controllerRef = useRef<CharacterBehaviourController | null>(null);
  if (!controllerRef.current) {
    controllerRef.current = new CharacterBehaviourController(agent, {
      x: stationX,
      y: 0.305,
      z: stationZ,
    });
  }

  useEffect(() => {
    if (controllersRef && controllerRef.current) {
      controllersRef.current[agent.id] = controllerRef.current;
    }
  }, [agent.id, controllersRef]);

  const rootRef = useRef<THREE.Group>(null);
  const modelGroupRef = useRef<THREE.Group>(null);
  const sitBlendRef = useRef<number>(1);
  const frameCountRef = useRef<number>(0);
  const waypointsRef = useRef<Point2D[]>([]);
  const lastPathGoalRef = useRef<string>("");

  const switchAnimation = (clipKey: string, timeScale = 1) => {
    const next = actions[clipKey] ?? actions["idle"];
    if (!next) return;
    next.timeScale = timeScale;
    if (activeClipKeyRef.current === clipKey) return;

    const prev = activeActionRef.current;
    next.reset().setEffectiveTimeScale(timeScale).setEffectiveWeight(1).play();
    if (prev && prev !== next) {
      prev.crossFadeTo(next, 0.28, true);
    }
    activeActionRef.current = next;
    activeClipKeyRef.current = clipKey;
  };

  useFrame((state, delta) => {
    if (!rootRef.current || !controllerRef.current) return;
    const ctrl = controllerRef.current;
    const pos = rootRef.current.position;
    const t = state.clock.elapsedTime;
    frameCountRef.current += 1;

    // Keep global registries up to date
    agentPositionsRef.current[agent.id] = pos;
    if (agentYawsRef) {
      agentYawsRef.current[agent.id] = rootRef.current.rotation.y;
    }
    ctrl.record.position = { x: pos.x, y: pos.y, z: pos.z };
    ctrl.record.rotation = rootRef.current.rotation.y;

    // Resolve follow target if FOLLOWING
    let activeGoalX = ctrl.record.targetPosition.x;
    let activeGoalZ = ctrl.record.targetPosition.z;
    if (ctrl.followTargetId && agentPositionsRef.current[ctrl.followTargetId]) {
      const fPos = agentPositionsRef.current[ctrl.followTargetId];
      activeGoalX = fPos.x + 1.2;
      activeGoalZ = fPos.z + 1.2;
      ctrl.record.targetPosition = { x: activeGoalX, y: fPos.y, z: activeGoalZ };
    }

    const totalGoalDist = Math.hypot(activeGoalX - pos.x, activeGoalZ - pos.z);
    ctrl.syncFromBackend(
      agent,
      { x: stationX, y: 0.305, z: stationZ },
      totalGoalDist,
      isCollab
    );
    if (!ctrl.followTargetId) {
      activeGoalX = ctrl.record.targetPosition.x;
      activeGoalZ = ctrl.record.targetPosition.z;
    }

    // Handle paused global or per-agent simulation cleanly without bone drift
    if (paused || ctrl.record.isPaused) {
      resetBonesToRest(bones, restFrames);
      mixer.setTime(mixer.time);
      const sitStatic = ctrl.shouldSit && totalGoalDist <= 0.25 ? 1 : 0;
      if (modelGroupRef.current) {
        modelGroupRef.current.position.y = GROUNDED_SEATED_HIP_DROP_Y * sitStatic;
      }
      applyProceduralCharacterPosture(bones, restFrames, {
        animation: sitStatic > 0.5 ? "sit" : "idle",
        expression: ctrl.expression,
        sitBlend: sitStatic,
        elapsed: 0,
        seedOffset: indexOffset,
        isSoldier,
      });
      return;
    }

    const camDist = state.camera.position.distanceTo(pos);
    const lodStride = computeAnimationLodStride(
      camDist,
      quality === "cinematic" || quality === "high"
        ? "ultra"
        : quality === "medium"
        ? "balanced"
        : "low"
    );

    // Obstacle-aware A* pathfinding when walking to a distant goal
    const finalDist = Math.hypot(activeGoalX - pos.x, activeGoalZ - pos.z);
    if (finalDist > 0.35) {
      const goalSig = `${activeGoalX.toFixed(1)},${activeGoalZ.toFixed(1)}`;
      if (lastPathGoalRef.current !== goalSig || waypointsRef.current.length === 0) {
        lastPathGoalRef.current = goalSig;
        waypointsRef.current = findWorldPath(
          navGrid,
          { x: pos.x, z: pos.z },
          { x: activeGoalX, z: activeGoalZ }
        );
      }
    } else {
      waypointsRef.current = [];
      lastPathGoalRef.current = "";
    }

    // Pairwise agent separation steering
    let steerX = 0;
    let steerZ = 0;
    if (finalDist > 0.25) {
      for (const [otherId, otherPos] of Object.entries(agentPositionsRef.current)) {
        if (otherId === agent.id) continue;
        const sepX = pos.x - otherPos.x;
        const sepZ = pos.z - otherPos.z;
        const sepDist = Math.hypot(sepX, sepZ);
        if (sepDist > 0.001 && sepDist < 0.85) {
          const push = (0.85 - sepDist) * 0.7;
          steerX += (sepX / sepDist) * push;
          steerZ += (sepZ / sepDist) * push;
        }
      }
    }

    const currentWp = waypointsRef.current[0] ?? { x: activeGoalX, z: activeGoalZ };
    const wpDx = currentWp.x - pos.x;
    const wpDz = currentWp.z - pos.z;
    if (waypointsRef.current.length > 1 && Math.hypot(wpDx, wpDz) < 0.55) {
      waypointsRef.current.shift();
    }

    const activeWp = waypointsRef.current[0] ?? { x: activeGoalX, z: activeGoalZ };
    const dx = activeWp.x + steerX - pos.x;
    const dz = activeWp.z + steerZ - pos.z;
    const stepDist = Math.hypot(dx, dz);

    // Smooth platform height ground contact (0.305 on district pads, 0.0 on campus floor)
    const distFromDistrict = Math.hypot(pos.x - locX, pos.z - locZ);
    const distFromStation = Math.hypot(pos.x - activeGoalX, pos.z - activeGoalZ);
    const onPlatform = distFromDistrict < 3.05;
    const targetGroundY = onPlatform ? 0.305 : 0;
    pos.y = THREE.MathUtils.lerp(pos.y, targetGroundY, Math.min(1, delta * 10));

    const wantSit = ctrl.shouldSit && finalDist <= 0.22;
    sitBlendRef.current = THREE.MathUtils.lerp(
      sitBlendRef.current,
      wantSit ? 1 : 0,
      Math.min(1, delta * 5.2)
    );

    const isMoving = finalDist > 0.22 && ctrl.record.movementSpeed > 0.1;
    ctrl.stepMovementWatchdog(finalDist, delta);

    let desiredLookYawOffset = 0;

    if (isMoving && stepDist > 0.05) {
      const isRunning = ctrl.record.state === "RUNNING";
      const moveSpeed = (isRunning ? 4.4 : 2.9) * speed;
      const moveStep = Math.min(stepDist, delta * moveSpeed);
      pos.x += (dx / stepDist) * moveStep;
      pos.z += (dz / stepDist) * moveStep;

      const moveAngle = Math.atan2(dx, dz);
      rootRef.current.rotation.y = lerpAngle(
        rootRef.current.rotation.y,
        moveAngle,
        Math.min(1, delta * 8)
      );
      if (modelGroupRef.current) {
        modelGroupRef.current.position.y = GROUNDED_SEATED_HIP_DROP_Y * sitBlendRef.current;
      }
      // Match locomotion clip speed to physical speed so feet stay planted
      switchAnimation(
        isRunning && actions["run"] ? "run" : "walk",
        Math.max(0.85, speed * (isRunning ? 1.15 : 1.0))
      );
    } else {
      // Face workstation monitor (-Z), meeting table center, or explicit look_at target
      let desiredYaw = Math.PI;
      if (ctrl.lookTarget) {
        desiredYaw = Math.atan2(ctrl.lookTarget.x - pos.x, ctrl.lookTarget.z - pos.z);
      } else if (isCollab) {
        desiredYaw = Math.atan2(locX - pos.x, locZ - pos.z);
      } else if (ctrl.record.state === "TALKING") {
        let nearestDist = Infinity;
        let partnerPos: THREE.Vector3 | null = null;
        for (const [otherId, otherPos] of Object.entries(agentPositionsRef.current)) {
          if (otherId === agent.id) continue;
          const d = pos.distanceTo(otherPos);
          if (d < 5.0 && d < nearestDist) {
            nearestDist = d;
            partnerPos = otherPos;
          }
        }
        if (partnerPos) {
          desiredYaw = Math.atan2(partnerPos.x - pos.x, partnerPos.z - pos.z);
        }
      } else {
        // Subtle head look toward nearest conversation partner if standing nearby
        desiredLookYawOffset = Math.sin(t * 0.45 + indexOffset) * 0.08;
      }

      rootRef.current.rotation.y = lerpAngle(
        rootRef.current.rotation.y,
        desiredYaw,
        Math.min(1, delta * 6)
      );
      if (modelGroupRef.current) {
        modelGroupRef.current.position.y = GROUNDED_SEATED_HIP_DROP_Y * sitBlendRef.current;
      }

      const anim = ctrl.record.currentAnimation;
      if (anim === "talk" || anim === "gesture" || anim === "point") {
        switchAnimation(actions["agree"] ? "agree" : "idle", 0.9);
      } else if (anim === "alert_error") {
        switchAnimation(actions["headshake"] ? "headshake" : "idle", 0.85);
      } else {
        switchAnimation("idle", 1);
      }
    }

    // Reset bones to bind-pose rest prior to evaluating clip + procedural posture (prevents any drift)
    resetBonesToRest(bones, restFrames);

    // Update base skeletal clip
    const safeDelta = Math.min(delta, 0.05) * speed;
    mixer.update(safeDelta);

    // Apply anatomically grounded procedural overlay (seated legs, typing hands, head/eye tracking)
    const runDetailUpdate = frameCountRef.current % lodStride === 0;
    applyProceduralCharacterPosture(bones, restFrames, {
      animation: isMoving
        ? ctrl.record.state === "RUNNING"
          ? "run"
          : "walk"
        : ctrl.record.currentAnimation,
      expression: ctrl.expression,
      sitBlend: sitBlendRef.current,
      elapsed: t,
      seedOffset: indexOffset,
      isSoldier,
      lookYawOffset: desiredLookYawOffset,
    });

    if (runDetailUpdate && (quality === "high" || quality === "cinematic" || camDist < 12)) {
      applyFacialMorphTargets(morphMeshes, ctrl.expression, t, indexOffset);
    }

    // Visual state validation & diagnostics
    if (onDiagnostic && Math.floor(t * 2) !== Math.floor((t - delta) * 2)) {
      let visualState: HumanActionState = "IDLE_SITTING";
      if (isMoving) visualState = ctrl.record.state === "RUNNING" ? "RUNNING" : "WALKING";
      else if (ctrl.record.currentAnimation === "work") visualState = "WORKING_TYPING";
      else if (ctrl.record.currentAnimation === "interact") visualState = "WORKING_MOUSE";
      else if (ctrl.record.currentAnimation === "think") visualState = "READING";
      else if (ctrl.record.state === "TALKING") visualState = "SPEAKING";
      else if (ctrl.record.state === "LISTENING") visualState = "LISTENING";
      else if (ctrl.record.state === "WAITING") visualState = "WAITING_FOR_APPROVAL";
      else if (agent.state === "Completed") visualState = "TASK_COMPLETED";
      else if (ctrl.record.state === "ERROR" || ctrl.record.state === "ALERT") visualState = "BLOCKED";
      else if (!wantSit) visualState = "IDLE_STANDING";

      const warnings: string[] = [];
      if ((agent.state === "Idle" || agent.state === "Completed") && visualState === "WORKING_TYPING") {
        warnings.push("Typing while idle/completed");
      }
      if (distFromStation <= 0.25 && !isCollab && Math.abs(Math.abs(rootRef.current.rotation.y) - Math.PI) > 0.65) {
        warnings.push("Not facing monitor");
      }
      onDiagnostic({
        agentId: agent.id,
        agentName: agent.name,
        backendState: agent.state,
        visualState,
        activeClip: activeClipKeyRef.current || "idle",
        deskAligned: distFromStation <= 0.3,
        warnings,
      });
    }
  });

  const isWorking =
    agent.state === "Working" ||
    agent.state === "Researching" ||
    agent.state === "Reviewing";
  const isTalking =
    agent.state === "Communicating" || agent.state === "Collaborating";
  const [sx, sy, sz] = profile.proportionScale;

  return (
    <group
      ref={rootRef}
      position={[stationX, 0.305, stationZ]}
      onClick={(e) => {
        e.stopPropagation();
        onSelect(agent);
      }}
    >
      {/* Subtle Selection & Status Floor Ring */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.015, 0]}>
        <ringGeometry args={[0.42, selected ? 0.56 : 0.48, 32]} />
        <meshBasicMaterial
          color={selected ? "#22d3ee" : agent.avatar_color || profile.accentColor}
          transparent
          opacity={selected ? 0.88 : isWorking || isTalking ? 0.5 : 0.18}
        />
      </mesh>

      {/* Rigged Realistic Human GLB with Non-Uniform Silhouette Proportions */}
      <group ref={modelGroupRef}>
        <primitive
          object={cloned}
          scale={[
            normalizedScale * sx,
            normalizedScale * sy,
            normalizedScale * sz,
          ]}
          position={[0, yOffset, 0]}
        />
      </group>

      {/* Compact Architectural Nameplate */}
      {showLabels && (
        <Html position={[0, profile.targetHeight + 0.14, 0]} center>
          <button
            onClick={() => onSelect(agent)}
            className={`flex items-center gap-1.5 rounded border px-2 py-0.5 text-[10px] whitespace-nowrap backdrop-blur-md transition ${
              selected
                ? "border-cyan-400/70 bg-slate-950/85 text-white shadow-lg shadow-cyan-500/10"
                : "border-white/10 bg-slate-950/60 text-slate-200 hover:border-cyan-400/50"
            }`}
            style={{
              borderLeftWidth: "2px",
              borderLeftColor: agent.avatar_color || profile.accentColor,
            }}
          >
            <span
              className="font-semibold"
              style={{ color: agent.avatar_color || profile.accentColor }}
            >
              {agent.name}
            </span>
            <span className="text-slate-400">{profile.archetypeLabel.split(" ")[0]} ·</span>
            <span
              className={
                agent.is_paused
                  ? "text-amber-400"
                  : isTalking
                  ? "text-amber-300"
                  : isWorking
                  ? "text-emerald-300"
                  : agent.state === "Failed"
                  ? "text-rose-400"
                  : "text-slate-300"
              }
            >
              {agent.is_paused ? "Paused" : agent.state}
            </span>
          </button>
        </Html>
      )}
    </group>
  );
}

function FallbackHumanSilhouette({ agent }: { agent: WorldAgent }) {
  return (
    <group position={[0, 0.305, 0]}>
      <mesh position={[0, 0.85, 0]}>
        <cylinderGeometry args={[0.16, 0.18, 1.65, 12]} />
        <meshStandardMaterial color={agent.avatar_color} roughness={0.7} />
      </mesh>
    </group>
  );
}

export function AgentCharacter3D(props: AgentCharacter3DProps) {
  return (
    <Suspense fallback={<FallbackHumanSilhouette agent={props.agent} />}>
      <RiggedHumanMesh {...props} />
    </Suspense>
  );
}
