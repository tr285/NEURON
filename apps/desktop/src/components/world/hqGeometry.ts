import * as THREE from "three";

export const HQ_FLOOR_HEIGHT = 4.4;
export const HQ_TOTAL_FLOORS = 11; // Floors 0..10

export interface WingFloorPlan {
  floorIndex: number;
  slabGeo: THREE.ExtrudeGeometry;
  woodCeilingGeo: THREE.ExtrudeGeometry;
  balustradeGeo: THREE.ExtrudeGeometry;
  westEdgeX: number;
  eastEdgeX: number;
  frontZ: number;
  backZ: number;
  atriumHalfWidth: number;
  hasSkyGardenWest: boolean;
  hasSkyGardenEast: boolean;
}

/**
 * Generates a NON-CYLINDRICAL, organic U-shaped / twin-wing sculptural architectural floor plate:
 * - Two bold asymmetric wings (West Wing & East Wing) connected by a sweeping curved North Spine
 * - Massive wide-open South-facing central cathedral atrium canyon
 * - Distinct floor-by-floor cantilevers, terraced setbacks, and asymmetric curved balconies
 *   (ZERO circular discs, ZERO repetitive rings!)
 */
export function buildWingFloorPlan(floorIndex: number): WingFloorPlan {
  // Architectural massing variation across podium (0-3), mid-rise (4-6), upper (7-9), crown (10)
  const isGround = floorIndex === 0;
  const isCrown = floorIndex === 10;

  // Asymmetric cantilever offsets per floor so every floor has a unique sculptural silhouette
  const westCantilever = Math.sin(floorIndex * 0.72) * 3.4 + (floorIndex <= 3 ? 2.8 : floorIndex <= 6 ? 1.2 : -1.4);
  const eastCantilever = Math.cos(floorIndex * 0.68) * 3.2 + (floorIndex <= 3 ? 2.4 : floorIndex <= 6 ? -0.6 : 1.0);
  const frontProjectionWest = 18.5 + Math.sin(floorIndex * 0.65) * 3.8 - floorIndex * 0.35;
  const frontProjectionEast = 17.0 + Math.cos(floorIndex * 0.62) * 3.6 - floorIndex * 0.3;
  const backZ = -19.5 - Math.sin((floorIndex / 10) * Math.PI) * 2.5;
  const westEdgeX = -32.0 - westCantilever;
  const eastEdgeX = 32.0 + eastCantilever;
  const atriumHalfWidth = isGround ? 0 : 10.5 + Math.sin(floorIndex * 0.52) * 1.8;
  const spineDepthZ = -6.5 + Math.cos(floorIndex * 0.58) * 1.6;

  const shape = new THREE.Shape();

  if (isGround) {
    // Ground Floor: Monumental sweeping travertine podium uniting both wings & grand lobby
    shape.moveTo(westEdgeX, frontProjectionWest);
    shape.bezierCurveTo(westEdgeX - 2, 0, westEdgeX + 2, backZ + 4, westEdgeX + 6, backZ);
    shape.bezierCurveTo(-12, backZ - 3.5, 12, backZ - 3.5, eastEdgeX - 6, backZ);
    shape.bezierCurveTo(eastEdgeX - 2, backZ + 4, eastEdgeX + 2, 0, eastEdgeX, frontProjectionEast);
    shape.bezierCurveTo(16, frontProjectionEast + 3.5, -16, frontProjectionWest + 3.5, westEdgeX, frontProjectionWest);
  } else if (isCrown) {
    // Floor 10 Executive Crown: Sweeping full-span sky-pavilion uniting both wings with central skylight oculus
    shape.moveTo(westEdgeX + 2, frontProjectionWest - 2);
    shape.bezierCurveTo(westEdgeX - 1, 0, westEdgeX + 2, backZ + 3, westEdgeX + 7, backZ);
    shape.bezierCurveTo(-10, backZ - 3, 10, backZ - 3, eastEdgeX - 7, backZ);
    shape.bezierCurveTo(eastEdgeX - 2, backZ + 3, eastEdgeX + 1, 0, eastEdgeX - 2, frontProjectionEast - 2);
    shape.bezierCurveTo(14, frontProjectionEast + 2, -14, frontProjectionWest + 2, westEdgeX + 2, frontProjectionWest - 2);

    // Sculptural asymmetric atrium oculus opening in the Executive Crown
    const hole = new THREE.Path();
    hole.moveTo(-10.5, 5.5);
    hole.bezierCurveTo(-11.5, -2.5, -6.5, -7.5, 0, -7.2);
    hole.bezierCurveTo(7.5, -7.0, 11.5, -1.5, 10.0, 5.2);
    hole.bezierCurveTo(8.5, 9.5, -8.5, 9.5, -10.5, 5.5);
    shape.holes.push(hole);
  } else {
    // Floors 1..9: Sweeping Asymmetric U-Wing Sculpture framing an open South-facing Grand Canyon Atrium
    const wIn = -atriumHalfWidth + Math.sin(floorIndex * 0.9) * 1.4;
    const eIn = atriumHalfWidth + Math.cos(floorIndex * 0.85) * 1.4;

    // Start at West Wing South-Inner balcony tip
    shape.moveTo(wIn, frontProjectionWest - 1.5);
    // Curve out to West Wing South-Outer prow
    shape.bezierCurveTo(
      wIn - 6,
      frontProjectionWest + 2.2,
      westEdgeX + 5,
      frontProjectionWest + 2.5,
      westEdgeX,
      frontProjectionWest - 2.0
    );
    // Sweep along sculptural West exterior facade
    shape.bezierCurveTo(
      westEdgeX - 2.4,
      2.0,
      westEdgeX - 0.8,
      backZ + 6,
      westEdgeX + 6.5,
      backZ
    );
    // Sweep across North Spine back curve
    shape.bezierCurveTo(
      -10,
      backZ - 3.2,
      10,
      backZ - 3.2,
      eastEdgeX - 6.5,
      backZ
    );
    // Sweep along sculptural East exterior facade
    shape.bezierCurveTo(
      eastEdgeX + 0.8,
      backZ + 6,
      eastEdgeX + 2.4,
      2.0,
      eastEdgeX,
      frontProjectionEast - 2.0
    );
    // Curve inward to East Wing South-Inner balcony tip
    shape.bezierCurveTo(
      eastEdgeX - 5,
      frontProjectionEast + 2.5,
      eIn + 6,
      frontProjectionEast + 2.2,
      eIn,
      frontProjectionEast - 1.5
    );
    // Organic curved inner East atrium balcony edge
    shape.bezierCurveTo(
      eIn - 1.8,
      6.0,
      eIn + 1.2,
      spineDepthZ + 4.5,
      eIn - 2.5,
      spineDepthZ
    );
    // Sweeping North Atrium Balcony Curve overlooking the canyon
    shape.bezierCurveTo(
      4.5,
      spineDepthZ - 2.6,
      -4.5,
      spineDepthZ - 2.6,
      wIn + 2.5,
      spineDepthZ
    );
    // Organic curved inner West atrium balcony edge back to start
    shape.bezierCurveTo(
      wIn - 1.2,
      spineDepthZ + 4.5,
      wIn + 1.8,
      6.0,
      wIn,
      frontProjectionWest - 1.5
    );
  }

  const slabGeo = new THREE.ExtrudeGeometry(shape, {
    depth: 0.42,
    bevelEnabled: true,
    bevelThickness: 0.08,
    bevelSize: 0.1,
    bevelSegments: 2,
    curveSegments: 28,
  });
  slabGeo.rotateX(Math.PI / 2);

  // Warm oak-wood architectural ceiling soffit (slightly inset beneath the white sculptural slab)
  const woodCeilingGeo = new THREE.ExtrudeGeometry(shape, {
    depth: 0.14,
    bevelEnabled: false,
    curveSegments: 24,
  });
  woodCeilingGeo.rotateX(Math.PI / 2);

  // Thin perimeter glass balustrade following the organic atrium canyon edge
  const balustradeGeo = new THREE.ExtrudeGeometry(shape, {
    depth: 1.05,
    bevelEnabled: false,
    curveSegments: 24,
  });
  balustradeGeo.rotateX(Math.PI / 2);

  return {
    floorIndex,
    slabGeo,
    woodCeilingGeo,
    balustradeGeo,
    westEdgeX,
    eastEdgeX,
    frontZ: Math.max(frontProjectionWest, frontProjectionEast),
    backZ,
    atriumHalfWidth,
    hasSkyGardenWest: floorIndex === 3 || floorIndex === 6 || floorIndex === 9,
    hasSkyGardenEast: floorIndex === 2 || floorIndex === 5 || floorIndex === 8,
  };
}

