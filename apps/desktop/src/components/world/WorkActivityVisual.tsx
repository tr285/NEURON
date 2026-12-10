import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { fetchCompanyLivingWorldActivity } from "../../lib/api";
import { recordDiagnostic } from "../../lib/runtime/diagnostics";
import type { CompanyEmployee, CompanyDepartment } from "../../lib/api";
import type { WorldQuality } from "./AgentCharacter3D";

export interface DepartmentActivity {
  department_id: string;
  floor_number: number;
  active_employees: number;
  total_employees: number;
  activity_count: number;
  recent_activities: Array<{
    employee_id: string;
    employee_name: string;
    task_type: string;
    description: string;
    timestamp: string;
  }>;
  build_status: { status: string; last_run: string } | null;
  test_status: { status: string; last_run: string } | null;
  deploy_status: { status: string; last_run: string } | null;
  security_alerts: number;
  last_update: string;
}

export interface GlobalActivity {
  total_active: number;
  total_employees: number;
  timestamp: string;
}

export interface LivingWorldActivityResponse {
  departments: Record<string, DepartmentActivity>;
  global: GlobalActivity;
}

interface WorkActivityVisualProps {
  activeFloor?: number;
  departments?: CompanyDepartment[];
  employees: CompanyEmployee[];
  selectedEmployeeId?: string | null;
  animateEnvironment?: boolean;
  reducedMotion?: boolean;
  quality: WorldQuality | "ultra";
  enabled?: boolean;
}

const ACTIVITY_COLORS: Record<string, THREE.Color> = {
  inference: new THREE.Color(0x00ffff),
  collaboration: new THREE.Color(0xff6b35),
  deterministic: new THREE.Color(0x34d399),
  build: new THREE.Color(0xfbbf24),
  test: new THREE.Color(0x818cf8),
  deploy: new THREE.Color(0xf472b6),
  security: new THREE.Color(0xfb7185),
};

const DEPARTMENT_FLOOR_MAP: Record<string, number> = {
  "dept-executive": 10,
  "dept-engineering": 9,
  "dept-operations": 9,
  "dept-ai-research": 8,
  "dept-data": 7,
  "dept-security": 6,
  "dept-product-design": 5,
  "dept-qa": 4,
  "dept-marketing": 3,
  "dept-sales": 3,
  "dept-finance": 2,
  "dept-hr-support": 1,
};

const FLOOR_Y_POSITIONS: Record<number, number> = {
  1: -4.5, 2: -3.5, 3: -2.5, 4: -1.5, 5: -0.5,
  6: 0.5, 7: 1.5, 8: 2.5, 9: 3.5, 10: 4.5,
};

export function WorkActivityVisual({
  activeFloor: _activeFloor,
  departments: _departments,
  employees: _employees,
  selectedEmployeeId: _selectedEmployeeId,
  animateEnvironment: _animateEnvironment,
  reducedMotion: _reducedMotion,
  quality,
  enabled = true,
}: WorkActivityVisualProps) {
  const [activityData, setActivityData] = useState<LivingWorldActivityResponse | null>(null);
  const intervalRef = useRef<number | null>(null);
  const particleRefs = useRef<Map<string, THREE.Points>>(new Map());
  const sceneRef = useRef<THREE.Scene | null>(null);

  useEffect(() => {
    if (!enabled) return;

    const loadActivity = async () => {
      try {
        const data = await fetchCompanyLivingWorldActivity();
        setActivityData(data);
      } catch (err) {
        const msg = err instanceof Error ? err.message : "Failed to load activity";
        recordDiagnostic("warn", `Work activity fetch failed: ${msg}`);
      }
    };

    loadActivity();

    intervalRef.current = window.setInterval(() => {
      loadActivity();
    }, 5000);

    return () => {
      if (intervalRef.current) {
        window.clearInterval(intervalRef.current);
      }
    };
  }, [enabled]);

  useEffect(() => {
    if (!activityData || quality === "low") return;

    const createActivityParticles = (deptId: string, activity: DepartmentActivity) => {
      const floorNumber = DEPARTMENT_FLOOR_MAP[deptId] ?? activity.floor_number;
      const baseY = FLOOR_Y_POSITIONS[floorNumber] ?? 0;
      const deptIndex = Object.keys(activityData.departments).indexOf(deptId);
      const baseX = (deptIndex % 4 - 1.5) * 8;
      const baseZ = Math.floor(deptIndex / 4) * 8 - 4;

      const particleCount = Math.min(activity.active_employees * 2, quality === "high" ? 50 : 20);
      if (particleCount === 0) return;

      const geometry = new THREE.BufferGeometry();
      const positions = new Float32Array(particleCount * 3);
      const colors = new Float32Array(particleCount * 3);
      const sizes = new Float32Array(particleCount);

      for (let i = 0; i < particleCount; i++) {
        const angle = (i / particleCount) * Math.PI * 2;
        const radius = 1.5 + Math.random() * 2;
        positions[i * 3] = baseX + Math.cos(angle) * radius;
        positions[i * 3 + 1] = baseY + 1 + Math.random() * 2;
        positions[i * 3 + 2] = baseZ + Math.sin(angle) * radius;

        const activityType = activity.recent_activities[i % activity.recent_activities.length]?.task_type ?? "inference";
        const color = ACTIVITY_COLORS[activityType] ?? ACTIVITY_COLORS.inference;
        colors[i * 3] = color.r;
        colors[i * 3 + 1] = color.g;
        colors[i * 3 + 2] = color.b;

        sizes[i] = 0.05 + Math.random() * 0.1;
      }

      geometry.setAttribute("position", new THREE.BufferAttribute(positions, 3));
      geometry.setAttribute("color", new THREE.BufferAttribute(colors, 3));
      geometry.setAttribute("size", new THREE.BufferAttribute(sizes, 1));

      const material = new THREE.PointsMaterial({
        size: 0.15,
        vertexColors: true,
        transparent: true,
        opacity: 0.8,
        sizeAttenuation: true,
        blending: THREE.AdditiveBlending,
      });

      const particles = new THREE.Points(geometry, material);
      particles.userData = { deptId, floorNumber, baseY, baseX, baseZ };

      if (sceneRef.current) {
        sceneRef.current.add(particles);
        particleRefs.current.set(deptId, particles);
      }
    };

    Object.entries(activityData.departments).forEach(([deptId, activity]) => {
      if (activity.active_employees > 0) {
        createActivityParticles(deptId, activity);
      }
    });

    return () => {
      particleRefs.current.forEach((particles) => {
        if (sceneRef.current) {
          sceneRef.current.remove(particles);
        }
        particles.geometry.dispose();
        (particles.material as THREE.Material).dispose();
      });
      particleRefs.current.clear();
    };
  }, [activityData, quality]);

  useEffect(() => {
    if (!activityData || quality === "low") return;

    particleRefs.current.forEach((particles, deptId) => {
      const activity = activityData.departments[deptId];
      if (!activity) return;

      const positions = particles.geometry.attributes.position.array as Float32Array;
      const time = Date.now() * 0.001;

      for (let i = 0; i < positions.length / 3; i++) {
        const baseY = FLOOR_Y_POSITIONS[activity.floor_number] ?? 0;
        positions[i * 3 + 1] = baseY + 1 + Math.sin(time * 2 + i) * 0.5;
        positions[i * 3] += Math.sin(time * 3 + i * 0.5) * 0.01;
        positions[i * 3 + 2] += Math.cos(time * 3 + i * 0.5) * 0.01;
      }

      particles.geometry.attributes.position.needsUpdate = true;
    });
  });

  return null;
}

