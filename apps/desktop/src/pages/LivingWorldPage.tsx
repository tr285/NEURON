import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Canvas } from "@react-three/fiber";
import { ContactShadows, Environment, Lightformer, OrbitControls, Stars } from "@react-three/drei";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import * as THREE from "three";
import {
  Activity,
  ChevronLeft,
  ChevronRight,
  Clock,
  Eye,
  Home,
  Navigation,
  Pause,
  Play,
  RotateCcw,
  Send,
  Sparkles,
  Users,
} from "lucide-react";
import {
  assignWorldTask,
  commandWorldAgent,
  createEventsWebSocket,
  fetchCollectiveObjectiveDetail,
  fetchCollectiveObjectives,
  fetchLabEntityDetail,
  fetchLabNeuralGraph,
  fetchLabWorkstations,
  fetchProjects,
  fetchWorldMessages,
  fetchWorldState,
  pauseWorldAgent,
  pauseWorldSimulation,
  resetWorldSimulation,
  resumeWorldAgent,
  resumeWorldSimulation,
  syncLabDigitalTwin,
  updateWorldSettings,
  fetchCompanyFloorDetail,
  pauseCompanyEmployee,
  resumeCompanyEmployee,
  speakCompanyVoice,
  type CompanyDepartment,
  type CompanyEmployee,
  type CompanyFloor,
} from "../lib/api";
import type {
  CollectiveObjectiveDetail,
  DigitalTwinEdge,
  DigitalTwinEntityDetail,
  DigitalTwinNode,
  LiveEvent,
  ProjectSummary,
  WorkstationSession,
  WorldAgent,
  WorldLocation,
  WorldMessage,
  WorldStateResponse,
} from "../lib/types";
import {
  AgentCharacter3D,
  type AgentDiagnostic,
  normalizeQualityTier,
  preloadAgentModels,
  type WorldQuality,
} from "../components/world/AgentCharacter3D";
import { BottomActivityDock } from "../components/world/BottomActivityDock";
import type { CharacterBehaviourController } from "../components/world/characterController";
import { CHARACTER_PROFILES } from "../components/world/characterProfiles";
import { LabEnvironment3D } from "../components/world/LabEnvironment3D";
import { NeuralCore3D } from "../components/world/NeuralCore3D";
import { type CameraMode, WorldCameraRig } from "../components/world/WorldCameraRig";
import { WorldDistricts3D } from "../components/world/WorldDistricts3D";
import { buildWorldNavGrid } from "../components/world/worldNavigation";
import { WorldPerfProbe, type WorldPerfSnapshot } from "../components/world/WorldPerfProbe";
import { ErrorBoundary } from "../components/ErrorBoundary";

function detectWebGLSupport(): boolean {
  try {
    const canvas = document.createElement("canvas");
    return Boolean(
      window.WebGLRenderingContext &&
        (canvas.getContext("webgl2") ||
          canvas.getContext("webgl") ||
          canvas.getContext("experimental-webgl"))
    );
  } catch {
    return false;
  }
}

