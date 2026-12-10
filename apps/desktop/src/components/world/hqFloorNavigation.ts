import { computeWingWorkstation, HQ_FLOOR_HEIGHT } from "./hqGeometry";

export interface Point3D {
  x: number;
  y: number;
  z: number;
}

export interface SeatTransform {
  x: number;
  y: number;
  z: number;
  yaw: number;
}

/**
 * Returns true if (x, z) is a walkable point on the given HQ floor (0..10).
 * Enforces:
 * - Building exterior curtain walls (or Ground Floor outdoor plaza in front)
 * - Open central atrium canyon void on Floors 1..10 (walkable ONLY on Skybridges at Floors 2, 5, 8)
 * - Monumental central architectural spire (x=0, z=-9.8)
 * - Ground Floor reflecting pool (walkable on the two stepping-stone bridges) & reception counter
 */
export function isWalkableOnFloor(floorIndex: number, x: number, z: number, allowExteriorPlaza = false): boolean {
  const maxZ = floorIndex === 0 && allowExteriorPlaza ? 40.0 : 16.6;
  const minZ = -18.6;
  const maxX = 31.8;

  if (x < -maxX || x > maxX || z < minZ || z > maxZ) {
    return false;
  }

  // Central architectural spire column rising through all floors at (0, -9.8), radius ~3.7m
  const dxSpire = x - 0;
  const dzSpire = z - -9.8;
  if (dxSpire * dxSpire + dzSpire * dzSpire < 3.85 * 3.85) {
    return false;
  }

  // Dual elevator shaft footprints at (-4.2, -14.8) and (4.2, -14.8)
  if (Math.abs(z - -14.8) < 1.55 && (Math.abs(x - -4.2) < 1.55 || Math.abs(x - 4.2) < 1.55)) {
    return false;
  }

  if (floorIndex === 0) {
    // Ground floor reflecting pool at x in [-3.8, 3.8], z in [-3.0, 10.6]
    // Two stone bridges cross at z in [-1.3, 0.1] and z in [7.5, 8.9]
    const inPoolX = Math.abs(x) < 3.85;
    const inPoolZ = z > -2.95 && z < 10.55;
    const onNorthBridge = z >= -1.35 && z <= 0.15 && Math.abs(x) < 2.25;
    const onSouthBridge = z >= 7.45 && z <= 8.95 && Math.abs(x) < 2.25;
    if (inPoolX && inPoolZ && !onNorthBridge && !onSouthBridge) {
      return false;
    }

    // Main Reception desk counter at x in [-5.3, 5.3], z in [12.3, 14.7]
    if (Math.abs(x) < 5.35 && z > 12.25 && z < 14.75) {
      return false;
    }
    return true;
  }

  // Upper Floors 1..9 have the grand open central atrium void: |x| < 10.4, z > -5.6
  // Floor 10 has a smaller central skylight void: |x| < 10.2, z in [-6.8, 5.4] (South Pavilion z > 5.6 is solid Executive Boardroom!)
  if (floorIndex === 10) {
    if (Math.abs(x) < 10.1 && z > -6.6 && z < 5.4) {
      return false;
    }
    return true;
  }

  const inAtriumVoid = Math.abs(x) < 10.3 && z > -5.5;
  if (!inAtriumVoid) {
    return true;
  }

  // Check if floor has a diagonal atrium skybridge (Floors 2, 5, 8)
  if (floorIndex === 2 || floorIndex === 5 || floorIndex === 8) {
    const bridgeIdx = floorIndex === 2 ? 0 : floorIndex === 5 ? 1 : 2;
    const bridgeZ = bridgeIdx % 2 === 0 ? 4.2 : -1.2;
    const bridgeRot = bridgeIdx % 2 === 0 ? 0.16 : -0.16;
    // Transform (x, z) into skybridge local frame
    const relX = x;
    const relZ = z - bridgeZ;
    const cosR = Math.cos(-bridgeRot);
    const sinR = Math.sin(-bridgeRot);
    const localX = relX * cosR - relZ * sinR;
    const localZ = relX * sinR + relZ * cosR;
    if (Math.abs(localX) <= 12.2 && Math.abs(localZ) <= 1.45) {
      return true;
    }
  }

  return false;
}

/**
 * Resolves movement from (prevX, prevZ) -> (nextX, nextZ) with axis-separated wall sliding
 * so characters and first-person visitors glide smoothly along atrium railings and walls.
 */
export function resolveFloorCollision(
  floorIndex: number,
  prevX: number,
  prevZ: number,
  nextX: number,
  nextZ: number,
  allowExteriorPlaza = false
): { x: number; z: number; collided: boolean } {
  if (isWalkableOnFloor(floorIndex, nextX, nextZ, allowExteriorPlaza)) {
    return { x: nextX, z: nextZ, collided: false };
  }
  // Try X-only slide
  if (isWalkableOnFloor(floorIndex, nextX, prevZ, allowExteriorPlaza)) {
    return { x: nextX, z: prevZ, collided: true };
  }
  // Try Z-only slide
  if (isWalkableOnFloor(floorIndex, prevX, nextZ, allowExteriorPlaza)) {
    return { x: prevX, z: nextZ, collided: true };
  }
  return { x: prevX, z: prevZ, collided: true };
}

/**
 * Returns the 3D conference seat position and inward-facing yaw for an employee
 * attending a real backend meeting on a floor (1..9 glass conference room, or Floor 10 Executive Boardroom).
 */
