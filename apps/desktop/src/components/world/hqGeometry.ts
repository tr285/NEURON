import * as THREE from "three";

export const HQ_FLOOR_HEIGHT = 4.4;
export const HQ_TOTAL_FLOORS = 11; // Floors 0..10

export interface WingFloorPlan {
  floorIndex: number;
  slabGeo: THREE.ExtrudeGeometry;
  woodAccentGeo: THREE.ExtrudeGeometry;
  westEdgeX: number;
  eastEdgeX: number;
  frontZ: number;
  backZ: number;
  atriumHalfWidth: number;
  hasSkyGardenWest: boolean;
  hasSkyGardenEast: boolean;
}

/**
 * Generates sleek, thin (0.24m) non-cylindrical multi-wing organic floor geometry
 * with low-triangle curveSegments (16) and refined warm-oak atrium edge trim
 * (eliminates oversized thick slabs and heavy brown full-floor undersides).
 */
export function buildWingFloorPlan(floorIndex: number): WingFloorPlan {
  const isGround = floorIndex === 0;
  const isCrown = floorIndex === 10;

  const westCantilever = Math.sin(floorIndex * 0.72) * 3.4 + (floorIndex <= 3 ? 2.6 : floorIndex <= 6 ? 1.1 : -1.4);
  const eastCantilever = Math.cos(floorIndex * 0.68) * 3.2 + (floorIndex <= 3 ? 2.2 : floorIndex <= 6 ? -0.6 : 1.0);
  const frontProjectionWest = 18.5 + Math.sin(floorIndex * 0.65) * 3.6 - floorIndex * 0.35;
  const frontProjectionEast = 17.0 + Math.cos(floorIndex * 0.62) * 3.4 - floorIndex * 0.3;
  const backZ = -19.5 - Math.sin((floorIndex / 10) * Math.PI) * 2.4;
  const westEdgeX = -32.0 - westCantilever;
  const eastEdgeX = 32.0 + eastCantilever;
  const atriumHalfWidth = isGround ? 0 : 10.6 + Math.sin(floorIndex * 0.52) * 1.7;
  const spineDepthZ = -6.5 + Math.cos(floorIndex * 0.58) * 1.5;

  const shape = new THREE.Shape();

  if (isGround) {
    shape.moveTo(westEdgeX, frontProjectionWest);
    shape.bezierCurveTo(westEdgeX - 2, 0, westEdgeX + 2, backZ + 4, westEdgeX + 6, backZ);
    shape.bezierCurveTo(-12, backZ - 3.2, 12, backZ - 3.2, eastEdgeX - 6, backZ);
    shape.bezierCurveTo(eastEdgeX - 2, backZ + 4, eastEdgeX + 2, 0, eastEdgeX, frontProjectionEast);
    shape.bezierCurveTo(16, frontProjectionEast + 3.2, -16, frontProjectionWest + 3.2, westEdgeX, frontProjectionWest);
  } else if (isCrown) {
    shape.moveTo(westEdgeX + 2, frontProjectionWest - 2);
    shape.bezierCurveTo(westEdgeX - 1, 0, westEdgeX + 2, backZ + 3, westEdgeX + 7, backZ);
    shape.bezierCurveTo(-10, backZ - 2.8, 10, backZ - 2.8, eastEdgeX - 7, backZ);
    shape.bezierCurveTo(eastEdgeX - 2, backZ + 3, eastEdgeX + 1, 0, eastEdgeX - 2, frontProjectionEast - 2);
    shape.bezierCurveTo(14, frontProjectionEast + 2, -14, frontProjectionWest + 2, westEdgeX + 2, frontProjectionWest - 2);

    const hole = new THREE.Path();
    hole.moveTo(-10.5, 5.5);
    hole.bezierCurveTo(-11.5, -2.5, -6.5, -7.5, 0, -7.2);
    hole.bezierCurveTo(7.5, -7.0, 11.5, -1.5, 10.0, 5.2);
    hole.bezierCurveTo(8.5, 9.5, -8.5, 9.5, -10.5, 5.5);
    shape.holes.push(hole);
  } else {
    const wIn = -atriumHalfWidth + Math.sin(floorIndex * 0.9) * 1.3;
    const eIn = atriumHalfWidth + Math.cos(floorIndex * 0.85) * 1.3;

    shape.moveTo(wIn, frontProjectionWest - 1.5);
    shape.bezierCurveTo(wIn - 6, frontProjectionWest + 2.0, westEdgeX + 5, frontProjectionWest + 2.2, westEdgeX, frontProjectionWest - 2.0);
    shape.bezierCurveTo(westEdgeX - 2.2, 2.0, westEdgeX - 0.8, backZ + 6, westEdgeX + 6.5, backZ);
    shape.bezierCurveTo(-10, backZ - 3.0, 10, backZ - 3.0, eastEdgeX - 6.5, backZ);
    shape.bezierCurveTo(eastEdgeX + 0.8, backZ + 6, eastEdgeX + 2.2, 2.0, eastEdgeX, frontProjectionEast - 2.0);
    shape.bezierCurveTo(eastEdgeX - 5, frontProjectionEast + 2.2, eIn + 6, frontProjectionEast + 2.0, eIn, frontProjectionEast - 1.5);
    shape.bezierCurveTo(eIn - 1.8, 6.0, eIn + 1.2, spineDepthZ + 4.5, eIn - 2.4, spineDepthZ);
    shape.bezierCurveTo(4.5, spineDepthZ - 2.4, -4.5, spineDepthZ - 2.4, wIn + 2.4, spineDepthZ);
    shape.bezierCurveTo(wIn - 1.2, spineDepthZ + 4.5, wIn + 1.8, 6.0, wIn, frontProjectionWest - 1.5);
  }

  // Sleek, thin architectural floor plate (0.24m) with subtle chamfered fascia edge
  const slabGeo = new THREE.ExtrudeGeometry(shape, {
    depth: 0.24,
    bevelEnabled: true,
    bevelThickness: 0.03,
    bevelSize: 0.05,
    bevelSegments: 1,
    curveSegments: 16,
  });
  slabGeo.rotateX(Math.PI / 2);

  // Refined thin oak-wood accent ribbon along the curved balcony lip ONLY (not a full brown ceiling slab!)
  const trimShape = new THREE.Shape();
  if (isGround || isCrown) {
    trimShape.moveTo(-10, -7.0);
    trimShape.lineTo(10, -7.0);
    trimShape.lineTo(10, -8.2);
    trimShape.lineTo(-10, -8.2);
    trimShape.closePath();
  } else {
    const wIn = -atriumHalfWidth + Math.sin(floorIndex * 0.9) * 1.3;
    const eIn = atriumHalfWidth + Math.cos(floorIndex * 0.85) * 1.3;
    trimShape.moveTo(wIn, frontProjectionWest - 2.5);
    trimShape.bezierCurveTo(wIn + 1.4, 6.0, wIn - 0.8, spineDepthZ + 4.5, wIn + 2.4, spineDepthZ);
    trimShape.bezierCurveTo(-4.5, spineDepthZ - 2.4, 4.5, spineDepthZ - 2.4, eIn - 2.4, spineDepthZ);
    trimShape.bezierCurveTo(eIn + 0.8, spineDepthZ + 4.5, eIn - 1.4, 6.0, eIn, frontProjectionEast - 2.5);
    trimShape.lineTo(eIn + 1.5, frontProjectionEast - 2.5);
    trimShape.bezierCurveTo(eIn + 0.1, 6.0, eIn + 2.3, spineDepthZ + 3.5, eIn - 1.5, spineDepthZ - 1.3);
    trimShape.bezierCurveTo(4.5, spineDepthZ - 3.8, -4.5, spineDepthZ - 3.8, wIn + 1.5, spineDepthZ - 1.3);
    trimShape.bezierCurveTo(wIn - 2.3, spineDepthZ + 3.5, wIn - 0.1, 6.0, wIn - 1.5, frontProjectionWest - 2.5);
    trimShape.closePath();
  }

  const woodAccentGeo = new THREE.ExtrudeGeometry(trimShape, {
    depth: 0.08,
    bevelEnabled: false,
    curveSegments: 14,
  });
  woodAccentGeo.rotateX(Math.PI / 2);

  return {
    floorIndex,
    slabGeo,
    woodAccentGeo,
    westEdgeX,
    eastEdgeX,
    frontZ: Math.max(frontProjectionWest, frontProjectionEast),
    backZ,
    atriumHalfWidth,
    hasSkyGardenWest: floorIndex === 3 || floorIndex === 6 || floorIndex === 9,
    hasSkyGardenEast: floorIndex === 2 || floorIndex === 5 || floorIndex === 8,
  };
}

