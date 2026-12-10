import { createContext, useContext, useReducer, useEffect, useCallback, ReactNode } from "react";
import type { WorldStateResponse, WorldAgent, LiveEvent } from "../../../lib/types";
import {
  fetchCompanyDashboard,
  fetchCompanyFloors,
  fetchCompanyFloorDetail,
  fetchCompanyEmployees,
  fetchCompanyProjects,
  fetchCompanyProjectDetail,
  fetchWorldState,
  createEventsWebSocket,
  type CompanyDashboard,
  type CompanyEmployee,
  type CompanyFloor,
  type CompanyDepartment,
  type CompanyProject,
  type CompanyTask,
} from "../../../lib/api";
import { recordDiagnostic } from "../../../lib/runtime/diagnostics";

// ============================================================================
// Types
// ============================================================================

export type LivingWorldMode = 
  | "overview" 
  | "floor" 
  | "department" 
  | "employee" 
  | "command-center" 
  | "executive" 
  | "visitor" 
  | "meeting" 
  | "workflow" 
  | "monitoring";

export interface WorldState {
  dashboard: CompanyDashboard | null;
  floors: CompanyFloor[];
  currentFloor: CompanyFloor | null;
  departments: CompanyDepartment[];
  employees: CompanyEmployee[];
  selectedEmployee: CompanyEmployee | null;
  projects: CompanyProject[];
  selectedProject: CompanyProject | null;
  tasks: CompanyTask[];
  worldState: WorldStateResponse | null;
  worldAgents: WorldAgent[];
  mode: LivingWorldMode;
  previousMode: LivingWorldMode | null;
  activeFloor: number;
  cameraPreset: string;
  visitorActive: boolean;
  visitorFirstPerson: boolean;
  visitorPosition: [number, number, number] | null;
  visitorYaw: number;
  sidePanelOpen: boolean;
  settingsOpen: boolean;
  performanceHudOpen: boolean;
  diagnosticsOpen: boolean;
  cinematicTourActive: boolean;
  cinematicTourStep: number;
  loading: boolean;
  error: string | null;
  lastEventSeq: number;
  liveEvents: LiveEvent[];
  wsConnected: boolean;
  quality: "low" | "medium" | "high" | "cinematic";
  lightingPreset: "day" | "night" | "auto_cycle";
  ambientPhase: number;
  crowdDensity: number;
  characterVisibility: boolean;
}

export type WorldAction =
  | { type: "SET_DASHBOARD"; payload: CompanyDashboard }
  | { type: "SET_FLOORS"; payload: CompanyFloor[] }
  | { type: "SET_CURRENT_FLOOR"; payload: CompanyFloor | null }
  | { type: "SET_DEPARTMENTS"; payload: CompanyDepartment[] }
  | { type: "SET_EMPLOYEES"; payload: CompanyEmployee[] }
  | { type: "SET_SELECTED_EMPLOYEE"; payload: CompanyEmployee | null }
  | { type: "SET_PROJECTS"; payload: CompanyProject[] }
  | { type: "SET_SELECTED_PROJECT"; payload: CompanyProject | null }
  | { type: "SET_TASKS"; payload: CompanyTask[] }
  | { type: "SET_WORLD_STATE"; payload: WorldStateResponse }
  | { type: "SET_WORLD_AGENTS"; payload: WorldAgent[] }
  | { type: "SET_MODE"; payload: LivingWorldMode }
  | { type: "SET_ACTIVE_FLOOR"; payload: number }
  | { type: "SET_CAMERA_PRESET"; payload: string }
  | { type: "SET_VISITOR_ACTIVE"; payload: boolean }
  | { type: "SET_VISITOR_FIRST_PERSON"; payload: boolean }
  | { type: "SET_VISITOR_POSITION"; payload: [number, number, number] | null }
  | { type: "SET_VISITOR_YAW"; payload: number }
  | { type: "SET_SIDE_PANEL_OPEN"; payload: boolean }
  | { type: "SET_SETTINGS_OPEN"; payload: boolean }
  | { type: "SET_PERFORMANCE_HUD_OPEN"; payload: boolean }
  | { type: "SET_DIAGNOSTICS_OPEN"; payload: boolean }
  | { type: "SET_CINEMATIC_TOUR_ACTIVE"; payload: boolean }
  | { type: "SET_CINEMATIC_TOUR_STEP"; payload: number }
  | { type: "SET_LOADING"; payload: boolean }
  | { type: "SET_ERROR"; payload: string | null }
  | { type: "SET_LAST_EVENT_SEQ"; payload: number }
  | { type: "ADD_LIVE_EVENT"; payload: LiveEvent }
  | { type: "SET_WS_CONNECTED"; payload: boolean }
  | { type: "SET_QUALITY"; payload: "low" | "medium" | "high" | "cinematic" }
  | { type: "SET_LIGHTING_PRESET"; payload: "day" | "night" | "auto_cycle" }
  | { type: "SET_AMBIENT_PHASE"; payload: number }
  | { type: "SET_CROWD_DENSITY"; payload: number }
  | { type: "SET_CHARACTER_VISIBILITY"; payload: boolean }
  | { type: "RESET_STATE" };

