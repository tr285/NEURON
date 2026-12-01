import { Suspense, useEffect, useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import { Html, useGLTF } from "@react-three/drei";
import * as THREE from "three";
import * as SkeletonUtils from "three/examples/jsm/utils/SkeletonUtils.js";
import type { WorldAgent, WorldLocation } from "../../lib/types";
import { findRigBone, retargetClipForRig } from "./animationRetarget";

export type WorldQuality = "low" | "balanced" | "ultra";

export type HumanActionState =
  | "IDLE_STANDING"
  | "IDLE_SITTING"
  | "WALKING"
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

const X_AXIS = new THREE.Vector3(1, 0, 0);
const Y_AXIS = new THREE.Vector3(0, 1, 0);
const _tmpQ = new THREE.Quaternion();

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
  onDiagnostic?: (diag: AgentDiagnostic) => void;
  agentPositionsRef: React.MutableRefObject<Record<string, THREE.Vector3>>;
  agentYawsRef?: React.MutableRefObject<Record<string, number>>;
  totalAgents?: number;
}

interface CharacterProfile {
  modelPath: string;
  targetHeight: number;
  topColor: string;
  bottomColor: string;
  footwearColor: string;
  accentColor: string;
  skinTint?: string;
  showBeard?: boolean;
  showHeadwear?: boolean;
  hasCustomTextures?: boolean;
  accessory: "earpiece" | "glasses" | "visor" | "badge" | "tome" | "shield";
}

const CHARACTER_PROFILES: Record<string, CharacterProfile> = {
  ORION: {
    modelPath: "/models/agents/readyplayer.me.glb",
    targetHeight: 1.8,
    topColor: "#0f294a",
    bottomColor: "#0b1324",
    footwearColor: "#090d16",
    accentColor: "#22d3ee",
    showBeard: false,
    showHeadwear: true,
    accessory: "earpiece",
  },
  ATLAS: {
    modelPath: "/models/agents/readyplayer.me.glb",
    targetHeight: 1.78,
    topColor: "#e2e8f0",
    bottomColor: "#1e293b",
    footwearColor: "#111827",
    accentColor: "#38bdf8",
    skinTint: "#dfb091",
    showBeard: true,
    showHeadwear: true,
    accessory: "glasses",
  },
  NOVA: {
    modelPath: "/models/agents/readyplayer.me.glb",
    targetHeight: 1.76,
    topColor: "#18181b",
    bottomColor: "#0f172a",
    footwearColor: "#09090b",
    accentColor: "#34d399",
    skinTint: "#d29978",
    showBeard: false,
    showHeadwear: true,
    accessory: "visor",
  },
  ECHO: {
    modelPath: "/models/agents/readyplayer.me.glb",
    targetHeight: 1.72,
    topColor: "#4c1d95",
    bottomColor: "#1e1b4b",
    footwearColor: "#0f172a",
    accentColor: "#a78bfa",
    skinTint: "#f1c7ad",
    showBeard: false,
    showHeadwear: false,
    accessory: "badge",
  },
  SAGE: {
    modelPath: "/models/agents/readyplayer.me.glb",
    targetHeight: 1.77,
    topColor: "#4c1d3d",
    bottomColor: "#1f1726",
    footwearColor: "#140f1a",
    accentColor: "#f472b6",
    skinTint: "#e3b99c",
    showBeard: true,
    showHeadwear: true,
    accessory: "tome",
  },
  AEGIS: {
    modelPath: "/models/agents/Soldier.glb",
    targetHeight: 1.82,
    topColor: "#1f2937",
    bottomColor: "#0f172a",
    footwearColor: "#090d16",
    accentColor: "#fbbf24",
    accessory: "shield",
  },
  TUKARAM: {
    modelPath: "/models/employees/tukaram.glb",
    targetHeight: 1.79,
    topColor: "#f8fafc",
    bottomColor: "#1e293b",
    footwearColor: "#111827",
    accentColor: "#f59e0b",
    skinTint: "#a66b46",
    showBeard: true,
    showHeadwear: false,
    accessory: "badge",
  },
  YASH: {
    modelPath: "/models/employees/yash.glb",
    targetHeight: 1.78,
    topColor: "#525866",
    bottomColor: "#1f2937",
    footwearColor: "#111827",
    accentColor: "#60a5fa",
    skinTint: "#c68c64",
    showBeard: true,
    showHeadwear: false,
    accessory: "glasses",
  },
  VAISHU: {
    modelPath: "/models/employees/vaishu.glb",
    targetHeight: 1.66,
    topColor: "#f5efe6",
    bottomColor: "#1d4ed8",
    footwearColor: "#f5f5f4",
    accentColor: "#34d399",
    skinTint: "#b87a56",
    showBeard: false,
    showHeadwear: false,
    accessory: "earpiece",
  },
  SHRUSHTI: {
    modelPath: "/models/employees/shrushti.glb",
    targetHeight: 1.65,
    topColor: "#f8f4ec",
    bottomColor: "#111827",
    footwearColor: "#1f2937",
    accentColor: "#f43f5e",
    skinTint: "#c68c64",
    showBeard: false,
    showHeadwear: false,
    accessory: "badge",
  },
  HARSHAL: {
    modelPath: "/models/employees/harshal.glb",
    targetHeight: 1.76,
    topColor: "#e2f1f3",
    bottomColor: "#1d4f8a",
    footwearColor: "#4b5563",
    accentColor: "#38bdf8",
    skinTint: "#b97d56",
    showBeard: false,
    showHeadwear: false,
    hasCustomTextures: true,
    accessory: "badge",
  },
};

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

