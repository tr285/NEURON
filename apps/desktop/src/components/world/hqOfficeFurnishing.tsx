import { useEffect, useMemo, useRef } from "react";
import { Html } from "@react-three/drei";
import * as THREE from "three";
import type { ActiveCompanyMeeting, CompanyEmployee } from "../../lib/api";
import { computeMeetingSeat } from "./hqFloorNavigation";
import { computeWingWorkstation, HQ_FLOOR_HEIGHT } from "./hqGeometry";

export interface HQOfficeFurnishingProps {
  employees: CompanyEmployee[];
  activeMeetings: ActiveCompanyMeeting[];
  activeFloor: number;
  selectedEmployeeId: string | null;
  castShadow: boolean;
  onSelectFloor?: (floorNumber: number) => void;
}

/**
 * GPU-Instanced Professional Corporate Interiors:
 * - Department-specific workspaces with unique visual identity
 * - Executive offices (Floor 10): CEO, CTO, COO, CFO, CIO, CSO, CPO, CMO, CRO, Strategy Analyst
 * - Collaboration rooms with acoustic glass
 * - Research laboratories with specialized equipment
 * - Engineering workstations with multiple monitors
 * - Conference rooms with live wall screens
 * - Credenzas, task lamps, ergonomic chairs
 * - Ground floor security speed-gates & digital directory
 */
