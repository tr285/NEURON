import { useEffect, useRef } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import * as THREE from "three";
import { HQ_FLOOR_HEIGHT } from "./hqGeometry";
import { resolveFloorCollision } from "./hqFloorNavigation";

export interface UnifiedVisitorControllerProps {
  active: boolean;
  paused: boolean;
  activeFloor: number;
  teleportTarget: [number, number, number] | null;
  teleportNonce: number;
  onNearInteractable: (label: string | null) => void;
  onInteract: (kind: "elevator" | "reception" | "command") => void;
  onEscape: () => void;
}

const EYE_HEIGHT = 1.72;

/**
 * First-person Visitor Controller operating inside the EXACT SAME unified FuturisticHQ3D world.
 * - Starts at Ground Floor Main Reception looking straight into the Grand Atrium, Fountain & Waterfalls
 * - WASD / Arrow keys: smooth movement, Shift: run, Space: gentle hop
 * - Mouse drag (or Q/E yaw): smooth 360° look without trapping macOS WebView pointer
 * - Boundary collision clamping + floor height tracking across all 11 floors (G–F10)
 * - E key: interact with Reception, Panoramic Elevators, or Command Center Portal
 */
export function UnifiedVisitorController({
  active,
  paused,
  activeFloor,
  teleportTarget,
  teleportNonce,
  onNearInteractable,
  onInteract,
  onEscape,
}: UnifiedVisitorControllerProps) {
  const { camera, gl } = useThree();
  const posRef = useRef(new THREE.Vector3(0, EYE_HEIGHT + 0.3, 11.4));
  const yawRef = useRef(0); // 0 = facing North (-Z) straight into Grand Atrium, Pool, Fountain & Waterfalls
  const pitchRef = useRef(0.05);
  const velYRef = useRef(0);
  const keysRef = useRef<Set<string>>(new Set());
  const draggingRef = useRef(false);
  const lastMouseRef = useRef<{ x: number; y: number }>({ x: 0, y: 0 });
  const lastPromptRef = useRef<string | null>(null);
  const nearKindRef = useRef<"elevator" | "reception" | "command" | null>(null);

  // Sync visitor floor elevation whenever activeFloor changes via Elevator or Guided Route
  useEffect(() => {
    if (!active) return;
    const floorY = activeFloor * HQ_FLOOR_HEIGHT + 0.3 + EYE_HEIGHT;
    if (teleportTarget) {
      posRef.current.set(teleportTarget[0], teleportTarget[1], teleportTarget[2]);
    } else if (activeFloor === 0) {
      posRef.current.set(0, floorY, 11.4);
      yawRef.current = 0;
      pitchRef.current = 0.04;
    } else {
      // Spawn cleanly on the sunlit North Atrium Balcony overlooking the Grand Canyon on Floors 1..10
      posRef.current.set(0, floorY, -11.8);
      yawRef.current = Math.PI; // face South into the Grand Atrium
      pitchRef.current = -0.04;
    }
    velYRef.current = 0;
  }, [active, activeFloor, teleportTarget, teleportNonce]);

  useEffect(() => {
    if (!active) return;

    const onKeyDown = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      const code = e.code;
      if (code === "Escape") {
        onEscape();
        return;
      }
      if (code === "KeyE" && nearKindRef.current) {
        onInteract(nearKindRef.current);
        return;
      }
      if (code === "Space" && velYRef.current === 0) {
        velYRef.current = 4.2;
      }
      keysRef.current.add(code);
    };

    const onKeyUp = (e: KeyboardEvent) => {
      keysRef.current.delete(e.code);
    };

    const dom = gl.domElement;
    const onPointerDown = (e: PointerEvent) => {
      draggingRef.current = true;
      lastMouseRef.current = { x: e.clientX, y: e.clientY };
    };
    const onPointerMove = (e: PointerEvent) => {
      if (!draggingRef.current || paused) return;
      const dx = e.clientX - lastMouseRef.current.x;
      const dy = e.clientY - lastMouseRef.current.y;
      lastMouseRef.current = { x: e.clientX, y: e.clientY };
      yawRef.current -= dx * 0.0045;
      pitchRef.current = THREE.MathUtils.clamp(pitchRef.current - dy * 0.0038, -0.75, 0.85);
    };
    const onPointerUp = () => {
      draggingRef.current = false;
    };

    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);
    dom.addEventListener("pointerdown", onPointerDown);
    window.addEventListener("pointermove", onPointerMove);
    window.addEventListener("pointerup", onPointerUp);

    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
      dom.removeEventListener("pointerdown", onPointerDown);
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("pointerup", onPointerUp);
      keysRef.current.clear();
    };
  }, [active, paused, gl.domElement, onEscape, onInteract]);

  useFrame((_, delta) => {
    if (!active) return;
    const dt = Math.min(delta, 0.05);
    const keys = keysRef.current;

    if (!paused) {
      const speed = keys.has("ShiftLeft") || keys.has("ShiftRight") ? 13.5 : 7.0;
      const forward = new THREE.Vector3(-Math.sin(yawRef.current), 0, -Math.cos(yawRef.current));
      const right = new THREE.Vector3(Math.cos(yawRef.current), 0, -Math.sin(yawRef.current));
      const move = new THREE.Vector3();

      if (keys.has("KeyW") || keys.has("ArrowUp")) move.add(forward);
      if (keys.has("KeyS") || keys.has("ArrowDown")) move.sub(forward);
      if (keys.has("KeyD") || keys.has("ArrowRight")) move.add(right);
      if (keys.has("KeyA") || keys.has("ArrowLeft")) move.sub(right);
      if (keys.has("KeyQ")) yawRef.current += dt * 1.8;

      if (move.lengthSq() > 0) {
        move.normalize().multiplyScalar(speed * dt);
        const candidateX = posRef.current.x + move.x;
        const candidateZ = posRef.current.z + move.z;
        const resolved = resolveFloorCollision(
          activeFloor,
          posRef.current.x,
          posRef.current.z,
          candidateX,
          candidateZ,
          activeFloor === 0
        );
        posRef.current.x = resolved.x;
        posRef.current.z = resolved.z;
      }

      // Gravity & smooth floor clamping
      const floorEyeY = activeFloor * HQ_FLOOR_HEIGHT + 0.3 + EYE_HEIGHT;
      if (velYRef.current !== 0 || posRef.current.y > floorEyeY) {
        velYRef.current -= 12.0 * dt;
        posRef.current.y += velYRef.current * dt;
        if (posRef.current.y <= floorEyeY) {
          posRef.current.y = floorEyeY;
          velYRef.current = 0;
        }
      } else {
        posRef.current.y = THREE.MathUtils.lerp(posRef.current.y, floorEyeY, dt * 8);
      }

      // Check proximity to real architectural interactables (Elevators, Reception, Command Portal)
      const px = posRef.current.x;
      const pz = posRef.current.z;
      let nextKind: "elevator" | "reception" | "command" | null = null;
      let nextPrompt: string | null = null;

      if (Math.abs(px) < 7.5 && pz < -10.0) {
        nextKind = "elevator";
        nextPrompt = "Press [E] to use Panoramic Glass Elevator (Floors G–10)";
      } else if (activeFloor === 0 && Math.abs(px) < 8.0 && Math.abs(pz - 13.5) < 5.5) {
        nextKind = "reception";
        nextPrompt = "Press [E] to speak with NEURON Reception";
      } else if (activeFloor === 10 && Math.abs(px) < 8.0 && Math.abs(pz - 12.0) < 6.0) {
        nextKind = "command";
        nextPrompt = "Press [E] to enter Neural Command Center";
      }

      nearKindRef.current = nextKind;
      if (nextPrompt !== lastPromptRef.current) {
        lastPromptRef.current = nextPrompt;
        onNearInteractable(nextPrompt);
      }
    }

    // Apply smooth first-person camera position & orientation
    camera.position.copy(posRef.current);
    const euler = new THREE.Euler(pitchRef.current, yawRef.current, 0, "YXZ");
    camera.quaternion.setFromEuler(euler);
  });

  return null;
}
