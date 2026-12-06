import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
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
  fetchCompanyDashboard,
  fetchCompanyEmployees,
  fetchCompanyFloorDetail,
  pauseCompanyEmployee,
  resumeCompanyEmployee,
  speakCompanyVoice,
  trainCompanyEmployee,
  type CompanyDashboard,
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
import { resolveCharacterProfile } from "../components/world/characterCatalog120";
import { LabEnvironment3D } from "../components/world/LabEnvironment3D";
import { BuildingExterior3D } from "../components/world/BuildingExterior3D";
import { COMMAND_SCREENS, type CommandModuleId } from "../components/world/NeuralCommandCenter3D";
import type { HQCameraPreset } from "../components/world/FuturisticHQ3D";
import { UnifiedVisitorController } from "../components/world/UnifiedVisitorController";
import {
  CINEMATIC_TOUR_STOPS,
  CinematicTourOverlay,
  WebGLFallbackView,
} from "../components/world/CinematicTourOverlay";

const FuturisticHQ3D = lazy(() =>
  import("../components/world/FuturisticHQ3D").then((m) => ({ default: m.FuturisticHQ3D }))
);
const NeuralCommandCenter3D = lazy(() =>
  import("../components/world/NeuralCommandCenter3D").then((m) => ({ default: m.NeuralCommandCenter3D }))
);
import {
  DEFAULT_VISITOR_APPEARANCE,
  VisitorCharacter3D,
  type VisitorAppearanceConfig,
} from "../components/world/VisitorCharacter3D";
import { BODY_PROFILE_LIST } from "../components/world/bodyProfiles";
import { LivingWorldSettingsModal } from "../components/world/LivingWorldSettingsModal";
import {
  lightingPresetToPhase,
  loadLivingWorldSettings,
  saveLivingWorldSettings,
  type LivingWorldSettings,
} from "../components/world/worldSettings";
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
  const [panelOpen, setPanelOpen] = useState(false);
  const [showDevTools, setShowDevTools] = useState(false);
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
  const [floorEmployees, setFloorEmployees] = useState<CompanyEmployee[]>([]);
  const [elevatorBanner, setElevatorBanner] = useState<string | null>(null);
  const [worldMode, setWorldMode] = useState<"hq" | "command" | "exterior" | "office" | "visitor">("hq");
  const [sceneMode, setSceneMode] = useState<"exterior" | "interior">("interior");
  const [hqCutaway, setHqCutaway] = useState(true);
  const [hqCameraPreset, setHqCameraPreset] = useState<HQCameraPreset>("atrium");
  const [hqCameraNonce, setHqCameraNonce] = useState(0);
  const [companyDash, setCompanyDash] = useState<CompanyDashboard | null>(null);
  const [allCompanyEmployees, setAllCompanyEmployees] = useState<CompanyEmployee[]>([]);
  const [selectedHqEmployee, setSelectedHqEmployee] = useState<CompanyEmployee | null>(null);
  const [activeCommandModule, setActiveCommandModule] = useState<CommandModuleId>("orchestrator");
  const [tourActive, setTourActive] = useState(false);
  const [tourStep, setTourStep] = useState(0);
  const [tourPlaying, setTourPlaying] = useState(true);
  const [isMobile, setIsMobile] = useState(() => (typeof window !== "undefined" ? window.innerWidth < 768 : false));
  const [reducedMotion, setReducedMotion] = useState(() =>
    typeof window !== "undefined" && window.matchMedia
      ? window.matchMedia("(prefers-reduced-motion: reduce)").matches
      : false
  );
  const [viewSettings, setViewSettings] = useState<LivingWorldSettings>(() => loadLivingWorldSettings());
  const [previousSettings, setPreviousSettings] = useState<LivingWorldSettings>(() => loadLivingWorldSettings());
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [visitorFirstPerson, setVisitorFirstPerson] = useState(false);
  const [visitorPaused, setVisitorPaused] = useState(false);
  const [visitorPrompt, setVisitorPrompt] = useState<string | null>(null);
  const [visitorTeleport, setVisitorTeleport] = useState<[number, number, number] | null>(null);
  const [visitorTeleportNonce, setVisitorTeleportNonce] = useState(0);
  const isUnifiedHqScene = worldMode === "hq" || worldMode === "office" || worldMode === "visitor";
  const [visitorDialog, setVisitorDialog] = useState<null | "elevator" | "reception" | "customize">(null);
  const [visitorAppearance, setVisitorAppearance] = useState<VisitorAppearanceConfig>(() => {
    try {
      const raw = window.localStorage.getItem("neuron.visitor_appearance.v1");
      return raw ? { ...DEFAULT_VISITOR_APPEARANCE, ...JSON.parse(raw) } : DEFAULT_VISITOR_APPEARANCE;
    } catch {
      return DEFAULT_VISITOR_APPEARANCE;
    }
  });
  const [ceoRequestNote, setCeoRequestNote] = useState<string | null>(null);
  const visitorPosRef = useRef<THREE.Vector3>(new THREE.Vector3(0, 0.305, 22));
  const visitorYawRef = useRef<number>(Math.PI);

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
        setFloorInfo(res);
        setFloorEmployees(res.employees ?? []);
      })
      .catch(() => {
        // fallback silently if company API isn't ready yet
      });
    return () => {
      cancelled = true;
    };
  }, [hqMode, activeFloor, world]);

  const switchFloor = (nextFloor: number) => {
    const maxAllowed = worldMode === "visitor" ? viewSettings.visitorAllowedMaxFloor : 10;
    const clamped = Math.max(0, Math.min(maxAllowed, nextFloor));
    if (nextFloor > maxAllowed && worldMode === "visitor") {
      setElevatorBanner(`Visitor access restricted to Floors 0–${maxAllowed}`);
      window.setTimeout(() => setElevatorBanner(null), 1800);
      return;
    }
    if (clamped === activeFloor && sceneMode === "interior") return;
    setSceneMode("interior");
    setActiveFloor(clamped);
    setSelectedAgentId(null);
    setElevatorBanner(clamped === 0 ? "Elevator -> Ground Floor Lobby" : `Elevator -> Floor ${clamped}`);
    window.setTimeout(() => setElevatorBanner(null), 1600);
  };

  useEffect(() => {
    const onResize = () => setIsMobile(window.innerWidth < 768);
    window.addEventListener("resize", onResize);
    const mq = window.matchMedia?.("(prefers-reduced-motion: reduce)");
    const onMotion = (e: MediaQueryListEvent) => setReducedMotion(e.matches);
    mq?.addEventListener?.("change", onMotion);
    return () => {
      window.removeEventListener("resize", onResize);
      mq?.removeEventListener?.("change", onMotion);
    };
  }, []);

  const loadCompanyWorldData = useCallback(async () => {
    try {
      const [dash, emps] = await Promise.all([
        fetchCompanyDashboard(),
        fetchCompanyEmployees({ limit: 120 }),
      ]);
      setCompanyDash(dash);
      setAllCompanyEmployees(emps);
    } catch {
      // keep previous snapshot if offline
    }
  }, []);

  useEffect(() => {
    void loadCompanyWorldData();
    const id = window.setInterval(() => {
      if (isVisible) void loadCompanyWorldData();
    }, 12000);
    return () => window.clearInterval(id);
  }, [loadCompanyWorldData, isVisible]);

  const enterBuildingMode = (mode: "hq" | "command" | "exterior" | "office" | "visitor") => {
    setWorldMode(mode);
    setVisitorPaused(false);
    setVisitorDialog(null);
    setSelectedHqEmployee(null);
    if (mode === "hq") {
      setSceneMode("exterior");
      setHqCutaway(true);
      setHqCameraPreset("atrium");
      setHqCameraNonce((n) => n + 1);
    } else if (mode === "command") {
      setSceneMode("interior");
      setCameraMode("overview");
    } else if (mode === "office") {
      setSceneMode("interior");
      setHqCutaway(true);
      setHqCameraPreset("upper_floor");
      setHqCameraNonce((n) => n + 1);
    } else if (mode === "visitor") {
      setActiveFloor(0);
      setHqCutaway(true);
      setVisitorTeleport(null);
      setVisitorTeleportNonce((n) => n + 1);
    } else {
      setSceneMode("exterior");
      setCameraMode("exterior_building");
    }
  };

  const applyTourStep = useCallback((idx: number) => {
    const clamped = ((idx % CINEMATIC_TOUR_STOPS.length) + CINEMATIC_TOUR_STOPS.length) % CINEMATIC_TOUR_STOPS.length;
    setTourStep(clamped);
    const stop = CINEMATIC_TOUR_STOPS[clamped];
    if (!stop) return;
    setWorldMode(stop.scene);
    if (stop.scene === "hq") {
      setSceneMode("exterior");
      setHqCutaway(Boolean(stop.cutaway));
      if (typeof stop.floor === "number") setActiveFloor(stop.floor);
      setCameraMode("exterior_building");
    } else if (stop.scene === "command") {
      setSceneMode("interior");
      setCameraMode("overview");
    } else {
      setSceneMode("interior");
      if (typeof stop.floor === "number") setActiveFloor(stop.floor);
      setCameraMode("overview");
    }
  }, []);

  const hqWorldAgents = useMemo<WorldAgent[]>(() => {
    if (!hqMode || floorEmployees.length === 0) return [];
    const locIds = (world?.locations ?? [])
      .filter((l) => l.id !== "neural_core")
      .map((l) => l.id);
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

  const displayedAgents = useMemo(() => {
    if (!viewSettings.characterVisibility) return [];
    const base = hqMode && hqWorldAgents.length > 0 ? hqWorldAgents : world?.agents ?? [];
    const count = Math.max(1, Math.round(base.length * viewSettings.crowdDensity));
    return base.slice(0, count);
  }, [hqMode, hqWorldAgents, world?.agents, viewSettings.characterVisibility, viewSettings.crowdDensity]);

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

  const quality: WorldQuality = normalizeQualityTier(
    viewSettings.quality === "ultra" ? "cinematic" : viewSettings.quality
  );
  const paused = Boolean(world?.settings.is_paused) || (worldMode === "visitor" && visitorPaused);
  const speed = world?.settings.simulation_speed ?? 1.0;

  // Sync lighting preset -> ambientPhase
  useEffect(() => {
    if (viewSettings.lightingPreset === "auto_cycle") {
      const id = window.setInterval(() => {
        setAmbientPhase(lightingPresetToPhase("auto_cycle", performance.now() / 1000));
      }, 1500);
      return () => window.clearInterval(id);
    }
    setAmbientPhase(lightingPresetToPhase(viewSettings.lightingPreset));
  }, [viewSettings.lightingPreset]);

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
    if (worldMode === "visitor") {
      setError("Visitor Mode is read-only. Exit Visitor Mode to assign tasks.");
      return;
    }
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
    if (worldMode === "visitor") {
      setError("Visitor Mode is read-only. Visitors cannot pause or control AI employees.");
      return;
    }
    try {
      if (ag.id.startsWith("titan-emp-") || ag.id.includes(":titan-emp-")) {
        if (ag.is_paused) await resumeCompanyEmployee(ag.id);
        else await pauseCompanyEmployee(ag.id);
        const res = await fetchCompanyFloorDetail(activeFloor);
        setFloorEmployees(res.employees ?? []);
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
    ? resolveCharacterProfile(selectedAgent.id, selectedAgent.name, selectedAgent.role)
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
            onClick={() => setAmbientPhase((p) => (p > 0.4 ? 0.16 : 0.62))}
            className="rounded-md border border-amber-500/35 bg-obsidian-950 px-2 py-1 text-[10px] font-semibold text-amber-200 hover:border-amber-400/60"
            title="Switch between bright natural daylight and warm blue-hour evening"
          >
            {ambientPhase > 0.4 ? "Daylight" : "Evening"}
          </button>
          <button
            type="button"
            onClick={() => setShowDevTools((d) => !d)}
            className={`rounded-md px-2 py-1 text-[10px] font-medium transition ${
              showDevTools
                ? "bg-indigo-600 text-white"
                : "border border-zinc-800 bg-obsidian-950 text-zinc-400 hover:border-zinc-700"
            }`}
            title="Toggle Developer & Render Quality Controls"
          >
            Dev
          </button>
          {showDevTools && (
            <>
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
            </>
          )}
          <div className="flex items-center gap-1 rounded-md border border-zinc-800 bg-obsidian-950 p-0.5 text-[10px]">
            {(
              [
                { id: "hq", label: "11-Floor HQ" },
                { id: "command", label: "Command Center" },
                { id: "office", label: "Floor Interior" },
                { id: "visitor", label: "Visitor Mode" },
              ] as const
            ).map((m) => (
              <button
                key={m.id}
                type="button"
                onClick={() => enterBuildingMode(m.id)}
                className={`rounded px-2 py-0.5 font-semibold transition ${
                  worldMode === m.id
                    ? m.id === "visitor"
                      ? "bg-emerald-500/25 text-emerald-200"
                      : m.id === "command"
                      ? "bg-blue-500/30 text-blue-200"
                      : "bg-cyan-500/25 text-cyan-200"
                    : "text-zinc-400 hover:text-zinc-200"
                }`}
              >
                {m.label}
              </button>
            ))}
          </div>
          {worldMode === "hq" && (
            <>
              <button
                type="button"
                onClick={() => setHqCutaway((v) => !v)}
                className={`rounded-md border px-2 py-1 text-[10px] font-semibold transition ${
                  hqCutaway
                    ? "border-cyan-400 bg-cyan-500/20 text-cyan-200"
                    : "border-zinc-700 bg-obsidian-950 text-zinc-300 hover:border-cyan-500/50"
                }`}
                title="Toggle open architectural cutaway vs closed glass curtain wall"
              >
                {hqCutaway ? "Open Atrium" : "Closed Glass"}
              </button>
              <select
                value={
                  ["full_overview", "three_quarter", "atrium", "upper_floor", "exterior_campus"].includes(hqCameraPreset)
                    ? hqCameraPreset
                    : "full_overview"
                }
                onChange={(e) => {
                  setHqCameraPreset(e.target.value as HQCameraPreset);
                  setHqCameraNonce((n) => n + 1);
                }}
                className="rounded-md border border-zinc-700 bg-obsidian-950 px-2 py-1 text-[10px] font-semibold text-cyan-200"
                title="World Camera Presets"
              >
                <option value="full_overview">Camera: Full HQ</option>
                <option value="three_quarter">Camera: 3/4 View</option>
                <option value="atrium">Camera: Central Atrium</option>
                <option value="upper_floor">Camera: Floor {activeFloor}</option>
                <option value="exterior_campus">Camera: Exterior Park</option>
              </select>
              <select
                value={
                  ["ai_lab", "robotics_lab", "innovation", "exec_boardroom", "ops_center"].includes(hqCameraPreset)
                    ? hqCameraPreset
                    : ""
                }
                onChange={(e) => {
                  const v = e.target.value;
                  if (v === "command") {
                    enterBuildingMode("command");
                    return;
                  }
                  if (!v) return;
                  const flMap: Record<string, number> = {
                    ai_lab: 8,
                    robotics_lab: 9,
                    innovation: 6,
                    exec_boardroom: 10,
                    ops_center: 5,
                  };
                  if (flMap[v] !== undefined) setActiveFloor(flMap[v]);
                  setHqCameraPreset(v as HQCameraPreset);
                  setHqCameraNonce((n) => n + 1);
                }}
                className="rounded-md border border-indigo-500/40 bg-obsidian-950 px-2 py-1 text-[10px] font-semibold text-indigo-200"
                title="Jump directly to Technology Laboratories & Executive Spaces"
              >
                <option value="">Tech Labs…</option>
                <option value="ai_lab">F8 · AI Research Lab</option>
                <option value="robotics_lab">F9 · Robotics Lab</option>
                <option value="innovation">F6 · Innovation Center</option>
                <option value="ops_center">F5 · Digital Ops Center</option>
                <option value="exec_boardroom">F10 · Executive Boardroom</option>
                <option value="command">Neural Command Center</option>
              </select>
            </>
          )}
          <button
            type="button"
            onClick={() => {
              if (tourActive) {
                setTourActive(false);
              } else {
                setTourActive(true);
                setTourPlaying(!reducedMotion);
                applyTourStep(0);
              }
            }}
            className={`rounded-md border px-2 py-1 text-[10px] font-semibold transition ${
              tourActive
                ? "border-amber-400 bg-amber-500/20 text-amber-200"
                : "border-zinc-700 bg-obsidian-950 text-zinc-300 hover:border-amber-400/50"
            }`}
            title="Start or exit the 0%–100% guided cinematic company tour"
          >
            {tourActive ? "Exit Tour" : "Guided Tour"}
          </button>
          <span
            className={`rounded-md border px-2 py-1 font-mono text-[10px] font-semibold ${
              companyDash
                ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
                : "border-rose-500/40 bg-rose-500/10 text-rose-300"
            }`}
            title="LIVE = real FastAPI backend telemetry | SIMULATED = ambient 3D motion"
          >
            {companyDash
              ? `LIVE · ${companyDash.employees.total} Staff (${companyDash.employees.active} Active)`
              : "OFFLINE"}
          </span>
          {worldMode === "visitor" && (
            <>
              <button
                type="button"
                onClick={() => {
                  const nextFp = !visitorFirstPerson;
                  setVisitorFirstPerson(nextFp);
                  setCameraMode(nextFp ? "first_person_visitor" : "third_person_visitor");
                }}
                className="rounded-md border border-emerald-500/40 bg-emerald-500/15 px-2 py-1 text-[10px] font-semibold text-emerald-200"
              >
                {visitorFirstPerson ? "1st Person" : "3rd Person"}
              </button>
              <button
                type="button"
                onClick={() => setVisitorDialog("customize")}
                className="rounded-md border border-cyan-500/40 bg-cyan-500/15 px-2 py-1 text-[10px] font-semibold text-cyan-200"
              >
                Customize Visitor
              </button>
            </>
          )}
          <button
            type="button"
            onClick={() => {
              setPreviousSettings(viewSettings);
              setSettingsOpen(true);
            }}
            className="rounded-md border border-zinc-700 bg-obsidian-950 px-2.5 py-1 text-[10px] font-semibold text-zinc-200 hover:border-cyan-500/50"
          >
            View Settings
          </button>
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
          {showDevTools && (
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
          )}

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
            <WebGLFallbackView dashboard={companyDash} />
          ) : (
            <ErrorBoundary title="3D Living World Scene Recovery">
              <Canvas
                shadows={!isMobile && viewSettings.shadowQuality !== "off"}
                dpr={
                  isMobile
                    ? [1, 1]
                    : viewSettings.quality === "low"
                    ? [1, 1]
                    : viewSettings.quality === "medium"
                    ? [1, 1.25]
                    : [1, 1.5]
                }
                frameloop={isVisible ? "always" : "demand"}
                gl={{
                  antialias: !isMobile && viewSettings.antiAliasing,
                  powerPreference: "high-performance",
                  toneMapping: THREE.ACESFilmicToneMapping,
                  toneMappingExposure: isUnifiedHqScene && isDay ? 1.15 : worldMode === "command" ? 1.05 : isDay ? 1.08 : 1.02,
                }}
                camera={{ position: isUnifiedHqScene ? [0, 15, 48] : [0, 17, 26], fov: viewSettings.fov }}
              >
                <color
                  attach="background"
                  args={[
                    worldMode === "command"
                      ? "#080B12"
                      : isUnifiedHqScene && isDay
                      ? "#dbeafe"
                      : bgHex,
                  ]}
                />
                <fog
                  attach="fog"
                  args={[
                    worldMode === "command"
                      ? "#080B12"
                      : isUnifiedHqScene && isDay
                      ? "#dbeafe"
                      : fogHex,
                    isUnifiedHqScene ? 85 : viewSettings.drawDistance * 0.35,
                    isUnifiedHqScene ? 230 : viewSettings.drawDistance,
                  ]}
                />
                <hemisphereLight args={[skyColor, groundBounceColor, isDay ? 0.95 : 0.6]} />
                <ambientLight intensity={(isDay ? 0.42 : 0.25) * viewSettings.indoorBrightness} />
                {!isUnifiedHqScene && (
                  <directionalLight
                    position={[18, 28, 16]}
                    intensity={keyIntensity * viewSettings.shadowIntensity}
                    color={keyColor}
                    castShadow={viewSettings.shadowQuality !== "off"}
                    shadow-mapSize-width={viewSettings.shadowQuality === "high" ? 2048 : viewSettings.shadowQuality === "medium" ? 1024 : 512}
                    shadow-mapSize-height={viewSettings.shadowQuality === "high" ? 2048 : viewSettings.shadowQuality === "medium" ? 1024 : 512}
                    shadow-camera-left={-32}
                    shadow-camera-right={32}
                    shadow-camera-top={32}
                    shadow-camera-bottom={-32}
                    shadow-camera-near={1}
                    shadow-camera-far={95}
                    shadow-bias={-0.0003}
                    shadow-normalBias={0.03}
                  />
                )}
                {/* Soft Architectural Rim & Fill Lights */}
                <directionalLight position={[-14, 12, -16]} intensity={isDay ? 0.65 : 0.45} color="#fde68a" />
                <directionalLight position={[12, 9, -18]} intensity={0.55} color="#bfdbfe" />
                {!isUnifiedHqScene && (
                  <pointLight position={[0, 6.5, 0]} intensity={1.4} color="#38bdf8" distance={28} />
                )}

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

                {!isUnifiedHqScene && (quality === "high" || quality === "cinematic") && world?.settings.effects_enabled === 1 && (
                  <Stars radius={58} depth={25} count={quality === "cinematic" ? 900 : 500} factor={2.2} fade speed={0.25} />
                )}

                {isUnifiedHqScene ? (
                  <Suspense fallback={null}>
                    <FuturisticHQ3D
                      quality={isMobile ? "low" : viewSettings.quality === "ultra" ? "ultra" : quality}
                      timeOfDay={ambientPhase}
                      animateEnvironment={viewSettings.environmentAnimations}
                      reducedMotion={reducedMotion}
                      cutaway={hqCutaway}
                      activeFloor={activeFloor}
                      cameraPreset={hqCameraPreset}
                      cameraTransitionNonce={hqCameraNonce}
                      visitorActive={worldMode === "visitor"}
                      controlsRef={controlsRef}
                      dashboard={companyDash}
                      floors={companyDash?.floors ?? []}
                      employees={allCompanyEmployees}
                      selectedEmployee={selectedHqEmployee}
                      onFocusPreset={(preset, fl) => {
                        if (typeof fl === "number") setActiveFloor(fl);
                        setHqCameraPreset(preset);
                        setHqCameraNonce((n) => n + 1);
                      }}
                      onSelectFloor={(fl) => {
                        setActiveFloor(fl);
                        setSelectedHqEmployee(null);
                        setHqCameraPreset("upper_floor");
                        setHqCameraNonce((n) => n + 1);
                      }}
                      onEnterFloor={(fl) => {
                        setActiveFloor(fl);
                        enterBuildingMode("office");
                      }}
                      onSelectEmployee={(emp) => {
                        setSelectedHqEmployee(emp);
                        setActiveFloor(emp.floor_number);
                        setHqCameraPreset("employee");
                        setHqCameraNonce((n) => n + 1);
                      }}
                      onOpenCommandCenter={() => enterBuildingMode("command")}
                    />
                    <UnifiedVisitorController
                      active={worldMode === "visitor"}
                      paused={visitorPaused}
                      activeFloor={activeFloor}
                      teleportTarget={visitorTeleport}
                      teleportNonce={visitorTeleportNonce}
                      onNearInteractable={setVisitorPrompt}
                      onInteract={(kind) => {
                        if (kind === "elevator") setVisitorDialog("elevator");
                        else if (kind === "reception") setVisitorDialog("reception");
                        else if (kind === "command") enterBuildingMode("command");
                      }}
                      onEscape={() => setVisitorPaused((p) => !p)}
                    />
                  </Suspense>
                ) : worldMode === "command" ? (
                  <Suspense fallback={null}>
                    <NeuralCommandCenter3D
                      animateEnvironment={viewSettings.environmentAnimations}
                      reducedMotion={reducedMotion}
                      dashboard={companyDash}
                      departments={companyDash?.departments ?? []}
                      activeModule={activeCommandModule}
                      onSelectModule={(mod) => setActiveCommandModule(mod)}
                      onSelectDepartment={(dept) => {
                        setActiveFloor(dept.floor_number);
                        enterBuildingMode("hq");
                        setHqCutaway(true);
                      }}
                      onReturnToHQ={() => enterBuildingMode("hq")}
                    />
                  </Suspense>
                ) : sceneMode === "exterior" ? (
                  <BuildingExterior3D
                    quality={viewSettings.quality === "ultra" ? "ultra" : quality}
                    timeOfDay={ambientPhase}
                    animateEnvironment={viewSettings.environmentAnimations}
                    doorOpenFactor={0}
                    onEnterLobby={() => {
                      setActiveFloor(0);
                      enterBuildingMode("hq");
                    }}
                    onSelectFloor={(fl) => {
                      setActiveFloor(fl);
                      enterBuildingMode("office");
                    }}
                  />
                ) : (
                  <>
                    <LabEnvironment3D
                      quality={quality}
                      paused={paused}
                      timeOfDay={ambientPhase * viewSettings.indoorBrightness}
                      floorNumber={hqMode ? activeFloor : 1}
                      onExitToExterior={() => enterBuildingMode("exterior")}
                      onOpenElevator={() => setVisitorDialog("elevator")}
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
                  </>
                )}

                <VisitorCharacter3D
                  active={worldMode === "visitor" && !isUnifiedHqScene}
                  sceneMode={sceneMode}
                  floorNumber={activeFloor}
                  locations={world?.locations ?? []}
                  firstPerson={visitorFirstPerson}
                  sensitivity={viewSettings.cameraSensitivity}
                  paused={visitorPaused}
                  appearance={visitorAppearance}
                  visitorPosRef={visitorPosRef}
                  visitorYawRef={visitorYawRef}
                  onInteractPrompt={setVisitorPrompt}
                  onPauseToggle={() => setVisitorPaused((p) => !p)}
                  onInteractAction={(target) => {
                    if (target === "enter_lobby") {
                      setSceneMode("interior");
                      setActiveFloor(0);
                    } else if (target === "exit_exterior") {
                      setSceneMode("exterior");
                    } else if (target === "elevator") {
                      setVisitorDialog("elevator");
                    } else if (target === "reception") {
                      setVisitorDialog("reception");
                    }
                  }}
                />

                <WorldPerfProbe onSample={viewSettings.showFps || showPerfHud ? setPerfSnap : undefined} />
                {!isUnifiedHqScene && worldMode !== "command" && (
                  <WorldCameraRig
                    mode={cameraMode}
                    selectedAgent={selectedAgent}
                    selectedDistrict={selectedDistrict}
                    locations={world?.locations ?? []}
                    agentPositionsRef={agentPositionsRef}
                    agentYawsRef={agentYawsRef}
                    controlsRef={controlsRef}
                    distanceScale={viewSettings.cameraDistance}
                    fov={viewSettings.fov}
                    smoothing={viewSettings.cameraSmoothing}
                    visitorPosRef={visitorPosRef}
                    visitorYawRef={visitorYawRef}
                    isExterior={sceneMode === "exterior"}
                  />
                )}
                {worldMode !== "visitor" && (
                  <OrbitControls
                    ref={controlsRef}
                    enableDamping
                    dampingFactor={0.07}
                    maxPolarAngle={Math.PI / 2 - 0.05}
                    minPolarAngle={0.14}
                    maxDistance={isUnifiedHqScene ? 175 : 46}
                    minDistance={1.5}
                  />
                )}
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
              {hqMode && floorInfo?.description && (
                <div className="mt-1 text-[10px] text-amber-300/90 line-clamp-2">
                  {floorInfo.description}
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
                      {selectedTitanEmployee.department_name} • {selectedTitanEmployee.employee_code}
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

      {/* Visitor Context Prompt */}
      {worldMode === "visitor" && visitorPrompt && !visitorPaused && (
        <div className="pointer-events-none fixed bottom-24 left-1/2 z-30 -translate-x-1/2 rounded-full border border-emerald-400/60 bg-slate-950/90 px-4 py-1.5 text-xs font-semibold text-emerald-200 shadow-lg">
          {visitorPrompt}
        </div>
      )}

      {/* Visitor Controls Hint */}
      {worldMode === "visitor" && (
        <div className="pointer-events-none fixed bottom-20 left-4 z-20 rounded-lg border border-emerald-500/30 bg-slate-950/80 px-3 py-1.5 font-mono text-[10px] text-emerald-200">
          VISITOR MODE (Read-Only) • WASD Move • Shift Run • Space Jump • E Interact • Esc Pause
        </div>
      )}

      {/* Visitor Pause Menu */}
      {worldMode === "visitor" && visitorPaused && (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-black/65 backdrop-blur-sm">
          <div className="w-80 rounded-2xl border border-zinc-700 bg-obsidian-900 p-5 text-center space-y-3 shadow-2xl">
            <div className="text-sm font-bold text-zinc-100">NEURON Visitor Mode Paused</div>
            <div className="text-xs text-zinc-400">
              Active Location: {sceneMode === "exterior" ? "Building Exterior" : `Floor ${activeFloor}`}
            </div>
            <div className="flex flex-col gap-2 pt-2">
              <button
                type="button"
                onClick={() => setVisitorPaused(false)}
                className="rounded-lg bg-emerald-500 py-1.5 text-xs font-semibold text-zinc-950"
              >
                Resume Exploration
              </button>
              <button
                type="button"
                onClick={() => {
                  setVisitorPaused(false);
                  setSettingsOpen(true);
                }}
                className="rounded-lg border border-zinc-700 py-1.5 text-xs text-zinc-200"
              >
                View & Graphics Settings
              </button>
              <button
                type="button"
                onClick={() => enterBuildingMode("office")}
                className="rounded-lg border border-rose-500/40 py-1.5 text-xs text-rose-300"
              >
                Exit Visitor Mode
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Corporate Elevator Floor Picker Modal */}
      {visitorDialog === "elevator" && (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-black/65 backdrop-blur-sm">
          <div className="w-96 rounded-2xl border border-cyan-500/40 bg-obsidian-900 p-5 space-y-3 shadow-2xl">
            <div className="flex items-center justify-between">
              <span className="text-sm font-bold text-cyan-200">NEURON TITAN X — Corporate Elevator</span>
              <button type="button" onClick={() => setVisitorDialog(null)} className="text-xs text-zinc-400">
                Close
              </button>
            </div>
            <div className="grid grid-cols-3 gap-2">
              {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((fl) => {
                const locked = worldMode === "visitor" && fl > viewSettings.visitorAllowedMaxFloor;
                return (
                  <button
                    key={fl}
                    type="button"
                    disabled={locked}
                    onClick={() => {
                      switchFloor(fl);
                      setVisitorDialog(null);
                    }}
                    className={`rounded-lg border py-2 text-xs font-semibold ${
                      activeFloor === fl
                        ? "border-cyan-400 bg-cyan-500/25 text-cyan-100"
                        : locked
                        ? "border-zinc-800 bg-zinc-950 text-zinc-600 cursor-not-allowed"
                        : "border-zinc-700 bg-obsidian-950 text-zinc-200 hover:border-cyan-500/50"
                    }`}
                  >
                    {fl === 0 ? "G Lobby" : fl === 10 ? "10 Exec" : `Floor ${fl}`}
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* Ground Floor Reception & CEO Meeting Request Modal */}
      {visitorDialog === "reception" && (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-black/65 backdrop-blur-sm">
          <div className="w-96 rounded-2xl border border-amber-500/40 bg-obsidian-900 p-5 space-y-3 shadow-2xl text-xs">
            <div className="flex items-center justify-between">
              <span className="text-sm font-bold text-amber-200">NEURON Headquarters Reception</span>
              <button type="button" onClick={() => setVisitorDialog(null)} className="text-zinc-400">
                Close
              </button>
            </div>
            <p className="text-zinc-300">
              Welcome to NEURON TITAN X. Our 120 autonomous AI employees operate across 12 departments and 11 floors.
              Visitors have read-only access to explore permitted floors and observe agents.
            </p>
            {ceoRequestNote && (
              <div className="rounded border border-emerald-500/40 bg-emerald-500/10 p-2 text-emerald-200">
                {ceoRequestNote}
              </div>
            )}
            <div className="flex gap-2 pt-1">
              <button
                type="button"
                onClick={() => {
                  setCeoRequestNote("Meeting request logged for CEO (Floor 10 Executive Headquarters).");
                }}
                className="flex-1 rounded-lg bg-amber-500 py-1.5 font-semibold text-zinc-950 hover:bg-amber-400"
              >
                Request CEO Meeting
              </button>
              <button
                type="button"
                onClick={() => {
                  setVisitorDialog("elevator");
                }}
                className="rounded-lg border border-cyan-500/40 px-3 py-1.5 text-cyan-200"
              >
                Use Elevator
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Visitor Customization Modal */}
      {visitorDialog === "customize" && (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-black/65 backdrop-blur-sm">
          <div className="w-[420px] rounded-2xl border border-cyan-500/40 bg-obsidian-900 p-5 space-y-3 shadow-2xl text-xs">
            <div className="flex items-center justify-between">
              <span className="text-sm font-bold text-cyan-200">Customize Visitor Body & Appearance</span>
              <button type="button" onClick={() => setVisitorDialog(null)} className="text-zinc-400">
                Close
              </button>
            </div>
            <div>
              <label className="text-[11px] text-zinc-400">Body Presentation & Build (16 Profiles)</label>
              <select
                value={visitorAppearance.bodyProfileId}
                onChange={(e) => {
                  const next = { ...visitorAppearance, bodyProfileId: e.target.value };
                  setVisitorAppearance(next);
                  window.localStorage.setItem("neuron.visitor_appearance.v1", JSON.stringify(next));
                }}
                className="mt-1 w-full rounded-lg border border-zinc-700 bg-obsidian-950 px-2.5 py-1.5 text-xs text-zinc-100"
              >
                {BODY_PROFILE_LIST.map((bp) => (
                  <option key={bp.id} value={bp.id}>
                    {bp.label} ({bp.targetHeight.toFixed(2)}m)
                  </option>
                ))}
              </select>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-[11px] text-zinc-400">Outfit Color</label>
                <input
                  type="color"
                  value={visitorAppearance.topColor}
                  onChange={(e) => {
                    const next = { ...visitorAppearance, topColor: e.target.value };
                    setVisitorAppearance(next);
                    window.localStorage.setItem("neuron.visitor_appearance.v1", JSON.stringify(next));
                  }}
                  className="mt-1 h-8 w-full rounded border border-zinc-700 bg-obsidian-950"
                />
              </div>
              <div>
                <label className="text-[11px] text-zinc-400">Skin Tone</label>
                <input
                  type="color"
                  value={visitorAppearance.skinTint}
                  onChange={(e) => {
                    const next = { ...visitorAppearance, skinTint: e.target.value };
                    setVisitorAppearance(next);
                    window.localStorage.setItem("neuron.visitor_appearance.v1", JSON.stringify(next));
                  }}
                  className="mt-1 h-8 w-full rounded border border-zinc-700 bg-obsidian-950"
                />
              </div>
            </div>
            <div className="flex justify-end pt-1">
              <button
                type="button"
                onClick={() => setVisitorDialog(null)}
                className="rounded-lg bg-cyan-500 px-4 py-1.5 font-semibold text-zinc-950 hover:bg-cyan-400"
              >
                Done
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Guided Cinematic Tour Overlay (0% -> 100%) */}
      <CinematicTourOverlay
        active={tourActive}
        stepIndex={tourStep}
        playing={tourPlaying}
        reducedMotion={reducedMotion}
        dashboard={companyDash}
        onSelectStep={applyTourStep}
        onTogglePlay={() => setTourPlaying((p) => !p)}
        onExit={() => setTourActive(false)}
      />

      {/* Command Center Operational Screen Inspector Card (Real Backend Telemetry) */}
      {worldMode === "command" && (
        <div className="pointer-events-auto absolute bottom-20 right-4 z-30 w-80 rounded-xl border border-cyan-400/35 bg-[#080B12]/92 p-4 text-xs text-[#F4F7FB] shadow-2xl backdrop-blur-md">
          {(() => {
            const mod = COMMAND_SCREENS.find((s) => s.id === activeCommandModule) ?? COMMAND_SCREENS[0];
            return (
              <>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="font-mono text-[10px] text-cyan-300">NEURAL COMMAND SCREEN</div>
                    <div className="font-['Space_Grotesk',sans-serif] text-sm font-semibold">{mod.title}</div>
                    <div className="text-[11px] text-[#8A97A8]">{mod.subtitle}</div>
                  </div>
                  <button
                    type="button"
                    onClick={() => enterBuildingMode("hq")}
                    className="rounded border border-amber-400/40 bg-amber-500/15 px-2 py-0.5 font-mono text-[10px] text-amber-200 hover:bg-amber-500/25"
                  >
                    ← HQ
                  </button>
                </div>
                <div className="mt-3 grid grid-cols-2 gap-2 rounded-lg border border-white/10 bg-[#101722] p-2.5 font-mono text-[10px]">
                  <div>Staff: <span className="text-cyan-300">{companyDash?.employees.total ?? 120}</span></div>
                  <div>Active: <span className="text-emerald-300">{companyDash?.employees.active ?? 0}</span></div>
                  <div>Completed: <span className="text-cyan-200">{companyDash?.tasks.completed ?? 0}</span></div>
                  <div>Gates: <span className="text-amber-300">{companyDash?.tasks.pending_approvals ?? 0}</span></div>
                  <div>Messages: <span className="text-slate-200">{companyDash?.messages_total ?? 0}</span></div>
                  <div>Lessons: <span className="text-emerald-300">{companyDash?.learning_records_total ?? 0}</span></div>
                </div>
              </>
            );
          })()}
        </div>
      )}

      {/* Selected 11-Floor HQ Employee Profile Card (Real Backend Data) */}
      {isUnifiedHqScene && selectedHqEmployee && (
        <div className="pointer-events-auto absolute bottom-20 right-4 z-30 w-80 rounded-xl border border-cyan-400/35 bg-[#080B12]/92 p-4 text-xs text-[#F4F7FB] shadow-2xl backdrop-blur-md">
          <div className="flex items-start justify-between gap-2">
            <div>
              <div className="font-mono text-[10px] text-cyan-300">
                {selectedHqEmployee.employee_code} · FLOOR {selectedHqEmployee.floor_number}
              </div>
              <div className="font-['Space_Grotesk',sans-serif] text-sm font-semibold">
                {selectedHqEmployee.name}
              </div>
              <div className="text-[11px] text-[#8A97A8]">
                {selectedHqEmployee.role} · {selectedHqEmployee.department_name}
              </div>
            </div>
            <button
              type="button"
              onClick={() => setSelectedHqEmployee(null)}
              className="rounded border border-white/10 px-1.5 py-0.5 text-[10px] text-slate-400 hover:text-white"
            >
              ✕
            </button>
          </div>
          <div className="mt-3 grid grid-cols-2 gap-2 rounded-lg border border-white/10 bg-[#101722] p-2 font-mono text-[10px]">
            <div>
              Status:{" "}
              <span className="text-emerald-300">
                {selectedHqEmployee.is_paused ? "paused" : selectedHqEmployee.status}
              </span>
            </div>
            <div>Completed: {selectedHqEmployee.tasks_completed}</div>
            <div>Workstation: {selectedHqEmployee.workstation_id}</div>
            <div>Source: LIVE DB</div>
          </div>
          <div className="mt-3 flex flex-wrap gap-1.5">
            <button
              type="button"
              onClick={() => {
                setActiveFloor(selectedHqEmployee.floor_number);
                enterBuildingMode("office");
              }}
              className="rounded-md bg-cyan-500/20 border border-cyan-400/40 px-2.5 py-1 text-[10px] font-semibold text-cyan-200 hover:bg-cyan-500/30"
            >
              Enter Floor {selectedHqEmployee.floor_number}
            </button>
            <button
              type="button"
              onClick={() => {
                void trainCompanyEmployee(selectedHqEmployee.id, { use_llm: true, apply_playbook: true }).then((r) => {
                  setElevatorBanner(`Trained ${r.name}: ${r.mastery_tier} (${r.score}/100)`);
                  window.setTimeout(() => setElevatorBanner(null), 2800);
                  void loadCompanyWorldData();
                });
              }}
              className="rounded-md bg-emerald-500/20 border border-emerald-400/40 px-2.5 py-1 text-[10px] font-semibold text-emerald-200 hover:bg-emerald-500/30"
            >
              Train Agent
            </button>
            <button
              type="button"
              onClick={() =>
                void speakCompanyVoice(
                  selectedHqEmployee.id,
                  `Hello, I am ${selectedHqEmployee.name}, ${selectedHqEmployee.role} on Floor ${selectedHqEmployee.floor_number}.`,
                  "agent_conversation"
                )
              }
              className="rounded-md border border-white/15 bg-[#101722] px-2.5 py-1 text-[10px] text-slate-200 hover:border-cyan-400/50"
            >
              Voice
            </button>
          </div>
        </div>
      )}

      <LivingWorldSettingsModal
        open={settingsOpen}
        current={viewSettings}
        previous={previousSettings}
        liveFps={perfSnap?.fps}
        onApply={(next) => {
          setViewSettings(next);
          saveLivingWorldSettings(next);
        }}
        onClose={() => setSettingsOpen(false)}
      />
    </div>
  );
}