export function computeMeetingSeat(
  floorIndex: number,
  seatIndex: number,
  totalParticipants: number,
  roomType: "floor_conference" | "exec_boardroom" = floorIndex === 10 ? "exec_boardroom" : "floor_conference"
): SeatTransform {
  const y = floorIndex * HQ_FLOOR_HEIGHT + 0.28;
  const count = Math.max(1, totalParticipants);

  if (roomType === "exec_boardroom" || floorIndex === 10) {
    const execY = 10 * HQ_FLOOR_HEIGHT + 0.28;
    // Oval ring around the 9.4m x 3.0m Executive Boardroom table at (0, execY, 12.2)
    const angle = (seatIndex / Math.max(count, 8)) * Math.PI * 2;
    const rx = 4.9;
    const rz = 2.05;
    const x = Math.cos(angle) * rx;
    const z = 12.2 + Math.sin(angle) * rz;
    const yaw = Math.atan2(0 - x, 12.2 - z);
    return { x, y: execY, z, yaw };
  }

  // Floor 1..9 Acoustic Glass Conference Room at (fl % 2 === 0 ? -25.5 : 25.5, y, -11.5)
  const cx = floorIndex % 2 === 0 ? -25.5 : 25.5;
  const cz = -11.5;
  const angle = (seatIndex / Math.max(count, 6)) * Math.PI * 2;
  const rx = 2.25;
  const rz = 1.45;
  const x = cx + Math.cos(angle) * rx;
  const z = cz + Math.sin(angle) * rz;
  const yaw = Math.atan2(cx - x, cz - z);
  return { x, y, z, yaw };
}

/**
 * Computes a natural collaboration/break waypoint on the employee's floor (atrium balcony,
 * skybridge overlook, or coffee lounge) for staggered idle micro-movement.
 */
export function computeLoungeWaypoint(floorIndex: number, slotIndex: number): SeatTransform {
  const y = floorIndex * HQ_FLOOR_HEIGHT + 0.28;
  if (floorIndex === 0) {
    const side = slotIndex % 2 === 0 ? -1 : 1;
    const x = side * (8.6 + (slotIndex % 3) * 1.1);
    const z = 11.4 + ((slotIndex * 3) % 3) * 0.7;
    return { x, y, z, yaw: side < 0 ? Math.PI * 0.35 : -Math.PI * 0.35 };
  }
  if (floorIndex === 2 || floorIndex === 5 || floorIndex === 8) {
    const bridgeIdx = floorIndex === 2 ? 0 : floorIndex === 5 ? 1 : 2;
    const bridgeZ = bridgeIdx % 2 === 0 ? 4.2 : -1.2;
    const x = ((slotIndex % 5) - 2) * 2.6;
    return { x, y, z: bridgeZ, yaw: 0 };
  }
  const side = slotIndex % 2 === 0 ? -1 : 1;
  const x = side * 12.2;
  const z = 2.0 - (slotIndex % 4) * 2.4;
  return { x, y, z, yaw: side < 0 ? Math.PI / 2 : -Math.PI / 2 };
}

/**
 * Computes collision-safe corridor waypoints on a single floor so characters walk around
 * the central atrium void via the North Spine corridor (z = -7.6) and wing aisles (x = ±13.6)
 * instead of cutting across open air.
 */
export function computeHQFloorPath(
  floorIndex: number,
  fromX: number,
  fromZ: number,
  toX: number,
  toZ: number
): Array<{ x: number; z: number }> {
  const dist = Math.hypot(toX - fromX, toZ - fromZ);
  if (dist < 0.45) {
    return [{ x: toX, z: toZ }];
  }

  // Check if direct straight segment is walkable at 5 sample points
  let directClear = true;
  for (let i = 1; i <= 5; i++) {
    const t = i / 6;
    const sx = fromX + (toX - fromX) * t;
    const sz = fromZ + (toZ - fromZ) * t;
    if (!isWalkableOnFloor(floorIndex, sx, sz, false)) {
      directClear = false;
      break;
    }
  }
  if (directClear) {
    return [{ x: toX, z: toZ }];
  }

  // Route cleanly around the atrium canyon via Wing Aisle -> North Spine Corridor -> Target Wing Aisle
  const waypoints: Array<{ x: number; z: number }> = [];
  const spineZ = floorIndex === 0 ? -4.2 : -7.6;
  const fromWingX = fromX < -4 ? -13.6 : fromX > 4 ? 13.6 : fromX;
  const toWingX = toX < -4 ? -13.6 : toX > 4 ? 13.6 : toX;

  if (Math.hypot(fromWingX - fromX, fromZ - fromZ) > 0.6 && isWalkableOnFloor(floorIndex, fromWingX, fromZ)) {
    waypoints.push({ x: fromWingX, z: fromZ });
  }
  if (isWalkableOnFloor(floorIndex, fromWingX, spineZ)) {
    waypoints.push({ x: fromWingX, z: spineZ });
  }
  if (Math.abs(toWingX - fromWingX) > 1.0 && isWalkableOnFloor(floorIndex, toWingX, spineZ)) {
    waypoints.push({ x: toWingX, z: spineZ });
  }
  if (Math.abs(toZ - spineZ) > 1.0 && isWalkableOnFloor(floorIndex, toWingX, toZ)) {
    waypoints.push({ x: toWingX, z: toZ });
  }
  waypoints.push({ x: toX, z: toZ });
  return waypoints;
}

export { computeWingWorkstation };