// ============================================================================
// Initial State
// ============================================================================

const initialState: WorldState = {
  dashboard: null,
  floors: [],
  currentFloor: null,
  departments: [],
  employees: [],
  selectedEmployee: null,
  projects: [],
  selectedProject: null,
  tasks: [],
  worldState: null,
  worldAgents: [],
  mode: "overview",
  previousMode: null,
  activeFloor: 0,
  cameraPreset: "overview",
  visitorActive: false,
  visitorFirstPerson: false,
  visitorPosition: null,
  visitorYaw: Math.PI,
  sidePanelOpen: false,
  settingsOpen: false,
  performanceHudOpen: false,
  diagnosticsOpen: false,
  cinematicTourActive: false,
  cinematicTourStep: 0,
  loading: false,
  error: null,
  lastEventSeq: 0,
  liveEvents: [],
  wsConnected: false,
  quality: "high",
  lightingPreset: "day",
  ambientPhase: 0.62,
  crowdDensity: 1.0,
  characterVisibility: true,
};

// ============================================================================
// Reducer
// ============================================================================

function worldReducer(state: WorldState, action: WorldAction): WorldState {
  switch (action.type) {
    case "SET_DASHBOARD":
      return { ...state, dashboard: action.payload };
    case "SET_FLOORS":
      return { ...state, floors: action.payload };
    case "SET_CURRENT_FLOOR":
      return { ...state, currentFloor: action.payload };
    case "SET_DEPARTMENTS":
      return { ...state, departments: action.payload };
    case "SET_EMPLOYEES":
      return { ...state, employees: action.payload };
    case "SET_SELECTED_EMPLOYEE":
      return { ...state, selectedEmployee: action.payload };
    case "SET_PROJECTS":
      return { ...state, projects: action.payload };
    case "SET_SELECTED_PROJECT":
      return { ...state, selectedProject: action.payload };
    case "SET_TASKS":
      return { ...state, tasks: action.payload };
    case "SET_WORLD_STATE":
      return { ...state, worldState: action.payload };
    case "SET_WORLD_AGENTS":
      return { ...state, worldAgents: action.payload };
    case "SET_MODE":
      return { ...state, previousMode: state.mode, mode: action.payload };
    case "SET_ACTIVE_FLOOR":
      return { ...state, activeFloor: action.payload };
    case "SET_CAMERA_PRESET":
      return { ...state, cameraPreset: action.payload };
    case "SET_VISITOR_ACTIVE":
      return { ...state, visitorActive: action.payload };
    case "SET_VISITOR_FIRST_PERSON":
      return { ...state, visitorFirstPerson: action.payload };
    case "SET_VISITOR_POSITION":
      return { ...state, visitorPosition: action.payload };
    case "SET_VISITOR_YAW":
      return { ...state, visitorYaw: action.payload };
    case "SET_SIDE_PANEL_OPEN":
      return { ...state, sidePanelOpen: action.payload };
    case "SET_SETTINGS_OPEN":
      return { ...state, settingsOpen: action.payload };
    case "SET_PERFORMANCE_HUD_OPEN":
      return { ...state, performanceHudOpen: action.payload };
    case "SET_DIAGNOSTICS_OPEN":
      return { ...state, diagnosticsOpen: action.payload };
    case "SET_CINEMATIC_TOUR_ACTIVE":
      return { ...state, cinematicTourActive: action.payload };
    case "SET_CINEMATIC_TOUR_STEP":
      return { ...state, cinematicTourStep: action.payload };
    case "SET_LOADING":
      return { ...state, loading: action.payload };
    case "SET_ERROR":
      return { ...state, error: action.payload };
    case "SET_LAST_EVENT_SEQ":
      return { ...state, lastEventSeq: action.payload };
    case "ADD_LIVE_EVENT":
      return { ...state, liveEvents: [action.payload, ...state.liveEvents].slice(0, 100) };
    case "SET_WS_CONNECTED":
      return { ...state, wsConnected: action.payload };
    case "SET_QUALITY":
      return { ...state, quality: action.payload };
    case "SET_LIGHTING_PRESET":
      return { ...state, lightingPreset: action.payload };
    case "SET_AMBIENT_PHASE":
      return { ...state, ambientPhase: action.payload };
    case "SET_CROWD_DENSITY":
      return { ...state, crowdDensity: Math.max(0, Math.min(1, action.payload)) };
    case "SET_CHARACTER_VISIBILITY":
      return { ...state, characterVisibility: action.payload };
    case "RESET_STATE":
      return initialState;
    default:
      return state;
  }
}