export function WorkActivityOverlay({
  activityData,
  selectedEmployeeId,
}: {
  activityData: LivingWorldActivityResponse | null;
  employees: CompanyEmployee[];
  selectedEmployeeId: string | null;
}) {
  if (!activityData) return null;

  const globalActivity = activityData.global;
  const activeDepartments = Object.entries(activityData.departments)
    .filter(([, a]) => a.active_employees > 0)
    .sort(([, a], [, b]) => b.activity_count - a.activity_count);

  return (
    <div className="fixed bottom-4 right-4 z-40 max-w-xs">
      <div className="rounded-xl border border-zinc-800/80 bg-obsidian-900/90 p-4 backdrop-blur-sm">
        <div className="flex items-center justify-between mb-3">
          <h3 className="font-semibold text-cyan-300 text-sm">Live Work Activity</h3>
          <span className="flex items-center gap-1.5 text-xs text-emerald-400">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            Live
          </span>
        </div>

        <div className="space-y-2 mb-3">
          <div className="flex items-center justify-between text-xs">
            <span className="text-zinc-400">Active Employees</span>
            <span className="font-mono text-cyan-300 tabular-nums">
              {globalActivity.total_active} / {globalActivity.total_employees}
            </span>
          </div>
          <div className="h-1.5 rounded-full bg-zinc-800 overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-cyan-500 to-emerald-500 transition-all duration-500"
              style={{ width: `${(globalActivity.total_active / globalActivity.total_employees) * 100}%` }}
            />
          </div>
        </div>

        <div className="border-t border-zinc-800/50 pt-3 space-y-1.5 max-h-48 overflow-y-auto">
          {activeDepartments.slice(0, 6).map(([deptId, activity]) => {
            const latestActivity = activity.recent_activities[0];
            return (
              <div
                key={deptId}
                className={`flex items-center gap-2 p-2 rounded-lg transition-colors ${
                  selectedEmployeeId && latestActivity?.employee_id === selectedEmployeeId
                    ? "bg-indigo-500/20 border border-indigo-500/30"
                    : "bg-obsidian-950/50 hover:bg-obsidian-900/80"
                }`}
              >
                <div className="w-2 h-2 rounded-full bg-cyan-400 animate-pulse" />
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between text-[10px]">
                    <span className="font-medium text-zinc-200 truncate">
                      {deptId.replace("dept-", "").replace("-", " ")}
                    </span>
                    <span className="font-mono text-cyan-300 tabular-nums">
                      {activity.active_employees}
                    </span>
                  </div>
                  {latestActivity && (
                    <div className="text-[10px] text-zinc-500 truncate flex items-center gap-1">
                      <span className="font-mono text-zinc-400">{latestActivity.employee_name}</span>
                      <span className="text-zinc-600">→</span>
                      <span className="truncate">{latestActivity.description.slice(0, 30)}</span>
                    </div>
                  )}
                </div>
              </div>
            );
          })}

          {activeDepartments.length === 0 && (
            <div className="text-center text-zinc-500 text-xs py-4">
              No active work detected. Dispatch objectives to start autonomous execution.
            </div>
          )}
        </div>

        <div className="flex items-center gap-2 text-[10px] text-zinc-500 mt-2">
          <span>Updated:</span>
          <span className="font-mono">{new Date(activityData.global.timestamp).toLocaleTimeString()}</span>
        </div>
      </div>
    </div>
  );
}