import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Canvas } from "@react-three/fiber";
import { ContactShadows, Environment, Lightformer, OrbitControls, Stars } from "@react-three/drei";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import * as THREE from "three";
import {
  Activity,
  ChevronLeft,
  ChevronRight,
  Eye,
  Home,
  Navigation,
  Pause,
  Play,
  RotateCcw,
  Send,
  Sparkles,
  Users,
  Settings,
  Layers,
  Building2,
  Sun,
  Moon,
  Zap,
  Cpu,
  Wifi,
  WifiOff,
  ChevronDown,
  ExternalLink,
} from "lucide-react";
import {
  approveCompanyTask,
  assignCompanyEmployeeTask,
  assignWorldTask,
  cancelCompanyTask,
  commandWorldAgent,
  conveneCompanyMeeting,
  dispatchCompanyObjective,
  endCompanyMeeting,
  fetchCompanyFloorDetail,
  fetchCompanyLivingWorldActivity,
  fetchCompanyMessages,
  fetchCompanyProjectDetail,
  fetchLabEntityDetail,
  pauseCompanyEmployee,
  pauseWorldAgent,
  pauseWorldSimulation,
  resetWorldSimulation,
  resumeCompanyEmployee,
  resumeWorldAgent,
  resumeWorldSimulation,
  speakCompanyVoice,
  syncLabDigitalTwin,
  trainCompanyEmployee,
  updateWorldSettings,
  type CompanyEmployee,
  type CompanyFloor,
  type CompanyProject,
} from "../lib/api";
import { recordDiagnostic } from "../lib/runtime/diagnostics";
import { useWorldState, type LivingWorldMode } from "../components/world/core";
import type {
  CollectiveObjectiveDetail,
  DigitalTwinEdge,
  DigitalTwinEntityDetail,
  DigitalTwinNode,
  WorkstationSession,
  WorldAgent,
  WorldLocation,
  WorldMessage,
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
import { COMMAND_SCREENS, type CommandModuleId } from "../components/world/commandScreens";
import type { HQCameraPreset } from "../components/world/FuturisticHQ3D";
import { UnifiedVisitorController } from "../components/world/UnifiedVisitorController";
import { WorkActivityOverlay, type LivingWorldActivityResponse } from "../components/world/WorkActivityVisual";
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
  const {
    state,
    switchMode,
    switchFloor: switchSharedFloor,
    selectEmployee,
    setError: setSharedError,
    clearError,
    loadCompanyData,
    loadWorldData,
  } = useWorldState();

  const [projectId, setProjectId] = useState("");
  const [objective, setObjective] = useState("");
  const [selectedAgentId, setSelectedAgentId] = useState<string | null>(null);
  const [selectedDistrict, setSelectedDistrict] = useState<WorldLocation | null>(null);
  const [messages] = useState<WorldMessage[]>([]);
  const [activeRegion] = useState("neural_core");
  const [cameraMode, setCameraMode] = useState<CameraMode>("overview");
  const [camDistance, setCamDistance] = useState(1.0);
  const [camFov, setCamFov] = useState(44);
  const [cinematicHud, setCinematicHud] = useState(false);
  const [panelOpen, setPanelOpen] = useState(false);
  const [showDevTools, setShowDevTools] = useState(false);
  const [visitorFirstPerson, setVisitorFirstPerson] = useState(false);
  const [ambientPhase, setAmbientPhase] = useState(0.62);
  const [busy, setBusy] = useState(false);
  const [agentTaskInput, setAgentTaskInput] = useState("");
  const [moveTargetLocId, setMoveTargetLocId] = useState("collaboration_center");
  const [error, setErrorState] = useState<string | null>(null);
  const [isVisible, setIsVisible] = useState(true);
  const [webglSupported] = useState(() => detectWebGLSupport());
  const agentPositionsRef = useRef<Record<string, THREE.Vector3>>({});
  const agentYawsRef = useRef<Record<string, number>>({});
  const controllersRef = useRef<Record<string, CharacterBehaviourController>>({});
  const controlsRef = useRef<OrbitControlsImpl | null>(null);
  const [workstations] = useState<WorkstationSession[]>([]);
  const [selectedWorkstation, setSelectedWorkstation] = useState<WorkstationSession | null>(null);
  
  const [graphLevel, setGraphLevel] = useState<1 | 2 | 3 | 4>(2);
  // graphLevel is read in JSX (Dev Tools graph level buttons)
  void graphLevel;
  const [graphNodes] = useState<DigitalTwinNode[]>([]);
  const [graphEdges] = useState<DigitalTwinEdge[]>([]);
  const [selectedNodeDetail, setSelectedNodeDetail] = useState<DigitalTwinEntityDetail | null>(null);
  const [latestObjective] = useState<CollectiveObjectiveDetail | null>(null);
  const [showDiag, setShowDiag] = useState(false);
  const [showPerfHud, setShowPerfHud] = useState(false);
  const [perfSnap, setPerfSnap] = useState<WorldPerfSnapshot | null>(null);
  const [diagnostics, setDiagnostics] = useState<Record<string, AgentDiagnostic>>({});
  const [hqMode, setHqMode] = useState(true);
  const [floorInfo, setFloorInfo] = useState<CompanyFloor | null>(null);
  const [floorEmployees, setFloorEmployees] = useState<CompanyEmployee[]>([]);
  const [elevatorBanner, setElevatorBanner] = useState<string | null>(null);
  const [sceneMode, setSceneMode] = useState<"exterior" | "interior">("interior");
  const [hqCutaway, setHqCutaway] = useState(true);
  const [hqCameraPreset, setHqCameraPreset] = useState<HQCameraPreset>("atrium");
  const [hqCameraNonce, setHqCameraNonce] = useState(0);
  const [selectedHqEmployee, setSelectedHqEmployeeLocal] = useState<CompanyEmployee | null>(null);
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
  
  const [visitorPaused, setVisitorPaused] = useState(false);
  const [visitorPrompt, setVisitorPrompt] = useState<string | null>(null);
  const [visitorTeleport, setVisitorTeleport] = useState<[number, number, number] | null>(null);
  const [visitorTeleportNonce, setVisitorTeleportNonce] = useState(0);
  const [visitorDialog, setVisitorDialog] = useState<null | "elevator" | "reception" | "customize">(null);
  const [visitorAppearance, setVisitorAppearance] = useState<VisitorAppearanceConfig>(() => {
    try {
      const raw = window.localStorage.getItem("neuron.visitor_appearance.v1");
      return raw ? { ...DEFAULT_VISITOR_APPEARANCE, ...JSON.parse(raw) } : DEFAULT_VISITOR_APPEARANCE;
    } catch {
      return DEFAULT_VISITOR_APPEARANCE;
    }
  });
  // Building view mode state
  const [buildingViewMode, setBuildingViewMode] = useState<"entire" | "exploded" | "transparent" | "floors" | "interior">("entire");
  const [floorFocus, setFloorFocus] = useState<number | null>(null);
  const [ceoRequestNote, setCeoRequestNote] = useState<string | null>(null);
  const [empTaskInput, setEmpTaskInput] = useState("");
  const [empTaskRunning, setEmpTaskRunning] = useState(false);
  const [empLastDeliverable, setEmpLastDeliverable] = useState<string | null>(null);
  const [meetingTitleInput, setMeetingTitleInput] = useState("");
  const [meetingBusy, setMeetingBusy] = useState(false);
  const [liveCommsFeed, setLiveCommsFeed] = useState<Array<Record<string, unknown>>>([]);
  const [selectedDeptId, setSelectedDeptId] = useState<string>("dept-engineering");
  const [workflowObjectiveInput, setWorkflowObjectiveInput] = useState("");
  const [workflowBusy, setWorkflowBusy] = useState(false);
  const [workflowProjectDetail, setWorkflowProjectDetail] = useState<CompanyProject | null>(null);
  const visitorPosRef = useRef<THREE.Vector3>(new THREE.Vector3(0, 0.305, 22));
  const visitorYawRef = useRef<number>(Math.PI);

  // ===== NEW UI STATE: Compact toolbar & Advanced Settings Drawer =====
  const [showAdvancedDrawer, setShowAdvancedDrawer] = useState(false);
  const [showTelemetryPanel, setShowTelemetryPanel] = useState(true);
  const [showLiveActivityPanel, setShowLiveActivityPanel] = useState(true);
  const [showEmployeeLabels, setShowEmployeeLabels] = useState(true);
  const [showTaskIndicators, setShowTaskIndicators] = useState(true);
  const [showBuildingInfo, setShowBuildingInfo] = useState(true);
  const [showPerformanceInfo, setShowPerformanceInfo] = useState(false);

  // Live work activity state
  const [activityData, setActivityData] = useState<LivingWorldActivityResponse | null>(null);


  // Persist HUD visibility settings
  useEffect(() => {
    const saved = localStorage.getItem("neuron.hud.visibility.v1");
    if (saved) {
      try {
        const parsed = JSON.parse(saved);
        setShowTelemetryPanel(parsed.telemetry ?? true);
        setShowLiveActivityPanel(parsed.activity ?? true);
        setShowEmployeeLabels(parsed.labels ?? true);
        setShowTaskIndicators(parsed.tasks ?? true);
        setShowBuildingInfo(parsed.building ?? true);
        setShowPerformanceInfo(parsed.performance ?? false);
      } catch {}
    }
  }, []);

  useEffect(() => {
    const visibility = {
      telemetry: showTelemetryPanel,
      activity: showLiveActivityPanel,
      labels: showEmployeeLabels,
      tasks: showTaskIndicators,
      building: showBuildingInfo,
      performance: showPerformanceInfo,
    };
    localStorage.setItem("neuron.hud.visibility.v1", JSON.stringify(visibility));
  }, [showTelemetryPanel, showLiveActivityPanel, showEmployeeLabels, showTaskIndicators, showBuildingInfo, showPerformanceInfo]);

  // Live work activity polling
  useEffect(() => {
    if (!showLiveActivityPanel) return;

    let mounted = true;
    let intervalId: number | null = null;

    const fetchActivity = async () => {
      try {
        const data = await fetchCompanyLivingWorldActivity();
        if (mounted) {
          setActivityData(data);
        }
      } catch (err) {
        if (mounted) {
          const msg = err instanceof Error ? err.message : "Failed to load activity";
          recordDiagnostic("warn", `Live activity fetch failed: ${msg}`);
        }
      }
    };

    fetchActivity();
    intervalId = window.setInterval(fetchActivity, 5000);

    return () => {
      mounted = false;
      if (intervalId) window.clearInterval(intervalId);
    };
  }, [showLiveActivityPanel]);

  // Shared state aliases (normalize LivingWorldMode -> unified HQ worldMode)
  const worldMode: "hq" | "command" | "exterior" | "office" | "visitor" =
    state.mode === "command-center"
      ? "command"
      : state.mode === "floor" || state.mode === "department"
      ? "office"
      : state.mode === "visitor"
      ? "visitor"
      : "hq";
  const activeFloor = state.activeFloor;
  const companyDash = state.dashboard;
  const allCompanyEmployees = state.employees;
  const activeMeetings = companyDash?.active_meetings ?? [];
  const isUnifiedHqScene = hqMode && (worldMode === "hq" || worldMode === "office" || worldMode === "visitor");

  const setError = useCallback(
    (msg: string | null) => {
      setErrorState(msg);
      if (msg) setSharedError(msg);
      else clearError();
    },
    [setSharedError, clearError]
  );

  const load = useCallback(async () => {
    await Promise.all([loadCompanyData(), loadWorldData()]);
  }, [loadCompanyData, loadWorldData]);

  // Sync shared state with local refs for backward compatibility
  const setWorldMode = (mode: "hq" | "command" | "exterior" | "office" | "visitor") => {
    const modeMap: Record<"hq" | "command" | "exterior" | "office" | "visitor", LivingWorldMode> = {
      hq: "overview",
      command: "command-center",
      exterior: "overview",
      office: "floor",
      visitor: "visitor",
    };
    switchMode(modeMap[mode]);
  };

  const setActiveFloor = (floor: number) => {
    switchSharedFloor(floor);
  };

  const setSelectedHqEmployee = (emp: CompanyEmployee | null) => {
    selectEmployee(emp);
    setSelectedHqEmployeeLocal(emp);
    if (!emp && state.mode === "employee") switchMode("overview");
  };

  // Legacy world state (for backward compatibility during transition)
  const world = state.worldState;
  const projects = state.projects;

  useEffect(() => {
    preloadAgentModels();
  }, []);

  // Use shared state's data loading + live company comms feed
  useEffect(() => {
    void loadCompanyData();
    void loadWorldData();
    fetchCompanyMessages(undefined, 12)
      .then((msgs) => setLiveCommsFeed(msgs))
      .catch((err) => {
        recordDiagnostic("warn", `Company messages fetch failed: ${err instanceof Error ? err.message : "Unknown"}`);
      });
  }, [loadCompanyData, loadWorldData]);

  // Keep selected employee card & comms feed synchronized whenever backend state updates via WebSocket
  useEffect(() => {
    if (selectedHqEmployee && allCompanyEmployees.length > 0) {
      const refreshed = allCompanyEmployees.find((e) => e.id === selectedHqEmployee.id);
      if (
        refreshed &&
        (refreshed.status !== selectedHqEmployee.status ||
          refreshed.tasks_completed !== selectedHqEmployee.tasks_completed ||
          refreshed.is_paused !== selectedHqEmployee.is_paused)
      ) {
        setSelectedHqEmployeeLocal(refreshed);
      }
    }
  }, [allCompanyEmployees, selectedHqEmployee]);

  useEffect(() => {
    if (state.liveEvents.length === 0) return;
    const latest = state.liveEvents[0];
    if (latest?.event_type?.startsWith("company_")) {
      fetchCompanyMessages(undefined, 12)
        .then((msgs) => setLiveCommsFeed(msgs))
        .catch((err) => {
          recordDiagnostic("warn", `Company messages fetch failed: ${err instanceof Error ? err.message : "Unknown"}`);
        });
      if (
        latest.event_type === "company_task_completed" &&
        selectedHqEmployee &&
        latest.metadata &&
        (latest.metadata as Record<string, unknown>).employee_id === selectedHqEmployee.id
      ) {
        const summary = String((latest.metadata as Record<string, unknown>).summary ?? "");
        if (summary) setEmpLastDeliverable(summary);
      }
    }
  }, [state.liveEvents, selectedHqEmployee]);

  useEffect(() => {
    const onVis = () => setIsVisible(!document.hidden);
    document.addEventListener("visibilitychange", onVis);
    return () => document.removeEventListener("visibilitychange", onVis);
  }, []);

  // WebSocket is handled by WorldStateProvider - no duplicate connection needed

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
    if (worldMode !== "visitor") {
      setHqCameraPreset(clamped === 0 ? "atrium" : clamped === 10 ? "exec_boardroom" : "upper_floor");
      setHqCameraNonce((n) => n + 1);
    }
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
      setBuildingViewMode("entire");
      setFloorFocus(null);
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

  const setBuildingView = (view: "entire" | "exploded" | "transparent" | "floors" | "interior") => {
    setBuildingViewMode(view);
    if (view === "exploded") {
      setSceneMode("exterior");
      setHqCutaway(true);
      setHqCameraPreset("full_overview");
      setHqCameraNonce((n) => n + 1);
    } else if (view === "transparent") {
      setSceneMode("exterior");
      setHqCutaway(false);
      setHqCameraPreset("three_quarter");
      setHqCameraNonce((n) => n + 1);
    } else if (view === "floors") {
      setSceneMode("exterior");
      setHqCutaway(true);
      setHqCameraPreset("full_overview");
      setHqCameraNonce((n) => n + 1);
    } else if (view === "interior") {
      setSceneMode("interior");
      setHqCutaway(true);
      setHqCameraPreset("upper_floor");
      setHqCameraNonce((n) => n + 1);
    } else {
      setSceneMode("exterior");
      setHqCutaway(true);
      setHqCameraPreset("atrium");
      setHqCameraNonce((n) => n + 1);
    }
  };

  const enterLivingMode = (mode: LivingWorldMode) => {
    setVisitorPaused(false);
    setVisitorDialog(null);
    setHqMode(true);
    switchMode(mode);

    if (mode === "overview") {
      setSelectedHqEmployeeLocal(null);
      selectEmployee(null);
      setSceneMode("exterior");
      setHqCutaway(true);
      setHqCameraPreset("three_quarter");
      setHqCameraNonce((n) => n + 1);
    } else if (mode === "floor") {
      setSelectedHqEmployeeLocal(null);
      selectEmployee(null);
      setSceneMode("interior");
      setHqCutaway(true);
      setHqCameraPreset(activeFloor === 0 ? "atrium" : "upper_floor");
      setHqCameraNonce((n) => n + 1);
    } else if (mode === "department") {
      setSelectedHqEmployeeLocal(null);
      selectEmployee(null);
      const depts = companyDash?.departments ?? [];
      const chosen =
        depts.find((d) => d.id === selectedDeptId) ??
        depts.find((d) => d.floor_number === activeFloor) ??
        depts[0];
      if (chosen) {
        setSelectedDeptId(chosen.id);
        setActiveFloor(chosen.floor_number);
      }
      setSceneMode("interior");
      setHqCutaway(true);
      setHqCameraPreset(chosen?.floor_number === 10 ? "exec_boardroom" : chosen?.floor_number === 0 ? "atrium" : "upper_floor");
      setHqCameraNonce((n) => n + 1);
    } else if (mode === "employee") {
      const targetEmp =
        selectedHqEmployee ??
        allCompanyEmployees.find((e) => e.floor_number === activeFloor) ??
        allCompanyEmployees[0] ??
        null;
      if (targetEmp) {
        setSelectedHqEmployeeLocal(targetEmp);
        selectEmployee(targetEmp);
        setActiveFloor(targetEmp.floor_number);
      }
      setSceneMode("interior");
      setHqCutaway(true);
      setHqCameraPreset("employee");
      setHqCameraNonce((n) => n + 1);
    } else if (mode === "command-center") {
      setSelectedHqEmployeeLocal(null);
      selectEmployee(null);
      setSceneMode("interior");
      setActiveCommandModule("orchestrator");
    } else if (mode === "executive") {
      setSelectedHqEmployeeLocal(null);
      selectEmployee(null);
      setActiveFloor(10);
      setSceneMode("interior");
      setHqCutaway(true);
      setHqCameraPreset("exec_boardroom");
      setHqCameraNonce((n) => n + 1);
    } else if (mode === "visitor") {
      setSelectedHqEmployeeLocal(null);
      selectEmployee(null);
      setActiveFloor(0);
      setHqCutaway(true);
      setVisitorTeleport(null);
      setVisitorTeleportNonce((n) => n + 1);
    } else if (mode === "meeting") {
      setSelectedHqEmployeeLocal(null);
      selectEmployee(null);
      const liveMeet = activeMeetings[0];
      const targetFl = liveMeet ? liveMeet.floor_number : activeFloor === 0 ? 9 : activeFloor;
      setActiveFloor(targetFl);
      setSceneMode("interior");
      setHqCutaway(true);
      setHqCameraPreset(targetFl === 10 ? "exec_boardroom" : "upper_floor");
      setHqCameraNonce((n) => n + 1);
    } else if (mode === "workflow") {
      setSelectedHqEmployeeLocal(null);
      selectEmployee(null);
      setSceneMode("interior");
      setHqCutaway(true);
      setHqCameraPreset("three_quarter");
      setHqCameraNonce((n) => n + 1);
      const latestProj = state.projects[0];
      if (latestProj) {
        void fetchCompanyProjectDetail(latestProj.id)
          .then((d) => setWorkflowProjectDetail(d))
          .catch(() => setWorkflowProjectDetail(latestProj));
      }
    } else if (mode === "monitoring") {
      setSelectedHqEmployeeLocal(null);
      selectEmployee(null);
      setShowPerfHud(true);
      setActiveFloor(5);
      setSceneMode("interior");
      setHqCutaway(true);
      setHqCameraPreset("ops_center");
      setHqCameraNonce((n) => n + 1);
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
    <div
      data-lw-mode={state.mode}
      data-lw-floor={activeFloor}
      data-lw-meetings={activeMeetings.length}
      className="relative flex h-full w-full flex-col overflow-hidden bg-obsidian-950"
    >
      {/* ===== NEW COMPACT TOOLBAR ===== */}
      <div className="z-10 border-b border-zinc-800/80 bg-obsidian-900/95 backdrop-blur">
        {/* Main Toolbar - Essential Controls Only */}
        <div className="flex items-center justify-between gap-3 px-4 py-2.5">
          {/* Left: Status & View Selector */}
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-cyan-400" />
              <span className="text-xs font-semibold text-zinc-100">
                {paused ? "Simulation Paused" : `Active (${speed}x)`}
              </span>
              <span className="hidden sm:inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-mono
                {companyDash ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30' : 'bg-rose-500/15 text-rose-300 border border-rose-500/30'}">
                {companyDash ? (
                  <>
                    <span className={state.wsConnected ? "text-emerald-300" : "text-amber-300"}>
                      {state.wsConnected ? "●" : "◐"}
                    </span>
                    LIVE · {companyDash.employees.total} Staff · {companyDash.employees.active} Working
                  </>
                ) : (
                  "OFFLINE"
                )}
              </span>
            </div>

            {/* View/Mode Selector - Single compact dropdown */}
            <select
              value={state.mode}
              onChange={(e) => enterLivingMode(e.target.value as LivingWorldMode)}
              className="hidden sm:block rounded-md border border-zinc-700 bg-obsidian-950 px-2.5 py-1.5 text-xs font-medium text-cyan-200 outline-none hover:border-cyan-500/50 min-w-[160px]"
              title="Switch Living World mode"
            >
              <option value="overview">Overview</option>
              <option value="floor">Floor View</option>
              <option value="department">Department</option>
              <option value="employee">Employee Focus</option>
              <option value="command-center">Command Center</option>
              <option value="executive">Executive HQ</option>
              <option value="visitor">Visitor Mode</option>
              <option value="meeting">Meeting</option>
              <option value="workflow">Workflow</option>
              <option value="monitoring">Monitoring</option>
            </select>

            {/* Building/Floor Selector (HQ modes only) */}
            {(worldMode === "hq" || worldMode === "office") && (
              <div className="flex items-center gap-1.5">
                <select
                  value={buildingViewMode}
                  onChange={(e) => setBuildingView(e.target.value as typeof buildingViewMode)}
                  className="rounded-md border border-zinc-700 bg-obsidian-950 px-2.5 py-1.5 text-xs font-medium text-amber-200 outline-none hover:border-amber-500/50 min-w-[130px]"
                  title="Building View Mode"
                >
                  <option value="entire">Entire Building</option>
                  <option value="exploded">Exploded View</option>
                  <option value="transparent">Transparent</option>
                  <option value="floors">Floor Selector</option>
                  <option value="interior">Interior</option>
                </select>
                {buildingViewMode === "floors" && companyDash?.floors && (
                  <select
                    value={floorFocus ?? ""}
                    onChange={(e) => {
                      const v = e.target.value;
                      setFloorFocus(v ? parseInt(v, 10) : null);
                    }}
                    className="rounded-md border border-amber-700 bg-obsidian-950 px-2 py-1.5 text-xs font-semibold text-amber-200 outline-none min-w-[160px]"
                    title="Select floor to focus"
                  >
                    <option value="">Focus Floor…</option>
                    {companyDash.floors
                      .slice()
                      .sort((a, b) => b.floor_number - a.floor_number)
                      .map((f) => (
                        <option key={f.floor_number} value={String(f.floor_number)}>
                          F{f.floor_number} · {f.name}
                        </option>
                      ))}
                  </select>
                )}
                <select
                  value={activeFloor}
                  onChange={(e) => setActiveFloor(parseInt(e.target.value, 10))}
                  className="rounded-md border border-cyan-700 bg-obsidian-950 px-2.5 py-1.5 text-xs font-semibold text-cyan-200 outline-none hover:border-cyan-500/50 min-w-[100px]"
                  title="Active Floor"
                >
                  {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((fl) => (
                    <option key={fl} value={String(fl)}>
                      {fl === 0 ? "G Lobby" : fl === 10 ? "10 Exec" : `Floor ${fl}`}
                    </option>
                  ))}
                </select>
              </div>
            )}

            {/* Camera/View Mode Selector */}
            <select
              value={cameraMode}
              onChange={(e) => setCameraMode(e.target.value as CameraMode)}
              className="hidden md:block rounded-md border border-zinc-700 bg-obsidian-950 px-2.5 py-1.5 text-xs font-medium text-zinc-200 outline-none hover:border-cyan-500/50 min-w-[170px]"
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
          </div>

          {/* Right: Essential Actions */}
          <div className="flex items-center gap-2">
            {/* Performance/Quality Indicator */}
            <div className="hidden lg:flex items-center gap-1.5 px-2.5 py-1 rounded-md border border-zinc-700 bg-obsidian-950 text-[10px]">
              <span className="text-zinc-500">Quality:</span>
              <span className={`font-mono font-semibold $
                quality === "low" ? "text-rose-400" :
                quality === "medium" ? "text-amber-400" :
                quality === "high" ? "text-emerald-400" :
                "text-cyan-400"
              }`}>
                {quality.charAt(0).toUpperCase() + quality.slice(1)}
              </span>
              {perfSnap && (
                <>
                  <span className="text-zinc-500">|</span>
                  <span className={perfSnap.fps >= 55 ? "text-emerald-400" : perfSnap.fps >= 30 ? "text-amber-400" : "text-rose-400"}>
                    {perfSnap.fps} FPS
                  </span>
                </>
              )}
            </div>

            {/* WS Status Indicator */}
            <button
              type="button"
              className={`p-1.5 rounded-lg transition $
                state.wsConnected ? "bg-emerald-500/15 text-emerald-400 hover:bg-emerald-500/25" : "bg-amber-500/15 text-amber-400 hover:bg-amber-500/25"
              }`}
              title={state.wsConnected ? "WebSocket: Connected (Live)" : "WebSocket: Reconnecting..."}
            >
              {state.wsConnected ? <Wifi className="h-4 w-4" /> : <WifiOff className="h-4 w-4" />}
            </button>

            {/* Guided Tour */}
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
              className={`p-2 rounded-lg border transition font-medium text-xs $
                tourActive
                  ? "border-amber-400 bg-amber-500/15 text-amber-200 hover:bg-amber-500/25"
                  : "border-zinc-700 bg-obsidian-950 text-zinc-300 hover:border-cyan-500/50"
              }`}
              title="Guided Cinematic Tour"
            >
              <ExternalLink className="h-3.5 w-3.5" />
              {tourActive ? "Exit Tour" : "Tour"}
            </button>

            {/* Advanced Settings Drawer Toggle */}
            <button
              type="button"
              onClick={() => setShowAdvancedDrawer(!showAdvancedDrawer)}
              className={`p-2 rounded-lg border transition font-medium text-xs $
                showAdvancedDrawer
                  ? "border-cyan-400 bg-cyan-500/15 text-cyan-200 hover:bg-cyan-500/25"
                  : "border-zinc-700 bg-obsidian-950 text-zinc-300 hover:border-cyan-500/50"
              }`}
              title={showAdvancedDrawer ? "Hide Advanced Settings" : "Show Advanced Settings"}
            >
              <Settings className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Advanced</span>
              <ChevronDown className="h-3.5 w-3.5" />
            </button>

            {/* Dev Tools Toggle */}
            <button
              type="button"
              onClick={() => setShowDevTools((v) => !v)}
              className={`p-2 rounded-lg border transition font-medium text-xs $
                showDevTools
                  ? "border-amber-400 bg-amber-500/15 text-amber-200 hover:bg-amber-500/25"
                  : "border-zinc-700 bg-obsidian-950 text-zinc-300 hover:border-cyan-500/50"
              }`}
              title={showDevTools ? "Hide Dev Tools" : "Show Dev Tools"}
            >
              <Activity className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Dev</span>
            </button>

            {/* Visitor First Person Toggle */}
            <button
              type="button"
              onClick={() => setVisitorFirstPerson((v) => !v)}
              className={`p-2 rounded-lg border transition font-medium text-xs $
                visitorFirstPerson
                  ? "border-emerald-400 bg-emerald-500/15 text-emerald-200 hover:bg-emerald-500/25"
                  : "border-zinc-700 bg-obsidian-950 text-zinc-300 hover:border-cyan-500/50"
              }`}
              title={visitorFirstPerson ? "Exit First Person" : "Enter First Person"}
            >
              <Eye className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">FP</span>
            </button>

            {/* Pause/Resume */}
            <button
              type="button"
              onClick={() => void handleTogglePause()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-700 bg-obsidian-950 px-3 py-1.5 text-xs font-medium text-zinc-200 hover:border-zinc-600"
            >
              {paused ? <Play className="h-3.5 w-3.5 text-emerald-400" /> : <Pause className="h-3.5 w-3.5 text-amber-400" />}
              {paused ? "Resume" : "Pause"}
            </button>

            {/* Reset */}
            <button
              type="button"
              onClick={() => void handleReset()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-700 bg-obsidian-950 px-3 py-1.5 text-xs font-medium text-zinc-200 hover:border-zinc-600"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Reset
            </button>

            {/* Intelligence Panel Toggle */}
            <button
              type="button"
              onClick={() => setPanelOpen((o) => !o)}
              className="inline-flex items-center gap-1 rounded-lg border border-zinc-700 bg-obsidian-950 px-2.5 py-1.5 text-zinc-300 hover:border-cyan-500/40"
              title="Toggle Intelligence Panel"
            >
              {panelOpen ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
            </button>
          </div>
        </div>

        {/* Advanced Settings Drawer - Collapsible */}
        {showAdvancedDrawer && (
          <div className="border-t border-zinc-800/60 bg-obsidian-900/95 px-4 py-3 animate-slide-down">
            <div className="flex flex-wrap items-center gap-3 text-[11px]">
              {/* Camera Controls Section */}
              <div className="flex items-center gap-2 border-r border-zinc-800/50 pr-3">
                <span className="text-zinc-500 font-medium">Camera:</span>
                <label className="flex items-center gap-1.5 text-[10px] text-zinc-400" title="Camera Distance">
                  Dist
                  <input
                    type="range"
                    min={0.6}
                    max={1.7}
                    step={0.05}
                    value={camDistance}
                    onChange={(e) => setCamDistance(Number(e.target.value))}
                    className="h-1 w-20 accent-cyan-400"
                  />
                  <span className="text-[10px] text-zinc-500 w-8">{camDistance.toFixed(1)}x</span>
                </label>
                <select
                  value={camFov}
                  onChange={(e) => setCamFov(Number(e.target.value))}
                  className="rounded-md border border-zinc-700 bg-obsidian-950 px-2 py-1 text-[10px] text-zinc-300 outline-none"
                  title="Camera Field of View"
                >
                  <option value={35}>35°</option>
                  <option value={44}>44°</option>
                  <option value={58}>58°</option>
                </select>
                <button
                  type="button"
                  onClick={() => setCinematicHud((h) => !h)}
                  className={`inline-flex items-center gap-1 rounded-md px-2 py-1 text-[10px] transition $
                    cinematicHud
                      ? "bg-cyan-600 text-white"
                      : "border border-zinc-700 bg-obsidian-950 text-zinc-300 hover:border-zinc-600"
                  }`}
                  title="Toggle Clean Cinematic HUD"
                >
                  <Eye className="h-3 w-3" />
                  HUD
                </button>
              </div>

              {/* Environment & Time */}
              <div className="flex items-center gap-2 border-r border-zinc-800/50 pr-3">
                <span className="text-zinc-500 font-medium">Environment:</span>
                <button
                  type="button"
                  onClick={() => setAmbientPhase((p) => (p > 0.4 ? 0.16 : 0.62))}
                  className="rounded-md border border-amber-500/35 bg-obsidian-950 px-2.5 py-1 text-[10px] font-semibold text-amber-200 hover:border-amber-400/60"
                  title="Switch between bright natural daylight and warm blue-hour evening"
                >
                  {ambientPhase > 0.4 ? (
                    <>
                      <Sun className="h-3 w-3 mr-1" /> Daylight
                    </>
                  ) : (
                    <>
                      <Moon className="h-3 w-3 mr-1" /> Evening
                    </>
                  )}
                </button>
                <select
                  value={quality}
                  onChange={(e) => void updateWorldSettings({ quality_preset: e.target.value as typeof quality }).then(load)}
                  className="rounded-md border border-zinc-700 bg-obsidian-950 px-2 py-1 text-[10px] text-zinc-300 outline-none"
                  title="Render Quality Preset"
                >
                  <option value="low">Performance</option>
                  <option value="medium">Balanced</option>
                  <option value="high">High</option>
                  <option value="cinematic">Cinematic</option>
                </select>
              </div>

              {/* HUD Visibility Toggles - Part 1 */}
              <div className="flex items-center gap-1.5 border-r border-zinc-800/50 pr-3">
                <span className="text-zinc-500 font-medium">HUD:</span>
                <button
                  type="button"
                  onClick={() => {
                    setShowTelemetryPanel((v) => !v);
                    const visibility = {
                      telemetry: !showTelemetryPanel,
                      activity: showLiveActivityPanel,
                      labels: showEmployeeLabels,
                      tasks: showTaskIndicators,
                      building: showBuildingInfo,
                      performance: showPerformanceInfo,
                    };
                    localStorage.setItem("neuron.hud.visibility.v1", JSON.stringify(visibility));
                  }}
                  className={`inline-flex items-center gap-1 rounded-md px-2 py-1 text-[10px] transition $
                    showTelemetryPanel
                      ? "bg-cyan-500/20 text-cyan-300 border border-cyan-500/30"
                      : "border border-zinc-700 bg-obsidian-950 text-zinc-400 hover:border-zinc-600"
                  }`}
                  title="Live Telemetry Panel"
                >
                  <Activity className="h-3 w-3" />
                  Telemetry
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setShowLiveActivityPanel((v) => !v);
                    const visibility = {
                      telemetry: showTelemetryPanel,
                      activity: !showLiveActivityPanel,
                      labels: showEmployeeLabels,
                      tasks: showTaskIndicators,
                      building: showBuildingInfo,
                      performance: showPerformanceInfo,
                    };
                    localStorage.setItem("neuron.hud.visibility.v1", JSON.stringify(visibility));
                  }}
                  className={`inline-flex items-center gap-1 rounded-md px-2 py-1 text-[10px] transition $
                    showLiveActivityPanel
                      ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/30"
                      : "border border-zinc-700 bg-obsidian-950 text-zinc-400 hover:border-zinc-600"
                  }`}
                  title="Live Activity Feed"
                >
                  <Zap className="h-3 w-3" />
                  Activity
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setShowEmployeeLabels((v) => !v);
                    const visibility = {
                      telemetry: showTelemetryPanel,
                      activity: showLiveActivityPanel,
                      labels: !showEmployeeLabels,
                      tasks: showTaskIndicators,
                      building: showBuildingInfo,
                      performance: showPerformanceInfo,
                    };
                    localStorage.setItem("neuron.hud.visibility.v1", JSON.stringify(visibility));
                  }}
                  className={`inline-flex items-center gap-1 rounded-md px-2 py-1 text-[10px] transition $
                    showEmployeeLabels
                      ? "bg-indigo-500/20 text-indigo-300 border border-indigo-500/30"
                      : "border border-zinc-700 bg-obsidian-950 text-zinc-400 hover:border-zinc-600"
                  }`}
                  title="Employee Labels"
                >
                  <Users className="h-3 w-3" />
                  Labels
                </button>

                <button
                  type="button"
                  onClick={() => {
                    setShowTaskIndicators((v) => !v);
                    const visibility = {
                      telemetry: showTelemetryPanel,
                      activity: showLiveActivityPanel,
                      labels: showEmployeeLabels,
                      tasks: !showTaskIndicators,
                      building: showBuildingInfo,
                      performance: showPerformanceInfo,
                    };
                    localStorage.setItem("neuron.hud.visibility.v1", JSON.stringify(visibility));
                  }}
                  className={`inline-flex items-center gap-1 rounded-md px-2 py-1 text-[10px] transition $
                    showTaskIndicators
                      ? "bg-amber-500/20 text-amber-300 border border-amber-500/30"
                      : "border border-zinc-700 bg-obsidian-950 text-zinc-400 hover:border-zinc-600"
                  }`}
                  title="Task Indicators"
                >
                  <Layers className="h-3 w-3" />
                  Tasks
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setShowBuildingInfo((v) => !v);
                    const visibility = {
                      telemetry: showTelemetryPanel,
                      activity: showLiveActivityPanel,
                      labels: showEmployeeLabels,
                      tasks: showTaskIndicators,
                      building: !showBuildingInfo,
                      performance: showPerformanceInfo,
                    };
                    localStorage.setItem("neuron.hud.visibility.v1", JSON.stringify(visibility));
                  }}
                  className={`inline-flex items-center gap-1 rounded-md px-2 py-1 text-[10px] transition $
                    showBuildingInfo
                      ? "bg-blue-500/20 text-blue-300 border border-blue-500/30"
                      : "border border-zinc-700 bg-obsidian-950 text-zinc-400 hover:border-zinc-600"
                  }`}
                  title="Building Information"
                >
                  <Building2 className="h-3 w-3" />
                  Building
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setShowPerformanceInfo((v) => !v);
                    const visibility = {
                      telemetry: showTelemetryPanel,
                      activity: showLiveActivityPanel,
                      labels: showEmployeeLabels,
                      tasks: showTaskIndicators,
                      building: showBuildingInfo,
                      performance: !showPerformanceInfo,
                    };
                    localStorage.setItem("neuron.hud.visibility.v1", JSON.stringify(visibility));
                  }}
                  className={`inline-flex items-center gap-1 rounded-md px-2 py-1 text-[10px] transition $
                    showPerformanceInfo
                      ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/30"
                      : "border border-zinc-700 bg-obsidian-950 text-zinc-400 hover:border-zinc-600"
                  }`}
                  title="Performance HUD"
                >
                  <Cpu className="h-3 w-3" />
                  Perf
                </button>
              </div>

              {/* HQ-Specific Controls */}
              {worldMode === "hq" && (
                <div className="flex items-center gap-2 border-r border-zinc-800/50 pr-3">
                  <span className="text-zinc-500 font-medium">HQ:</span>
                  <button
                    type="button"
                    onClick={() => setHqCutaway((v) => !v)}
                    className={`rounded-md border px-2 py-1 text-[10px] font-semibold transition $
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
                    className="rounded-md border border-zinc-700 bg-obsidian-950 px-2 py-1 text-[10px] font-semibold text-cyan-200 outline-none"
                    title="World Camera Presets"
                  >
                    <option value="full_overview">Full HQ</option>
                    <option value="three_quarter">3/4 View</option>
                    <option value="atrium">Central Atrium</option>
                    <option value="upper_floor">Floor {activeFloor}</option>
                    <option value="exterior_campus">Exterior Park</option>
                  </select>
                </div>
              )}

              {/* Dev/Debug Tools */}
              {showDevTools && (
                <div className="flex items-center gap-1.5 border-r border-zinc-800/50 pr-3">
                  <span className="text-zinc-500 font-medium">Dev:</span>
                  <button
                    type="button"
                    onClick={() => setShowPerfHud((p) => !p)}
                    className={`inline-flex items-center gap-1 rounded-md px-2 py-1 text-[10px] transition $
                      showPerfHud
                        ? "bg-emerald-600 text-white"
                        : "border border-zinc-700 bg-obsidian-950 text-zinc-400 hover:border-zinc-600"
                    }`}
                    title="Toggle Apple Silicon Performance HUD"
                  >
                    <Activity className="h-3 w-3" />
                    Perf HUD
                  </button>
                  <button
                    type="button"
                    onClick={() => setShowDiag((s) => !s)}
                    className={`rounded-md px-2 py-1 text-[10px] transition $
                      showDiag
                        ? "bg-amber-600 text-white"
                        : "border border-zinc-700 bg-obsidian-950 text-zinc-400 hover:border-zinc-600"
                    }`}
                    title="Toggle Animation State Validation Diagnostics"
                  >
                    Diag
                  </button>
                  {([1, 2, 3, 4] as const).map((lvl) => (
                    <button
                      key={lvl}
                      type="button"
                      onClick={() => setGraphLevel(lvl)}
                      className={`rounded px-1.5 py-0.5 font-mono text-[10px] transition $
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
                    className="rounded px-1.5 py-0.5 text-emerald-300 hover:bg-emerald-500/15 text-[10px]"
                    title="Sync Mac Digital Twin Graph"
                  >
                    Sync
                  </button>
                </div>
              )}

              {/* Layout Presets */}
              <div className="flex items-center gap-2">
                <span className="text-zinc-500 font-medium">Layout:</span>
                <button
                  type="button"
                  onClick={() => {
                    setShowTelemetryPanel(true);
                    setShowLiveActivityPanel(true);
                    setShowEmployeeLabels(true);
                    setShowTaskIndicators(true);
                    setShowBuildingInfo(true);
                    setShowPerformanceInfo(false);
                    localStorage.setItem("neuron.hud.visibility.v1", JSON.stringify({
                      telemetry: true, activity: true, labels: true, tasks: true, building: true, performance: false
                    }));
                  }}
                  className="rounded-md border border-zinc-700 bg-obsidian-950 px-2 py-1 text-[10px] text-zinc-300 hover:border-zinc-600"
                >
                  Show All
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setShowTelemetryPanel(false);
                    setShowLiveActivityPanel(false);
                    setShowEmployeeLabels(false);
                    setShowTaskIndicators(false);
                    setShowBuildingInfo(false);
                    setShowPerformanceInfo(false);
                    localStorage.setItem("neuron.hud.visibility.v1", JSON.stringify({
                      telemetry: false, activity: false, labels: false, tasks: false, building: false, performance: false
                    }));
                  }}
                  className="rounded-md border border-zinc-700 bg-obsidian-950 px-2 py-1 text-[10px] text-zinc-300 hover:border-zinc-600"
                >
                  Hide All
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setShowTelemetryPanel(true);
                    setShowLiveActivityPanel(true);
                    setShowEmployeeLabels(true);
                    setShowTaskIndicators(true);
                    setShowBuildingInfo(true);
                    setShowPerformanceInfo(false);
                    localStorage.setItem("neuron.hud.visibility.v1", JSON.stringify({
                      telemetry: true, activity: true, labels: true, tasks: true, building: true, performance: false
                    }));
                  }}
                  className="rounded-md border border-cyan-500/40 bg-cyan-500/15 px-2 py-1 text-[10px] font-semibold text-cyan-200 hover:bg-cyan-500/25"
                >
                  Restore Default
                </button>
              </div>
            </div>
          </div>
        )}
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
                      activeMeetings={activeMeetings}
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
                      buildingViewMode={buildingViewMode}
                      explodedOffset={buildingViewMode === "exploded" ? 1.0 : 0}
                      floorFocus={buildingViewMode === "floors" ? floorFocus : null}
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
                  <div>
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
                  </div>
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
            <option key={p.id} value={p.id}>{p.title}</option>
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

      {!cinematicHud && showLiveActivityPanel && (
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
        <div
          style={{ backgroundColor: "rgba(6, 16, 20, 0.92)" }}
          className="pointer-events-none fixed bottom-32 left-1/2 z-20 -translate-x-1/2 whitespace-nowrap rounded-full border border-emerald-500/45 px-3.5 py-1 font-mono text-[10px] text-emerald-200 shadow-lg"
        >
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
        <div
          style={{ backgroundColor: "rgba(8, 12, 20, 0.96)" }}
          className="pointer-events-auto absolute bottom-24 right-4 z-30 w-80 rounded-xl border border-cyan-400/45 p-4 text-xs text-[#F4F7FB] shadow-2xl"
        >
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

      {/* Mode-Specific Live Operational Cards (Department / Executive / Meeting / Workflow / Monitoring) */}
      {isUnifiedHqScene && !tourActive && state.mode === "department" && (() => {
        const depts = companyDash?.departments ?? [];
        const dept = depts.find((d) => d.id === selectedDeptId) ?? depts[0];
        if (!dept) return null;
        return (
          <div
            data-testid="mode-panel-department"
            style={{ backgroundColor: "rgba(8, 12, 20, 0.96)" }}
            className="pointer-events-auto absolute bottom-24 right-4 z-30 w-84 max-w-sm rounded-xl border border-cyan-400/50 p-4 text-xs text-[#F4F7FB] shadow-2xl"
          >
            <div className="flex items-center justify-between gap-2">
              <div className="font-mono text-[10px] text-cyan-300">DEPARTMENT MODE · F{dept.floor_number}</div>
              <button
                type="button"
                onClick={() => enterLivingMode("overview")}
                className="rounded border border-white/10 px-1.5 py-0.5 text-[10px] text-slate-400 hover:text-white"
              >
                ✕
              </button>
            </div>
            <select
              value={dept.id}
              onChange={(e) => {
                const next = depts.find((d) => d.id === e.target.value);
                setSelectedDeptId(e.target.value);
                if (next) {
                  setActiveFloor(next.floor_number);
                  setHqCameraPreset(next.floor_number === 10 ? "exec_boardroom" : next.floor_number === 0 ? "atrium" : "upper_floor");
                  setHqCameraNonce((n) => n + 1);
                }
              }}
              className="mt-2 w-full rounded-md border border-slate-700 bg-[#0d1420] px-2 py-1 text-xs font-semibold text-cyan-100"
            >
              {depts.map((d) => (
                <option key={d.id} value={d.id}>
                  F{d.floor_number} · {d.name} ({d.employee_count})
                </option>
              ))}
            </select>
            <div className="mt-2.5 grid grid-cols-2 gap-1.5 rounded-lg border border-white/10 bg-[#101722] p-2 font-mono text-[10px]">
              <div>Staff: <span className="text-cyan-300">{dept.employee_count ?? 0}</span></div>
              <div>Active: <span className="text-emerald-300">{dept.active_count ?? 0}</span></div>
              <div>Completed: <span className="text-cyan-200">{dept.completed_tasks ?? 0}</span></div>
              <div>Failed: <span className="text-rose-300">{dept.failed_count ?? 0}</span></div>
            </div>
            <div className="mt-2.5 flex gap-1.5">
              <button
                type="button"
                onClick={() => {
                  void conveneCompanyMeeting({
                    title: `${dept.name} Operations Sync`,
                    agenda: "Live department progress & coordination.",
                    department_id: dept.id,
                    floor_number: dept.floor_number,
                    duration_seconds: 180,
                  }).then(() => {
                    switchMode("meeting");
                    void loadCompanyData();
                  });
                }}
                className="flex-1 rounded-md border border-emerald-400/50 bg-emerald-500/20 px-2.5 py-1 text-[10px] font-semibold text-emerald-200 hover:bg-emerald-500/30"
              >
                Convene Dept Meeting
              </button>
              <button
                type="button"
                onClick={() => enterLivingMode("floor")}
                className="rounded-md border border-cyan-400/40 bg-cyan-500/15 px-2.5 py-1 text-[10px] font-semibold text-cyan-200"
              >
                Inspect F{dept.floor_number}
              </button>
            </div>
          </div>
        );
      })()}

      {isUnifiedHqScene && !tourActive && state.mode === "executive" && (
        <div
          data-testid="mode-panel-executive"
          style={{ backgroundColor: "rgba(8, 12, 20, 0.96)" }}
          className="pointer-events-auto absolute bottom-24 right-4 z-30 w-80 rounded-xl border border-amber-400/50 p-4 text-xs text-[#F4F7FB] shadow-2xl"
        >
          <div className="flex items-center justify-between">
            <div className="font-mono text-[10px] text-amber-300">EXECUTIVE MODE · FLOOR 10</div>
            <button
              type="button"
              onClick={() => enterLivingMode("overview")}
              className="rounded border border-white/10 px-1.5 py-0.5 text-[10px] text-slate-400 hover:text-white"
            >
              ✕
            </button>
          </div>
          <div className="mt-1 text-sm font-semibold">Executive Headquarters &amp; Governance</div>
          <div className="mt-2 grid grid-cols-2 gap-1.5 rounded-lg border border-white/10 bg-[#101722] p-2 font-mono text-[10px]">
            <div>Projects: <span className="text-cyan-300">{companyDash?.projects_total ?? 0}</span></div>
            <div>Approvals: <span className="text-amber-300">{companyDash?.tasks.pending_approvals ?? 0}</span></div>
            <div>Staff: <span className="text-emerald-300">{companyDash?.employees.total ?? 120}</span></div>
            <div>Meetings: <span className="text-cyan-200">{activeMeetings.length}</span></div>
          </div>
          <div className="mt-2.5 flex gap-1.5">
            <button
              type="button"
              onClick={() => {
                void conveneCompanyMeeting({
                  title: "Executive All-Hands Strategy Sync",
                  agenda: "Company-wide review across 12 departments.",
                  floor_number: 10,
                  duration_seconds: 180,
                }).then(() => void loadCompanyData());
              }}
              className="flex-1 rounded-md border border-amber-400/50 bg-amber-500/20 px-2.5 py-1 text-[10px] font-semibold text-amber-200 hover:bg-amber-500/30"
            >
              Convene All-Hands
            </button>
            <button
              type="button"
              onClick={() => enterLivingMode("command-center")}
              className="rounded-md border border-cyan-400/40 bg-cyan-500/15 px-2.5 py-1 text-[10px] font-semibold text-cyan-200"
            >
              Command Center
            </button>
          </div>
        </div>
      )}

      {isUnifiedHqScene && !tourActive && state.mode === "meeting" && (
        <div
          data-testid="mode-panel-meeting"
          style={{ backgroundColor: "rgba(8, 12, 20, 0.96)" }}
          className="pointer-events-auto absolute bottom-24 right-4 z-30 w-84 max-w-sm rounded-xl border border-emerald-400/50 p-4 text-xs text-[#F4F7FB] shadow-2xl"
        >
          <div className="flex items-center justify-between">
            <div className="font-mono text-[10px] text-emerald-300">MEETING MODE · LIVE ROOMS ({activeMeetings.length})</div>
            <button
              type="button"
              onClick={() => enterLivingMode("overview")}
              className="rounded border border-white/10 px-1.5 py-0.5 text-[10px] text-slate-400 hover:text-white"
            >
              ✕
            </button>
          </div>
          <div className="mt-2 space-y-1.5 max-h-36 overflow-y-auto">
            {activeMeetings.length === 0 ? (
              <div className="rounded border border-white/10 bg-[#101722] p-2 text-[11px] text-slate-400">
                No active meetings. Convene a conference room meeting on any floor below.
              </div>
            ) : (
              activeMeetings.map((m) => (
                <div key={m.id} className="flex items-center justify-between gap-2 rounded border border-emerald-500/30 bg-[#0d1c19] p-2">
                  <div className="min-w-0">
                    <div className="truncate font-semibold text-emerald-200">{m.title}</div>
                    <div className="font-mono text-[10px] text-slate-400">
                      F{m.floor_number} · {m.room_type} · {m.participant_ids.length} staff
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => void endCompanyMeeting(m.id).then(() => void loadCompanyData())}
                    className="shrink-0 rounded border border-amber-400/50 bg-amber-500/15 px-2 py-0.5 text-[10px] text-amber-200"
                  >
                    End
                  </button>
                </div>
              ))
            )}
          </div>
          <div className="mt-2.5 flex gap-1.5">
            <input
              type="text"
              value={meetingTitleInput}
              onChange={(e) => setMeetingTitleInput(e.target.value)}
              placeholder={`Meeting title for Floor ${activeFloor === 0 ? 10 : activeFloor}…`}
              className="min-w-0 flex-1 rounded-md border border-white/15 bg-[#0e1520] px-2 py-1 text-[11px] text-slate-100"
            />
            <button
              type="button"
              disabled={meetingBusy}
              onClick={() => {
                setMeetingBusy(true);
                const fl = activeFloor === 0 ? 10 : activeFloor;
                void conveneCompanyMeeting({
                  title: meetingTitleInput.trim() || `Floor ${fl} Architecture Sync`,
                  agenda: "Live conference review & operational sync.",
                  floor_number: fl,
                  duration_seconds: 180,
                })
                  .then((m) => {
                    setMeetingTitleInput("");
                    setActiveFloor(m.floor_number);
                    setHqCameraPreset(m.floor_number === 10 ? "exec_boardroom" : "upper_floor");
                    setHqCameraNonce((n) => n + 1);
                    return loadCompanyData();
                  })
                  .finally(() => setMeetingBusy(false));
              }}
              className="rounded-md border border-emerald-400/50 bg-emerald-500/25 px-2.5 py-1 text-[10px] font-semibold text-emerald-100"
            >
              Convene
            </button>
          </div>
        </div>
      )}

      {isUnifiedHqScene && !tourActive && state.mode === "workflow" && (
        <div
          data-testid="mode-panel-workflow"
          style={{ backgroundColor: "rgba(8, 12, 20, 0.96)" }}
          className="pointer-events-auto absolute bottom-24 right-4 z-30 w-96 max-w-md rounded-xl border border-cyan-400/50 p-4 text-xs text-[#F4F7FB] shadow-2xl"
        >
          <div className="flex items-center justify-between">
            <div className="font-mono text-[10px] text-cyan-300">WORKFLOW MODE · CEO DAG &amp; TASKS</div>
            <button
              type="button"
              onClick={() => enterLivingMode("overview")}
              className="rounded border border-white/10 px-1.5 py-0.5 text-[10px] text-slate-400 hover:text-white"
            >
              ✕
            </button>
          </div>
          <form
            className="mt-2 flex gap-1.5"
            onSubmit={(e) => {
              e.preventDefault();
              if (!workflowObjectiveInput.trim() || workflowBusy) return;
              setWorkflowBusy(true);
              void dispatchCompanyObjective(workflowObjectiveInput.trim(), undefined, true, { mode: "specialist" })
                .then((proj) => {
                  setWorkflowObjectiveInput("");
                  setWorkflowProjectDetail(proj);
                  return loadCompanyData();
                })
                .catch((err) => setError(err instanceof Error ? err.message : "Workflow dispatch failed"))
                .finally(() => setWorkflowBusy(false));
            }}
          >
            <input
              type="text"
              value={workflowObjectiveInput}
              onChange={(e) => setWorkflowObjectiveInput(e.target.value)}
              placeholder="Dispatch company specialist objective…"
              className="min-w-0 flex-1 rounded-md border border-white/15 bg-[#0e1520] px-2 py-1 text-[11px] text-slate-100"
            />
            <button
              type="submit"
              disabled={workflowBusy || !workflowObjectiveInput.trim()}
              className="rounded-md border border-cyan-400/50 bg-cyan-500/25 px-2.5 py-1 text-[10px] font-semibold text-cyan-100 disabled:opacity-40"
            >
              {workflowBusy ? "…" : "Run"}
            </button>
          </form>
          <div className="mt-2.5 max-h-40 space-y-1.5 overflow-y-auto">
            {(workflowProjectDetail?.tasks ?? state.tasks).length > 0 ? (
              (workflowProjectDetail?.tasks ?? state.tasks).slice(0, 6).map((t) => (
                <div key={t.id} className="flex items-center justify-between gap-2 rounded border border-white/10 bg-[#101722] p-2">
                  <div className="min-w-0">
                    <div className="truncate font-semibold text-slate-100">{t.title}</div>
                    <div className="font-mono text-[10px] text-slate-400">
                      {t.assignee_name ?? t.assigned_employee_id} · {t.status}
                    </div>
                  </div>
                  {t.status === "waiting_approval" && (
                    <div className="flex shrink-0 gap-1">
                      <button
                        type="button"
                        onClick={() =>
                          void approveCompanyTask(t.id).then((d) => {
                            setWorkflowProjectDetail(d);
                            void loadCompanyData();
                          })
                        }
                        className="rounded border border-emerald-400/50 bg-emerald-500/20 px-1.5 py-0.5 text-[10px] text-emerald-200"
                      >
                        Approve
                      </button>
                      <button
                        type="button"
                        onClick={() => void cancelCompanyTask(t.id).then(() => void loadCompanyData())}
                        className="rounded border border-rose-400/50 bg-rose-500/20 px-1.5 py-0.5 text-[10px] text-rose-200"
                      >
                        Cancel
                      </button>
                    </div>
                  )}
                </div>
              ))
            ) : (
              state.projects.slice(0, 4).map((p) => (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => void fetchCompanyProjectDetail(p.id).then(setWorkflowProjectDetail)}
                  className="block w-full rounded border border-white/10 bg-[#101722] p-2 text-left hover:border-cyan-400/40"
                >
                  <div className="truncate font-semibold text-slate-100">{p.title}</div>
                  <div className="font-mono text-[10px] text-slate-400">{p.status}</div>
                </button>
              ))
            )}
          </div>
        </div>
      )}

      {isUnifiedHqScene && !tourActive && state.mode === "monitoring" && (
        <div
          data-testid="mode-panel-monitoring"
          style={{ backgroundColor: "rgba(8, 12, 20, 0.96)" }}
          className="pointer-events-auto absolute bottom-24 right-4 z-30 w-84 max-w-sm rounded-xl border border-emerald-400/50 p-4 text-xs text-[#F4F7FB] shadow-2xl"
        >
          <div className="flex items-center justify-between">
            <div className="font-mono text-[10px] text-emerald-300">MONITORING MODE · F5 OPS &amp; WEBGL</div>
            <button
              type="button"
              onClick={() => enterLivingMode("overview")}
              className="rounded border border-white/10 px-1.5 py-0.5 text-[10px] text-slate-400 hover:text-white"
            >
              ✕
            </button>
          </div>
          <div className="mt-2 grid grid-cols-2 gap-1.5 rounded-lg border border-white/10 bg-[#101722] p-2 font-mono text-[10px]">
            <div>FPS: <span className="text-emerald-300">{perfSnap?.fps ?? "sampling"}</span></div>
            <div>P95 Frame: <span className="text-cyan-300">{perfSnap?.frameMsP95 ?? "n/a"} ms</span></div>
            <div>Draw Calls: <span className="text-cyan-200">{perfSnap?.drawCalls ?? "n/a"}</span></div>
            <div>Triangles: <span className="text-slate-200">{perfSnap ? perfSnap.triangles.toLocaleString() : "n/a"}</span></div>
            <div>JS Heap: <span className="text-amber-300">{perfSnap?.jsHeapMB ?? "n/a"} MB</span></div>
            <div>WS Stream: <span className={state.wsConnected ? "text-emerald-300" : "text-amber-300"}>{state.wsConnected ? "LIVE" : "RECONNECT"}</span></div>
          </div>
          <div className="mt-2 flex items-center justify-between text-[10px] text-slate-400">
            <span>Skinned: {perfSnap?.skinnedMeshes ?? 0} · Tex: {perfSnap?.textures ?? 0}</span>
            <span>Events: {state.liveEvents.length}</span>
          </div>
        </div>
      )}

      {/* Live HQ Operations & Comms Feed Card (Bottom-Left, Sourced 100% from Real Backend State) */}
      {isUnifiedHqScene && !tourActive && showTelemetryPanel && (
        <div
          style={{ backgroundColor: "rgba(8, 12, 20, 0.95)" }}
          className="pointer-events-auto absolute bottom-24 left-4 z-20 w-80 rounded-xl border border-slate-700/80 p-3 text-[11px] text-slate-100 shadow-2xl"
        >
          <div className="flex items-center justify-between border-b border-white/10 pb-1.5">
            <span className="font-mono text-[10px] font-semibold tracking-wider text-cyan-300">
              {floorInfo
                ? `F${activeFloor} · ${floorInfo.name.replace(/^Floor \d+\s*[—-]\s*/i, "")}`
                : `FLOOR ${activeFloor} · LIVE TELEMETRY`}
            </span>
            <span
              className={`font-mono text-[9px] ${
                state.wsConnected ? "text-emerald-300" : "text-amber-300"
              }`}
            >
              {state.wsConnected ? "● WS LIVE" : "○ POLLING"}
            </span>
          </div>
          <div className="mt-2 grid grid-cols-3 gap-1.5 font-mono text-[10px]">
            <div className="rounded border border-white/10 bg-[#0f1623] px-2 py-1">
              <div className="text-[9px] text-slate-400">WORKING</div>
              <div className="text-cyan-300">{companyDash?.employees.active ?? 0}</div>
            </div>
            <div className="rounded border border-white/10 bg-[#0f1623] px-2 py-1">
              <div className="text-[9px] text-slate-400">TASKS DONE</div>
              <div className="text-emerald-300">{companyDash?.tasks.completed ?? 0}</div>
            </div>
            <div className="rounded border border-white/10 bg-[#0f1623] px-2 py-1">
              <div className="text-[9px] text-slate-400">MEETINGS</div>
              <div className="text-amber-200">{activeMeetings.length}</div>
            </div>
          </div>
          {allCompanyEmployees.length > 0 && (
            <div className="mt-2 flex flex-wrap gap-1 border-t border-white/10 pt-1.5">
              {allCompanyEmployees
                .filter((e) => e.floor_number === activeFloor)
                .slice(0, 6)
                .map((emp) => {
                  const isSel = selectedHqEmployee?.id === emp.id;
                  const isWork = emp.status === "working" || emp.status === "running";
                  const isMeet = activeMeetings.some((m) => m.participant_ids.includes(emp.id));
                  return (
                    <button
                      key={emp.id}
                      type="button"
                      onClick={() => {
                        setSelectedHqEmployee(emp);
                        setHqCameraPreset("employee");
                        setHqCameraNonce((n) => n + 1);
                      }}
                      className={`rounded border px-1.5 py-0.5 font-mono text-[9px] transition ${
                        isSel
                          ? "border-cyan-400 bg-cyan-500/25 text-cyan-100"
                          : isWork
                          ? "border-cyan-400/50 bg-cyan-500/15 text-cyan-200"
                          : isMeet
                          ? "border-emerald-400/50 bg-emerald-500/15 text-emerald-200"
                          : "border-white/10 bg-[#0d1420] text-slate-300 hover:border-cyan-400/50"
                      }`}
                      title={`${emp.name} (${emp.role}) — click to focus in 3D & open profile`}
                    >
                      {isWork ? "⚡ " : isMeet ? "● " : ""}
                      {emp.name.split(" ")[0]}
                    </button>
                  );
                })}
            </div>
          )}
          {liveCommsFeed.length > 0 && (
            <div className="mt-2 max-h-24 space-y-1 overflow-y-auto border-t border-white/10 pt-1.5 text-[10px]">
              {liveCommsFeed.slice(0, 3).map((m, idx) => (
                <div key={String(m.id ?? idx)} className="truncate text-slate-300">
                  <span className="font-semibold text-cyan-200">
                    {String(m.sender_name ?? m.sender_id ?? "Agent")}:
                  </span>{" "}
                  {String(m.content ?? "")}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Selected 11-Floor HQ Employee Profile Card (Real Backend Data + Live Task Assignment) */}
      {isUnifiedHqScene && selectedHqEmployee && (
        <div
          style={{ backgroundColor: "rgba(8, 12, 20, 0.96)" }}
          className="pointer-events-auto absolute bottom-24 right-4 z-30 w-84 max-w-sm rounded-xl border border-cyan-400/50 p-4 text-xs text-[#F4F7FB] shadow-2xl"
        >
          {(() => {
            const charProf = resolveCharacterProfile(
              selectedHqEmployee.id,
              selectedHqEmployee.name,
              selectedHqEmployee.role
            );
            const inMeeting = activeMeetings.find((m) =>
              m.participant_ids.includes(selectedHqEmployee.id)
            );
            const isActivelyWorking =
              selectedHqEmployee.status === "working" || selectedHqEmployee.status === "running";
            const liveStatus = selectedHqEmployee.is_paused
              ? "paused"
              : isActivelyWorking
              ? "working (live autonomous task)"
              : selectedHqEmployee.status === "waiting_approval"
              ? "waiting_approval"
              : inMeeting
              ? `in meeting (${inMeeting.title})`
              : selectedHqEmployee.status;
            return (
              <>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="font-mono text-[10px] text-cyan-300">
                      {selectedHqEmployee.employee_code} · FLOOR {selectedHqEmployee.floor_number} ·{" "}
                      {charProf.targetHeight.toFixed(2)}m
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
                    onClick={() => {
                      setSelectedHqEmployee(null);
                      setEmpLastDeliverable(null);
                    }}
                    className="rounded border border-white/10 px-1.5 py-0.5 text-[10px] text-slate-400 hover:text-white"
                  >
                    ✕
                  </button>
                </div>
                <div className="mt-2.5 grid grid-cols-2 gap-1.5 rounded-lg border border-white/10 bg-[#101722] p-2 font-mono text-[10px]">
                  <div className="col-span-2 truncate">
                    Status:{" "}
                    <span
                      className={
                        selectedHqEmployee.status === "working"
                          ? "font-semibold text-cyan-300"
                          : inMeeting
                          ? "font-semibold text-emerald-300"
                          : "text-emerald-300"
                      }
                    >
                      {liveStatus}
                    </span>
                  </div>
                  <div>Completed: {selectedHqEmployee.tasks_completed}</div>
                  <div>Desk: {selectedHqEmployee.workstation_id}</div>
                  <div className="col-span-2 truncate text-[9px] text-slate-400">
                    Avatar: {charProf.bodyPresentation} · {charProf.hairStyle} · {charProf.clothingSilhouette}
                  </div>
                </div>

                {worldMode !== "visitor" && (
                  <form
                    className="mt-2.5 space-y-1.5"
                    onSubmit={(e) => {
                      e.preventDefault();
                      if (!empTaskInput.trim() || empTaskRunning) return;
                      const taskText = empTaskInput.trim();
                      setEmpTaskRunning(true);
                      setEmpLastDeliverable(null);
                      void assignCompanyEmployeeTask(selectedHqEmployee.id, {
                        task: taskText,
                        execute_async: true,
                      })
                        .then((proj) => {
                          setEmpTaskInput("");
                          setElevatorBanner(
                            `Dispatched live task to ${selectedHqEmployee.name} (${proj.id})`
                          );
                          window.setTimeout(() => setElevatorBanner(null), 2600);
                          void loadCompanyData();
                        })
                        .catch((err) => {
                          setError(err instanceof Error ? err.message : "Task dispatch failed");
                        })
                        .finally(() => setEmpTaskRunning(false));
                    }}
                  >
                    <div className="flex gap-1.5">
                      <input
                        type="text"
                        value={empTaskInput}
                        onChange={(e) => setEmpTaskInput(e.target.value)}
                        placeholder={`Assign real task to ${selectedHqEmployee.name.split(" ")[0]}…`}
                        className="min-w-0 flex-1 rounded-md border border-white/15 bg-[#0e1520] px-2 py-1 text-[11px] text-slate-100 placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none"
                      />
                      <button
                        type="submit"
                        disabled={empTaskRunning || !empTaskInput.trim()}
                        className="rounded-md border border-cyan-400/50 bg-cyan-500/25 px-2.5 py-1 text-[10px] font-semibold text-cyan-100 hover:bg-cyan-500/35 disabled:opacity-40"
                      >
                        {empTaskRunning ? "…" : "Assign"}
                      </button>
                    </div>
                  </form>
                )}

                {empLastDeliverable && (
                  <div className="mt-2 max-h-20 overflow-y-auto rounded border border-emerald-500/30 bg-emerald-950/30 p-1.5 text-[10px] text-emerald-100">
                    {empLastDeliverable}
                  </div>
                )}

                <div className="mt-2.5 flex flex-wrap gap-1.5">
                  <button
                    type="button"
                    onClick={() => {
                      setActiveFloor(selectedHqEmployee.floor_number);
                      enterBuildingMode("office");
                    }}
                    className="rounded-md border border-cyan-400/40 bg-cyan-500/20 px-2.5 py-1 text-[10px] font-semibold text-cyan-200 hover:bg-cyan-500/30"
                  >
                    Enter Floor {selectedHqEmployee.floor_number}
                  </button>
                  {worldMode !== "visitor" && (
                    <button
                      type="button"
                      onClick={() => {
                        const fn = selectedHqEmployee.is_paused
                          ? resumeCompanyEmployee
                          : pauseCompanyEmployee;
                        void fn(selectedHqEmployee.id).then((updated) => {
                          setSelectedHqEmployeeLocal(updated);
                          void loadCompanyData();
                        });
                      }}
                      className="rounded-md border border-amber-400/40 bg-amber-500/15 px-2.5 py-1 text-[10px] font-semibold text-amber-200 hover:bg-amber-500/25"
                    >
                      {selectedHqEmployee.is_paused ? "Resume" : "Pause"}
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => {
                      void trainCompanyEmployee(selectedHqEmployee.id, {
                        use_llm: true,
                        apply_playbook: true,
                      }).then((r) => {
                        setElevatorBanner(
                          `Trained ${r.name}: ${r.mastery_tier} (${r.score}/100)`
                        );
                        window.setTimeout(() => setElevatorBanner(null), 2800);
                        void loadCompanyData();
                      });
                    }}
                    className="rounded-md border border-emerald-400/40 bg-emerald-500/20 px-2.5 py-1 text-[10px] font-semibold text-emerald-200 hover:bg-emerald-500/30"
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
              </>
            );
          })()}
        </div>
      )}

      <LivingWorldSettingsModal
        open={settingsOpen}
        current={viewSettings}
        previous={previousSettings}
        liveFps={perfSnap?.fps}
        onApply={(next) => {
          setPreviousSettings(viewSettings);
          setViewSettings(next);
          saveLivingWorldSettings(next);
        }}
        onClose={() => setSettingsOpen(false)}
      />
      {showLiveActivityPanel && activityData && (
        <WorkActivityOverlay
          activityData={activityData}
          employees={allCompanyEmployees}
          selectedEmployeeId={selectedHqEmployee?.id ?? null}
        />
      )}
    </div>
  );
}