// ============================================================================
// Context
// ============================================================================

interface WorldContextValue {
  state: WorldState;
  dispatch: React.Dispatch<WorldAction>;
  loadCompanyData: () => Promise<void>;
  loadWorldData: () => Promise<void>;
  switchMode: (mode: LivingWorldMode) => void;
  switchFloor: (floor: number) => void;
  selectEmployee: (employee: CompanyEmployee | null) => void;
  selectProject: (project: CompanyProject | null) => void;
  toggleSidePanel: () => void;
  toggleSettings: () => void;
  startCinematicTour: () => void;
  stopCinematicTour: () => void;
  nextTourStep: () => void;
  setError: (error: string | null) => void;
  clearError: () => void;
  connectWebSocket: () => void;
  disconnectWebSocket: () => void;
}

const WorldContext = createContext<WorldContextValue | null>(null);

// ============================================================================
// Provider
// ============================================================================

let wsInstance: WebSocket | null = null;
let wsReconnectTimer: ReturnType<typeof setTimeout> | null = null;

export function WorldStateProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(worldReducer, initialState);

  // Load company data (dashboard, floors, departments, employees, projects)
  const loadCompanyData = useCallback(async () => {
    dispatch({ type: "SET_LOADING", payload: true });
    dispatch({ type: "SET_ERROR", payload: null });
    
    try {
      const [dashboard, floors, employees, projects] = await Promise.all([
        fetchCompanyDashboard(),
        fetchCompanyFloors(),
        fetchCompanyEmployees({ limit: 120 }),
        fetchCompanyProjects(20),
      ]);
      
      dispatch({ type: "SET_DASHBOARD", payload: dashboard });
      dispatch({ type: "SET_FLOORS", payload: floors });
      dispatch({ type: "SET_DEPARTMENTS", payload: dashboard.departments });
      dispatch({ type: "SET_EMPLOYEES", payload: employees });
      dispatch({ type: "SET_PROJECTS", payload: projects });

      // Set initial floor to first available
      if (floors.length > 0 && state.activeFloor === 0 && !state.currentFloor) {
        const groundFloor = floors.find((f) => f.floor_number === 0);
        if (groundFloor) {
          dispatch({ type: "SET_CURRENT_FLOOR", payload: groundFloor });
        }
      }
    } catch (err) {
      dispatch({ type: "SET_ERROR", payload: err instanceof Error ? err.message : "Failed to load company data" });
    } finally {
      dispatch({ type: "SET_LOADING", payload: false });
    }
  }, [state.activeFloor, state.currentFloor]);

  // Load legacy world data (for backward compatibility during transition)
  const loadWorldData = useCallback(async () => {
    try {
      const worldState = await fetchWorldState();
      
      if (worldState) {
        dispatch({ type: "SET_WORLD_STATE", payload: worldState });
        dispatch({ type: "SET_WORLD_AGENTS", payload: worldState.agents });
      }
    } catch (err) {
      // Silently fail - legacy world is being deprecated
      const msg = err instanceof Error ? err.message : "Unknown error";
      recordDiagnostic("warn", `Legacy world data load failed: ${msg}`);
    }
  }, []);

  // Initialize on mount
  useEffect(() => {
    loadCompanyData();
    loadWorldData();
  }, [loadCompanyData, loadWorldData]);

  // WebSocket connection for live events
  const connectWebSocket = useCallback(() => {
    if (wsInstance?.readyState === WebSocket.OPEN) return;
    
    wsInstance = createEventsWebSocket(state.lastEventSeq);
    
    wsInstance.onopen = () => {
      dispatch({ type: "SET_WS_CONNECTED", payload: true });
    };
    
    wsInstance.onclose = () => {
      dispatch({ type: "SET_WS_CONNECTED", payload: false });
      wsReconnectTimer = setTimeout(connectWebSocket, 3000);
    };
    
    wsInstance.onmessage = (msg) => {
      try {
        const event = JSON.parse(msg.data) as LiveEvent;
        dispatch({ type: "SET_LAST_EVENT_SEQ", payload: Math.max(state.lastEventSeq, event.seq) });
        dispatch({ type: "ADD_LIVE_EVENT", payload: event });
        
        // Refresh data on real-time company & world events
        if (
          event.event_type.startsWith("company_") ||
          event.event_type.startsWith("task_") ||
          event.event_type.startsWith("agent_") ||
          event.event_type.startsWith("simulation_") ||
          event.event_type === "collaboration_started"
        ) {
          void loadCompanyData();
        }
      } catch {
        // Ignore parse errors
      }
    };
  }, [state.lastEventSeq, loadCompanyData]);

  const disconnectWebSocket = useCallback(() => {
    if (wsReconnectTimer) {
      clearTimeout(wsReconnectTimer);
      wsReconnectTimer = null;
    }
    if (wsInstance) {
      wsInstance.close();
      wsInstance = null;
    }
    dispatch({ type: "SET_WS_CONNECTED", payload: false });
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    connectWebSocket();
    return () => {
      disconnectWebSocket();
    };
  }, [connectWebSocket, disconnectWebSocket]);

  // Action helpers
  const switchMode = useCallback((mode: LivingWorldMode) => {
    dispatch({ type: "SET_MODE", payload: mode });
  }, []);

  const switchFloor = useCallback(async (floor: number) => {
    dispatch({ type: "SET_ACTIVE_FLOOR", payload: floor });
    try {
      const floorDetail = await fetchCompanyFloorDetail(floor);
      dispatch({ type: "SET_CURRENT_FLOOR", payload: floorDetail });
      // IMPORTANT: Keep all 120 employees in state.employees so the full 11-floor HQ stays populated
    } catch {
      // Fallback to existing floor data
    }
  }, []);

  const selectEmployee = useCallback((employee: CompanyEmployee | null) => {
    dispatch({ type: "SET_SELECTED_EMPLOYEE", payload: employee });
  }, []);

  const selectProject = useCallback(async (project: CompanyProject | null) => {
    dispatch({ type: "SET_SELECTED_PROJECT", payload: project });
    if (project) {
      try {
        const detail = await fetchCompanyProjectDetail(project.id);
        dispatch({ type: "SET_SELECTED_PROJECT", payload: detail });
        dispatch({ type: "SET_TASKS", payload: detail.tasks ?? [] });
      } catch {
        // Keep basic project info
      }
    }
  }, []);

  const toggleSidePanel = useCallback(() => {
    dispatch({ type: "SET_SIDE_PANEL_OPEN", payload: !state.sidePanelOpen });
  }, [state.sidePanelOpen]);

  const toggleSettings = useCallback(() => {
    dispatch({ type: "SET_SETTINGS_OPEN", payload: !state.settingsOpen });
  }, [state.settingsOpen]);

  const startCinematicTour = useCallback(() => {
    dispatch({ type: "SET_CINEMATIC_TOUR_ACTIVE", payload: true });
    dispatch({ type: "SET_CINEMATIC_TOUR_STEP", payload: 0 });
  }, []);

  const stopCinematicTour = useCallback(() => {
    dispatch({ type: "SET_CINEMATIC_TOUR_ACTIVE", payload: false });
  }, []);

  const nextTourStep = useCallback(() => {
    dispatch({ type: "SET_CINEMATIC_TOUR_STEP", payload: state.cinematicTourStep + 1 });
  }, [state.cinematicTourStep]);

  const setError = useCallback((error: string | null) => {
    dispatch({ type: "SET_ERROR", payload: error });
  }, []);

  const clearError = useCallback(() => {
    dispatch({ type: "SET_ERROR", payload: null });
  }, []);

  const value: WorldContextValue = {
    state,
    dispatch,
    loadCompanyData,
    loadWorldData,
    switchMode,
    switchFloor,
    selectEmployee,
    selectProject,
    toggleSidePanel,
    toggleSettings,
    startCinematicTour,
    stopCinematicTour,
    nextTourStep,
    setError,
    clearError,
    connectWebSocket,
    disconnectWebSocket,
  };

  return <WorldContext.Provider value={value}>{children}</WorldContext.Provider>;
}

// ============================================================================
// Hook
// ============================================================================

export function useWorldState() {
  const context = useContext(WorldContext);
  if (!context) {
    throw new Error("useWorldState must be used within a WorldStateProvider");
  }
  return context;
}