import * as THREE from "three";

export const HQ_FLOOR_HEIGHT = 4.4;
export const HQ_TOTAL_FLOORS = 11; // Floors 0..10

/**
 * Generates an organic, sculptural architectural contour using harmonic wave modulation
 * so every floor has a distinct sweeping silhouette (inspired by contemporary parametric HQ design)
 * rather than identical stacked circular plates.
 */
function sampleOrganicContour(
  rx: number,
  rz: number,
  floorIndex: number,
  segments: number,
  isAtriumHole: boolean
): THREE.Vector2[] {
  const pts: THREE.Vector2[] = [];
  const phase = floorIndex * 0.42;
  const wave2 = isAtriumHole ? 0.08 : 0.095;
  const wave3 = isAtriumHole ? 0.055 : 0.065;
  // Subtle sculptural twist & taper as the building rises
  const heightTaper = isAtriumHole
    ? 1.0 + Math.sin((floorIndex / 10) * Math.PI) * 0.12
    : 1.0 - floorIndex * 0.012 + Math.sin((floorIndex / 10) * Math.PI) * 0.05;

  for (let i = 0; i < segments; i++) {
    const a = (i / segments) * Math.PI * 2;
    const mod =
      1.0 +
      Math.sin(a * 2 + phase) * wave2 +
      Math.cos(a * 3 - phase * 0.7) * wave3;
    const x = Math.cos(a) * rx * heightTaper * mod;
    const z = Math.sin(a) * rz * heightTaper * mod;
    pts.push(new THREE.Vector2(x, z));
  }
  return pts;
}

export interface FloorGeometrySet {
  slabGeo: THREE.ExtrudeGeometry;
  woodSoffitGeo: THREE.ExtrudeGeometry;
  balustradeGeo: THREE.ExtrudeGeometry;
  facadeRibbonGeo: THREE.ExtrudeGeometry;
  outerRadiusX: number;
  outerRadiusZ: number;
  atriumRadiusX: number;
  atriumRadiusZ: number;
}

/**
 * Builds distinct organic architectural geometry for a single floor (0..10):
 * - White sculptural composite floor slab with open central atrium void (Floors 1..10)
 * - Warm oak-wood soffit accent band along the curved atrium balcony
 * - Clear architectural glass balustrade around the atrium edge
 * - Sculptural white cantilevered facade ribbon wrapping the exterior perimeter
 */
export function buildOrganicFloorGeometry(floorIndex: number): FloorGeometrySet {
  const outerRx = floorIndex === 0 ? 31.0 : 28.5;
  const outerRz = floorIndex === 0 ? 23.0 : 21.0;
  const atriumRx = floorIndex === 0 ? 0 : 12.2 + Math.sin(floorIndex * 0.55) * 1.1;
  const atriumRz = floorIndex === 0 ? 0 : 8.6 + Math.cos(floorIndex * 0.55) * 0.85;

  const segments = 64;
  const outerPts = sampleOrganicContour(outerRx, outerRz, floorIndex, segments, false);
  const outerShape = new THREE.Shape(outerPts);

  if (floorIndex > 0) {
    const holePts = sampleOrganicContour(atriumRx, atriumRz, floorIndex, segments, true).reverse();
    const hole = new THREE.Path(holePts);
    outerShape.holes.push(hole);
  }

  const slabGeo = new THREE.ExtrudeGeometry(outerShape, {
    depth: 0.46,
    bevelEnabled: true,
    bevelThickness: 0.08,
    bevelSize: 0.08,
    bevelSegments: 2,
    curveSegments: 32,
  });
  slabGeo.rotateX(Math.PI / 2);

  // Warm oak wood balcony soffit band bordering the atrium
  const woodOuterPts = sampleOrganicContour(
    floorIndex === 0 ? outerRx : atriumRx + 1.85,
    floorIndex === 0 ? outerRz : atriumRz + 1.55,
    floorIndex,
    segments,
    floorIndex > 0
  );
  const woodShape = new THREE.Shape(woodOuterPts);
  if (floorIndex > 0) {
    const woodHolePts = sampleOrganicContour(atriumRx - 0.05, atriumRz - 0.05, floorIndex, segments, true).reverse();
    woodShape.holes.push(new THREE.Path(woodHolePts));
  }
  const woodSoffitGeo = new THREE.ExtrudeGeometry(woodShape, {
    depth: 0.22,
    bevelEnabled: false,
  });
  woodSoffitGeo.rotateX(Math.PI / 2);

  // Clear glass balustrade rising from the atrium balcony edge
  const railOuterPts = sampleOrganicContour(
    floorIndex === 0 ? 1 : atriumRx + 0.12,
    floorIndex === 0 ? 1 : atriumRz + 0.12,
    floorIndex,
    segments,
    true
  );
  const railShape = new THREE.Shape(railOuterPts);
  if (floorIndex > 0) {
    const railHolePts = sampleOrganicContour(atriumRx - 0.02, atriumRz - 0.02, floorIndex, segments, true).reverse();
    railShape.holes.push(new THREE.Path(railHolePts));
  }
  const balustradeGeo = new THREE.ExtrudeGeometry(railShape, {
    depth: 1.08,
    bevelEnabled: false,
  });
  balustradeGeo.rotateX(Math.PI / 2);

  // Sculptural white exterior facade band (continuous sweeping parapet ribbon)
  const ribbonOuterPts = sampleOrganicContour(outerRx + 0.55, outerRz + 0.55, floorIndex, segments, false);
  const ribbonShape = new THREE.Shape(ribbonOuterPts);
  const ribbonHolePts = sampleOrganicContour(outerRx - 0.25, outerRz - 0.25, floorIndex, segments, false).reverse();
  ribbonShape.holes.push(new THREE.Path(ribbonHolePts));
  const facadeRibbonGeo = new THREE.ExtrudeGeometry(ribbonShape, {
    depth: 0.92,
    bevelEnabled: true,
    bevelThickness: 0.06,
    bevelSize: 0.06,
    bevelSegments: 2,
  });
  facadeRibbonGeo.rotateX(Math.PI / 2);

  return {
    slabGeo,
    woodSoffitGeo,
    balustradeGeo,
    facadeRibbonGeo,
    outerRadiusX: outerRx,
    outerRadiusZ: outerRz,
    atriumRadiusX: atriumRx,
    atriumRadiusZ: atriumRz,
  };
}

/**
 * Computes a deterministic workstation position & facing yaw along the organic floor gallery
 * between the atrium rim and the exterior curtain wall.
 */
export function computeWorkstationTransform(
  floorIndex: number,
  slotIndex: number,
  totalOnFloor: number
): { x: number; y: number; z: number; yaw: number } {
  const count = Math.max(totalOnFloor, 1);
  // Leave a clean sightline opening on the front atrium side for Ground Floor reception
  const angleOffset = floorIndex * 0.42 + (floorIndex === 0 ? 0.35 : 0.15);
  const a = (slotIndex / count) * Math.PI * 2 + angleOffset;
  const lane = slotIndex % 2;
  const rx = floorIndex === 0 ? 11.0 + lane * 6.5 : 17.6 + lane * 4.4;
  const rz = floorIndex === 0 ? 7.8 + lane * 4.6 : 12.8 + lane * 3.3;
  const x = Math.cos(a) * rx;
  const z = Math.sin(a) * rz;
  const y = floorIndex * HQ_FLOOR_HEIGHT + 0.48;
  // Face inward toward the sunlit atrium / monitor
  const yaw = Math.atan2(-x, -z);
  return { x, y, z, yaw };
}
