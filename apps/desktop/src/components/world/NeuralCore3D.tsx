import { useEffect, useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";
import type { DigitalTwinEdge, DigitalTwinNode } from "../../lib/types";
import type { WorldQuality } from "./AgentCharacter3D";

interface NeuralCore3DProps {
  activeRegion: string;
  quality: WorldQuality;
  speed: number;
  paused: boolean;
  graphNodes?: DigitalTwinNode[];
  graphEdges?: DigitalTwinEdge[];
  selectedNodeId?: string | null;
  onSelectNode?: (node: DigitalTwinNode) => void;
}

const ENTITY_COLORS: Record<string, string> = {
  resource: "#22d3ee",
  project: "#38bdf8",
  directory: "#60a5fa",
  file: "#34d399",
  symbol: "#a78bfa",
  application: "#fbbf24",
  process: "#fb7185",
  service: "#818cf8",
  agent: "#2dd4bf",
  task: "#f59e0b",
  memory: "#f472b6",
  decision: "#10b981",
};

const REGION_COLORS: Record<string, string> = {
  neural_core: "#22d3ee",
  indexing: "#38bdf8",
  memory: "#f472b6",
  reasoning: "#34d399",
  collaboration: "#fbbf24",
  integration: "#818cf8",
  output: "#fb7185",
};

/**
 * Instanced 3D Neural Knowledge & Digital Twin Core:
 * Renders all graph nodes in 1 InstancedMesh draw call and all edges in 1 LineSegments draw call
 * (down from 140+ draw calls), saving massive GPU budget on Apple Silicon M1.
 */
export function NeuralCore3D({
  activeRegion,
  quality,
  speed,
  paused,
  graphNodes = [],
  graphEdges = [],
  selectedNodeId,
  onSelectNode,
}: NeuralCore3DProps) {
  const groupRef = useRef<THREE.Group>(null);
  const ringRef = useRef<THREE.Mesh>(null);
  const instNodesRef = useRef<THREE.InstancedMesh>(null);

  const hasTwinData = graphNodes.length > 0;
  const fallbackCount = quality === "low" ? 24 : quality === "medium" ? 42 : 64;

  const layout = useMemo(() => {
    if (hasTwinData) {
      const posMap = new Map<string, [number, number, number]>();
      const goldenAngle = Math.PI * (3 - Math.sqrt(5));
      const total = graphNodes.length;

      const positioned = graphNodes.map((n, i) => {
        const radius = 0.8 + (n.level - 1) * 0.72;
        const yNorm = 1 - (i / Math.max(1, total - 1)) * 2;
        const r = Math.sqrt(Math.max(0, 1 - yNorm * yNorm));
        const theta = goldenAngle * i;
        const pos: [number, number, number] = [
          Math.cos(theta) * r * radius,
          yNorm * 1.45 + 3.0,
          Math.sin(theta) * r * radius,
        ];
        posMap.set(n.id, pos);
        const col = ENTITY_COLORS[n.entity_type] ?? "#22d3ee";
        const scale = n.level === 1 ? 1.5 : 1.05;
        return { node: n as DigitalTwinNode | null, pos, col, scale };
      });

      const edgePositions: number[] = [];
      for (const e of graphEdges) {
        const s = posMap.get(e.source_entity_id);
        const t = posMap.get(e.target_entity_id);
        if (s && t) {
          edgePositions.push(s[0], s[1], s[2], t[0], t[1], t[2]);
        }
      }
      return { positioned, edgeFloat: new Float32Array(edgePositions) };
    }

    const regionKeys = Object.keys(REGION_COLORS);
    const goldenAngle = Math.PI * (3 - Math.sqrt(5));
    const positioned: Array<{
      node: DigitalTwinNode | null;
      pos: [number, number, number];
      col: string;
      scale: number;
    }> = [];
    for (let i = 0; i < fallbackCount; i++) {
      const y = 1 - (i / Math.max(1, fallbackCount - 1)) * 2;
      const r = Math.sqrt(Math.max(0, 1 - y * y));
      const theta = goldenAngle * i;
      const reg = regionKeys[i % regionKeys.length];
      positioned.push({
        node: null,
        pos: [Math.cos(theta) * r * 2.1, y * 1.35 + 2.8, Math.sin(theta) * r * 1.6],
        col: REGION_COLORS[reg] ?? "#22d3ee",
        scale: 0.9,
      });
    }
    const edgePositions: number[] = [];
    for (let i = 0; i < positioned.length; i++) {
      const a = positioned[i].pos;
      const b = positioned[(i + 3) % positioned.length].pos;
      edgePositions.push(a[0], a[1], a[2], b[0], b[1], b[2]);
    }
    return { positioned, edgeFloat: new Float32Array(edgePositions) };
  }, [hasTwinData, graphNodes, graphEdges, fallbackCount]);

  // Populate instanced nodes
  useEffect(() => {
    const mesh = instNodesRef.current;
    if (!mesh) return;
    const dummy = new THREE.Object3D();
    const color = new THREE.Color();
    layout.positioned.forEach((item, idx) => {
      dummy.position.set(...item.pos);
      const isSelected = item.node && item.node.id === selectedNodeId;
      const s = isSelected ? item.scale * 1.6 : item.scale;
      dummy.scale.set(s, s, s);
      dummy.updateMatrix();
      mesh.setMatrixAt(idx, dummy.matrix);
      color.set(item.col);
      mesh.setColorAt(idx, color);
    });
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  }, [layout, selectedNodeId]);

  const edgeGeom = useMemo(() => {
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(layout.edgeFloat, 3));
    return g;
  }, [layout.edgeFloat]);

  useEffect(() => {
    return () => {
      edgeGeom.dispose();
    };
  }, [edgeGeom]);

  useFrame((_, delta) => {
    if (paused) return;
    const step = Math.min(delta, 0.05) * speed;
    if (groupRef.current) {
      groupRef.current.rotation.y += step * (hasTwinData ? 0.08 : 0.18);
    }
    if (ringRef.current) {
      ringRef.current.rotation.z += step * 0.35;
    }
  });

  const activeColor = REGION_COLORS[activeRegion] ?? "#22d3ee";

  return (
    <group position={[0, 0, 0]}>
      {/* Core Pedestal */}
      <mesh position={[0, 0.25, 0]} receiveShadow castShadow={quality !== "low"}>
        <cylinderGeometry args={[3.2, 3.8, 0.5, 32]} />
        <meshStandardMaterial color="#111827" metalness={0.68} roughness={0.32} />
      </mesh>
      <mesh ref={ringRef} position={[0, 0.52, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[2.65, 2.82, 48]} />
        <meshBasicMaterial color={activeColor} transparent opacity={0.45} side={THREE.DoubleSide} />
      </mesh>

      {/* Instanced Graph Nodes & Batched Edges */}
      <group ref={groupRef}>
        <lineSegments geometry={edgeGeom}>
          <lineBasicMaterial color="#38bdf8" transparent opacity={0.28} />
        </lineSegments>
        <instancedMesh
          key={layout.positioned.length}
          ref={instNodesRef}
          args={[undefined, undefined, layout.positioned.length]}
          onClick={(e) => {
            if (typeof e.instanceId === "number" && onSelectNode) {
              const target = layout.positioned[e.instanceId]?.node;
              if (target) {
                e.stopPropagation();
                onSelectNode(target);
              }
            }
          }}
        >
          <sphereGeometry args={[0.1, 12, 12]} />
          <meshStandardMaterial roughness={0.25} metalness={0.2} emissive="#0f172a" />
        </instancedMesh>
      </group>
    </group>
  );
}