export function LivingWorldPage() {
  const [world, setWorld] = useState<WorldStateResponse | null>(null);
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [projectId, setProjectId] = useState("");
  const [objective, setObjective] = useState("");
  const [selectedAgentId, setSelectedAgentId] = useState<string | null>(null);
  const [selectedDistrict, setSelectedDistrict] = useState<WorldLocation | null>(null);
  const [messages, setMessages] = useState<WorldMessage[]>([]);
  const [activeRegion, setActiveRegion] = useState("neural_core");
  const [cameraMode, setCameraMode] = useState<CameraMode>("overview");
  const [camDistance, setCamDistance] = useState(1.0);
  const [camFov, setCamFov] = useState(44);
  const [cinematicHud, setCinematicHud] = useState(false);
  const [panelOpen, setPanelOpen] = useState(true);
  const [ambientPhase, setAmbientPhase] = useState(0.62); // Day-lit studio by default
  const [busy, setBusy] = useState(false);
  const [agentTaskInput, setAgentTaskInput] = useState("");
  const [moveTargetLocId, setMoveTargetLocId] = useState("collaboration_center");
  const [error, setError] = useState<string | null>(null);
  const [isVisible, setIsVisible] = useState(true);
  const [webglSupported] = useState(() => detectWebGLSupport());
  const lastSeqRef = useRef(0);
  const agentPositionsRef = useRef<Record<string, THREE.Vector3>>({});
  const agentYawsRef = useRef<Record<string, number>>({});
  const controllersRef = useRef<Record<string, CharacterBehaviourController>>({});
  const controlsRef = useRef<OrbitControlsImpl | null>(null);
  const [workstations, setWorkstations] = useState<WorkstationSession[]>([]);
  const [selectedWorkstation, setSelectedWorkstation] = useState<WorkstationSession | null>(null);
  const [graphLevel, setGraphLevel] = useState<1 | 2 | 3 | 4>(2);
  const [graphNodes, setGraphNodes] = useState<DigitalTwinNode[]>([]);
  const [graphEdges, setGraphEdges] = useState<DigitalTwinEdge[]>([]);
  const [selectedNodeDetail, setSelectedNodeDetail] = useState<DigitalTwinEntityDetail | null>(null);
  const [latestObjective, setLatestObjective] = useState<CollectiveObjectiveDetail | null>(null);
  const [showDiag, setShowDiag] = useState(false);
  const [showPerfHud, setShowPerfHud] = useState(false);
  const [perfSnap, setPerfSnap] = useState<WorldPerfSnapshot | null>(null);
  const [diagnostics, setDiagnostics] = useState<Record<string, AgentDiagnostic>>({});
  const [hqMode, setHqMode] = useState(true);
  const [activeFloor, setActiveFloor] = useState<number>(10);
  const [floorInfo, setFloorInfo] = useState<CompanyFloor | null>(null);
  const [floorDepts, setFloorDepts] = useState<CompanyDepartment[]>([]);
  const [floorEmployees, setFloorEmployees] = useState<CompanyEmployee[]>([]);
  const [elevatorBanner, setElevatorBanner] = useState<string | null>(null);

  useEffect(() => {
    preloadAgentModels();
  }, []);

  const load = useCallback(async () => {
    try {
      const [ws, projs, msgs, wstations, graph, objs] = await Promise.all([
        fetchWorldState(),
        fetchProjects(),
        fetchWorldMessages(),
        fetchLabWorkstations().catch(() => ({ workstations: [] })),
        fetchLabNeuralGraph({ max_level: graphLevel }).catch(() => ({
          nodes: [],
          edges: [],
          max_level: graphLevel,
        })),
        fetchCollectiveObjectives().catch(() => ({ objectives: [] })),
      ]);
      setWorld(ws);
      setProjects(projs);
      setMessages(msgs);
      setWorkstations(wstations.workstations);
      setGraphNodes(graph.nodes);
      setGraphEdges(graph.edges);
      if (objs.objectives.length > 0) {
        const d = await fetchCollectiveObjectiveDetail(objs.objectives[0].id).catch(() => null);
        if (d) setLatestObjective(d);
      }
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load Living World");
    }
  }, [graphLevel]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    const onVis = () => setIsVisible(!document.hidden);
    document.addEventListener("visibilitychange", onVis);
    return () => document.removeEventListener("visibilitychange", onVis);
  }, []);

  useEffect(() => {
    let ws: WebSocket | null = null;
    let timer: number | null = null;
    let closed = false;

    const connect = () => {
      if (closed) return;
      ws = createEventsWebSocket(lastSeqRef.current);
      ws.onclose = () => {
        if (!closed) timer = window.setTimeout(connect, 3000);
      };
      ws.onmessage = (msg) => {
        try {
          const ev = JSON.parse(msg.data) as LiveEvent;
          lastSeqRef.current = Math.max(lastSeqRef.current, ev.seq);
          const reg = ev.metadata?.region;
          if (typeof reg === "string") setActiveRegion(reg);
          if (
            ev.event_type.startsWith("task_") ||
            ev.event_type.startsWith("message_") ||
            ev.event_type.startsWith("simulation_") ||
            ev.event_type.startsWith("agent_") ||
            ev.event_type === "collaboration_started"
          ) {
            void load();
          }
        } catch {
          // ignore
        }
      };
    };

    connect();
    return () => {
      closed = true;
      if (timer) window.clearTimeout(timer);
      ws?.close();
    };
  }, [load]);

  useEffect(() => {
    if (!hqMode) return;
    let cancelled = false;
    fetchCompanyFloorDetail(activeFloor)
      .then((res) => {
        if (cancelled) return;
        setFloorInfo(res.floor);
        setFloorDepts(res.departments);
        setFloorEmployees(res.employees);
      })
      .catch(() => {
        // fallback silently if company API isn't ready yet
      });
    return () => {
      cancelled = true;
    };
  }, [hqMode, activeFloor, world]);

  const switchFloor = (nextFloor: number) => {
    const clamped = Math.max(0, Math.min(10, nextFloor));
    if (clamped === activeFloor) return;
    setActiveFloor(clamped);
    setSelectedAgentId(null);
    setElevatorBanner(clamped === 0 ? "Elevator -> Ground Floor Lobby" : `Elevator -> Floor ${clamped}`);
    window.setTimeout(() => setElevatorBanner(null), 1600);
  };

  const hqWorldAgents = useMemo<WorldAgent[]>(() => {
    if (!hqMode || floorEmployees.length === 0) return [];
    const locIds = (world?.locations ?? []).map((l) => l.id);
    return floorEmployees.map((emp, idx) => {
      const mappedState =
        emp.is_paused === 1
          ? "paused"
          : emp.status === "working" || emp.status === "running"
          ? "working"
          : emp.status === "waiting_approval" || emp.status === "blocked"
          ? "blocked"
          : emp.status === "failed"
          ? "error"
          : "idle";
      const locId = locIds[idx % Math.max(locIds.length, 1)] ?? "neural_core";
      return {
        id: emp.id,
        name: emp.name,
        role: emp.role,
        description: `${emp.department_id} • Floor ${emp.floor_number} • ${emp.memory_namespace}`,
        avatar_color: emp.department_id === "dept-executive" ? "#fbbf24" : "#38bdf8",
        home_location_id: locId,
        current_location_id: locId,
        current_task_id: emp.current_task_id,
        objective: emp.current_task_id ? `Task ${emp.current_task_id}` : `${emp.role} (Floor ${emp.floor_number})`,
        state: mappedState,
        status_message: `${emp.tasks_completed} tasks completed`,
        project_id: null,
        is_paused: emp.is_paused,
        updated_at: new Date().toISOString(),
      };
    });
  }, [hqMode, floorEmployees, world?.locations]);

  const displayedAgents = useMemo(
    () => (hqMode && hqWorldAgents.length > 0 ? hqWorldAgents : world?.agents ?? []),
    [hqMode, hqWorldAgents, world?.agents]
  );

  const selectedAgent = useMemo(
    () => displayedAgents.find((a) => a.id === selectedAgentId) ?? null,
    [displayedAgents, selectedAgentId]
  );

  const selectedTitanEmployee = useMemo(
    () => floorEmployees.find((e) => e.id === selectedAgentId) ?? null,
    [floorEmployees, selectedAgentId]
  );

  const navGrid = useMemo(
    () => buildWorldNavGrid(world?.locations ?? []),
    [world?.locations]
  );

  const quality: WorldQuality = normalizeQualityTier(world?.settings.quality_preset);
  const paused = Boolean(world?.settings.is_paused);
  const speed = world?.settings.simulation_speed ?? 1.0;

  // Read-only debug hook for test verification
  useEffect(() => {
    (window as unknown as Record<string, unknown>).__NEURON_WORLD_DEBUG__ = {
      quality,
      cameraMode,
      camDistance,
      camFov,
      getCharacters: () =>
        Object.fromEntries(
          Object.entries(controllersRef.current).map(([id, c]) => [id, c.report_status()])
        ),
    };
  }, [quality, cameraMode, camDistance, camFov]);

  const handleAssign = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!objective.trim()) return;
    setBusy(true);
    setError(null);
    try {
      await assignWorldTask(objective.trim(), projectId || null);
      setObjective("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Task assignment failed");
    } finally {
      setBusy(false);
    }
  };

  const handleAgentPauseToggle = async (ag: WorldAgent) => {
    try {
      if (ag.id.startsWith("titan-emp-") || ag.id.includes(":titan-emp-")) {
        if (ag.is_paused) await resumeCompanyEmployee(ag.id);
        else await pauseCompanyEmployee(ag.id);
        const res = await fetchCompanyFloorDetail(activeFloor);
        setFloorEmployees(res.employees);
        return;
      }
      if (ag.is_paused) await resumeWorldAgent(ag.id);
      else await pauseWorldAgent(ag.id);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to toggle agent pause");
    }
  };

  const handleAgentCommand = async (
    ag: WorldAgent,
    action: "move" | "return_home" | "interact" | "assign_task",
    opts?: { location_id?: string; objective?: string }
  ) => {
    setError(null);
    try {
      await commandWorldAgent(ag.id, {
        action,
        location_id: opts?.location_id ?? null,
        objective: opts?.objective ?? null,
        project_id: projectId || null,
      });
      if (action === "assign_task") setAgentTaskInput("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Command failed");
    }
  };

  const handleTogglePause = async () => {
    if (!world) return;
    if (world.settings.is_paused) await resumeWorldSimulation();
    else await pauseWorldSimulation();
    await load();
  };

  const handleReset = async () => {
    await resetWorldSimulation();
    await load();
  };

  const dpr: [number, number] =
    quality === "low"
      ? [1, 1]
      : quality === "medium"
      ? [1, 1.25]
      : quality === "high"
      ? [1, 1.5]
      : [1, 2];
  const locationMap = new Map(world?.locations.map((l) => [l.id, l]) ?? []);

  // Day/Night studio lighting curves (restrained cinematic grading, zero excessive neon)
  const isDay = ambientPhase >= 0.32;
  const bgHex = isDay ? "#141d2e" : "#090f1b";
  const fogHex = isDay ? "#162033" : "#090f1b";
  const keyIntensity = quality === "low" ? 1.3 : 1.55 + ambientPhase * 0.75;
  const keyColor = isDay ? "#fff6eb" : "#cbd5e1";
  const skyColor = isDay ? "#dbeafe" : "#64748b";
  const groundBounceColor = isDay ? "#263142" : "#0f172a";

  const selectedCtrl = selectedAgent ? controllersRef.current[selectedAgent.id] : null;
  const selectedProfile = selectedAgent
    ? CHARACTER_PROFILES[selectedAgent.name] ?? CHARACTER_PROFILES.ORION
    : null;

  return (
    <div className="relative flex h-full w-full flex-col overflow-hidden bg-obsidian-950">
      {/* Compact Floating Control Bar */}
      <div className="z-10 flex flex-wrap items-center justify-between gap-2 border-b border-zinc-800/80 bg-obsidian-900/90 px-4 py-2 backdrop-blur">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-cyan-400" />
          <span className="text-xs font-semibold text-zinc-100">
            {paused ? "Simulation Paused" : `Active (${speed}x)`}
          </span>
          <div className="hidden md:flex items-center gap-1.5 pl-2 text-[11px] text-zinc-400">
            <Clock className="h-3.5 w-3.5 text-cyan-400" />
            <input
              type="range"
              min={0}
              max={1}
              step={0.05}
              value={ambientPhase}
              onChange={(e) => setAmbientPhase(Number(e.target.value))}
              className="h-1 w-20 accent-cyan-400"
              title="Day / Night Atmospheric Cycle"
            />
            <span className="text-[10px] text-zinc-500">{isDay ? "Day" : "Night"}</span>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
          <select
            value={cameraMode}
            onChange={(e) => setCameraMode(e.target.value as CameraMode)}
            className="rounded-md border border-zinc-800 bg-obsidian-950 px-2 py-1 text-[11px] text-cyan-300 outline-none"
            title="Camera Viewpoint Preset"
          >
            <option value="overview">Team Overview</option>
            <option value="third_person">Third-Person Exploration</option>
            <option value="cinematic">Cinematic Overview</option>
            <option value="character_focus">Character Focus</option>
            <option value="workstation">Workstation View</option>
            <option value="top_down">Top-Down World</option>
            <option value="free">Free Camera</option>
            <option value="full_body">Full-Body View</option>
            <option value="face_closeup">Face Close-Up</option>
            <option value="three_quarter_portrait">3/4 Portrait</option>
            <option value="side_portrait">Side Portrait</option>
            <option value="follow">Follow Selected</option>
            <option value="desk">Desk Over-Shoulder</option>
            <option value="eye_level">Eye-Level View</option>
            <option value="meeting">Meeting Room</option>
            <option value="neural_core">Neural Core</option>
            <option value="district">Selected District</option>
          </select>

          <label className="hidden xl:flex items-center gap-1 text-[10px] text-zinc-400" title="Camera Distance">
            Dist
            <input
              type="range"
              min={0.6}
              max={1.7}
              step={0.05}
              value={camDistance}
              onChange={(e) => setCamDistance(Number(e.target.value))}
              className="h-1 w-14 accent-cyan-400"
            />
          </label>
          <select
            value={camFov}
            onChange={(e) => setCamFov(Number(e.target.value))}
            className="hidden xl:block rounded-md border border-zinc-800 bg-obsidian-950 px-1.5 py-1 text-[10px] text-zinc-300"
            title="Camera Field of View"
          >
            <option value={35}>FOV 35°</option>
            <option value={44}>FOV 44°</option>
            <option value={58}>FOV 58°</option>
          </select>

          <button
            type="button"
            onClick={() => setCinematicHud((h) => !h)}
            className={`inline-flex items-center gap-1 rounded-md px-2 py-1 text-[10px] transition ${
              cinematicHud
                ? "bg-cyan-600 text-white"
                : "border border-zinc-800 bg-obsidian-950 text-zinc-300 hover:border-zinc-700"
            }`}
            title="Toggle Clean Cinematic HUD"
          >
            <Eye className="h-3 w-3" />
            HUD
          </button>
          <button
            type="button"
            onClick={() => setShowPerfHud((p) => !p)}
            className={`inline-flex items-center gap-1 rounded-md px-2 py-1 text-[10px] transition ${
              showPerfHud
                ? "bg-emerald-600 text-white"
                : "border border-zinc-800 bg-obsidian-950 text-zinc-400 hover:border-zinc-700"
            }`}
            title="Toggle Apple Silicon Performance HUD"
          >
            <Activity className="h-3 w-3" />
            Perf
          </button>
          <button
            type="button"
            onClick={() => setShowDiag((s) => !s)}
            className={`rounded-md px-2 py-1 text-[10px] transition ${
              showDiag
                ? "bg-amber-600 text-white"
                : "border border-zinc-800 bg-obsidian-950 text-zinc-400 hover:border-zinc-700"
            }`}
            title="Toggle Animation State Validation Diagnostics"
          >
            Diag
          </button>
          <span className="mx-1 text-zinc-700">|</span>
          {(["low", "medium", "high", "cinematic"] as const).map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => void updateWorldSettings({ quality_preset: q }).then(load)}
              className={`rounded-md px-2 py-1 text-[10px] uppercase transition-colors ${
                quality === q
                  ? "bg-indigo-600 text-white"
                  : "border border-zinc-800 bg-obsidian-950 text-zinc-400 hover:border-zinc-700"
              }`}
            >
              {q}
            </button>
          ))}
          <div className="flex items-center gap-1 rounded-md border border-zinc-800 bg-obsidian-950 p-0.5 text-[10px]">
            <button
              type="button"
              onClick={() => setHqMode((v) => !v)}
              className={`rounded px-2 py-0.5 font-semibold transition ${
                hqMode ? "bg-amber-500/20 text-amber-300" : "text-zinc-400 hover:text-zinc-200"
              }`}
              title="Toggle 11-Floor TITAN X HQ vs Lab Mode"
            >
              {hqMode ? "TITAN X HQ" : "Lab Mode"}
            </button>
            {hqMode && (
              <>
                <span className="text-zinc-700">|</span>
                {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((fl) => (
                  <button
                    key={fl}
                    type="button"
                    onClick={() => switchFloor(fl)}
                    className={`rounded px-1.5 py-0.5 font-mono transition ${
                      activeFloor === fl
                        ? fl === 10
                          ? "bg-amber-500/25 text-amber-200"
                          : "bg-cyan-500/25 text-cyan-200"
                        : "text-zinc-400 hover:text-zinc-200"
                    }`}
                    title={fl === 0 ? "Ground Floor Lobby" : fl === 10 ? "Floor 10: Executive HQ" : `Floor ${fl}`}
                  >
                    {fl === 0 ? "G" : fl}
                  </button>
                ))}
              </>
            )}
          </div>
          <div className="flex items-center gap-1 rounded-md border border-zinc-800 bg-obsidian-950 p-0.5 text-[10px]">
            {([1, 2, 3, 4] as const).map((lvl) => (
              <button
                key={lvl}
                type="button"
                onClick={() => setGraphLevel(lvl)}
                className={`rounded px-1.5 py-0.5 font-mono transition ${
                  graphLevel === lvl
                    ? "bg-cyan-500/20 text-cyan-300"
                    : "text-zinc-400 hover:text-zinc-200"
                }`}
                title={`Neural Graph Level ${lvl}`}
              >
                L{lvl}
              </button>
            ))}
            <button
              type="button"
              onClick={() => void syncLabDigitalTwin().then(() => load())}
              className="rounded px-1.5 py-0.5 text-emerald-300 hover:bg-emerald-500/15"
              title="Sync Mac Digital Twin Graph"
            >
              Sync
            </button>
          </div>

          <button
            type="button"
            onClick={() => void handleTogglePause()}
            className="inline-flex items-center gap-1 rounded-md border border-zinc-800 bg-obsidian-950 px-2.5 py-1 text-zinc-200 hover:border-zinc-700"
          >
            {paused ? <Play className="h-3 w-3 text-emerald-400" /> : <Pause className="h-3 w-3 text-amber-400" />}
            {paused ? "Resume" : "Pause"}
          </button>
          <button
            type="button"
            onClick={() => void handleReset()}
            className="inline-flex items-center gap-1 rounded-md border border-zinc-800 bg-obsidian-950 px-2.5 py-1 text-zinc-200 hover:border-zinc-700"
          >
            <RotateCcw className="h-3 w-3" />
            Reset
          </button>
          <button
            type="button"
            onClick={() => setPanelOpen((o) => !o)}
            className="inline-flex items-center gap-1 rounded-md border border-zinc-800 bg-obsidian-950 px-2 py-1 text-zinc-300 hover:border-cyan-500/40"
            title="Toggle Intelligence Panel"
          >
            {panelOpen ? <ChevronRight className="h-3.5 w-3.5" /> : <ChevronLeft className="h-3.5 w-3.5" />}
          </button>
        </div>
      </div>

      {error && (
        <div className="z-10 bg-rose-500/20 px-4 py-1.5 text-xs text-rose-200">{error}</div>
      )}

      {/* Main 3D Viewport + Collapsible Right Intelligence Panel */}
      <div className="relative flex flex-1 overflow-hidden">
        <div className="relative flex-1">
          {showPerfHud && perfSnap && (
            <div className="pointer-events-none absolute left-3 top-3 z-20 rounded-lg border border-zinc-700/80 bg-obsidian-950/85 px-3 py-2 font-mono text-[10px] text-zinc-200 backdrop-blur">
              <div className="text-emerald-400 font-semibold">
                {perfSnap.fps} FPS (p95 {perfSnap.frameMsP95} ms) · DPR {perfSnap.dpr}
              </div>
              <div className="text-zinc-400">
                Calls: {perfSnap.drawCalls} · Tris: {perfSnap.triangles.toLocaleString()}
              </div>
              <div className="text-zinc-400">
                Geoms: {perfSnap.geometries} · Tex: {perfSnap.textures} · Heap:{" "}
                {perfSnap.jsHeapMB ?? "n/a"} MB
              </div>
            </div>
          )}

          {!webglSupported ? (
            <div className="flex h-full flex-col items-center justify-center p-8 text-center text-xs text-zinc-400">
              <p className="font-semibold text-amber-300">WebGL Unavailable — 2D Fallback Active</p>
              <p className="mt-1 max-w-md">
                3D rendering is unavailable in this environment. Agent simulation, task dispatch, and live communications remain operational.
              </p>
            </div>
          ) : (
            <ErrorBoundary title="3D Living World Scene Recovery">
              <Canvas
                shadows={quality !== "low"}
                dpr={dpr}
                frameloop={isVisible ? "always" : "demand"}
                gl={{
                  antialias: true,
                  powerPreference: "high-performance",
                  toneMapping: THREE.ACESFilmicToneMapping,
                  toneMappingExposure: isDay ? 1.08 : 1.02,
                }}
                camera={{ position: [0, 17, 26], fov: 44 }}
              >
                <color attach="background" args={[bgHex]} />
                <fog attach="fog" args={[fogHex, isDay ? 42 : 36, isDay ? 98 : 88]} />
                <hemisphereLight args={[skyColor, groundBounceColor, isDay ? 0.95 : 0.6]} />
                <ambientLight intensity={isDay ? 0.42 : 0.25} />
                <directionalLight
                  position={[18, 28, 16]}
                  intensity={keyIntensity}
                  color={keyColor}
                  castShadow={quality !== "low"}
                  shadow-mapSize-width={quality === "high" || quality === "cinematic" ? 2048 : 1024}
                  shadow-mapSize-height={quality === "high" || quality === "cinematic" ? 2048 : 1024}
                  shadow-camera-left={-32}
                  shadow-camera-right={32}
                  shadow-camera-top={32}
                  shadow-camera-bottom={-32}
                  shadow-camera-near={1}
                  shadow-camera-far={95}
                  shadow-bias={-0.0003}
                  shadow-normalBias={0.03}
                />
                {/* Soft Architectural Rim & Fill Lights */}
                <directionalLight position={[-14, 12, -16]} intensity={isDay ? 0.65 : 0.45} color="#fde68a" />
                <directionalLight position={[12, 9, -18]} intensity={0.55} color="#bfdbfe" />
                <pointLight position={[0, 6.5, 0]} intensity={1.4} color="#38bdf8" distance={28} />

                {quality !== "low" && (
                  <Environment resolution={128}>
                    <Lightformer form="rect" intensity={1.5} color="#fff7ed" position={[0, 8, -6]} scale={[14, 6, 1]} target={[0, 0, 0]} />
                    <Lightformer form="rect" intensity={0.95} color="#bae6fd" position={[-10, 4, 8]} scale={[10, 4, 1]} target={[0, 0, 0]} />
                    <Lightformer form="ring" intensity={0.65} color="#93c5fd" position={[0, 10, 0]} rotation={[Math.PI / 2, 0, 0]} scale={[12, 12, 1]} />
                  </Environment>
                )}

                {quality !== "low" && (
                  <ContactShadows
                    position={[0, 0.005, 0]}
                    opacity={0.35}
                    scale={68}
                    blur={2.2}
                    far={5}
                    frames={1}
                    resolution={256}
                  />
                )}

                {(quality === "high" || quality === "cinematic") && world?.settings.effects_enabled === 1 && (
                  <Stars radius={58} depth={25} count={quality === "cinematic" ? 900 : 500} factor={2.2} fade speed={0.25} />
                )}

                <LabEnvironment3D
                  quality={quality}
                  paused={paused}
                  timeOfDay={ambientPhase}
                  floorNumber={hqMode ? activeFloor : 1}
                />
                <WorldDistricts3D
                  locations={world?.locations ?? []}
                  workstations={workstations}
                  quality={quality}
                  showLabels={!cinematicHud && quality !== "low" && cameraMode !== "follow" && cameraMode !== "desk" && cameraMode !== "third_person"}
                  onSelectDistrict={(loc) => {
                    setSelectedDistrict(loc);
                    setCameraMode("district");
                  }}
                  onSelectWorkstation={(loc, ws) => {
                    setSelectedDistrict(loc);
                    if (ws) {
                      setSelectedWorkstation(ws);
                      setSelectedNodeDetail(null);
                      setPanelOpen(true);
                    }
                  }}
                />
                <NeuralCore3D
                  activeRegion={activeRegion}
                  quality={quality}
                  speed={speed}
                  paused={paused}
                  graphNodes={graphNodes}
                  graphEdges={graphEdges}
                  selectedNodeId={selectedNodeDetail?.entity.id ?? null}
                  onSelectNode={(node) => {
                    void fetchLabEntityDetail(node.id).then((d) => {
                      setSelectedNodeDetail(d);
                      setSelectedWorkstation(null);
                      setPanelOpen(true);
                    });
                  }}
                />

                {displayedAgents.map((agent, idx) => (
                  <AgentCharacter3D
                    key={agent.id}
                    agent={agent}
                    targetLocation={locationMap.get(agent.current_location_id)}
                    selected={selectedAgent?.id === agent.id}
                    onSelect={(ag) => {
                      setSelectedAgentId(ag.id);
                      setCameraMode("character_focus");
                    }}
                    paused={paused}
                    speed={speed}
                    indexOffset={idx}
                    quality={quality}
                    showLabels={!cinematicHud}
                    navGrid={navGrid}
                    onDiagnostic={
                      showDiag
                        ? (d) =>
                            setDiagnostics((prev) => ({
                              ...prev,
                              [d.agentId]: d,
                            }))
                        : undefined
                    }
                    agentPositionsRef={agentPositionsRef}
                    agentYawsRef={agentYawsRef}
                    controllersRef={controllersRef}
                    totalAgents={displayedAgents.length || 10}
                  />
                ))}

                <WorldPerfProbe onSample={showPerfHud ? setPerfSnap : undefined} />
                <WorldCameraRig
                  mode={cameraMode}
                  selectedAgent={selectedAgent}
                  selectedDistrict={selectedDistrict}
                  locations={world?.locations ?? []}
                  agentPositionsRef={agentPositionsRef}
                  agentYawsRef={agentYawsRef}
                  controlsRef={controlsRef}
                  distanceScale={camDistance}
                  fov={camFov}
                />
                <OrbitControls
                  ref={controlsRef}
                  enableDamping
                  dampingFactor={0.07}
                  maxPolarAngle={Math.PI / 2 - 0.05}
                  minPolarAngle={0.14}
                  maxDistance={46}
                  minDistance={1.5}
                />
              </Canvas>
            </ErrorBoundary>
          )}
        </div>

        {/* Collapsible Right Intelligence & Character Inspector Panel */}
        {panelOpen && !cinematicHud && (
          <aside className="flex w-80 shrink-0 flex-col border-l border-zinc-800/80 bg-obsidian-900/95 backdrop-blur">
            <div className="border-b border-zinc-800/80 p-3">
              <div className="flex items-center justify-between text-xs font-semibold text-zinc-200">
                <span className="flex items-center gap-1.5">
                  <Users className="h-3.5 w-3.5 text-cyan-400" />
                  {hqMode && floorInfo
                    ? `${floorInfo.name} (${displayedAgents.length})`
                    : `Digital Agents (${displayedAgents.length})`}
                </span>
              </div>
              {hqMode && floorDepts.length > 0 && (
                <div className="mt-1 text-[10px] text-amber-300/90">
                  {floorDepts.map((d) => d.name).join(" • ")}
                </div>
              )}
              {elevatorBanner && (
                <div className="mt-1.5 rounded border border-cyan-500/40 bg-cyan-500/15 px-2 py-1 text-[10px] font-mono text-cyan-200">
                  {elevatorBanner}
                </div>
              )}
              <div className="mt-2 grid grid-cols-2 gap-1.5 max-h-52 overflow-y-auto pr-0.5">
                {displayedAgents.map((a) => (
                  <button
                    key={a.id}
                    type="button"
                    onClick={() => {
                      setSelectedAgentId(a.id);
                      setCameraMode("character_focus");
                    }}
                    className={`rounded-lg border px-2 py-1.5 text-left text-[11px] transition-colors ${
                      selectedAgent?.id === a.id
                        ? "border-cyan-500/60 bg-obsidian-800"
                        : "border-zinc-800 bg-obsidian-950/80 hover:border-zinc-700"
                    }`}
                  >
                    <div className="font-mono font-bold" style={{ color: a.avatar_color }}>
                      {a.name}
                    </div>
                    <div className="truncate text-[10px] text-zinc-400">
                      {a.is_paused ? "Paused" : a.state}
                    </div>
                  </button>
                ))}
              </div>
            </div>

            {selectedAgent && selectedProfile && (
              <div className="border-b border-zinc-800/80 bg-obsidian-950/70 p-3 text-[11px] space-y-2">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="font-mono font-bold text-zinc-100">
                      {selectedAgent.name} — {selectedProfile.archetypeLabel}
                    </div>
                    <div className="text-[10px] text-zinc-400">{selectedAgent.role}</div>
                  </div>
                  <button
                    type="button"
                    onClick={() => void handleAgentPauseToggle(selectedAgent)}
                    className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-[10px] ${
                      selectedAgent.is_paused
                        ? "bg-emerald-600/20 text-emerald-300 border border-emerald-500/40"
                        : "bg-amber-600/20 text-amber-300 border border-amber-500/40"
                    }`}
                  >
                    {selectedAgent.is_paused ? "Resume" : "Pause"}
                  </button>
                </div>

                <p className="text-[10px] text-zinc-400">{selectedProfile.personality}</p>

                <div className="grid grid-cols-2 gap-1 font-mono text-[10px]">
                  <span className="text-zinc-500">Backend: <strong className="text-zinc-200">{selectedAgent.state}</strong></span>
                  <span className="text-zinc-500">FSM: <strong className="text-cyan-300">{selectedCtrl?.record.state ?? "IDLE"}</strong></span>
                  <span className="text-zinc-500">Anim: <strong className="text-emerald-300">{selectedCtrl?.record.currentAnimation ?? "sit"}</strong></span>
                  <span className="text-zinc-500 truncate">Loc: <strong className="text-zinc-200">{locationMap.get(selectedAgent.current_location_id)?.name ?? selectedAgent.current_location_id}</strong></span>
                </div>

                <div className="text-[10px] text-zinc-300">
                  Task: <span className="text-zinc-400">{selectedAgent.objective || selectedAgent.status_message}</span>
                </div>

                {selectedTitanEmployee && (
                  <div className="flex items-center justify-between rounded border border-amber-500/30 bg-amber-500/10 px-2 py-1 text-[10px]">
                    <span className="text-amber-200 truncate">
                      Dept: {selectedTitanEmployee.department_id} • #{selectedTitanEmployee.employee_number}
                    </span>
                    <button
                      type="button"
                      onClick={() =>
                        void speakCompanyVoice(
                          selectedTitanEmployee.id,
                          `${selectedTitanEmployee.name}, ${selectedTitanEmployee.role}, reporting from Floor ${selectedTitanEmployee.floor_number}.`,
                          "agent_conversation"
                        )
                      }
                      className="rounded bg-amber-500/25 px-1.5 py-0.5 font-semibold text-amber-100 hover:bg-amber-500/40"
                    >
                      Speak
                    </button>
                  </div>
                )}

                {/* Interactive Agent Controls: Move, Interact, Return Home */}
                <div className="flex items-center gap-1 pt-1">
                  <select
                    value={moveTargetLocId}
                    onChange={(e) => setMoveTargetLocId(e.target.value)}
                    className="flex-1 rounded border border-zinc-800 bg-zinc-900 px-1.5 py-1 text-[10px] text-zinc-200"
                  >
                    {world?.locations.map((loc) => (
                      <option key={loc.id} value={loc.id}>{loc.name}</option>
                    ))}
                  </select>
                  <button
                    type="button"
                    onClick={() => void handleAgentCommand(selectedAgent, "move", { location_id: moveTargetLocId })}
                    className="inline-flex items-center gap-1 rounded bg-cyan-600/25 border border-cyan-500/40 px-2 py-1 text-[10px] text-cyan-200 hover:bg-cyan-600/40"
                    title="Command character to move"
                  >
                    <Navigation className="h-3 w-3" /> Move
                  </button>
                </div>

                <div className="flex gap-1">
                  <button
                    type="button"
                    onClick={() => void handleAgentCommand(selectedAgent, "interact", { location_id: selectedAgent.current_location_id })}
                    className="flex-1 rounded border border-zinc-700 bg-zinc-800/80 px-2 py-1 text-[10px] text-zinc-200 hover:bg-zinc-700"
                  >
                    Interact
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleAgentCommand(selectedAgent, "return_home")}
                    className="inline-flex items-center justify-center gap-1 flex-1 rounded border border-zinc-700 bg-zinc-800/80 px-2 py-1 text-[10px] text-zinc-200 hover:bg-zinc-700"
                  >
                    <Home className="h-3 w-3" /> Home
                  </button>
                </div>

                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    if (agentTaskInput.trim()) {
                      void handleAgentCommand(selectedAgent, "assign_task", { objective: agentTaskInput.trim() });
                    }
                  }}
                  className="flex gap-1"
                >
                  <input
                    type="text"
                    value={agentTaskInput}
                    onChange={(e) => setAgentTaskInput(e.target.value)}
                    placeholder={`Assign task to ${selectedAgent.name}...`}
                    className="flex-1 rounded border border-zinc-800 bg-zinc-950 px-2 py-1 text-[10px] text-zinc-100 placeholder:text-zinc-600"
                  />
                  <button
                    type="submit"
                    disabled={!agentTaskInput.trim() || Boolean(selectedAgent.is_paused)}
                    className="rounded bg-emerald-600 px-2 py-1 text-[10px] text-white disabled:bg-zinc-800 disabled:text-zinc-500"
                  >
                    Run
                  </button>
                </form>
              </div>
            )}

            {showDiag && (
              <div className="border-b border-zinc-800/80 bg-amber-500/5 px-3 py-2 text-[10px]">
                <div className="font-semibold text-amber-300">Animation Validation Diagnostics</div>
                <div className="mt-1 space-y-1">
                  {Object.values(diagnostics).map((d) => (
                    <div key={d.agentId} className="flex items-center justify-between text-zinc-300">
                      <span>{d.agentName}: {d.visualState} ({d.activeClip})</span>
                      <span className={d.warnings.length ? "text-rose-300" : "text-emerald-300"}>
                        {d.warnings.length ? d.warnings.join(", ") : d.deskAligned ? "OK" : "Moving"}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {selectedWorkstation && (
              <div className="border-b border-zinc-800/80 bg-cyan-500/5 px-3 py-2.5">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-semibold text-cyan-300">
                    {selectedWorkstation.agent_name} Workstation
                  </span>
                  <button
                    type="button"
                    onClick={() => setSelectedWorkstation(null)}
                    className="text-[10px] text-zinc-400 hover:text-zinc-200"
                  >
                    Close
                  </button>
                </div>
                <p className="mt-1 text-[11px] font-medium text-zinc-200">
                  {selectedWorkstation.current_task}
                </p>
                <p className="mt-0.5 text-[10px] text-zinc-400">
                  {selectedWorkstation.active_operation}
                </p>
                {selectedWorkstation.tool_invoked && (
                  <p className="mt-0.5 font-mono text-[10px] text-emerald-300">
                    {selectedWorkstation.tool_invoked} • {selectedWorkstation.task_status}
                  </p>
                )}
              </div>
            )}

            {selectedNodeDetail && (
              <div className="border-b border-zinc-800/80 bg-indigo-500/5 px-3 py-2.5">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-semibold text-indigo-300">
                    {selectedNodeDetail.entity.label} ({selectedNodeDetail.entity.entity_type})
                  </span>
                  <button
                    type="button"
                    onClick={() => setSelectedNodeDetail(null)}
                    className="text-[10px] text-zinc-400 hover:text-zinc-200"
                  >
                    Close
                  </button>
                </div>
                <p className="mt-1 truncate font-mono text-[10px] text-zinc-400">
                  {selectedNodeDetail.entity.identifier}
                </p>
                <p className="mt-1 text-[10px] text-zinc-400">
                  Parents: {selectedNodeDetail.parents.length} • Children: {selectedNodeDetail.children.length}
                </p>
              </div>
            )}

            <div className="flex-1 overflow-y-auto p-3 space-y-2 text-[11px]">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-zinc-500">
                Live Communications ({messages.length})
              </div>
              {messages.length === 0 ? (
                <div className="text-zinc-500">Dispatch an objective below to observe agent collaboration.</div>
              ) : (
                messages.slice(0, 25).map((m) => (
                  <div key={m.id} className="rounded-lg border border-zinc-800/80 bg-obsidian-950/80 p-2">
                    <div className="font-mono text-[10px] text-cyan-300">
                      {m.sender_id.replace("agent-", "").toUpperCase()} →{" "}
                      {m.receiver_id ? m.receiver_id.replace("agent-", "").toUpperCase() : "ALL"}
                    </div>
                    <div className="mt-0.5 text-zinc-200">{m.message_content}</div>
                  </div>
                ))
              )}
            </div>
          </aside>
        )}
      </div>

      {/* Bottom Task Dispatch Bar */}
      <form
        onSubmit={(e) => void handleAssign(e)}
        className="z-10 flex flex-wrap items-center gap-2 border-t border-zinc-800/80 bg-obsidian-900/95 px-4 py-2.5"
      >
        <select
          value={projectId}
          onChange={(e) => setProjectId(e.target.value)}
          className="rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-1.5 text-xs text-zinc-200 focus:border-cyan-500 focus:outline-none"
        >
          <option value="">Auto-detect Project</option>
          {projects.map((p) => (
            <option key={p.id} value={p.id}>{p.name}</option>
          ))}
        </select>
        <input
          type="text"
          value={objective}
          onChange={(e) => setObjective(e.target.value)}
          placeholder="Assign objective to ORION & digital agents..."
          className="flex-1 rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-1.5 text-xs text-zinc-100 placeholder:text-zinc-500 focus:border-cyan-500 focus:outline-none"
        />
        <button
          type="submit"
          disabled={busy || !objective.trim() || paused}
          className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-600 px-4 py-1.5 text-xs font-medium text-white hover:bg-cyan-500 disabled:bg-zinc-800 disabled:text-zinc-500"
        >
          <Send className="h-3.5 w-3.5" />
          {busy ? "Running..." : "Dispatch Agents"}
        </button>
      </form>

      {!cinematicHud && (
        <BottomActivityDock
          agents={world?.agents ?? []}
          messages={messages}
          events={(world?.recent_tasks ?? []).map((t) => ({
            id: t.id,
            event_type: t.status,
            summary: t.objective,
          }))}
          workstations={workstations}
          latestObjective={latestObjective}
        />
      )}
    </div>
  );
}