export function HQOfficeFurnishing({
  employees,
  activeMeetings,
  activeFloor,
  selectedEmployeeId,
  castShadow,
  onSelectFloor,
}: HQOfficeFurnishingProps) {
  const confGlassRef = useRef<THREE.InstancedMesh>(null);
  const confFrameRef = useRef<THREE.InstancedMesh>(null);
  const confTableRef = useRef<THREE.InstancedMesh>(null);
  const confScreenRef = useRef<THREE.InstancedMesh>(null);
  const confChairSeatRef = useRef<THREE.InstancedMesh>(null);
  const confChairBackRef = useRef<THREE.InstancedMesh>(null);
  const credenzaRef = useRef<THREE.InstancedMesh>(null);

  const deskTopRef = useRef<THREE.InstancedMesh>(null);
  const deskLegsRef = useRef<THREE.InstancedMesh>(null);
  const chairSeatRef = useRef<THREE.InstancedMesh>(null);
  const chairBackRef = useRef<THREE.InstancedMesh>(null);
  const monitorRef = useRef<THREE.InstancedMesh>(null);
  const keyboardRef = useRef<THREE.InstancedMesh>(null);
  const deskLampRef = useRef<THREE.InstancedMesh>(null);

  // Executive office refs (Floor 10)
  const execDeskRef = useRef<THREE.InstancedMesh>(null);
  const execChairRef = useRef<THREE.InstancedMesh>(null);
  const execSofaRef = useRef<THREE.InstancedMesh>(null);
  const execTableRef = useRef<THREE.InstancedMesh>(null);
  const execBookcaseRef = useRef<THREE.InstancedMesh>(null);
  const execArtRef = useRef<THREE.InstancedMesh>(null);

  // Department-specific elements
  const deptElementRef = useRef<THREE.InstancedMesh>(null);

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
    }> = [];

    for (const [fl, list] of byFloor.entries()) {
      list.forEach((emp, idx) => {
        const tf = computeWingWorkstation(fl, idx, list.length);
        out.push({ emp, x: tf.x, y: tf.y, z: tf.z, yaw: tf.yaw });
      });
    }
    return out;
  }, [employees]);

  // Acoustic Glass Conference Rooms on Floors 1..9 (Floor 10 uses the Grand Executive Boardroom)
  const conferenceRooms = useMemo(() => {
    const rooms: Array<{ pos: [number, number, number]; floor: number }> = [];
    for (let fl = 1; fl <= 9; fl++) {
      const y = fl * HQ_FLOOR_HEIGHT + 0.28;
      const x = fl % 2 === 0 ? -25.5 : 25.5;
      rooms.push({ pos: [x, y, -11.5], floor: fl });
    }
    return rooms;
  }, []);

  const meetingByFloor = useMemo(() => {
    const map = new Map<number, ActiveCompanyMeeting>();
    for (const m of activeMeetings) {
      map.set(m.floor_number, m);
    }
    return map;
  }, [activeMeetings]);

  // Executive office placements (Floor 10)
  const executiveOffices = useMemo(() => {
    const offices: Array<{ pos: [number, number, number]; role: string; color: string }> = [
      { pos: [-18, 10 * HQ_FLOOR_HEIGHT + 0.28, 8], role: "CEO", color: "#f59e0b" },
      { pos: [18, 10 * HQ_FLOOR_HEIGHT + 0.28, 8], role: "CTO", color: "#34d399" },
      { pos: [-18, 10 * HQ_FLOOR_HEIGHT + 0.28, -8], role: "COO", color: "#38bdf8" },
      { pos: [18, 10 * HQ_FLOOR_HEIGHT + 0.28, -8], role: "CFO", color: "#a78bfa" },
      { pos: [-24, 10 * HQ_FLOOR_HEIGHT + 0.28, 0], role: "CIO", color: "#f472b6" },
      { pos: [24, 10 * HQ_FLOOR_HEIGHT + 0.28, 0], role: "CSO", color: "#fbbf24" },
      { pos: [-12, 10 * HQ_FLOOR_HEIGHT + 0.28, -16], role: "CPO", color: "#2dd4bf" },
      { pos: [12, 10 * HQ_FLOOR_HEIGHT + 0.28, -16], role: "CMO", color: "#fb7185" },
      { pos: [-12, 10 * HQ_FLOOR_HEIGHT + 0.28, 16], role: "CRO", color: "#60a5fa" },
      { pos: [12, 10 * HQ_FLOOR_HEIGHT + 0.28, 16], role: "Strategy Analyst", color: "#22d3ee" },
    ];
    return offices;
  }, []);

  // Department-specific workspace elements
  const deptElements = useMemo(() => {
    const elements: Array<{ pos: [number, number, number]; type: string; color: string; scale: [number, number, number] }> = [];
    
    // Engineering (Floor 9) - Dual monitor stands, server racks
    for (let i = 0; i < 4; i++) {
      elements.push({
        pos: [-30 + i * 8, 9 * HQ_FLOOR_HEIGHT + 0.28, -18],
        type: "server_rack",
        color: "#1e293b",
        scale: [1.2, 2.4, 0.8]
      });
    }
    
    // AI Research (Floor 8) - GPU clusters, data visualization walls
    for (let i = 0; i < 3; i++) {
      elements.push({
        pos: [-20 + i * 10, 8 * HQ_FLOOR_HEIGHT + 0.28, -18],
        type: "gpu_cluster",
        color: "#38bdf8",
        scale: [1.5, 1.8, 0.6]
      });
    }
    
    // Data Engineering (Floor 7) - Database monitors, ETL pipelines
    for (let i = 0; i < 3; i++) {
      elements.push({
        pos: [-20 + i * 10, 7 * HQ_FLOOR_HEIGHT + 0.28, -18],
        type: "data_wall",
        color: "#a78bfa",
        scale: [2.0, 1.2, 0.1]
      });
    }
    
    // Cybersecurity (Floor 6) - SOC monitors, threat maps
    for (let i = 0; i < 3; i++) {
      elements.push({
        pos: [-20 + i * 10, 6 * HQ_FLOOR_HEIGHT + 0.28, -18],
        type: "soc_monitor",
        color: "#fbbf24",
        scale: [2.4, 1.4, 0.1]
      });
    }
    
    // Product & Design (Floor 5) - 3D printers, material library
    for (let i = 0; i < 2; i++) {
      elements.push({
        pos: [-15 + i * 20, 5 * HQ_FLOOR_HEIGHT + 0.28, -18],
        type: "design_printer",
        color: "#f472b6",
        scale: [1.0, 1.6, 0.8]
      });
    }
    
    // QA (Floor 4) - Device farms, test racks
    for (let i = 0; i < 3; i++) {
      elements.push({
        pos: [-20 + i * 10, 4 * HQ_FLOOR_HEIGHT + 0.28, -18],
        type: "device_farm",
        color: "#2dd4bf",
        scale: [1.8, 1.2, 0.5]
      });
    }
    
    // Marketing & Sales (Floor 3) - Campaign screens, presentation walls
    for (let i = 0; i < 2; i++) {
      elements.push({
        pos: [-25 + i * 30, 3 * HQ_FLOOR_HEIGHT + 0.28, -18],
        type: "campaign_wall",
        color: "#fb7185",
        scale: [3.0, 1.8, 0.1]
      });
    }
    
    // Finance (Floor 2) - Bloomberg terminals, financial displays
    for (let i = 0; i < 2; i++) {
      elements.push({
        pos: [-15 + i * 20, 2 * HQ_FLOOR_HEIGHT + 0.28, -18],
        type: "bloomberg_terminal",
        color: "#3b82f6",
        scale: [1.0, 0.6, 0.3]
      });
    }
    
    // HR & Support (Floor 1) - Collaboration pods, training screens
    for (let i = 0; i < 2; i++) {
      elements.push({
        pos: [-15 + i * 20, 1 * HQ_FLOOR_HEIGHT + 0.28, -18],
        type: "collab_pod",
        color: "#22d3ee",
        scale: [2.5, 1.0, 2.5]
      });
    }
    
    return elements;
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

      const deskX = p.x + forward.x * 0.84;
      const deskZ = p.z + forward.z * 0.84;
      if (deskTopRef.current && deskLegsRef.current) {
        dummy.position.set(deskX, p.y + 0.76, deskZ);
        dummy.rotation.set(0, p.yaw, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        deskTopRef.current.setMatrixAt(idx, dummy.matrix);

        dummy.position.set(deskX, p.y + 0.37, deskZ);
        dummy.updateMatrix();
        deskLegsRef.current.setMatrixAt(idx, dummy.matrix);
      }

      if (monitorRef.current) {
        dummy.position.set(deskX + forward.x * 0.18, p.y + 1.13, deskZ + forward.z * 0.18);
        dummy.rotation.set(0, p.yaw, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        monitorRef.current.setMatrixAt(idx, dummy.matrix);
        const status = (p.emp.status || "idle").toLowerCase();
        const isWorking = status === "working" || status === "running" || status === "executing";
        const isWaiting = status === "waiting_approval" || status === "blocked";
        color.set(
          isWorking ? "#6ff2ff" : isWaiting ? "#f59e0b" : isSelected ? "#60a5fa" : "#2f4763"
        );
        monitorRef.current.setColorAt(idx, color);
      }

      if (keyboardRef.current) {
        dummy.position.set(deskX - forward.x * 0.14, p.y + 0.81, deskZ - forward.z * 0.14);
        dummy.rotation.set(0, p.yaw, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        keyboardRef.current.setMatrixAt(idx, dummy.matrix);
      }

      if (deskLampRef.current) {
        dummy.position.set(
          deskX + right.x * 0.74 + forward.x * 0.12,
          p.y + 1.0,
          deskZ + right.z * 0.74 + forward.z * 0.12
        );
        dummy.rotation.set(0, p.yaw, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        deskLampRef.current.setMatrixAt(idx, dummy.matrix);
      }

      if (chairSeatRef.current && chairBackRef.current) {
        dummy.position.set(p.x - forward.x * 0.08, p.y + 0.46, p.z - forward.z * 0.08);
        dummy.rotation.set(0, p.yaw, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        chairSeatRef.current.setMatrixAt(idx, dummy.matrix);

        dummy.position.set(p.x - forward.x * 0.36, p.y + 0.85, p.z - forward.z * 0.36);
        dummy.rotation.set(-0.08, p.yaw, 0);
        dummy.updateMatrix();
        chairBackRef.current.setMatrixAt(idx, dummy.matrix);
      }
    });

    for (const ref of [
      deskTopRef,
      deskLegsRef,
      monitorRef,
      keyboardRef,
      deskLampRef,
      chairSeatRef,
      chairBackRef,
    ]) {
      if (ref.current) {
        ref.current.count = count;
        ref.current.instanceMatrix.needsUpdate = true;
        if (ref.current.instanceColor) ref.current.instanceColor.needsUpdate = true;
      }
    }
  }, [placements, selectedEmployeeId]);

  // Populate instanced glass conference rooms, tables, presentation screens, 72 chairs, and credenzas
  useEffect(() => {
    const dummy = new THREE.Object3D();
    const color = new THREE.Color();
    let chairCursor = 0;

    conferenceRooms.forEach((rm, idx) => {
      const [rx, ry, rz] = rm.pos;
      const hasLiveMeeting = meetingByFloor.has(rm.floor);

      if (confGlassRef.current) {
        dummy.position.set(rx, ry + 1.55, rz);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        confGlassRef.current.setMatrixAt(idx, dummy.matrix);
      }
      if (confFrameRef.current) {
        dummy.position.set(rx, ry + 3.1, rz);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        confFrameRef.current.setMatrixAt(idx, dummy.matrix);
      }
      if (confTableRef.current) {
        dummy.position.set(rx, ry + 0.74, rz);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1.3, 1, 0.9);
        dummy.updateMatrix();
        confTableRef.current.setMatrixAt(idx, dummy.matrix);
      }
      if (confScreenRef.current) {
        dummy.position.set(rx, ry + 1.75, rz - 2.48);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        confScreenRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(hasLiveMeeting ? "#38f6d1" : "#1e3a5f");
        confScreenRef.current.setColorAt(idx, color);
      }

      // 8 chairs around each conference room oval table
      for (let s = 0; s < 8; s++) {
        const seat = computeMeetingSeat(rm.floor, s, 8, "floor_conference");
        const sinS = Math.sin(seat.yaw);
        const cosS = Math.cos(seat.yaw);
        if (confChairSeatRef.current && confChairBackRef.current) {
          dummy.position.set(seat.x, ry + 0.45, seat.z);
          dummy.rotation.set(0, seat.yaw, 0);
          dummy.scale.set(1, 1, 1);
          dummy.updateMatrix();
          confChairSeatRef.current.setMatrixAt(chairCursor, dummy.matrix);

          dummy.position.set(seat.x - sinS * 0.28, ry + 0.82, seat.z - cosS * 0.28);
          dummy.rotation.set(-0.06, seat.yaw, 0);
          dummy.updateMatrix();
          confChairBackRef.current.setMatrixAt(chairCursor, dummy.matrix);
        }
        chairCursor += 1;
      }

      if (credenzaRef.current) {
        const i0 = idx * 2;
        dummy.position.set(-28.6, ry + 0.44, 1.5);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        credenzaRef.current.setMatrixAt(i0, dummy.matrix);

        dummy.position.set(28.6, ry + 0.44, 1.5);
        dummy.updateMatrix();
        credenzaRef.current.setMatrixAt(i0 + 1, dummy.matrix);
      }
    });

    for (const [ref, cnt] of [
      [confGlassRef, conferenceRooms.length],
      [confFrameRef, conferenceRooms.length],
      [confTableRef, conferenceRooms.length],
      [confScreenRef, conferenceRooms.length],
      [confChairSeatRef, chairCursor],
      [confChairBackRef, chairCursor],
      [credenzaRef, conferenceRooms.length * 2],
    ] as const) {
      if (ref.current) {
        ref.current.count = cnt;
        ref.current.instanceMatrix.needsUpdate = true;
        if (ref.current.instanceColor) ref.current.instanceColor.needsUpdate = true;
      }
    }
  }, [conferenceRooms, meetingByFloor]);

  // Populate executive offices (Floor 10)
  useEffect(() => {
    const dummy = new THREE.Object3D();
    const color = new THREE.Color();
    const count = executiveOffices.length;

    executiveOffices.forEach((office, idx) => {
      const [ox, oy, oz] = office.pos;
      
      // Executive desk
      if (execDeskRef.current) {
        dummy.position.set(ox, oy + 0.76, oz);
        dummy.rotation.set(0, Math.PI, 0); // Facing inward
        dummy.scale.set(1.2, 1, 1);
        dummy.updateMatrix();
        execDeskRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(office.color);
        execDeskRef.current.setColorAt(idx, color);
      }
      
      // Executive chair
      if (execChairRef.current) {
        dummy.position.set(ox, oy + 0.46, oz + 0.8);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        execChairRef.current.setMatrixAt(idx, dummy.matrix);
        color.set("#1e293b");
        execChairRef.current.setColorAt(idx, color);
      }
      
      // Executive sofa (visitor seating)
      if (execSofaRef.current) {
        dummy.position.set(ox, oy + 0.3, oz - 1.5);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1.5, 0.6, 0.8);
        dummy.updateMatrix();
        execSofaRef.current.setMatrixAt(idx, dummy.matrix);
        color.set("#1e293b");
        execSofaRef.current.setColorAt(idx, color);
      }
      
      // Side table
      if (execTableRef.current) {
        dummy.position.set(ox + 1.8, oy + 0.35, oz + 1.5);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(0.8, 0.5, 0.8);
        dummy.updateMatrix();
        execTableRef.current.setMatrixAt(idx, dummy.matrix);
        color.set("#a47144");
        execTableRef.current.setColorAt(idx, color);
      }
      
      // Bookcase
      if (execBookcaseRef.current) {
        dummy.position.set(ox - 1.8, oy + 1.2, oz + 1.5);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1.2, 2.0, 0.4);
        dummy.updateMatrix();
        execBookcaseRef.current.setMatrixAt(idx, dummy.matrix);
        color.set("#4b3621");
        execBookcaseRef.current.setColorAt(idx, color);
      }
      
      // Art piece
      if (execArtRef.current) {
        dummy.position.set(ox, oy + 1.6, oz + 1.55);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.set(1.2, 0.8, 0.05);
        dummy.updateMatrix();
        execArtRef.current.setMatrixAt(idx, dummy.matrix);
        color.set("#d6b376");
        execArtRef.current.setColorAt(idx, color);
      }
    });

    for (const ref of [
      execDeskRef,
      execChairRef,
      execSofaRef,
      execTableRef,
      execBookcaseRef,
      execArtRef,
    ]) {
      if (ref.current) {
        ref.current.count = count;
        ref.current.instanceMatrix.needsUpdate = true;
        if (ref.current.instanceColor) ref.current.instanceColor.needsUpdate = true;
      }
    }
  }, [executiveOffices]);

  // Populate department-specific elements
  useEffect(() => {
    const dummy = new THREE.Object3D();
    const color = new THREE.Color();
    const count = deptElements.length;

    deptElements.forEach((elem, idx) => {
      const [ex, ey, ez] = elem.pos;
      
      if (deptElementRef.current) {
        dummy.position.set(ex, ey, ez);
        dummy.rotation.set(0, Math.PI / 2, 0);
        dummy.scale.set(...elem.scale);
        dummy.updateMatrix();
        deptElementRef.current.setMatrixAt(idx, dummy.matrix);
        color.set(elem.color);
        deptElementRef.current.setColorAt(idx, color);
      }
    });

    if (deptElementRef.current) {
      deptElementRef.current.count = count;
      deptElementRef.current.instanceMatrix.needsUpdate = true;
      if (deptElementRef.current.instanceColor) deptElementRef.current.instanceColor.needsUpdate = true;
    }
  }, [deptElements]);

  const maxCount = Math.max(placements.length, 1);

  return (
    <group>
      {/* Acoustic Glass Conference Enclosures, Bronze Frames, Oval Tables, 85" Wall Screens & 72 Chairs */}
      <instancedMesh ref={confGlassRef} args={[undefined, undefined, conferenceRooms.length]} frustumCulled={false}>
        <boxGeometry args={[6.6, 3.1, 5.2]} />
        <meshPhysicalMaterial
          color="#e2f3fd"
          transparent
          opacity={0.18}
          roughness={0.05}
          metalness={0.1}
          depthWrite={false}
        />
      </instancedMesh>
      <instancedMesh ref={confFrameRef} args={[undefined, undefined, conferenceRooms.length]} frustumCulled={false}>
        <boxGeometry args={[6.7, 0.1, 5.3]} />
        <meshStandardMaterial color="#b69767" roughness={0.28} metalness={0.78} />
      </instancedMesh>
      <instancedMesh ref={confTableRef} args={[undefined, undefined, conferenceRooms.length]} castShadow={castShadow} frustumCulled={false}>
        <cylinderGeometry args={[1.65, 1.45, 0.08, 20]} />
        <meshStandardMaterial color="#a47144" roughness={0.42} />
      </instancedMesh>
      <instancedMesh ref={confScreenRef} args={[undefined, undefined, conferenceRooms.length]} frustumCulled={false}>
        <boxGeometry args={[2.8, 1.45, 0.09]} />
        <meshStandardMaterial roughness={0.2} metalness={0.35} />
      </instancedMesh>
      <instancedMesh ref={confChairSeatRef} args={[undefined, undefined, conferenceRooms.length * 8]} frustumCulled={false}>
        <boxGeometry args={[0.52, 0.07, 0.52]} />
        <meshStandardMaterial color="#334155" roughness={0.75} />
      </instancedMesh>
      <instancedMesh ref={confChairBackRef} args={[undefined, undefined, conferenceRooms.length * 8]} frustumCulled={false}>
        <boxGeometry args={[0.5, 0.62, 0.07]} />
        <meshStandardMaterial color="#1e293b" roughness={0.78} />
      </instancedMesh>

      {/* Live Conference Room Occupancy Badges */}
      {conferenceRooms.map((rm) => {
        const liveMeeting = meetingByFloor.get(rm.floor);
        if (!liveMeeting && rm.floor !== activeFloor) return null;
        return (
          <Html
            key={`conf-badge-${rm.floor}`}
            position={[rm.pos[0], rm.pos[1] + 3.25, rm.pos[2]]}
            center
          >
            <button
              type="button"
              onClick={() => onSelectFloor?.(rm.floor)}
              style={{ backgroundColor: "rgba(6, 14, 24, 0.94)" }}
              className={`whitespace-nowrap rounded-md border px-2 py-0.5 font-mono text-[10px] font-semibold shadow-lg ${
                liveMeeting
                  ? "border-emerald-400 text-emerald-200"
                  : "border-slate-600 text-slate-200"
              }`}
            >
              {liveMeeting
                ? `● LIVE MEETING · F${rm.floor} · ${liveMeeting.title} (${liveMeeting.participant_ids.length})`
                : `F${rm.floor} · Glass Conference Suite`}
            </button>
          </Html>
        );
      })}

      {/* Perimeter Wing Storage Credenzas */}
      <instancedMesh ref={credenzaRef} args={[undefined, undefined, conferenceRooms.length * 2]} frustumCulled={false}>
        <boxGeometry args={[1.05, 0.88, 6.2]} />
        <meshStandardMaterial color="#e7ebf0" roughness={0.44} />
      </instancedMesh>

      {/* 120 GPU-Instanced Oak-Top Executive Workstations, Ultrawide Monitors, Keyboards, Task Lamps & Chairs */}
      <instancedMesh ref={deskTopRef} args={[undefined, undefined, maxCount]} castShadow={castShadow} receiveShadow={castShadow} frustumCulled={false}>
        <boxGeometry args={[1.92, 0.065, 0.94]} />
        <meshStandardMaterial color="#c89662" roughness={0.46} metalness={0.04} />
      </instancedMesh>
      <instancedMesh ref={deskLegsRef} args={[undefined, undefined, maxCount]} frustumCulled={false}>
        <boxGeometry args={[1.76, 0.72, 0.74]} />
        <meshStandardMaterial color="#cbd5e1" roughness={0.34} metalness={0.62} />
      </instancedMesh>
      <instancedMesh ref={monitorRef} args={[undefined, undefined, maxCount]} frustumCulled={false}>
        <boxGeometry args={[0.96, 0.46, 0.05]} />
        <meshStandardMaterial roughness={0.2} metalness={0.38} />
      </instancedMesh>
      <instancedMesh ref={keyboardRef} args={[undefined, undefined, maxCount]} frustumCulled={false}>
        <boxGeometry args={[0.46, 0.02, 0.17]} />
        <meshStandardMaterial color="#1e293b" roughness={0.5} metalness={0.3} />
      </instancedMesh>
      <instancedMesh ref={deskLampRef} args={[undefined, undefined, maxCount]} frustumCulled={false}>
        <cylinderGeometry args={[0.04, 0.09, 0.44, 8]} />
        <meshStandardMaterial color="#d6b376" roughness={0.28} metalness={0.78} />
      </instancedMesh>
      <instancedMesh ref={chairSeatRef} args={[undefined, undefined, maxCount]} castShadow={castShadow} frustumCulled={false}>
        <boxGeometry args={[0.6, 0.08, 0.6]} />
        <meshStandardMaterial color="#334155" roughness={0.78} />
      </instancedMesh>
      <instancedMesh ref={chairBackRef} args={[undefined, undefined, maxCount]} castShadow={castShadow} frustumCulled={false}>
        <boxGeometry args={[0.58, 0.72, 0.09]} />
        <meshStandardMaterial color="#1e293b" roughness={0.8} />
      </instancedMesh>

      {/* Executive Offices - Floor 10 Premium Suite */}
      <instancedMesh ref={execDeskRef} args={[undefined, undefined, executiveOffices.length]} castShadow={castShadow} frustumCulled={false}>
        <boxGeometry args={[2.4, 0.08, 1.2]} />
        <meshStandardMaterial color="#4b3621" roughness={0.32} metalness={0.08} />
      </instancedMesh>
      <instancedMesh ref={execChairRef} args={[undefined, undefined, executiveOffices.length]} castShadow={castShadow} frustumCulled={false}>
        <boxGeometry args={[0.7, 1.0, 0.7]} />
        <meshStandardMaterial color="#1e293b" roughness={0.72} metalness={0.15} />
      </instancedMesh>
      <instancedMesh ref={execSofaRef} args={[undefined, undefined, executiveOffices.length]} castShadow={castShadow} frustumCulled={false}>
        <boxGeometry args={[1.8, 0.4, 0.9]} />
        <meshStandardMaterial color="#2d1b0e" roughness={0.68} metalness={0.08} />
      </instancedMesh>
      <instancedMesh ref={execTableRef} args={[undefined, undefined, executiveOffices.length]} castShadow={castShadow} frustumCulled={false}>
        <cylinderGeometry args={[0.5, 0.5, 0.5, 16]} />
        <meshStandardMaterial color="#a47144" roughness={0.38} metalness={0.06} />
      </instancedMesh>
      <instancedMesh ref={execBookcaseRef} args={[undefined, undefined, executiveOffices.length]} castShadow={castShadow} frustumCulled={false}>
        <boxGeometry args={[1.2, 2.0, 0.35]} />
        <meshStandardMaterial color="#3d2b1f" roughness={0.42} metalness={0.05} />
      </instancedMesh>
      <instancedMesh ref={execArtRef} args={[undefined, undefined, executiveOffices.length]} frustumCulled={false}>
        <boxGeometry args={[1.2, 0.8, 0.05]} />
        <meshStandardMaterial color="#d6b376" roughness={0.28} metalness={0.72} emissive="#d6b376" emissiveIntensity={0.15} />
      </instancedMesh>

      {/* Department-Specific Workspace Elements */}
      <instancedMesh ref={deptElementRef} args={[undefined, undefined, deptElements.length]} castShadow={castShadow} frustumCulled={false}>
        <boxGeometry args={[1, 1, 1]} />
        <meshStandardMaterial roughness={0.3} metalness={0.4} />
      </instancedMesh>

      {/* Ground Floor Optical Security Speed-Gates & Digital Directory Monolith */}
      <group position={[0, 0.3, 16.8]}>
        {[-6.6, -4.8, 4.8, 6.6].map((gx, i) => (
          <group key={`gate-${i}`} position={[gx, 0, 0]}>
            <mesh position={[0, 0.48, 0]} castShadow={castShadow}>
              <boxGeometry args={[0.24, 0.96, 1.35]} />
              <meshStandardMaterial color="#cbd5e1" roughness={0.26} metalness={0.76} />
            </mesh>
            <mesh position={[0, 0.97, 0]}>
              <boxGeometry args={[0.18, 0.03, 1.25]} />
              <meshStandardMaterial color="#10b981" emissive="#10b981" emissiveIntensity={0.85} />
            </mesh>
            <mesh position={[i % 2 === 0 ? 0.46 : -0.46, 0.46, 0]}>
              <boxGeometry args={[0.64, 0.82, 0.03]} />
              <meshPhysicalMaterial color="#dff6ff" transparent opacity={0.32} roughness={0.05} />
            </mesh>
          </group>
        ))}
        {/* Digital Company Directory Totem */}
        <group position={[-8.2, 0, -2.4]} rotation={[0, 0.32, 0]}>
          <mesh position={[0, 1.15, 0]} castShadow={castShadow}>
            <boxGeometry args={[0.92, 2.3, 0.16]} />
            <meshStandardMaterial color="#0f172a" roughness={0.25} metalness={0.7} />
          </mesh>
          <mesh position={[0, 1.22, 0.09]}>
            <planeGeometry args={[0.78, 1.75]} />
            <meshStandardMaterial color="#0c2238" emissive="#38bdf8" emissiveIntensity={0.55} />
          </mesh>
        </group>
      </group>
    </group>
  );
}