/**
 * Places each of the 120 employees in realistic, structured architectural office bays
 * across the West Wing, East Wing, and North Spine of their registered floor (NOT on a circle!).
 */
export function computeWingWorkstation(
  floorIndex: number,
  slotIndex: number,
  totalOnFloor: number
): { x: number; y: number; z: number; yaw: number; wing: "west" | "east" | "north" } {
  const y = floorIndex * HQ_FLOOR_HEIGHT + 0.46;

  if (floorIndex === 0) {
    // Ground Floor: Reception & Welcome Specialists arranged in West & East lobby pavilions
    const side = slotIndex % 2 === 0 ? -1 : 1;
    const row = Math.floor(slotIndex / 2);
    const x = side * (14.5 + (row % 2) * 5.2);
    const z = 8.5 - row * 3.8;
    return { x, y, z, yaw: side < 0 ? Math.PI / 2 : -Math.PI / 2, wing: side < 0 ? "west" : "east" };
  }

  // Floors 1..10: Split cleanly into West Wing (40%), East Wing (40%), and North Spine (20%)
  const count = Math.max(totalOnFloor, 1);
  const westSlots = Math.max(1, Math.floor(count * 0.4));
  const eastSlots = Math.max(1, Math.floor(count * 0.4));

  if (slotIndex < westSlots) {
    // Structured 2-column office desk bay in West Wing overlooking the atrium
    const col = slotIndex % 2;
    const row = Math.floor(slotIndex / 2);
    const x = -16.5 - col * 5.8;
    const z = 9.5 - row * 5.2;
    return { x, y, z, yaw: Math.PI / 2, wing: "west" };
  }

  if (slotIndex < westSlots + eastSlots) {
    // Structured 2-column office desk bay in East Wing overlooking the atrium
    const localIdx = slotIndex - westSlots;
    const col = localIdx % 2;
    const row = Math.floor(localIdx / 2);
    const x = 16.5 + col * 5.8;
    const z = 9.5 - row * 5.2;
    return { x, y, z, yaw: -Math.PI / 2, wing: "east" };
  }

  // North Spine overlooking the Grand Canyon Atrium (facing South into the sunlight)
  const northIdx = slotIndex - (westSlots + eastSlots);
  const northCount = Math.max(1, count - westSlots - eastSlots);
  const spread = (northIdx - (northCount - 1) / 2) * 5.4;
  return { x: spread, y, z: -13.2, yaw: 0, wing: "north" };
}
