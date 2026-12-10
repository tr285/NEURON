import { useState, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";
import type { CompanyEmployee } from "../../lib/api";
import { NEURON_COLORS } from "../../lib/neuronTheme";
import {
  deriveEmployeeStatus,
  EmployeeStatus,
  STATUS_ACCENTS,
  isExecutingStatus,
} from "../../lib/employeeStatus";

const nodeColorFor = (status: EmployeeStatus): string => {
  const accent = STATUS_ACCENTS[status];
  return accent ?? NEURON_COLORS.cyan;
};


export function NeuralEmployeeNode({
  employee,
  active,
  position,
  onSelect,
  reducedMotion = false,
}: {
  employee: CompanyEmployee;
  active: boolean;
  position: [number, number, number];
  onSelect: (emp: CompanyEmployee) => void;
  reducedMotion?: boolean;
}) {
  const [hovered, setHovered] = useState(false);
  const meshRef = useRef<THREE.Mesh | null>(null);

  const status = deriveEmployeeStatus(
    employee.status,
    employee.current_task_id,
    employee.is_paused,
  );
  const nodeColor = nodeColorFor(status);
  const isActive = isExecutingStatus(status);

  useFrame((state) => {
    if (reducedMotion) return;
    const t = state.clock.elapsedTime;
    if (!meshRef.current) return;
    const float = Math.sin(t * 1.5 + position[0]) * 0.06;
    meshRef.current.position.y = position[1] + float;
    const p = isActive || hovered ? 1 + Math.sin(t * 4) * 0.08 : 1;
    meshRef.current.scale.set(p, p, p);
  });

  return (
    <mesh
      ref={meshRef}
      position={position}
      onPointerEnter={() => setHovered(true)}
      onPointerLeave={() => setHovered(false)}
      onClick={(e) => {
        e.stopPropagation();
        onSelect(employee);
      }}
    >
      <octahedronGeometry args={[active || hovered ? 0.45 : 0.32, 0]} />
      <meshStandardMaterial
        color={nodeColor}
        emissive={nodeColor}
        emissiveIntensity={isActive || hovered ? 2.0 : 0.9}
        transparent
        opacity={0.95}
      />
      <ringGeometry args={[active || hovered ? 0.62 : 0.48, active || hovered ? 0.72 : 0.58, 32]} />
      <meshBasicMaterial
        color={nodeColor}
        transparent
        opacity={isActive || hovered ? 0.6 : 0.25}
        side={THREE.DoubleSide}
      />
    </mesh>
  );
}
