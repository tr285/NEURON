import { useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import { Line } from "@react-three/drei";
import * as THREE from "three";
import type { DigitalTwinEdge, DigitalTwinNode } from "../../lib/types";

interface NeuralCore3DProps {
  activeRegion: string;
  quality: "low" | "balanced" | "high";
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

  const hasTwinData = graphNodes.length > 0;
  const fallbackCount = quality === "low" ? 24 : quality === "balanced" ? 48 : 72;

  const layout = useMemo(() => {
    if (hasTwinData) {
      const posMap = new Map<string, [number, number, number]>();
      const goldenAngle = Math.PI * (3 - Math.sqrt(5));
      const total = graphNodes.length;

      const positioned = graphNodes.map((n, i) => {
        // Spatial clustering by level (Level 1 center, outer shells for Levels 2-4)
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
        return { node: n, pos };
      });

      const edgeSegs: Array<[[number, number, number], [number, number, number], string]> = [];
      for (const e of graphEdges) {
        const s = posMap.get(e.source_entity_id);
        const t = posMap.get(e.target_entity_id);
        if (s && t) {
          edgeSegs.push([s, t, "#22d3ee"]);
        }
      }
      return { positioned, edgeSegs };
    }

    // Fallback region nodes when Digital Twin has not yet been synced
    const regionKeys = Object.keys(REGION_COLORS);
    const goldenAngle = Math.PI * (3 - Math.sqrt(5));
    const pts: Array<{ pos: [number, number, number]; region: string }> = [];
    for (let i = 0; i < fallbackCount; i++) {
      const y = 1 - (i / Math.max(1, fallbackCount - 1)) * 2;
      const r = Math.sqrt(Math.max(0, 1 - y * y));
      const theta = goldenAngle * i;
      pts.push({
        pos: [Math.cos(theta) * r * 2.1, y * 1.35 + 2.8, Math.sin(theta) * r * 1.6],
        region: regionKeys[i % regionKeys.length],
      });
    }
    const segs: Array<[[number, number, number], [number, number, number], string]> = [];
    for (let i = 0; i < pts.length; i++) {
      segs.push([pts[i].pos, pts[(i + 3) % pts.length].pos, "#22d3ee"]);
    }
    return {
      positioned: pts.map((p, idx) => ({
        node: null as DigitalTwinNode | null,
        pos: p.pos,
        region: p.region,
        idx,
      })),
      edgeSegs: segs,
    };
  }, [hasTwinData, graphNodes, graphEdges, fallbackCount]);

  useFrame((_, delta) => {
    if (paused) return;
    const step = delta * speed;
    if (groupRef.current) {
      groupRef.current.rotation.y += step * (hasTwinData ? 0.08 : 0.22);
    }
    if (ringRef.current) {
      ringRef.current.rotation.z += step * 0.4;
    }
  });

  const activeColor = REGION_COLORS[activeRegion] ?? "#22d3ee";

  return (
    <group position={[0, 0, 0]}>
      {/* Core Pedestal */}
      <mesh position={[0, 0.25, 0]} receiveShadow>
        <cylinderGeometry args={[3.2, 3.8, 0.5, 24]} />
        <meshStandardMaterial color="#111827" metalness={0.7} roughness={0.3} />
      </mesh>
      <mesh ref={ringRef} position={[0, 0.55, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[2.6, 2.85, 48]} />
        <meshBasicMaterial color={activeColor} transparent opacity={0.65} side={THREE.DoubleSide} />
      </mesh>

      {/* Interactive 3D Neural Knowledge & System Graph */}
      <group ref={groupRef}>
        {layout.edgeSegs.map((seg, idx) => (
          <Line
            key={idx}
            points={[seg[0], seg[1]]}
            color={seg[2]}
            lineWidth={1}
            transparent
            opacity={0.32}
          />
        ))}
        {layout.positioned.map((item, idx) => {
          const twinNode = item.node;
          const isSelected = twinNode ? twinNode.id === selectedNodeId : false;
          const col = twinNode
            ? ENTITY_COLORS[twinNode.entity_type] ?? "#22d3ee"
            : REGION_COLORS[(item as { region?: string }).region ?? "neural_core"] ?? "#22d3ee";
          const radius = twinNode
            ? isSelected
              ? 0.2
              : twinNode.level === 1
              ? 0.16
              : 0.11
            : 0.09;

          return (
            <mesh
              key={twinNode ? twinNode.id : idx}
              position={item.pos}
              onClick={(e) => {
                if (twinNode && onSelectNode) {
                  e.stopPropagation();
                  onSelectNode(twinNode);
                }
              }}
            >
              <sphereGeometry args={[radius, 12, 12]} />
              <meshStandardMaterial
                color={col}
                emissive={col}
                emissiveIntensity={isSelected ? 2.2 : 0.75}
                roughness={0.2}
              />
            </mesh>
          );
        })}
      </group>
    </group>
  );
}
