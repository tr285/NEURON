import { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { HQ_FLOOR_HEIGHT } from "./hqGeometry";

interface TreeSeed {
  x: number;
  y: number;
  z: number;
  scale: number;
  rotY: number;
  hasPlanter: boolean;
}

const LEAF_PALETTE = ["#346b42", "#3e7e4e", "#4b8e58", "#5a9a62", "#2c5c39", "#65a36a"];

export interface HQLandscapingProps {
  isNight: boolean;
  castShadow: boolean;
}

/**
 * GPU-Instanced Realistic Multi-Branch Trees, Indoor Atrium Gardens,
 * Exterior Park Benches, Balcony Planters, and Distant Modern Campus Skyline.
 * Collapses ~170 meshes into just 5 GPU-instanced draw calls!
 */
export function HQLandscaping({ isNight, castShadow }: HQLandscapingProps) {
  const trunkBranchRef = useRef<THREE.InstancedMesh>(null);
  const foliageRef = useRef<THREE.InstancedMesh>(null);
  const planterRef = useRef<THREE.InstancedMesh>(null);
  const benchRef = useRef<THREE.InstancedMesh>(null);
  const skylineRef = useRef<THREE.InstancedMesh>(null);

  const trees = useMemo<TreeSeed[]>(() => {
    const out: TreeSeed[] = [
      // 16 Landscaped Campus Park Trees
      { x: -48, y: 0, z: 26, scale: 1.45, rotY: 0.4, hasPlanter: false },
      { x: -40, y: 0, z: 36, scale: 1.25, rotY: 1.2, hasPlanter: false },
      { x: -24, y: 0, z: 44, scale: 1.3, rotY: 2.1, hasPlanter: false },
      { x: 24, y: 0, z: 44, scale: 1.35, rotY: 0.9, hasPlanter: false },
      { x: 40, y: 0, z: 36, scale: 1.2, rotY: 2.8, hasPlanter: false },
      { x: 48, y: 0, z: 26, scale: 1.4, rotY: 1.7, hasPlanter: false },
      { x: -54, y: 0, z: 4, scale: 1.5, rotY: 0.2, hasPlanter: false },
      { x: 54, y: 0, z: 4, scale: 1.42, rotY: 3.0, hasPlanter: false },
      { x: -46, y: 0, z: -22, scale: 1.32, rotY: 1.1, hasPlanter: false },
      { x: 46, y: 0, z: -22, scale: 1.38, rotY: 2.4, hasPlanter: false },
      { x: -28, y: 0, z: -40, scale: 1.28, rotY: 0.6, hasPlanter: false },
      { x: 28, y: 0, z: -40, scale: 1.34, rotY: 1.9, hasPlanter: false },
      { x: -64, y: 0, z: 18, scale: 1.55, rotY: 2.5, hasPlanter: false },
      { x: 64, y: 0, z: 18, scale: 1.48, rotY: 0.7, hasPlanter: false },
      { x: -62, y: 0, z: -12, scale: 1.4, rotY: 1.5, hasPlanter: false },
      { x: 62, y: 0, z: -12, scale: 1.45, rotY: 2.9, hasPlanter: false },

      // 6 Tall Multi-Trunk Indoor Atrium Trees on Ground Floor
      { x: -6.8, y: 0.3, z: 6.5, scale: 1.15, rotY: 0.3, hasPlanter: true },
      { x: 6.8, y: 0.3, z: 6.5, scale: 1.2, rotY: 1.8, hasPlanter: true },
      { x: -6.2, y: 0.3, z: -2.2, scale: 1.1, rotY: 2.6, hasPlanter: true },
      { x: 6.2, y: 0.3, z: -2.2, scale: 1.12, rotY: 0.9, hasPlanter: true },
      { x: -3.6, y: 0.3, z: -9.2, scale: 1.22, rotY: 1.4, hasPlanter: true },
      { x: 3.6, y: 0.3, z: -9.2, scale: 1.22, rotY: 2.1, hasPlanter: true },

      // 6 Elevated Sky Garden Terrace Trees (Floors 2, 3, 5, 6, 8, 9)
      { x: 12.2, y: 2 * HQ_FLOOR_HEIGHT + 0.3, z: 8.4, scale: 0.68, rotY: 0.5, hasPlanter: true },
      { x: -12.2, y: 3 * HQ_FLOOR_HEIGHT + 0.3, z: 8.4, scale: 0.72, rotY: 1.6, hasPlanter: true },
      { x: 12.2, y: 5 * HQ_FLOOR_HEIGHT + 0.3, z: 8.4, scale: 0.7, rotY: 2.2, hasPlanter: true },
      { x: -12.2, y: 6 * HQ_FLOOR_HEIGHT + 0.3, z: 8.4, scale: 0.74, rotY: 0.8, hasPlanter: true },
      { x: 12.2, y: 8 * HQ_FLOOR_HEIGHT + 0.3, z: 8.4, scale: 0.66, rotY: 1.3, hasPlanter: true },
      { x: -12.2, y: 9 * HQ_FLOOR_HEIGHT + 0.3, z: 8.4, scale: 0.7, rotY: 2.7, hasPlanter: true },
    ];
    return out;
  }, []);

  // Small balcony planter shrubs on Floors 1..9
  const smallPlanters = useMemo(() => {
    const out: Array<[number, number, number]> = [];
    for (let fl = 1; fl <= 9; fl++) {
      const y = fl * HQ_FLOOR_HEIGHT + 0.28;
      out.push([-12.0, y, -2.5], [12.0, y, -2.5]);
    }
    return out;
  }, []);

  // Exterior plaza architectural seating benches
  const benches = useMemo<Array<{ pos: [number, number, number]; rotY: number }>>(
    () => [
      { pos: [-10, 0.28, 30], rotY: 0 },
      { pos: [10, 0.28, 30], rotY: 0 },
      { pos: [-10, 0.28, 42], rotY: Math.PI / 2 },
      { pos: [10, 0.28, 42], rotY: Math.PI / 2 },
      { pos: [-26, 0.28, 25], rotY: 0.4 },
      { pos: [26, 0.28, 25], rotY: -0.4 },
    ],
    []
  );

  // Distant modern architectural campus skyline (24 towers in 1 draw call)
  const skyline = useMemo(() => {
    const out: Array<{ pos: [number, number, number]; size: [number, number, number]; shade: string }> = [];
    const shades = ["#dce5ef", "#cfdce8", "#e4ebf2", "#c8d6e5"];
    for (let i = 0; i < 24; i++) {
      const a = (i / 24) * Math.PI * 2 + 0.12;
      const dist = 128 + (i % 3) * 24;
      const h = 14 + ((i * 17) % 30);
      const w = 11 + (i % 4) * 5;
      const d = 10 + ((i + 1) % 3) * 5;
      out.push({
        pos: [Math.cos(a) * dist, h / 2 - 0.4, Math.sin(a) * dist],
        size: [w, h, d],
        shade: shades[i % shades.length],
      });
    }
    return out;
  }, []);

  const maxTrunkSegments = trees.length * 4; // 1 main trunk + 3 spreading branches per tree
  const maxFoliageClusters = trees.length * 6 + smallPlanters.length * 2;
  const maxPlanters = trees.filter((t) => t.hasPlanter).length + smallPlanters.length;

  useEffect(() => {
    const dummy = new THREE.Object3D();
    const color = new THREE.Color();

    let tbIdx = 0;
    let folIdx = 0;
    let plIdx = 0;

    trees.forEach((t, ti) => {
      const s = t.scale;
      const baseY = t.y + (t.hasPlanter ? 0.55 : 0);

      // Planter box if indoor / sky garden
      if (t.hasPlanter && planterRef.current) {
        dummy.position.set(t.x, t.y + 0.32, t.z);
        dummy.rotation.set(0, t.rotY, 0);
        dummy.scale.set(1.65 * Math.min(1.1, s), 0.64, 1.65 * Math.min(1.1, s));
        dummy.updateMatrix();
        planterRef.current.setMatrixAt(plIdx++, dummy.matrix);
      }

      // Main tapered trunk
      if (trunkBranchRef.current) {
        dummy.position.set(t.x, baseY + 1.8 * s, t.z);
        dummy.rotation.set(0.03 * Math.sin(ti), t.rotY, 0.03 * Math.cos(ti));
        dummy.scale.set(0.24 * s, 3.6 * s, 0.24 * s);
        dummy.updateMatrix();
        trunkBranchRef.current.setMatrixAt(tbIdx++, dummy.matrix);

        // 3 spreading Y-branches
        for (let b = 0; b < 3; b++) {
          const ba = t.rotY + (b / 3) * Math.PI * 2 + 0.4;
          dummy.position.set(
            t.x + Math.cos(ba) * 0.65 * s,
            baseY + 3.2 * s,
            t.z + Math.sin(ba) * 0.65 * s
          );
          dummy.rotation.set(Math.sin(ba) * 0.55, ba, -Math.cos(ba) * 0.55);
          dummy.scale.set(0.11 * s, 1.9 * s, 0.11 * s);
          dummy.updateMatrix();
          trunkBranchRef.current.setMatrixAt(tbIdx++, dummy.matrix);
        }
      }

      // 6 Layered Organic Irregular Leaf Clusters (flattened ellipsoid clouds, NOT spheres!)
      if (foliageRef.current) {
        const offsets: Array<[number, number, number, number, number, number]> = [
          [0, 4.4, 0, 1.85, 1.05, 1.75],
          [1.25, 3.9, 0.75, 1.45, 0.88, 1.35],
          [-1.2, 4.05, 0.65, 1.5, 0.92, 1.4],
          [0.35, 3.85, -1.25, 1.4, 0.85, 1.45],
          [-0.75, 4.85, -0.55, 1.3, 0.82, 1.25],
          [0.85, 4.75, 0.25, 1.2, 0.78, 1.25],
        ];
        offsets.forEach(([ox, oy, oz, sx, sy, sz], oi) => {
          const cosR = Math.cos(t.rotY);
          const sinR = Math.sin(t.rotY);
          const rx = ox * cosR - oz * sinR;
          const rz = ox * sinR + oz * cosR;
          dummy.position.set(t.x + rx * s, baseY + oy * s, t.z + rz * s);
          dummy.rotation.set(0.12 * oi, t.rotY + oi * 0.9, -0.08 * oi);
          dummy.scale.set(sx * s, sy * s, sz * s);
          dummy.updateMatrix();
          foliageRef.current!.setMatrixAt(folIdx, dummy.matrix);
          color.set(LEAF_PALETTE[(ti + oi) % LEAF_PALETTE.length]);
          foliageRef.current!.setColorAt(folIdx, color);
          folIdx++;
        });
      }
    });

    // Small balcony planter shrubs
    smallPlanters.forEach(([px, py, pz], si) => {
      if (planterRef.current) {
        dummy.position.set(px, py + 0.24, pz);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1.15, 0.48, 0.85);
        dummy.updateMatrix();
        planterRef.current.setMatrixAt(plIdx++, dummy.matrix);
      }
      if (foliageRef.current) {
        for (let k = 0; k < 2; k++) {
          dummy.position.set(px + (k === 0 ? -0.25 : 0.25), py + 0.68, pz);
          dummy.rotation.set(0, si + k, 0);
          dummy.scale.set(0.55, 0.36, 0.48);
          dummy.updateMatrix();
          foliageRef.current.setMatrixAt(folIdx, dummy.matrix);
          color.set(LEAF_PALETTE[(si + k + 2) % LEAF_PALETTE.length]);
          foliageRef.current.setColorAt(folIdx, color);
          folIdx++;
        }
      }
    });

    // Exterior benches
    if (benchRef.current) {
      benches.forEach((b, bi) => {
        dummy.position.set(...b.pos);
        dummy.rotation.set(0, b.rotY, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        benchRef.current!.setMatrixAt(bi, dummy.matrix);
      });
      benchRef.current.count = benches.length;
      benchRef.current.instanceMatrix.needsUpdate = true;
    }

    // Distant campus skyline
    if (skylineRef.current) {
      skyline.forEach((b, bi) => {
        dummy.position.set(...b.pos);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(...b.size);
        dummy.updateMatrix();
        skylineRef.current!.setMatrixAt(bi, dummy.matrix);
        color.set(isNight ? "#162236" : b.shade);
        skylineRef.current!.setColorAt(bi, color);
      });
      skylineRef.current.count = skyline.length;
      skylineRef.current.instanceMatrix.needsUpdate = true;
      if (skylineRef.current.instanceColor) skylineRef.current.instanceColor.needsUpdate = true;
    }

    if (trunkBranchRef.current) {
      trunkBranchRef.current.count = tbIdx;
      trunkBranchRef.current.instanceMatrix.needsUpdate = true;
    }
    if (foliageRef.current) {
      foliageRef.current.count = folIdx;
      foliageRef.current.instanceMatrix.needsUpdate = true;
      if (foliageRef.current.instanceColor) foliageRef.current.instanceColor.needsUpdate = true;
    }
    if (planterRef.current) {
      planterRef.current.count = plIdx;
      planterRef.current.instanceMatrix.needsUpdate = true;
    }
  }, [trees, smallPlanters, benches, skyline, isNight]);

  return (
    <group>
      {/* Multi-Branch Tree Trunks & Limbs (1 draw call) */}
      <instancedMesh ref={trunkBranchRef} args={[undefined, undefined, maxTrunkSegments]} castShadow={castShadow}>
        <cylinderGeometry args={[0.72, 1.0, 1.0, 7]} />
        <meshStandardMaterial color="#684d35" roughness={0.92} />
      </instancedMesh>

      {/* Layered Organic Irregular Foliage Clouds (1 draw call) */}
      <instancedMesh ref={foliageRef} args={[undefined, undefined, maxFoliageClusters]} castShadow={castShadow}>
        <icosahedronGeometry args={[1.0, 1]} />
        <meshStandardMaterial roughness={0.86} metalness={0.02} />
      </instancedMesh>

      {/* Architectural Limestone Planter Boxes (1 draw call) */}
      <instancedMesh ref={planterRef} args={[undefined, undefined, maxPlanters]}>
        <boxGeometry args={[1.0, 1.0, 1.0]} />
        <meshStandardMaterial color="#ede8df" roughness={0.72} />
      </instancedMesh>

      {/* Exterior Warm-Oak & Limestone Seating Benches (1 draw call) */}
      <instancedMesh ref={benchRef} args={[undefined, undefined, benches.length]}>
        <boxGeometry args={[3.2, 0.48, 0.72]} />
        <meshStandardMaterial color="#c69564" roughness={0.62} />
      </instancedMesh>

      {/* Distant Modern Campus Skyline (1 draw call) */}
      <instancedMesh ref={skylineRef} args={[undefined, undefined, skyline.length]}>
        <boxGeometry args={[1.0, 1.0, 1.0]} />
        <meshStandardMaterial roughness={0.58} metalness={0.14} />
      </instancedMesh>
    </group>
  );
}