function buildPatternTexture(kind: "plaid" | "stripes"): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = 256;
  c.height = 256;
  const ctx = c.getContext("2d");
  if (ctx) {
    if (kind === "stripes") {
      ctx.fillStyle = "#f5efe6";
      ctx.fillRect(0, 0, 256, 256);
      ctx.fillStyle = "#b91c1c";
      for (let y = 8; y < 256; y += 20) {
        ctx.fillRect(0, y, 256, 3);
      }
    } else {
      ctx.fillStyle = "#f8fafc";
      ctx.fillRect(0, 0, 256, 256);
      ctx.fillStyle = "rgba(15, 118, 110, 0.48)";
      for (let x = 0; x < 256; x += 24) ctx.fillRect(x, 0, 10, 256);
      ctx.fillStyle = "rgba(29, 78, 216, 0.36)";
      for (let y = 0; y < 256; y += 24) ctx.fillRect(0, y, 256, 10);
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(3, 3);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function attachHumanAccessories(cloned: THREE.Object3D, agentName: string) {
  const head = findRigBone(cloned, "Head");
  const spine2 = findRigBone(cloned, "Spine2") ?? findRigBone(cloned, "Spine1");
  const leftForeArm = findRigBone(cloned, "LeftForeArm");
  const rightForeArm = findRigBone(cloned, "RightForeArm");

  if (agentName === "HARSHAL") {
    if (head) {
      // Sculpted organic dark hair cap + swept-right top wave hugging the skull down to hairline
      const hairMat = new THREE.MeshStandardMaterial({
        color: "#141519",
        roughness: 0.72,
        metalness: 0.04,
      });
      const hairGroup = new THREE.Group();
      // Main cranial hair cap centered on skull
      const cap = new THREE.Mesh(new THREE.SphereGeometry(0.108, 24, 20), hairMat);
      cap.scale.set(0.96, 0.88, 1.06);
      cap.position.set(0, 0.088, -0.004);
      // Thick swept-right top volume
      const topWave = new THREE.Mesh(new THREE.SphereGeometry(0.094, 22, 16), hairMat);
      topWave.scale.set(0.98, 0.46, 0.96);
      topWave.position.set(0.012, 0.132, 0.016);
      topWave.rotation.set(-0.08, 0.12, -0.12);
      // Front hairline fringe right above eyebrows
      const fringe = new THREE.Mesh(new THREE.SphereGeometry(0.082, 18, 14), hairMat);
      fringe.scale.set(1.02, 0.42, 0.78);
      fringe.position.set(0.008, 0.105, 0.042);
      // Tapered back & side temples
      const nape = new THREE.Mesh(new THREE.SphereGeometry(0.094, 18, 16), hairMat);
      nape.scale.set(0.92, 0.86, 0.76);
      nape.position.set(0, 0.042, -0.048);
      const leftTemple = new THREE.Mesh(new THREE.SphereGeometry(0.046, 14, 12), hairMat);
      leftTemple.scale.set(0.45, 0.95, 0.98);
      leftTemple.position.set(-0.086, 0.062, -0.008);
      const rightTemple = new THREE.Mesh(new THREE.SphereGeometry(0.046, 14, 12), hairMat);
      rightTemple.scale.set(0.45, 0.95, 0.98);
      rightTemple.position.set(0.086, 0.062, -0.008);
      hairGroup.add(cap, topWave, fringe, nape, leftTemple, rightTemple);
      head.add(hairGroup);
    }
    if (leftForeArm) {
      // Dark circular wristwatch + strap on left wrist matching harshal_reference.png
      const watchGroup = new THREE.Group();
      const strap = new THREE.Mesh(
        new THREE.TorusGeometry(0.029, 0.006, 8, 18),
        new THREE.MeshStandardMaterial({ color: "#111827", roughness: 0.7 })
      );
      strap.rotation.x = Math.PI / 2;
      const dial = new THREE.Mesh(
        new THREE.CylinderGeometry(0.018, 0.018, 0.008, 18),
        new THREE.MeshStandardMaterial({ color: "#1e293b", metalness: 0.65, roughness: 0.25 })
      );
      dial.position.set(0, 0, 0.03);
      dial.rotation.x = Math.PI / 2;
      watchGroup.add(strap, dial);
      watchGroup.position.set(0, 0.21, 0);
      leftForeArm.add(watchGroup);
    }
    if (rightForeArm) {
      // Thin silver band on right wrist matching harshal_reference.png
      const band = new THREE.Mesh(
        new THREE.TorusGeometry(0.028, 0.0035, 8, 18),
        new THREE.MeshStandardMaterial({ color: "#e2e8f0", metalness: 0.88, roughness: 0.2 })
      );
      band.rotation.x = Math.PI / 2;
      band.position.set(0, 0.21, 0);
      rightForeArm.add(band);
    }
  }

  if (agentName === "YASH" && head) {
    // Dark-tinted metal-frame sunglasses matching yash_reference.png
    const glasses = new THREE.Group();
    const lensMat = new THREE.MeshStandardMaterial({ color: "#111827", metalness: 0.75, roughness: 0.15 });
    const frameMat = new THREE.MeshStandardMaterial({ color: "#cbd5e1", metalness: 0.85, roughness: 0.25 });
    const leftLens = new THREE.Mesh(new THREE.BoxGeometry(0.055, 0.032, 0.01), lensMat);
    leftLens.position.set(-0.036, 0.025, 0.11);
    const rightLens = new THREE.Mesh(new THREE.BoxGeometry(0.055, 0.032, 0.01), lensMat);
    rightLens.position.set(0.036, 0.025, 0.11);
    const bridge = new THREE.Mesh(new THREE.BoxGeometry(0.022, 0.006, 0.008), frameMat);
    bridge.position.set(0, 0.03, 0.112);
    glasses.add(leftLens, rightLens, bridge);
    head.add(glasses);
  }

  if (agentName === "TUKARAM" && spine2) {
    // Blue organization lanyard matching tukaram_reference.jpg
    const lanyardMat = new THREE.MeshStandardMaterial({ color: "#1d4ed8", roughness: 0.65 });
    const strap = new THREE.Mesh(new THREE.TorusGeometry(0.115, 0.01, 8, 24, Math.PI * 1.15), lanyardMat);
    strap.position.set(0, 0.16, 0.035);
    strap.rotation.set(Math.PI * 0.42, 0, Math.PI * 0.92);
    const tag = new THREE.Mesh(new THREE.BoxGeometry(0.035, 0.055, 0.008), new THREE.MeshStandardMaterial({ color: "#2563eb" }));
    tag.position.set(0.055, 0.06, 0.12);
    spine2.add(strap, tag);
  }

  if (agentName === "HARSHAL" && leftForeArm) {
    // Dark circular wristwatch on left forearm matching harshal_reference.png
    const watch = new THREE.Mesh(
      new THREE.CylinderGeometry(0.024, 0.024, 0.018, 16),
      new THREE.MeshStandardMaterial({ color: "#1e293b", metalness: 0.6, roughness: 0.3 })
    );
    watch.position.set(0, 0.18, 0);
    leftForeArm.add(watch);
  }
}

function cloneAndStyleCharacter(
  sourceScene: THREE.Object3D,
  profile: CharacterProfile,
  castShadow: boolean,
  agentName: string
): {
  cloned: THREE.Object3D;
  normalizedScale: number;
  yOffset: number;
} {
  const cloned = SkeletonUtils.clone(sourceScene);
  const patternTex =
    !profile.hasCustomTextures && agentName === "SHRUSHTI"
      ? buildPatternTexture("stripes")
      : !profile.hasCustomTextures && agentName === "HARSHAL"
      ? buildPatternTexture("plaid")
      : null;

  cloned.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    if (!mesh.isMesh) return;

    mesh.castShadow = castShadow;
    mesh.receiveShadow = true;
    mesh.frustumCulled = true;

    const lowerName = mesh.name.toLowerCase();
    if (profile.showBeard === false && lowerName.includes("beard")) {
      mesh.visible = false;
    }
    if (profile.showHeadwear === false && lowerName.includes("headwear")) {
      mesh.visible = false;
    }

    if (profile.hasCustomTextures) {
      return;
    }

    const materials = Array.isArray(mesh.material)
      ? mesh.material
      : [mesh.material];

    const updated = materials.map((mat) => {
      if (!mat) return mat;
      const m = mat.clone() as THREE.MeshStandardMaterial;
      const mName = (m.name || "").toLowerCase();

      if (mName.includes("outfit_top") || mName.includes("ch03_body")) {
        if (mName.includes("outfit_top")) {
          m.color = new THREE.Color(profile.topColor);
          if (patternTex) {
            m.map = patternTex;
          }
          m.roughness = 0.68;
          m.metalness = 0.06;
        } else {
          // Subtle attire tint for Michelle-based female human employees
          m.color = m.color.clone().lerp(new THREE.Color(profile.topColor), 0.42);
          if (patternTex) {
            m.map = patternTex;
          }
          m.roughness = 0.62;
        }
      } else if (mName.includes("outfit_bottom")) {
        m.color = new THREE.Color(profile.bottomColor);
        m.roughness = 0.72;
      } else if (mName.includes("outfit_footwear")) {
        m.color = new THREE.Color(profile.footwearColor);
        m.roughness = 0.45;
      } else if (mName.includes("skin") && profile.skinTint) {
        m.color = new THREE.Color(profile.skinTint);
        m.roughness = 0.55;
      } else if (mName.includes("visor")) {
        m.color = new THREE.Color(profile.accentColor);
        m.emissive = new THREE.Color(profile.accentColor);
        m.emissiveIntensity = 0.65;
        m.metalness = 0.8;
        m.roughness = 0.18;
      } else if (mName.includes("vanguardbodymat")) {
        m.color = m.color.clone().lerp(new THREE.Color(profile.topColor), 0.45);
        m.metalness = 0.45;
        m.roughness = 0.42;
      }
      return m;
    });

    mesh.material = Array.isArray(mesh.material) ? updated : updated[0];
  });

  attachHumanAccessories(cloned, agentName);

  // Normalize height to realistic ~1.65-1.82m regardless of source GLB scale
  cloned.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(cloned);
  const size = new THREE.Vector3();
  box.getSize(size);
  const rawHeight = size.y > 0.01 ? size.y : 1.75;
  const normalizedScale = profile.targetHeight / rawHeight;
  const yOffset = -box.min.y * normalizedScale;

  return { cloned, normalizedScale, yOffset };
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
  onDiagnostic,
  agentPositionsRef,
  agentYawsRef,
  totalAgents = 11,
}: AgentCharacter3DProps) {
  const profile = CHARACTER_PROFILES[agent.name] ?? CHARACTER_PROFILES.ORION;
  const castShadow = quality !== "low";

  const characterGltf = useGLTF(profile.modelPath);
  const animGltf = useGLTF("/models/agents/Xbot.glb");

  const { cloned, normalizedScale, yOffset } = useMemo(
    () => cloneAndStyleCharacter(characterGltf.scene, profile, castShadow, agent.name),
    [characterGltf.scene, profile, castShadow, agent.name]
  );

  // Set up AnimationMixer & clips:
  // Use native clips when the model already ships Idle+Walk (e.g. Soldier.glb),
  // otherwise retarget Xbot.glb Mixamo clips cleanly (readyplayer.me.glb, Michelle.glb).
  const mixer = useMemo(() => new THREE.AnimationMixer(cloned), [cloned]);
  const actions = useMemo(() => {
    const map: Record<string, THREE.AnimationAction> = {};
    const nativeNames = new Set(
      characterGltf.animations.map((c) => c.name.toLowerCase())
    );
    const hasNativeLocomotion =
      nativeNames.has("idle") && nativeNames.has("walk");
    const sourceClips = hasNativeLocomotion
      ? characterGltf.animations
      : animGltf.animations;

    for (const clip of sourceClips) {
      const key = clip.name.toLowerCase();
      if (["idle", "walk", "run", "agree", "headshake"].includes(key)) {
        const retargeted = hasNativeLocomotion
          ? clip
          : retargetClipForRig(clip, cloned, key);
        if (retargeted.tracks.length > 0) {
          map[key] = mixer.clipAction(retargeted);
        }
      }
    }
    return map;
  }, [animGltf.animations, characterGltf.animations, cloned, mixer]);

  const activeActionRef = useRef<THREE.AnimationAction | null>(null);
  const activeClipKeyRef = useRef<string>("");

  // Start in idle and immediately evaluate frame 0 so characters never appear in A-pose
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

  // Cache key bones for seated posture & behavioral overlays (typing, mouse, reading, talking)
  const bones = useMemo(() => {
    return {
      hips: findRigBone(cloned, "Hips"),
      head: findRigBone(cloned, "Head"),
      spine: findRigBone(cloned, "Spine1"),
      leftArm: findRigBone(cloned, "LeftArm"),
      rightArm: findRigBone(cloned, "RightArm"),
      leftForeArm: findRigBone(cloned, "LeftForeArm"),
      rightForeArm: findRigBone(cloned, "RightForeArm"),
      leftUpLeg: findRigBone(cloned, "LeftUpLeg"),
      rightUpLeg: findRigBone(cloned, "RightUpLeg"),
      leftLeg: findRigBone(cloned, "LeftLeg"),
      rightLeg: findRigBone(cloned, "RightLeg"),
    };
  }, [cloned]);

  const rootRef = useRef<THREE.Group>(null);
  const modelGroupRef = useRef<THREE.Group>(null);
  const angleOffset = (indexOffset / Math.max(1, totalAgents)) * Math.PI * 2;
  const isCollab = targetLocation?.district_type === "collaboration";

  // Align character with their ergonomic workstation chair (-0.82 Z) or conference chair (radius 1.95)
  const locX = (targetLocation?.pos_x ?? 0) * 1.8;
  const locZ = (targetLocation?.pos_z ?? 0) * 1.8;
  const targetX = isCollab ? locX + Math.cos(angleOffset) * 1.95 : locX;
  const targetZ = isCollab ? locZ + Math.sin(angleOffset) * 1.95 : locZ - 0.82;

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
    if (!rootRef.current) return;
    const pos = rootRef.current.position;

    // Keep shared position & yaw registry updated for collision avoidance, partner facing & camera framing
    agentPositionsRef.current[agent.id] = pos;
    if (agentYawsRef) {
      agentYawsRef.current[agent.id] = rootRef.current.rotation.y;
    }

    if (paused) {
      // Reset mixer to current time before applying seated pose so bone rotations never accumulate
      const isSoldierPaused = profile.modelPath.includes("Soldier.glb");
      const desiredPausedYaw = isCollab ? Math.atan2(locX - pos.x, locZ - pos.z) : Math.PI;
      rootRef.current.rotation.y = desiredPausedYaw;
      if (agentYawsRef) {
        agentYawsRef.current[agent.id] = desiredPausedYaw;
      }
      if (modelGroupRef.current) modelGroupRef.current.position.y = -0.34;
      if (!isSoldierPaused && bones.leftUpLeg && bones.rightUpLeg && bones.leftLeg && bones.rightLeg) {
        mixer.setTime(mixer.time);
        bones.leftUpLeg.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, -1.42));
        bones.rightUpLeg.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, -1.42));
        bones.leftLeg.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 1.42));
        bones.rightLeg.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 1.42));
        if (bones.leftArm && bones.rightArm) {
          bones.leftArm.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 0.28));
          bones.rightArm.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 0.28));
        }
      }
      return;
    }

    const t = state.clock.elapsedTime;

    // Pairwise collision avoidance steering
    let steerX = 0;
    let steerZ = 0;
    for (const [otherId, otherPos] of Object.entries(agentPositionsRef.current)) {
      if (otherId === agent.id) continue;
      const sepX = pos.x - otherPos.x;
      const sepZ = pos.z - otherPos.z;
      const sepDist = Math.hypot(sepX, sepZ);
      if (sepDist > 0.001 && sepDist < 0.9) {
        const push = (0.9 - sepDist) * 0.8;
        steerX += (sepX / sepDist) * push;
        steerZ += (sepZ / sepDist) * push;
      }
    }

    const dx = targetX + steerX - pos.x;
    const dz = targetZ + steerZ - pos.z;
    const dist = Math.hypot(dx, dz);

    // Determine platform elevation (y = 0.305 on district platform, 0 on campus floor)
    const distFromDistrict = Math.hypot(pos.x - locX, pos.z - locZ);
    const targetGroundY = distFromDistrict < 3.1 ? 0.305 : 0;
    pos.y = THREE.MathUtils.lerp(pos.y, targetGroundY, Math.min(1, delta * 8));

    if (dist > 0.14) {
      const moveSpeed = 3.4 * speed;
      const moveStep = Math.min(dist, delta * moveSpeed);
      pos.x += (dx / dist) * moveStep;
      pos.z += (dz / dist) * moveStep;

      const moveAngle = Math.atan2(dx, dz);
      rootRef.current.rotation.y = lerpAngle(
        rootRef.current.rotation.y,
        moveAngle,
        Math.min(1, delta * 7)
      );
      if (modelGroupRef.current) {
        modelGroupRef.current.position.y = THREE.MathUtils.lerp(modelGroupRef.current.position.y, 0, Math.min(1, delta * 8));
      }
      switchAnimation("walk", Math.max(0.85, speed * 1.05));
    } else {
      // Face meeting table center, conversation partner, or workstation monitor (-Z)
      let desiredYaw = Math.PI;
      if (isCollab) {
        desiredYaw = Math.atan2(locX - pos.x, locZ - pos.z);
      } else if (agent.state === "Communicating" || agent.state === "Collaborating") {
        let nearestDist = Infinity;
        let partnerPos: THREE.Vector3 | null = null;
        for (const [otherId, otherPos] of Object.entries(agentPositionsRef.current)) {
          if (otherId === agent.id) continue;
          const d = pos.distanceTo(otherPos);
          if (d < 4.5 && d < nearestDist) {
            nearestDist = d;
            partnerPos = otherPos;
          }
        }
        if (partnerPos) {
          desiredYaw = Math.atan2(partnerPos.x - pos.x, partnerPos.z - pos.z);
        }
      }

      rootRef.current.rotation.y = lerpAngle(
        rootRef.current.rotation.y,
        desiredYaw,
        Math.min(1, delta * 6)
      );
      if (modelGroupRef.current) {
        modelGroupRef.current.position.y = THREE.MathUtils.lerp(modelGroupRef.current.position.y, -0.34, Math.min(1, delta * 6));
      }

      if (agent.state === "Communicating" || agent.state === "Collaborating") {
        switchAnimation("agree", 0.95);
      } else if (agent.state === "Reviewing") {
        switchAnimation("headshake", 0.8);
      } else {
        switchAnimation("idle", 1);
      }
    }

    const isSoldier = profile.modelPath.includes("Soldier.glb");
    mixer.update(delta * speed);

    // Derive explicit HumanActionState from real backend state + spatial context
    let visualState: HumanActionState = "IDLE_SITTING";
    if (dist > 0.14) {
      visualState = "WALKING";
    } else if (agent.state === "Working") {
      visualState = "WORKING_TYPING";
    } else if (agent.state === "Researching" || agent.state === "Reviewing") {
      visualState = "READING";
    } else if (agent.state === "Communicating") {
      visualState = "SPEAKING";
    } else if (agent.state === "Collaborating") {
      visualState = "MEETING";
    } else if (agent.state === "Waiting") {
      visualState = "WAITING_FOR_APPROVAL";
    } else if (agent.state === "Completed") {
      visualState = "TASK_COMPLETED";
    } else if (agent.state === "Failed") {
      visualState = "BLOCKED";
    }

    // Rig-specific seated skeletal pose using parent-frame quaternion premultiplication
    if (dist <= 0.14 && !isSoldier) {
      if (bones.leftUpLeg && bones.rightUpLeg && bones.leftLeg && bones.rightLeg) {
        bones.leftUpLeg.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, -1.42));
        bones.rightUpLeg.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, -1.42));
        bones.leftLeg.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 1.42));
        bones.rightLeg.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 1.42));
      }

      if (visualState === "WORKING_TYPING" && bones.leftArm && bones.rightArm && bones.leftForeArm && bones.rightForeArm) {
        // Natural typing: upper arms relaxed forward/down, forearms bent toward keyboard
        bones.leftArm.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 0.45));
        bones.rightArm.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 0.45));
        bones.leftForeArm.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 0.65 + Math.sin(t * 11) * 0.05));
        bones.rightForeArm.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 0.65 + Math.cos(t * 11) * 0.05));
      } else if (visualState === "READING" && bones.head && bones.rightArm && bones.rightForeArm) {
        // Reading + subtle mouse interaction
        bones.head.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 0.08 + Math.sin(t * 1.4) * 0.03));
        bones.leftArm?.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 0.25));
        bones.rightArm.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 0.42));
        bones.rightForeArm.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 0.58));
        bones.rightForeArm.quaternion.premultiply(_tmpQ.setFromAxisAngle(Y_AXIS, Math.sin(t * 2.2) * 0.07));
      } else if ((visualState === "SPEAKING" || visualState === "MEETING") && bones.rightArm && bones.rightForeArm) {
        bones.leftArm?.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 0.25));
        bones.rightArm.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 0.35 + Math.sin(t * 3.8) * 0.08));
        bones.rightForeArm.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 0.55 + Math.cos(t * 3.8) * 0.1));
      } else if (bones.leftArm && bones.rightArm && bones.leftForeArm && bones.rightForeArm) {
        // IDLE_SITTING / TASK_COMPLETED / WAITING_FOR_APPROVAL: arms relaxed downward, NO typing
        bones.leftArm.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 0.28));
        bones.rightArm.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 0.28));
        bones.leftForeArm.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 0.38));
        bones.rightForeArm.quaternion.premultiply(_tmpQ.setFromAxisAngle(X_AXIS, 0.38));
      }
    } else if (isSoldier && modelGroupRef.current) {
      // Soldier.glb uses Z-up bind pose; keep upright at review console
      modelGroupRef.current.position.y = 0;
    }

    if (onDiagnostic && Math.floor(t * 2) !== Math.floor((t - delta) * 2)) {
      const warnings: string[] = [];
      if ((agent.state === "Idle" || agent.state === "Completed") && visualState === "WORKING_TYPING") {
        warnings.push("Typing while idle/completed");
      }
      if (dist <= 0.14 && !isCollab && Math.abs(Math.abs(rootRef.current.rotation.y) - Math.PI) > 0.6) {
        warnings.push("Not facing monitor");
      }
      onDiagnostic({
        agentId: agent.id,
        agentName: agent.name,
        backendState: agent.state,
        visualState,
        activeClip: activeClipKeyRef.current || "idle",
        deskAligned: dist <= 0.2,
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

  return (
    <group
      ref={rootRef}
      position={[targetX, 0.305, targetZ]}
      onClick={(e) => {
        e.stopPropagation();
        onSelect(agent);
      }}
    >
      {/* Selection & Status Ground Halo */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 0]}>
        <ringGeometry args={[0.42, selected ? 0.62 : 0.52, 32]} />
        <meshBasicMaterial
          color={selected ? "#22d3ee" : agent.avatar_color || profile.accentColor}
          transparent
          opacity={selected ? 0.92 : isWorking || isTalking ? 0.6 : 0.28}
        />
      </mesh>

      {/* Rigged Realistic Human GLB */}
      <group ref={modelGroupRef}>
        <primitive
          object={cloned}
          scale={[normalizedScale, normalizedScale, normalizedScale]}
          position={[0, yOffset, 0]}
        />
      </group>

      {/* Transparent Spatial Nameplate */}
      {showLabels && (
        <Html position={[0, profile.targetHeight + 0.12, 0]} center>
          <button
            onClick={() => onSelect(agent)}
            className={`flex items-center gap-1.5 rounded border px-2 py-0.5 text-[10px] whitespace-nowrap backdrop-blur-md transition ${
              selected
                ? "border-cyan-400/70 bg-slate-950/80 text-white"
                : "border-white/10 bg-slate-950/55 text-slate-200 hover:border-cyan-400/50"
            }`}
            style={{ borderLeftWidth: "2px", borderLeftColor: agent.avatar_color || profile.accentColor }}
          >
            <span className="font-semibold" style={{ color: agent.avatar_color || profile.accentColor }}>
              {agent.name}
            </span>
            <span className="text-slate-400">{agent.role} ·</span>
            <span
              className={
                isTalking
                  ? "text-amber-300"
                  : isWorking
                  ? "text-emerald-300"
                  : "text-slate-300"
              }
            >
              {agent.state}
            </span>
          </button>
        </Html>
      )}
    </group>
  );
}

function FallbackHumanCapsule({ agent }: { agent: WorldAgent }) {
  return (
    <group position={[0, 0.305, 0]}>
      <mesh position={[0, 0.9, 0]}>
        <capsuleGeometry args={[0.2, 0.9, 6, 12]} />
        <meshStandardMaterial color={agent.avatar_color} />
      </mesh>
    </group>
  );
}

export function AgentCharacter3D(props: AgentCharacter3DProps) {
  return (
    <Suspense fallback={<FallbackHumanCapsule agent={props.agent} />}>
      <RiggedHumanMesh {...props} />
    </Suspense>
  );
}
