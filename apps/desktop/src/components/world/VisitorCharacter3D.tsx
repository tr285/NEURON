import { Suspense, useEffect, useMemo, useRef } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import { Html, useGLTF } from "@react-three/drei";
import * as THREE from "three";
import * as SkeletonUtils from "three/examples/jsm/utils/SkeletonUtils.js";
import type { WorldLocation } from "../../lib/types";
import { retargetClipForRig } from "./animationRetarget";
import {
  BODY_PROFILES,
  applyBodyProfileToSkeleton,
  pickBaseModelForPresentation,
  getBodyMeshScale,
} from "./bodyProfiles";

export interface VisitorAppearanceConfig {
  bodyProfileId: string;
  topColor: string;
  bottomColor: string;
  footwearColor: string;
  accentColor: string;
  skinTint: string;
  hairColor: string;
  hairStyle: string;
}

export const DEFAULT_VISITOR_APPEARANCE: VisitorAppearanceConfig = {
  bodyProfileId: "andro_balanced",
  topColor: "#0f766e",
  bottomColor: "#0d1b1a",
  footwearColor: "#111827",
  accentColor: "#2dd4bf",
  skinTint: "#dfb496",
  hairColor: "#1b1d24",
  hairStyle: "short_part",
};

export interface VisitorCharacter3DProps {
  active: boolean;
  sceneMode: "exterior" | "interior";
  floorNumber: number;
  locations: WorldLocation[];
  firstPerson: boolean;
  sensitivity: number;
  paused: boolean;
  appearance?: VisitorAppearanceConfig;
  visitorPosRef: React.MutableRefObject<THREE.Vector3>;
  visitorYawRef: React.MutableRefObject<number>;
  onInteractPrompt?: (prompt: string | null) => void;
  onInteractAction?: (target: "enter_lobby" | "exit_exterior" | "elevator" | "reception") => void;
  onPauseToggle?: () => void;
}

function collidesInterior(x: number, z: number, locations: WorldLocation[], floorNumber: number): boolean {
  // Perimeter walls
  if (x < -31.5 || x > 31.5 || z < -30.5 || z > 32.5) return true;
  // Central Neural Core pedestal
  if (Math.hypot(x, z) < 3.4) return true;
  // Elevator Shaft (-28, -28)
  if (x > -30.6 && x < -25.4 && z > -30.4 && z < -25.6) return true;
  // Floor 10 Boardroom Table (18, -14)
  if (floorNumber === 10 && x > 14.0 && x < 22.0 && z > -16.0 && z < -12.0) return true;
  // Ground Floor Reception Desk (0, 18)
  if (floorNumber === 0 && x > -4.5 && x < 4.5 && z > 16.9 && z < 19.1) return true;
  // Workstation desks
  for (const loc of locations) {
    if (loc.district_type === "core" || loc.district_type === "collaboration") continue;
    const lx = loc.pos_x * 1.8;
    const lz = loc.pos_z * 1.8;
    if (x > lx - 1.35 && x < lx + 1.35 && z > lz - 2.15 && z < lz - 0.9) {
      return true;
    }
  }
  return false;
}

function collidesExterior(x: number, z: number): boolean {
  if (x < -68 || x > 68 || z < -45 || z > 52) return true;
  // Skyscraper footprint: width 34 (x: -17..17), depth 26 centered at z=-4 (z: -17..9)
  if (x > -17.4 && x < 17.4 && z > -17.4 && z < 9.4) return true;
  return false;
}

