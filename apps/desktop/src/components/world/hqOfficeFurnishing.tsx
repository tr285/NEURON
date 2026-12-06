import { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import type { CompanyEmployee } from "../../lib/api";
import { computeWorkstationTransform, HQ_FLOOR_HEIGHT } from "./hqGeometry";

export interface HQOfficeFurnishingProps {
  employees: CompanyEmployee[];
  selectedEmployeeId: string | null;
  castShadow: boolean;
  onSelectEmployee: (emp: CompanyEmployee) => void;
}

const SKIN_TONES = ["#e8c3a8", "#d7a17d", "#c68b63", "#f1cbb1", "#9f6642", "#deb090"];
const HAIR_COLORS = ["#1b1a1e", "#2d1f16", "#442c1c", "#5b422d", "#242933", "#646973"];
const JACKET_COLORS = [
  "#1f2b3e", // tailored navy
  "#2f3640", // charcoal blazer
  "#3b4a5a", // slate blue
  "#6e5a49", // warm taupe
  "#2a3f3a", // deep sage
  "#4c3540", // muted burgundy
  "#d6cfc7", // warm cream blazer
  "#273142", // midnight ink
];
const TROUSER_COLORS = ["#1b2029", "#252b36", "#31363f", "#2c2824"];

const STATUS_INDICATOR: Record<string, string> = {
  working: "#48DDF5",
  executing: "#48DDF5",
  thinking: "#3987FF",
  communicating: "#38bdf8",
  idle: "#55D69E",
  waiting_approval: "#F2A65A",
  blocked: "#F2A65A",
  failed: "#FF5C69",
  paused: "#94a3b8",
  offline: "#64748b",
};

/**
 * GPU-Instanced Realistic Office Interiors & 120 Human-Like Employees across All 11 Floors:
 * - 120 oak-top desks + brushed-aluminum legs + ergonomic chairs + curved monitors
 * - 120 articulated multi-part human figures (trousers/legs, tailored business torso, left/right arms,
 *   natural skin head, hairstyle crown) seated at desks or standing in collaboration posture
 * - Glass conference rooms with oval meeting tables on Floors 1–10
 * - Multi-level curved balcony planters & indoor greenery
 */
export function HQOfficeFurnishing({
  employees,
  selectedEmployeeId,
  castShadow,
  onSelectEmployee,
}: HQOfficeFurnishingProps) {
  // Furniture instanced refs
  const deskTopRef = useRef<THREE.InstancedMesh>(null);
  const chairSeatRef = useRef<THREE.InstancedMesh>(null);
  const chairBackRef = useRef<THREE.InstancedMesh>(null);
  const monitorRef = useRef<THREE.InstancedMesh>(null);

  // Articulated human employee instanced refs
  const legsRef = useRef<THREE.InstancedMesh>(null);
  const torsoRef = useRef<THREE.InstancedMesh>(null);
  const leftArmRef = useRef<THREE.InstancedMesh>(null);
  const rightArmRef = useRef<THREE.InstancedMesh>(null);
  const headRef = useRef<THREE.InstancedMesh>(null);
  const hairRef = useRef<THREE.InstancedMesh>(null);
  const statusRingRef = useRef<THREE.InstancedMesh>(null);

  // Compute deterministic workstation transforms for all 120 real employees
  const placements = useMemo(() => {
    const byFloor = new Map<number, CompanyEmployee[]>();
    for (const emp of employees) {
      const fl = Number(emp.floor_number ?? 0);
      const list = byFloor.get(fl) ?? [];
      list.push(emp);
      byFloor.set(fl, list);
    }

    const out: Array<{
      emp: CompanyEmployee;
      x: number;
      y: number;
      z: number;
      yaw: number;
      seated: boolean;
      statusColor: string;
    }> = [];

    for (const [fl, list] of byFloor.entries()) {
      list.forEach((emp, idx) => {
        const tf = computeWorkstationTransform(fl, idx, list.length);
        const statusKey = emp.is_paused ? "paused" : (emp.status || "idle").toLowerCase();
        // ~75% seated at desks, ~25% standing/collaborating for natural office life
        const seated = idx % 4 !== 3;
        out.push({
          emp,
          ...tf,
          seated,
          statusColor: STATUS_INDICATOR[statusKey] ?? "#55D69E",
        });
      });
    }
    return out;
  }, [employees]);

  // Conference room locations on Floors 1..10 (2 glass meeting rooms per floor on East & West wings)
  const conferenceRooms = useMemo(() => {
    const rooms: Array<{ pos: [number, number, number]; rotY: number; floor: number }> = [];
    for (let fl = 1; fl <= 10; fl++) {
      const y = fl * HQ_FLOOR_HEIGHT + 0.48;
      const side = fl % 2 === 0 ? 1 : -1;
      rooms.push({ pos: [side * 20.5, y, 0], rotY: side > 0 ? Math.PI / 2 : -Math.PI / 2, floor: fl });
    }
    return rooms;
  }, []);

  // Multi-level indoor balcony planters around the atrium on every floor
  const balconyPlanters = useMemo(() => {
    const out: Array<[number, number, number]> = [];
    for (let fl = 1; fl <= 10; fl++) {
      const y = fl * HQ_FLOOR_HEIGHT + 0.48;
      for (let k = 0; k < 4; k++) {
        const a = (k / 4) * Math.PI * 2 + fl * 0.52;
        out.push([Math.cos(a) * 14.3, y, Math.sin(a) * 10.4]);
      }
    }
    return out;
  }, []);

  useEffect(() => {
    const count = placements.length;
    if (count === 0) return;

    const dummy = new THREE.Object3D();
    const color = new THREE.Color();
    const forward = new THREE.Vector3();
    const right = new THREE.Vector3();

    placements.forEach((p, idx) => {
      const isSelected = p.emp.id === selectedEmployeeId;
      const sinY = Math.sin(p.yaw);
      const cosY = Math.cos(p.yaw);
      forward.set(sinY, 0, cosY);
      right.set(cosY, 0, -sinY);

      // 1. Oak-top Desk positioned slightly in front of employee
      const deskX = p.x + forward.x * 0.72;
      const deskZ = p.z + forward.z * 0.72;
      if (deskTopRef.current) {
        dummy.position.set(deskX, p.y + 0.74, deskZ);
        dummy.rotation.set(0, p.yaw, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        deskTopRef.current.setMatrixAt(idx, dummy.matrix);
      }

      // 2. Curved Monitor on Desk
      if (monitorRef.current) {
        dummy.position.set(deskX + forward.x * 0.16, p.y + 1.06, deskZ + forward.z * 0.16);
        dummy.rotation.set(0, p.yaw, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        monitorRef.current.setMatrixAt(idx, dummy.matrix);
        const isActive = p.emp.status === "working" || p.emp.status === "running" || isSelected;
        color.set(isActive ? "#7ce3ff" : "#3b5675");
        monitorRef.current.setColorAt(idx, color);
      }

      // 3. Ergonomic Office Chair (seat + backrest)
      if (chairSeatRef.current && chairBackRef.current) {
        dummy.position.set(p.x - forward.x * 0.08, p.y + 0.45, p.z - forward.z * 0.08);
        dummy.rotation.set(0, p.yaw, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        chairSeatRef.current.setMatrixAt(idx, dummy.matrix);

        dummy.position.set(p.x - forward.x * 0.34, p.y + 0.78, p.z - forward.z * 0.34);
        dummy.rotation.set(-0.08, p.yaw, 0);
        dummy.updateMatrix();
        chairBackRef.current.setMatrixAt(idx, dummy.matrix);
      }

      // 4. Articulated Multi-Part Human Character
      const heightScale = 0.94 + ((idx * 17) % 13) * 0.011; // natural 1.62m–1.86m variation
      const hipY = p.seated ? p.y + 0.56 : p.y + 0.86 * heightScale;
      const personX = p.seated ? p.x : p.x - forward.x * 0.55;
      const personZ = p.seated ? p.z : p.z - forward.z * 0.55;

      // Trousers / lower body
      if (legsRef.current) {
        dummy.position.set(personX, p.seated ? p.y + 0.36 : p.y + 0.44 * heightScale, personZ);
        dummy.rotation.set(p.seated ? 0.55 : 0, p.yaw, 0);
        dummy.scale.set(1, p.seated ? 0.62 : heightScale, 1);
        dummy.updateMatrix();
        legsRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(TROUSER_COLORS[idx % TROUSER_COLORS.length]);
        legsRef.current.setColorAt(idx, color);
      }

      // Tailored Jacket / Torso
      if (torsoRef.current) {
        dummy.position.set(personX, hipY + 0.32 * heightScale, personZ);
        dummy.rotation.set(0, p.yaw, 0);
        dummy.scale.set(isSelected ? 1.12 : 1, heightScale, isSelected ? 1.12 : 1);
        dummy.updateMatrix();
        torsoRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(isSelected ? "#48DDF5" : JACKET_COLORS[idx % JACKET_COLORS.length]);
        torsoRef.current.setColorAt(idx, color);
      }

      // Left & Right Arms (typing forward if seated, relaxed at sides if standing)
      const armY = hipY + 0.31 * heightScale;
      const armPitch = p.seated ? -0.95 : 0.08;
      const armOffsetFwd = p.seated ? 0.16 : 0.0;
      if (leftArmRef.current && rightArmRef.current) {
        dummy.position.set(
          personX - right.x * 0.25 + forward.x * armOffsetFwd,
          armY,
          personZ - right.z * 0.25 + forward.z * armOffsetFwd
        );
        dummy.rotation.set(armPitch, p.yaw, 0.12);
        dummy.scale.set(1, heightScale, 1);
        dummy.updateMatrix();
        leftArmRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(JACKET_COLORS[idx % JACKET_COLORS.length]);
        leftArmRef.current.setColorAt(idx, color);

        dummy.position.set(
          personX + right.x * 0.25 + forward.x * armOffsetFwd,
          armY,
          personZ + right.z * 0.25 + forward.z * armOffsetFwd
        );
        dummy.rotation.set(armPitch, p.yaw, -0.12);
        dummy.updateMatrix();
        rightArmRef.current.setMatrixAt(idx, dummy.matrix);
        rightArmRef.current.setColorAt(idx, color);
      }

      // Human Head
      const headY = hipY + 0.72 * heightScale;
      if (headRef.current) {
        dummy.position.set(personX, headY, personZ);
        dummy.rotation.set(0, p.yaw, 0);
        dummy.scale.set(1, 1.06, 0.96);
        dummy.updateMatrix();
        headRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(SKIN_TONES[idx % SKIN_TONES.length]);
        headRef.current.setColorAt(idx, color);
      }

      // Hairstyle Crown
      if (hairRef.current) {
        dummy.position.set(personX - forward.x * 0.02, headY + 0.07, personZ - forward.z * 0.02);
        dummy.rotation.set(0, p.yaw, 0);
        dummy.scale.set(1.06, 0.78, 1.06);
        dummy.updateMatrix();
        hairRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(HAIR_COLORS[idx % HAIR_COLORS.length]);
        hairRef.current.setColorAt(idx, color);
      }

      // Subtle Ground Presence Ring (only brightly accented when selected or actively working)
      if (statusRingRef.current) {
        dummy.position.set(personX, p.y + 0.025, personZ);
        dummy.rotation.set(-Math.PI / 2, 0, 0);
        dummy.scale.set(isSelected ? 1.55 : 0.85, isSelected ? 1.55 : 0.85, 1);
        dummy.updateMatrix();
        statusRingRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(isSelected ? "#48DDF5" : p.statusColor);
        statusRingRef.current.setColorAt(idx, color);
      }
    });

    const refs = [
      deskTopRef.current,
      chairSeatRef.current,
      chairBackRef.current,
      monitorRef.current,
      legsRef.current,
      torsoRef.current,
      leftArmRef.current,
      rightArmRef.current,
      headRef.current,
      hairRef.current,
      statusRingRef.current,
    ];
    for (const m of refs) {
      if (!m) continue;
      m.count = count;
      m.instanceMatrix.needsUpdate = true;
      if (m.instanceColor) m.instanceColor.needsUpdate = true;
    }
  }, [placements, selectedEmployeeId]);

  const maxCount = Math.max(placements.length, 1);

  const handleEmployeeClick = (e: { stopPropagation: () => void; instanceId?: number }) => {
    e.stopPropagation();
    if (typeof e.instanceId === "number" && placements[e.instanceId]) {
      onSelectEmployee(placements[e.instanceId].emp);
    }
  };

  return (
    <group>
      {/* 120 Oak-Top Workstations */}
      <instancedMesh ref={deskTopRef} args={[undefined, undefined, maxCount]} castShadow={castShadow} receiveShadow={castShadow}>
        <boxGeometry args={[1.65, 0.07, 0.82]} />
        <meshStandardMaterial color="#c99b6d" roughness={0.52} metalness={0.05} />
      </instancedMesh>

      {/* 120 Ultrawide Displays */}
      <instancedMesh ref={monitorRef} args={[undefined, undefined, maxCount]}>
        <boxGeometry args={[0.92, 0.42, 0.04]} />
        <meshStandardMaterial roughness={0.2} metalness={0.4} emissive="#1d4ed8" emissiveIntensity={0.35} />
      </instancedMesh>

      {/* 120 Ergonomic Chairs */}
      <instancedMesh ref={chairSeatRef} args={[undefined, undefined, maxCount]}>
        <boxGeometry args={[0.52, 0.08, 0.5]} />
        <meshStandardMaterial color="#27303f" roughness={0.75} />
      </instancedMesh>
      <instancedMesh ref={chairBackRef} args={[undefined, undefined, maxCount]}>
        <boxGeometry args={[0.48, 0.58, 0.07]} />
        <meshStandardMaterial color="#333e50" roughness={0.72} />
      </instancedMesh>

      {/* 120 Articulated Multi-Part Human Employees */}
      <instancedMesh ref={legsRef} args={[undefined, undefined, maxCount]} onClick={handleEmployeeClick}>
        <boxGeometry args={[0.34, 0.82, 0.24]} />
        <meshStandardMaterial roughness={0.78} metalness={0.04} />
      </instancedMesh>
      <instancedMesh ref={torsoRef} args={[undefined, undefined, maxCount]} castShadow={castShadow} onClick={handleEmployeeClick}>
        <boxGeometry args={[0.42, 0.58, 0.24]} />
        <meshStandardMaterial roughness={0.62} metalness={0.06} />
      </instancedMesh>
      <instancedMesh ref={leftArmRef} args={[undefined, undefined, maxCount]} onClick={handleEmployeeClick}>
        <capsuleGeometry args={[0.065, 0.42, 4, 8]} />
        <meshStandardMaterial roughness={0.64} metalness={0.05} />
      </instancedMesh>
      <instancedMesh ref={rightArmRef} args={[undefined, undefined, maxCount]} onClick={handleEmployeeClick}>
        <capsuleGeometry args={[0.065, 0.42, 4, 8]} />
        <meshStandardMaterial roughness={0.64} metalness={0.05} />
      </instancedMesh>
      <instancedMesh ref={headRef} args={[undefined, undefined, maxCount]} castShadow={castShadow} onClick={handleEmployeeClick}>
        <sphereGeometry args={[0.145, 12, 12]} />
        <meshStandardMaterial roughness={0.52} metalness={0.02} />
      </instancedMesh>
      <instancedMesh ref={hairRef} args={[undefined, undefined, maxCount]} onClick={handleEmployeeClick}>
        <sphereGeometry args={[0.15, 10, 10]} />
        <meshStandardMaterial roughness={0.85} metalness={0.04} />
      </instancedMesh>
      <instancedMesh ref={statusRingRef} args={[undefined, undefined, maxCount]}>
        <ringGeometry args={[0.38, 0.46, 16]} />
        <meshBasicMaterial transparent opacity={0.55} side={THREE.DoubleSide} />
      </instancedMesh>

      {/* Glass Conference Rooms & Executive Meeting Tables on Floors 1–10 */}
      {conferenceRooms.map((room) => (
        <group key={`conf-${room.floor}`} position={room.pos} rotation={[0, room.rotY, 0]}>
          {/* Glass Enclosure Partition */}
          <mesh position={[0, 1.75, 0]}>
            <boxGeometry args={[6.4, 3.5, 4.4]} />
            <meshPhysicalMaterial
              color="#dff2ff"
              transparent
              opacity={0.18}
              roughness={0.08}
              metalness={0.1}
              depthWrite={false}
            />
          </mesh>
          {/* Oval Natural Wood Conference Table */}
          <mesh position={[0, 0.76, 0]} scale={[1.4, 1, 0.72]}>
            <cylinderGeometry args={[1.6, 1.6, 0.08, 24]} />
            <meshStandardMaterial color="#b98757" roughness={0.45} metalness={0.06} />
          </mesh>
          <mesh position={[0, 0.38, 0]}>
            <cylinderGeometry args={[0.35, 0.55, 0.72, 12]} />
            <meshStandardMaterial color="#cbd5e1" roughness={0.3} metalness={0.7} />
          </mesh>
        </group>
      ))}

      {/* Multi-Level Curved Balcony Planters & Indoor Greenery */}
      {balconyPlanters.map(([px, py, pz], idx) => (
        <group key={`bp-${idx}`} position={[px, py, pz]}>
          <mesh position={[0, 0.24, 0]}>
            <cylinderGeometry args={[0.55, 0.45, 0.48, 12]} />
            <meshStandardMaterial color="#f1ede6" roughness={0.65} />
          </mesh>
          <mesh position={[0, 0.85, 0]}>
            <dodecahedronGeometry args={[0.58, 1]} />
            <meshStandardMaterial color={idx % 2 === 0 ? "#3f8d58" : "#4ea168"} roughness={0.85} />
          </mesh>
        </group>
      ))}
    </group>
  );
}
