import { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import type { CompanyEmployee } from "../../lib/api";
import { computeWingWorkstation, HQ_FLOOR_HEIGHT } from "./hqGeometry";

export interface HQOfficeFurnishingProps {
  employees: CompanyEmployee[];
  selectedEmployeeId: string | null;
  castShadow: boolean;
  onSelectEmployee: (emp: CompanyEmployee) => void;
}

const SKIN_TONES = ["#ecc7ab", "#daa480", "#c48860", "#f3ceb5", "#9d633e", "#e0b393"];
const HAIR_COLORS = ["#1a191d", "#2d1f16", "#462d1c", "#5e432c", "#232832", "#696e78"];
const JACKET_COLORS = [
  "#1e2c42", // tailored navy
  "#2e3540", // charcoal suit
  "#3b4d61", // slate blazer
  "#76604d", // warm camel/taupe
  "#28423c", // deep forest
  "#523542", // muted burgundy
  "#dcd4cb", // cream blazer
  "#242f44", // midnight blue
];
const TROUSER_COLORS = ["#191e27", "#232934", "#2e343e", "#2b2622"];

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
 * Structured Architectural Office Interiors & 120 Properly Scaled Human Employees
 * arranged cleanly inside the West Wing, East Wing, and North Spine of Floors 0–10.
 */
export function HQOfficeFurnishing({
  employees,
  selectedEmployeeId,
  castShadow,
  onSelectEmployee,
}: HQOfficeFurnishingProps) {
  // Conference room & storage instanced refs (replaces 40+ individual meshes!)
  const confGlassRef = useRef<THREE.InstancedMesh>(null);
  const confTableRef = useRef<THREE.InstancedMesh>(null);
  const keyboardRef = useRef<THREE.InstancedMesh>(null);
  const credenzaRef = useRef<THREE.InstancedMesh>(null);
  // Furniture instanced refs
  const deskTopRef = useRef<THREE.InstancedMesh>(null);
  const deskLegsRef = useRef<THREE.InstancedMesh>(null);
  const chairSeatRef = useRef<THREE.InstancedMesh>(null);
  const chairBackRef = useRef<THREE.InstancedMesh>(null);
  const monitorRef = useRef<THREE.InstancedMesh>(null);

  // Articulated human employee instanced refs (separate left/right legs, torso, arms, head, hair)
  const leftLegRef = useRef<THREE.InstancedMesh>(null);
  const rightLegRef = useRef<THREE.InstancedMesh>(null);
  const torsoRef = useRef<THREE.InstancedMesh>(null);
  const leftArmRef = useRef<THREE.InstancedMesh>(null);
  const rightArmRef = useRef<THREE.InstancedMesh>(null);
  const headRef = useRef<THREE.InstancedMesh>(null);
  const hairRef = useRef<THREE.InstancedMesh>(null);
  const statusRingRef = useRef<THREE.InstancedMesh>(null);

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
        const tf = computeWingWorkstation(fl, idx, list.length);
        const statusKey = emp.is_paused ? "paused" : (emp.status || "idle").toLowerCase();
        const seated = idx % 4 !== 3;
        out.push({
          emp,
          x: tf.x,
          y: tf.y,
          z: tf.z,
          yaw: tf.yaw,
          seated,
          statusColor: STATUS_INDICATOR[statusKey] ?? "#55D69E",
        });
      });
    }
    return out;
  }, [employees]);

  // Conference rooms & credenzas placed cleanly in the outer wing bays on Floors 1..10
  const conferenceRooms = useMemo(() => {
    const rooms: Array<{ pos: [number, number, number]; floor: number }> = [];
    for (let fl = 1; fl <= 10; fl++) {
      const y = fl * HQ_FLOOR_HEIGHT + 0.28;
      const x = fl % 2 === 0 ? -25.5 : 25.5;
      rooms.push({ pos: [x, y, -11.5], floor: fl });
    }
    return rooms;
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

      // 1. Oak-top Desk + Brushed Steel Frame
      const deskX = p.x + forward.x * 0.84;
      const deskZ = p.z + forward.z * 0.84;
      if (deskTopRef.current && deskLegsRef.current) {
        dummy.position.set(deskX, p.y + 0.78, deskZ);
        dummy.rotation.set(0, p.yaw, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        deskTopRef.current.setMatrixAt(idx, dummy.matrix);

        dummy.position.set(deskX, p.y + 0.38, deskZ);
        dummy.updateMatrix();
        deskLegsRef.current.setMatrixAt(idx, dummy.matrix);
      }

      // 2. Curved Ultrawide Monitor + Keyboard
      if (monitorRef.current) {
        dummy.position.set(deskX + forward.x * 0.18, p.y + 1.14, deskZ + forward.z * 0.18);
        dummy.rotation.set(0, p.yaw, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        monitorRef.current.setMatrixAt(idx, dummy.matrix);
        const isActive = p.emp.status === "working" || p.emp.status === "running" || isSelected;
        color.set(isActive ? "#7ce3ff" : "#3b5675");
        monitorRef.current.setColorAt(idx, color);
      }
      if (keyboardRef.current) {
        dummy.position.set(deskX - forward.x * 0.14, p.y + 0.83, deskZ - forward.z * 0.14);
        dummy.rotation.set(0, p.yaw, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        keyboardRef.current.setMatrixAt(idx, dummy.matrix);
      }

      // 3. Ergonomic Office Chair
      if (chairSeatRef.current && chairBackRef.current) {
        dummy.position.set(p.x - forward.x * 0.1, p.y + 0.48, p.z - forward.z * 0.1);
        dummy.rotation.set(0, p.yaw, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        chairSeatRef.current.setMatrixAt(idx, dummy.matrix);

        dummy.position.set(p.x - forward.x * 0.38, p.y + 0.86, p.z - forward.z * 0.38);
        dummy.rotation.set(-0.08, p.yaw, 0);
        dummy.updateMatrix();
        chairBackRef.current.setMatrixAt(idx, dummy.matrix);
      }

      // 4. Properly Scaled Articulated Human Character (1.76m–1.92m visual presence)
      const s = 1.12 + ((idx * 17) % 11) * 0.014;
      const hipY = p.seated ? p.y + 0.62 : p.y + 0.94 * s;
      const px = p.seated ? p.x : p.x - forward.x * 0.6;
      const pz = p.seated ? p.z : p.z - forward.z * 0.6;
      const trouserColor = TROUSER_COLORS[idx % TROUSER_COLORS.length];
      const jacketColor = isSelected ? "#48DDF5" : JACKET_COLORS[idx % JACKET_COLORS.length];

      // Separate Left & Right Legs
      if (leftLegRef.current && rightLegRef.current) {
        const legY = p.seated ? p.y + 0.36 : p.y + 0.48 * s;
        const legPitch = p.seated ? 0.62 : 0;
        const legScaleY = p.seated ? 0.68 * s : s;

        dummy.position.set(px - right.x * 0.12, legY, pz - right.z * 0.12);
        dummy.rotation.set(legPitch, p.yaw, 0);
        dummy.scale.set(1, legScaleY, 1);
        dummy.updateMatrix();
        leftLegRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(trouserColor);
        leftLegRef.current.setColorAt(idx, color);

        dummy.position.set(px + right.x * 0.12, legY, pz + right.z * 0.12);
        dummy.updateMatrix();
        rightLegRef.current.setMatrixAt(idx, dummy.matrix);
        rightLegRef.current.setColorAt(idx, color);
      }

      // Tailored Torso / Business Jacket
      if (torsoRef.current) {
        dummy.position.set(px, hipY + 0.36 * s, pz);
        dummy.rotation.set(0, p.yaw, 0);
        dummy.scale.set(isSelected ? 1.12 : 1.04, s, isSelected ? 1.12 : 1.04);
        dummy.updateMatrix();
        torsoRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(jacketColor);
        torsoRef.current.setColorAt(idx, color);
      }

      // Left & Right Arms
      const armY = hipY + 0.34 * s;
      const armPitch = p.seated ? -0.92 : 0.08;
      const armFwd = p.seated ? 0.2 : 0.0;
      if (leftArmRef.current && rightArmRef.current) {
        dummy.position.set(px - right.x * 0.29 + forward.x * armFwd, armY, pz - right.z * 0.29 + forward.z * armFwd);
        dummy.rotation.set(armPitch, p.yaw, 0.1);
        dummy.scale.set(1, s, 1);
        dummy.updateMatrix();
        leftArmRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(jacketColor);
        leftArmRef.current.setColorAt(idx, color);

        dummy.position.set(px + right.x * 0.29 + forward.x * armFwd, armY, pz + right.z * 0.29 + forward.z * armFwd);
        dummy.rotation.set(armPitch, p.yaw, -0.1);
        dummy.updateMatrix();
        rightArmRef.current.setMatrixAt(idx, dummy.matrix);
        rightArmRef.current.setColorAt(idx, color);
      }

      // Human Head
      const headY = hipY + 0.8 * s;
      if (headRef.current) {
        dummy.position.set(px, headY, pz);
        dummy.rotation.set(0, p.yaw, 0);
        dummy.scale.set(s * 0.96, s * 1.04, s * 0.95);
        dummy.updateMatrix();
        headRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(SKIN_TONES[idx % SKIN_TONES.length]);
        headRef.current.setColorAt(idx, color);
      }

      // Hairstyle Crown
      if (hairRef.current) {
        dummy.position.set(px - forward.x * 0.02, headY + 0.08 * s, pz - forward.z * 0.02);
        dummy.rotation.set(0, p.yaw, 0);
        dummy.scale.set(s * 1.03, s * 0.78, s * 1.03);
        dummy.updateMatrix();
        hairRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(HAIR_COLORS[idx % HAIR_COLORS.length]);
        hairRef.current.setColorAt(idx, color);
      }

      // Subtle Floor Status Ring
      if (statusRingRef.current) {
        dummy.position.set(px, p.y + 0.03, pz);
        dummy.rotation.set(-Math.PI / 2, 0, 0);
        dummy.scale.set(isSelected ? 1.65 : 0.92, isSelected ? 1.65 : 0.92, 1);
        dummy.updateMatrix();
        statusRingRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(isSelected ? "#48DDF5" : p.statusColor);
        statusRingRef.current.setColorAt(idx, color);
      }
    });

    const refs = [
      deskTopRef.current,
      deskLegsRef.current,
      chairSeatRef.current,
      chairBackRef.current,
      monitorRef.current,
      keyboardRef.current,
      leftLegRef.current,
      rightLegRef.current,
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

    // Populate instanced conference rooms & storage credenzas
    conferenceRooms.forEach((room, ri) => {
      const [rx, ry, rz] = room.pos;
      if (confGlassRef.current) {
        dummy.position.set(rx, ry + 1.85, rz);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        confGlassRef.current.setMatrixAt(ri, dummy.matrix);
      }
      if (confTableRef.current) {
        dummy.position.set(rx, ry + 0.78, rz);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1.45, 1, 0.75);
        dummy.updateMatrix();
        confTableRef.current.setMatrixAt(ri, dummy.matrix);
      }
      if (credenzaRef.current) {
        dummy.position.set(rx, ry + 0.45, rz - 2.1);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        credenzaRef.current.setMatrixAt(ri, dummy.matrix);
      }
    });
    for (const m of [confGlassRef.current, confTableRef.current, credenzaRef.current]) {
      if (!m) continue;
      m.count = conferenceRooms.length;
      m.instanceMatrix.needsUpdate = true;
    }
  }, [placements, selectedEmployeeId, conferenceRooms]);

  const maxCount = Math.max(placements.length, 1);
  const handleEmployeeClick = (e: { stopPropagation: () => void; instanceId?: number }) => {
    e.stopPropagation();
    if (typeof e.instanceId === "number" && placements[e.instanceId]) {
      onSelectEmployee(placements[e.instanceId].emp);
    }
  };

  return (
    <group>
      {/* 120 Oak-Top Workstations & Brushed Steel Supports */}
      <instancedMesh ref={deskTopRef} args={[undefined, undefined, maxCount]} castShadow={castShadow} receiveShadow={castShadow}>
        <boxGeometry args={[1.85, 0.08, 0.9]} />
        <meshStandardMaterial color="#cca072" roughness={0.48} metalness={0.05} />
      </instancedMesh>
      <instancedMesh ref={deskLegsRef} args={[undefined, undefined, maxCount]}>
        <boxGeometry args={[1.7, 0.72, 0.75]} />
        <meshStandardMaterial color="#cbd5e1" roughness={0.35} metalness={0.65} wireframe />
      </instancedMesh>

      {/* 120 Ultrawide Displays */}
      <instancedMesh ref={monitorRef} args={[undefined, undefined, maxCount]}>
        <boxGeometry args={[1.05, 0.46, 0.05]} />
        <meshStandardMaterial roughness={0.18} metalness={0.42} emissive="#2563eb" emissiveIntensity={0.35} />
      </instancedMesh>

      {/* 120 Ergonomic Office Chairs */}
      <instancedMesh ref={chairSeatRef} args={[undefined, undefined, maxCount]}>
        <boxGeometry args={[0.58, 0.09, 0.56]} />
        <meshStandardMaterial color="#27303f" roughness={0.74} />
      </instancedMesh>
      <instancedMesh ref={chairBackRef} args={[undefined, undefined, maxCount]}>
        <boxGeometry args={[0.54, 0.66, 0.08]} />
        <meshStandardMaterial color="#333e50" roughness={0.7} />
      </instancedMesh>

      {/* 120 Properly Scaled Articulated Human Employees */}
      <instancedMesh ref={leftLegRef} args={[undefined, undefined, maxCount]} onClick={handleEmployeeClick}>
        <capsuleGeometry args={[0.09, 0.68, 4, 8]} />
        <meshStandardMaterial roughness={0.78} />
      </instancedMesh>
      <instancedMesh ref={rightLegRef} args={[undefined, undefined, maxCount]} onClick={handleEmployeeClick}>
        <capsuleGeometry args={[0.09, 0.68, 4, 8]} />
        <meshStandardMaterial roughness={0.78} />
      </instancedMesh>
      <instancedMesh ref={torsoRef} args={[undefined, undefined, maxCount]} castShadow={castShadow} onClick={handleEmployeeClick}>
        <boxGeometry args={[0.46, 0.62, 0.25]} />
        <meshStandardMaterial roughness={0.6} metalness={0.05} />
      </instancedMesh>
      <instancedMesh ref={leftArmRef} args={[undefined, undefined, maxCount]} onClick={handleEmployeeClick}>
        <capsuleGeometry args={[0.072, 0.46, 4, 8]} />
        <meshStandardMaterial roughness={0.62} />
      </instancedMesh>
      <instancedMesh ref={rightArmRef} args={[undefined, undefined, maxCount]} onClick={handleEmployeeClick}>
        <capsuleGeometry args={[0.072, 0.46, 4, 8]} />
        <meshStandardMaterial roughness={0.62} />
      </instancedMesh>
      <instancedMesh ref={headRef} args={[undefined, undefined, maxCount]} castShadow={castShadow} onClick={handleEmployeeClick}>
        <sphereGeometry args={[0.16, 12, 12]} />
        <meshStandardMaterial roughness={0.5} />
      </instancedMesh>
      <instancedMesh ref={hairRef} args={[undefined, undefined, maxCount]} onClick={handleEmployeeClick}>
        <sphereGeometry args={[0.165, 10, 10]} />
        <meshStandardMaterial roughness={0.84} />
      </instancedMesh>
      <instancedMesh ref={statusRingRef} args={[undefined, undefined, maxCount]}>
        <ringGeometry args={[0.42, 0.5, 16]} />
        <meshBasicMaterial transparent opacity={0.52} side={THREE.DoubleSide} />
      </instancedMesh>

      {/* 120 Keyboards */}
      <instancedMesh ref={keyboardRef} args={[undefined, undefined, maxCount]}>
        <boxGeometry args={[0.46, 0.025, 0.16]} />
        <meshStandardMaterial color="#1e293b" roughness={0.6} />
      </instancedMesh>

      {/* 10 Instanced Glass Conference Rooms, Oval Wood Tables & Credenzas (3 draw calls total!) */}
      <instancedMesh ref={confGlassRef} args={[undefined, undefined, conferenceRooms.length]}>
        <boxGeometry args={[7.2, 3.6, 5.0]} />
        <meshPhysicalMaterial
          color="#eef7fc"
          transparent
          opacity={0.16}
          roughness={0.05}
          metalness={0.1}
          depthWrite={false}
        />
      </instancedMesh>
      <instancedMesh ref={confTableRef} args={[undefined, undefined, conferenceRooms.length]}>
        <cylinderGeometry args={[1.7, 1.7, 0.08, 20]} />
        <meshStandardMaterial color="#c49262" roughness={0.44} />
      </instancedMesh>
      <instancedMesh ref={credenzaRef} args={[undefined, undefined, conferenceRooms.length]}>
        <boxGeometry args={[3.2, 0.86, 0.55]} />
        <meshStandardMaterial color="#e5e0d8" roughness={0.55} />
      </instancedMesh>
    </group>
  );
}