export function computeWingWorkstation(
  floorIndex: number,
  slotIndex: number,
  totalOnFloor: number
): { x: number; y: number; z: number; yaw: number; wing: "west" | "east" | "north" } {
  const y = floorIndex * HQ_FLOOR_HEIGHT + 0.28;

  if (floorIndex === 0) {
    const side = slotIndex % 2 === 0 ? -1 : 1;
    const row = Math.floor(slotIndex / 2);
    const x = side * (14.5 + (row % 2) * 5.2);
    const z = 8.5 - row * 3.8;
    return { x, y, z, yaw: side < 0 ? Math.PI / 2 : -Math.PI / 2, wing: side < 0 ? "west" : "east" };
  }

  const count = Math.max(totalOnFloor, 1);
  const westSlots = Math.max(1, Math.floor(count * 0.4));
  const eastSlots = Math.max(1, Math.floor(count * 0.4));

  if (slotIndex < westSlots) {
    const col = slotIndex % 2;
    const row = Math.floor(slotIndex / 2);
    const x = -16.5 - col * 5.8;
    const z = 9.5 - row * 5.2;
    return { x, y, z, yaw: Math.PI / 2, wing: "west" };
  }

  if (slotIndex < westSlots + eastSlots) {
    const localIdx = slotIndex - westSlots;
    const col = localIdx % 2;
    const row = Math.floor(localIdx / 2);
    const x = 16.5 + col * 5.8;
    const z = 9.5 - row * 5.2;
    return { x, y, z, yaw: -Math.PI / 2, wing: "east" };
  }

  const northIdx = slotIndex - (westSlots + eastSlots);
  const northCount = Math.max(1, count - westSlots - eastSlots);
  const spread = (northIdx - (northCount - 1) / 2) * 5.4;
  return { x: spread, y, z: -13.2, yaw: 0, wing: "north" };
}