function VisitorMesh({
  moving,
  running,
  visible,
  appearance,
}: {
  moving: React.MutableRefObject<boolean>;
  running: React.MutableRefObject<boolean>;
  visible: boolean;
  appearance: VisitorAppearanceConfig;
}) {
  const body = BODY_PROFILES[appearance.bodyProfileId] ?? BODY_PROFILES.andro_balanced;
  const modelPath = pickBaseModelForPresentation(body.presentation, 0);
  const meshScale = getBodyMeshScale(body);
  const gltf = useGLTF(modelPath);
  const animGltf = useGLTF("/models/agents/Xbot.glb");
  const { cloned, normalizedScale, yOffset } = useMemo(() => {
    const c = SkeletonUtils.clone(gltf.scene);
    c.traverse((obj) => {
      if ((obj as THREE.Mesh).isMesh) {
        const mesh = obj as THREE.Mesh;
        mesh.castShadow = true;
        const mName = ((mesh.material as THREE.MeshStandardMaterial)?.name || "").toLowerCase();
        const meshName = (mesh.name || "").toLowerCase();
        if (meshName.includes("shirt") || meshName.includes("top") || meshName.includes("jacket") || mName.includes("outfit_top")) {
          mesh.material = new THREE.MeshStandardMaterial({ color: appearance.topColor, roughness: 0.65 });
        } else if (meshName.includes("pants") || meshName.includes("bottom") || mName.includes("outfit_bottom")) {
          mesh.material = new THREE.MeshStandardMaterial({ color: appearance.bottomColor, roughness: 0.76 });
        } else if (meshName.includes("shoe") || meshName.includes("footwear") || mName.includes("outfit_footwear")) {
          mesh.material = new THREE.MeshStandardMaterial({ color: appearance.footwearColor, roughness: 0.42 });
        } else if (mName.includes("ch03_body")) {
          const mat = (mesh.material as THREE.MeshStandardMaterial).clone();
          mat.color = new THREE.Color("#ffffff").lerp(new THREE.Color(appearance.topColor), 0.45);
          mesh.material = mat;
        } else if (mName.includes("skin")) {
          const mat = (mesh.material as THREE.MeshStandardMaterial).clone();
          mat.color = new THREE.Color(appearance.skinTint);
          mesh.material = mat;
        }
      }
    });
    applyBodyProfileToSkeleton(c, body);
    c.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(c);
    const size = new THREE.Vector3();
    box.getSize(size);
    const scale = body.targetHeight / (size.y > 0.01 ? size.y : 1.75);
    return { cloned: c, normalizedScale: scale, yOffset: -box.min.y * scale };
  }, [gltf.scene, body, appearance.topColor, appearance.bottomColor, appearance.footwearColor, appearance.skinTint]);

  const mixer = useMemo(() => new THREE.AnimationMixer(cloned), [cloned]);
  const actions = useMemo(() => {
    const map: Record<string, THREE.AnimationAction> = {};
    for (const clip of animGltf.animations) {
      const k = clip.name.toLowerCase();
      if (k === "idle" || k === "walk" || k === "run") {
        map[k] = mixer.clipAction(retargetClipForRig(clip, animGltf.scene, cloned));
      }
    }
    return map;
  }, [animGltf.animations, cloned, mixer]);

  const activeKeyRef = useRef("idle");

  useEffect(() => {
    actions["idle"]?.play();
    return () => {
      mixer.stopAllAction();
    };
  }, [actions, mixer]);

  useFrame((_, delta) => {
    const dt = Math.min(delta, 0.05);
    const nextKey = moving.current ? (running.current && actions["run"] ? "run" : "walk") : "idle";
    if (nextKey !== activeKeyRef.current && actions[nextKey]) {
      actions[activeKeyRef.current]?.fadeOut(0.18);
      actions[nextKey].reset().fadeIn(0.18).play();
      activeKeyRef.current = nextKey;
    }
    mixer.update(dt);
  });

  if (!visible) return null;
  const [sx, sy, sz] = meshScale;
  return <primitive object={cloned} scale={[normalizedScale * sx, normalizedScale * sy, normalizedScale * sz]} position={[0, yOffset, 0]} />;
}

export function VisitorCharacter3D({
  active,
  sceneMode,
  floorNumber,
  locations,
  firstPerson,
  sensitivity,
  paused,
  appearance = DEFAULT_VISITOR_APPEARANCE,
  visitorPosRef,
  visitorYawRef,
  onInteractPrompt,
  onInteractAction,
  onPauseToggle,
}: VisitorCharacter3DProps) {
  const groupRef = useRef<THREE.Group>(null);
  const keysRef = useRef<Record<string, boolean>>({});
  const velRef = useRef(new THREE.Vector3());
  const yVelRef = useRef(0);
  const groundedRef = useRef(true);
  const movingRef = useRef(false);
  const runningRef = useRef(false);
  const draggingRef = useRef(false);
  const lastPromptRef = useRef<string | null>(null);
  const { gl } = useThree();

  // Reset position cleanly on scene transition
  useEffect(() => {
    if (!active) return;
    if (sceneMode === "exterior") {
      visitorPosRef.current.set(0, 0, 22);
      visitorYawRef.current = Math.PI;
    } else if (floorNumber === 0) {
      visitorPosRef.current.set(0, 0.305, 25);
      visitorYawRef.current = Math.PI;
    } else {
      visitorPosRef.current.set(-22, 0.305, -23);
      visitorYawRef.current = 0;
    }
    velRef.current.set(0, 0, 0);
  }, [active, sceneMode, floorNumber, visitorPosRef, visitorYawRef]);

  useEffect(() => {
    if (!active) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      const code = e.code;
      keysRef.current[code] = true;
      if (code === "Escape") {
        onPauseToggle?.();
      }
      if (code === "KeyE") {
        const p = visitorPosRef.current;
        if (sceneMode === "exterior" && Math.hypot(p.x, p.z - 12.5) < 6.5) {
          onInteractAction?.("enter_lobby");
        } else if (sceneMode === "interior") {
          if (floorNumber === 0 && Math.hypot(p.x, p.z - 31) < 6.5) {
            onInteractAction?.("exit_exterior");
          } else if (Math.hypot(p.x + 28, p.z + 25.5) < 5.5) {
            onInteractAction?.("elevator");
          } else if (floorNumber === 0 && Math.hypot(p.x, p.z - 18) < 6.5) {
            onInteractAction?.("reception");
          }
        }
      }
    };
    const onKeyUp = (e: KeyboardEvent) => {
      keysRef.current[e.code] = false;
    };
    const onMouseDown = (e: MouseEvent) => {
      if (e.button === 0 || e.button === 2) draggingRef.current = true;
    };
    const onMouseUp = () => {
      draggingRef.current = false;
    };
    const onMouseMove = (e: MouseEvent) => {
      if (!draggingRef.current && document.pointerLockElement !== gl.domElement) return;
      visitorYawRef.current -= e.movementX * 0.0035 * sensitivity;
    };

    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);
    const dom = gl.domElement;
    dom.addEventListener("mousedown", onMouseDown);
    window.addEventListener("mouseup", onMouseUp);
    window.addEventListener("mousemove", onMouseMove);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
      dom.removeEventListener("mousedown", onMouseDown);
      window.removeEventListener("mouseup", onMouseUp);
      window.removeEventListener("mousemove", onMouseMove);
    };
  }, [active, sceneMode, floorNumber, sensitivity, gl.domElement, onInteractAction, onPauseToggle, visitorPosRef, visitorYawRef]);

  useFrame((_, delta) => {
    if (!active || !groupRef.current) return;
    if (paused) return;
    const dt = Math.min(delta, 0.05);
    const keys = keysRef.current;

    const fwd = (keys["KeyW"] || keys["ArrowUp"] ? 1 : 0) - (keys["KeyS"] || keys["ArrowDown"] ? 1 : 0);
    const strafe = (keys["KeyD"] || keys["ArrowRight"] ? 1 : 0) - (keys["KeyA"] || keys["ArrowLeft"] ? 1 : 0);
    const run = Boolean(keys["ShiftLeft"] || keys["ShiftRight"]);
    runningRef.current = run;

    const yaw = visitorYawRef.current;
    const sinY = Math.sin(yaw);
    const cosY = Math.cos(yaw);

    const wishX = -sinY * fwd + cosY * strafe;
    const wishZ = -cosY * fwd - sinY * strafe;
    const wishLen = Math.hypot(wishX, wishZ);
    const targetSpeed = wishLen > 0.01 ? (run ? 7.2 : 3.8) : 0;

    const dirX = wishLen > 0.01 ? wishX / wishLen : 0;
    const dirZ = wishLen > 0.01 ? wishZ / wishLen : 0;

    // Smooth acceleration & deceleration
    const accel = wishLen > 0.01 ? 10 : 12;
    velRef.current.x = THREE.MathUtils.lerp(velRef.current.x, dirX * targetSpeed, Math.min(1, dt * accel));
    velRef.current.z = THREE.MathUtils.lerp(velRef.current.z, dirZ * targetSpeed, Math.min(1, dt * accel));
    movingRef.current = Math.hypot(velRef.current.x, velRef.current.z) > 0.35;

    const pos = visitorPosRef.current;
    const floorY = sceneMode === "exterior" ? 0 : 0.305;

    // Jump + gravity
    if (keys["Space"] && groundedRef.current) {
      yVelRef.current = 4.6;
      groundedRef.current = false;
    }
    yVelRef.current -= 13.5 * dt;
    pos.y += yVelRef.current * dt;
    if (pos.y <= floorY) {
      pos.y = floorY;
      yVelRef.current = 0;
      groundedRef.current = true;
    }

    // Axis-separated AABB collision
    const nextX = pos.x + velRef.current.x * dt;
    const blockedX =
      sceneMode === "exterior"
        ? collidesExterior(nextX, pos.z)
        : collidesInterior(nextX, pos.z, locations, floorNumber);
    if (!blockedX) pos.x = nextX;

    const nextZ = pos.z + velRef.current.z * dt;
    const blockedZ =
      sceneMode === "exterior"
        ? collidesExterior(pos.x, nextZ)
        : collidesInterior(pos.x, nextZ, locations, floorNumber);
    if (!blockedZ) pos.z = nextZ;

    groupRef.current.position.copy(pos);
    groupRef.current.rotation.y = yaw + Math.PI;

    // Context-sensitive interaction prompt
    let prompt: string | null = null;
    if (sceneMode === "exterior" && Math.hypot(pos.x, pos.z - 12.5) < 6.5) {
      prompt = "Press [E] to Enter NEURON Reception Lobby";
    } else if (sceneMode === "interior") {
      if (floorNumber === 0 && Math.hypot(pos.x, pos.z - 31) < 6.5) {
        prompt = "Press [E] to Exit to Building Exterior";
      } else if (Math.hypot(pos.x + 28, pos.z + 25.5) < 5.5) {
        prompt = "Press [E] to Use Corporate Elevator";
      } else if (floorNumber === 0 && Math.hypot(pos.x, pos.z - 18) < 6.5) {
        prompt = "Press [E] to Check In at Reception / Request CEO Meeting";
      }
    }
    if (prompt !== lastPromptRef.current) {
      lastPromptRef.current = prompt;
      onInteractPrompt?.(prompt);
    }
  });

  if (!active) return null;

  return (
    <group ref={groupRef} position={[visitorPosRef.current.x, visitorPosRef.current.y, visitorPosRef.current.z]}>
      <Suspense fallback={null}>
        <VisitorMesh moving={movingRef} running={runningRef} visible={!firstPerson} appearance={appearance} />
      </Suspense>
      {!firstPerson && (
        <Html position={[0, 2.05, 0]} center distanceFactor={14}>
          <div className="pointer-events-none rounded-full border border-emerald-400/60 bg-slate-950/90 px-2 py-0.5 text-[10px] font-bold text-emerald-300">
            VISITOR
          </div>
        </Html>
      )}
    </group>
  );
}
