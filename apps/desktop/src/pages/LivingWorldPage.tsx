import { useCallback, useEffect, useRef, useState } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { Environment, Lightformer, OrbitControls, Stars } from "@react-three/drei";
import * as THREE from "three";
import {
  ChevronLeft,
  ChevronRight,
  Clock,
  Eye,
  Pause,
  Play,
  RotateCcw,
  Send,
  Sparkles,
  Users,
} from "lucide-react";
import {
  assignWorldTask,
  createEventsWebSocket,
  fetchCollectiveObjectiveDetail,
  fetchCollectiveObjectives,
  fetchLabEntityDetail,
  fetchLabNeuralGraph,
  fetchLabWorkstations,
  fetchProjects,
  fetchWorldMessages,
  fetchWorldState,
  pauseWorldSimulation,
  resetWorldSimulation,
  resumeWorldSimulation,
  syncLabDigitalTwin,
  updateWorldSettings,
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
import { AgentCharacter3D, type AgentDiagnostic, preloadAgentModels } from "../components/world/AgentCharacter3D";
import { BottomActivityDock } from "../components/world/BottomActivityDock";
import { LabEnvironment3D } from "../components/world/LabEnvironment3D";
import { NeuralCore3D } from "../components/world/NeuralCore3D";
import { WorldDistricts3D } from "../components/world/WorldDistricts3D";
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

export type CameraMode =
  | "overview"
  | "cinematic"
  | "full_body"
  | "face_closeup"
  | "front_portrait"
  | "three_quarter_portrait"
  | "side_portrait"
  | "eye_level"
  | "follow"
  | "desk"
  | "meeting"
  | "neural_core"
  | "district"
  | "free";

function clampCameraPosition(v: THREE.Vector3): void {
  v.x = THREE.MathUtils.clamp(v.x, -32.0, 32.0);
  v.y = THREE.MathUtils.clamp(v.y, 0.45, 8.8);
  v.z = THREE.MathUtils.clamp(v.z, -31.0, 33.0);
}

function getAgentWorldPos(
  agent: WorldAgent,
  locations: WorldLocation[],
  agentPositionsRef: React.MutableRefObject<Record<string, THREE.Vector3>>
): THREE.Vector3 {
  const livePos = agentPositionsRef.current[agent.id];
  if (livePos) return livePos.clone();
  const loc = locations.find((l) => l.id === agent.current_location_id);
  return new THREE.Vector3((loc?.pos_x ?? 0) * 1.8, 0.3, (loc?.pos_z ?? 0) * 1.8);
}

function CameraRig({
  mode,
  selectedAgent,
  selectedDistrict,
  locations,
  agentPositionsRef,
  agentYawsRef,
}: {
  mode: CameraMode;
  selectedAgent: WorldAgent | null;
  selectedDistrict: WorldLocation | null;
  locations: WorldLocation[];
  agentPositionsRef: React.MutableRefObject<Record<string, THREE.Vector3>>;
  agentYawsRef: React.MutableRefObject<Record<string, number>>;
}) {
  const { camera } = useThree();
  const targetVec = useRef(new THREE.Vector3(0, 17, 26));
  const lookVec = useRef(new THREE.Vector3(0, 1.2, 1.5));

  useFrame((state, delta) => {
    if (mode === "free") return;

    if (mode === "overview") {
      targetVec.current.set(0, 17, 26);
      lookVec.current.set(0, 1.2, 1.5);
    } else if (mode === "cinematic") {
      const a = state.clock.elapsedTime * 0.14;
      targetVec.current.set(Math.sin(a) * 22, 8.2, Math.cos(a) * 22);
      lookVec.current.set(0, 1.4, 0);
    } else if (mode === "eye_level") {
      targetVec.current.set(0, 1.75, 16);
      lookVec.current.set(0, 1.5, 0);
    } else if (mode === "meeting") {
      targetVec.current.set(3.5, 4.5, 22.5);
      lookVec.current.set(0, 1.1, 18);
    } else if (mode === "neural_core") {
      targetVec.current.set(4.5, 4.8, 6.2);
      lookVec.current.set(0, 2.6, 0);
    } else if (mode === "desk" && selectedAgent) {
      const loc = locations.find((l) => l.id === selectedAgent.home_location_id);
      const x = (loc?.pos_x ?? 0) * 1.8;
      const z = (loc?.pos_z ?? 0) * 1.8;
      targetVec.current.set(x + 1.5, 2.05, z + 1.45);
      lookVec.current.set(x, 1.2, z - 1.35);
    } else if (mode === "full_body" && selectedAgent) {
      const p = getAgentWorldPos(selectedAgent, locations, agentPositionsRef);
      const yaw = agentYawsRef.current[selectedAgent.id] ?? Math.PI;
      const fx = Math.sin(yaw);
      const fz = Math.cos(yaw);
      const rx = Math.cos(yaw);
      const rz = -Math.sin(yaw);
      targetVec.current.set(p.x + fx * 2.1 + rx * 0.9, p.y + 1.05, p.z + fz * 2.1 + rz * 0.9);
      lookVec.current.set(p.x, p.y + 0.78, p.z);
    } else if (mode === "face_closeup" && selectedAgent) {
      const p = getAgentWorldPos(selectedAgent, locations, agentPositionsRef);
      const yaw = agentYawsRef.current[selectedAgent.id] ?? Math.PI;
      const fx = Math.sin(yaw);
      const fz = Math.cos(yaw);
      targetVec.current.set(p.x + fx * 0.56, p.y + 1.28, p.z + fz * 0.56);
      lookVec.current.set(p.x, p.y + 1.24, p.z);
    } else if (mode === "front_portrait" && selectedAgent) {
      const p = getAgentWorldPos(selectedAgent, locations, agentPositionsRef);
      const yaw = agentYawsRef.current[selectedAgent.id] ?? Math.PI;
      const fx = Math.sin(yaw);
      const fz = Math.cos(yaw);
      targetVec.current.set(p.x + fx * 0.74, p.y + 1.22, p.z + fz * 0.74);
      lookVec.current.set(p.x, p.y + 1.14, p.z);
    } else if (mode === "three_quarter_portrait" && selectedAgent) {
      const p = getAgentWorldPos(selectedAgent, locations, agentPositionsRef);
      const yaw = agentYawsRef.current[selectedAgent.id] ?? Math.PI;
      const fx = Math.sin(yaw);
      const fz = Math.cos(yaw);
      const rx = Math.cos(yaw);
      const rz = -Math.sin(yaw);
      targetVec.current.set(p.x + fx * 0.65 + rx * 0.55, p.y + 1.26, p.z + fz * 0.65 + rz * 0.55);
      lookVec.current.set(p.x, p.y + 1.14, p.z);
    } else if (mode === "side_portrait" && selectedAgent) {
      const p = getAgentWorldPos(selectedAgent, locations, agentPositionsRef);
      const yaw = agentYawsRef.current[selectedAgent.id] ?? Math.PI;
      const rx = Math.cos(yaw);
      const rz = -Math.sin(yaw);
      targetVec.current.set(p.x + rx * 1.32, p.y + 1.22, p.z + rz * 1.32);
      lookVec.current.set(p.x, p.y + 1.14, p.z);
    } else if (mode === "follow" && selectedAgent) {
      const p = getAgentWorldPos(selectedAgent, locations, agentPositionsRef);
      targetVec.current.set(p.x + 1.1, p.y + 1.55, p.z + 2.55);
      lookVec.current.set(p.x, p.y + 1.15, p.z);
    } else if (mode === "district" && selectedDistrict) {
      const sx = selectedDistrict.pos_x * 1.8;
      const sz = selectedDistrict.pos_z * 1.8;
      targetVec.current.set(sx + 4.5, 6.0, sz + 7.2);
      lookVec.current.set(sx, 1.0, sz);
    } else {
      return;
    }

    clampCameraPosition(targetVec.current);
    camera.position.lerp(targetVec.current, Math.min(1, delta * 3.8));
    camera.lookAt(lookVec.current);
  });

  return null;
}

export function LivingWorldPage() {
  const [world, setWorld] = useState<WorldStateResponse | null>(null);
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [projectId, setProjectId] = useState("");
  const [objective, setObjective] = useState("");
  const [selectedAgent, setSelectedAgent] = useState<WorldAgent | null>(null);
  const [selectedDistrict, setSelectedDistrict] = useState<WorldLocation | null>(null);
  const [messages, setMessages] = useState<WorldMessage[]>([]);
  const [activeRegion, setActiveRegion] = useState("neural_core");
  const [cameraMode, setCameraMode] = useState<CameraMode>("overview");
  const [cinematicHud, setCinematicHud] = useState(false);
  const [panelOpen, setPanelOpen] = useState(true);
  const [ambientPhase, setAmbientPhase] = useState(0.35); // 4D time-of-day ambient cycle
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isVisible, setIsVisible] = useState(true);
  const [webglSupported] = useState(() => detectWebGLSupport());
  const lastSeqRef = useRef(0);
  const agentPositionsRef = useRef<Record<string, THREE.Vector3>>({});
  const agentYawsRef = useRef<Record<string, number>>({});
  const [workstations, setWorkstations] = useState<WorkstationSession[]>([]);
  const [selectedWorkstation, setSelectedWorkstation] = useState<WorkstationSession | null>(null);
  const [graphLevel, setGraphLevel] = useState<1 | 2 | 3 | 4>(2);
  const [graphNodes, setGraphNodes] = useState<DigitalTwinNode[]>([]);
  const [graphEdges, setGraphEdges] = useState<DigitalTwinEdge[]>([]);
  const [selectedNodeDetail, setSelectedNodeDetail] = useState<DigitalTwinEntityDetail | null>(null);
  const [latestObjective, setLatestObjective] = useState<CollectiveObjectiveDetail | null>(null);
  const [showDiag, setShowDiag] = useState(false);
  const [diagnostics, setDiagnostics] = useState<Record<string, AgentDiagnostic>>({});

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
        fetchLabNeuralGraph({ max_level: graphLevel }).catch(() => ({ nodes: [], edges: [], max_level: graphLevel })),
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

  const handleTogglePause = async () => {
    if (!world) return;
    if (world.settings.is_paused) {
      await resumeWorldSimulation();
    } else {
      await pauseWorldSimulation();
    }
    await load();
  };

  const handleReset = async () => {
    await resetWorldSimulation();
    await load();
  };

  const quality = world?.settings.quality_preset ?? "balanced";
  const paused = Boolean(world?.settings.is_paused);
  const speed = world?.settings.simulation_speed ?? 1.0;
  const dpr: [number, number] = quality === "low" ? [1, 1] : quality === "balanced" ? [1, 1.5] : [1, 2];
  const locationMap = new Map(world?.locations.map((l) => [l.id, l]) ?? []);
  const ambientIntensity = 0.35 + ambientPhase * 0.45;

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
              title="4D Ambient Time Cycle"
            />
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
            <option value="cinematic">Cinematic Lab</option>
            <option value="full_body">Full-Body View</option>
            <option value="face_closeup">Face Close-Up</option>
            <option value="front_portrait">Front Portrait</option>
            <option value="three_quarter_portrait">3/4 Portrait</option>
            <option value="side_portrait">Side Portrait</option>
            <option value="desk">Workstation View</option>
            <option value="follow">Follow Selected</option>
            <option value="eye_level">Eye-Level View</option>
            <option value="meeting">Meeting Room</option>
            <option value="neural_core">Neural Core</option>
            <option value="district">Selected District</option>
            <option value="free">Free Explore</option>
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
          {(["low", "balanced", "high"] as const).map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => void updateWorldSettings({ quality_preset: q }).then(load)}
              className={`rounded-md px-2.5 py-1 uppercase transition-colors ${
                quality === q
                  ? "bg-indigo-600 text-white"
                  : "border border-zinc-800 bg-obsidian-950 text-zinc-400 hover:border-zinc-700"
              }`}
            >
              {q === "high" ? "ULTRA" : q}
            </button>
          ))}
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
                  toneMapping: THREE.ACESFilmicToneMapping,
                  toneMappingExposure: 1.18,
                }}
                camera={{ position: [0, 17, 26], fov: 44 }}
              >
                <color attach="background" args={["#0b1220"]} />
                <fog attach="fog" args={["#0b1220", 40, 96]} />
                <hemisphereLight args={["#e0f2fe", "#1e293b", 0.9]} />
                <ambientLight intensity={Math.max(0.55, ambientIntensity)} />
                <directionalLight
                  position={[16, 26, 18]}
                  intensity={quality === "low" ? 1.15 : 1.75}
                  castShadow={quality !== "low"}
                  shadow-mapSize-width={quality === "high" ? 2048 : 1024}
                  shadow-mapSize-height={quality === "high" ? 2048 : 1024}
                  shadow-bias={-0.0004}
                />
                {/* Soft warm key + cool rim lights for clear facial modeling */}
                <directionalLight position={[-12, 10, -14]} intensity={0.85} color="#fde68a" />
                <directionalLight position={[10, 8, -16]} intensity={0.75} color="#bae6fd" />
                <pointLight position={[0, 7, 0]} intensity={2.2} color="#38bdf8" distance={38} />
                {quality !== "low" && (
                  <Environment resolution={256}>
                    <Lightformer form="rect" intensity={1.8} color="#fff7ed" position={[0, 8, -6]} scale={[14, 6, 1]} target={[0, 0, 0]} />
                    <Lightformer form="rect" intensity={1.1} color="#bae6fd" position={[-10, 4, 8]} scale={[10, 4, 1]} target={[0, 0, 0]} />
                    <Lightformer form="ring" intensity={0.9} color="#38bdf8" position={[0, 10, 0]} rotation={[Math.PI / 2, 0, 0]} scale={[12, 12, 1]} />
                  </Environment>
                )}

                {quality !== "low" && world?.settings.effects_enabled === 1 && (
                  <Stars radius={55} depth={30} count={quality === "high" ? 1400 : 600} factor={2.5} fade speed={0.4} />
                )}

                <LabEnvironment3D quality={quality} paused={paused} />
                <WorldDistricts3D
                  locations={world?.locations ?? []}
                  workstations={workstations}
                  showLabels={!cinematicHud && quality !== "low" && cameraMode !== "follow" && cameraMode !== "desk"}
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

                {world?.agents.map((agent, idx) => (
                  <AgentCharacter3D
                    key={agent.id}
                    agent={agent}
                    targetLocation={locationMap.get(agent.current_location_id)}
                    selected={selectedAgent?.id === agent.id}
                    onSelect={(ag) => {
                      setSelectedAgent(ag);
                      setCameraMode("follow");
                    }}
                    paused={paused}
                    speed={speed}
                    indexOffset={idx}
                    quality={quality === "high" ? "ultra" : quality}
                    showLabels={!cinematicHud}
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
                    totalAgents={world?.agents.length ?? 11}
                  />
                ))}

                <CameraRig
                  mode={cameraMode}
                  selectedAgent={selectedAgent}
                  selectedDistrict={selectedDistrict}
                  locations={world?.locations ?? []}
                  agentPositionsRef={agentPositionsRef}
                  agentYawsRef={agentYawsRef}
                />
                <OrbitControls
                  enableDamping
                  dampingFactor={0.07}
                  maxPolarAngle={Math.PI / 2 - 0.06}
                  minPolarAngle={0.18}
                  maxDistance={46}
                  minDistance={2.5}
                />
              </Canvas>
            </ErrorBoundary>
          )}
        </div>

        {/* Collapsible Right Intelligence Panel */}
        {panelOpen && !cinematicHud && (
          <aside className="flex w-80 shrink-0 flex-col border-l border-zinc-800/80 bg-obsidian-900/95 backdrop-blur">
            <div className="border-b border-zinc-800/80 p-3">
              <div className="flex items-center justify-between text-xs font-semibold text-zinc-200">
                <span className="flex items-center gap-1.5">
                  <Users className="h-3.5 w-3.5 text-cyan-400" />
                  Digital Agents ({world?.agents.length ?? 0})
                </span>
              </div>
              <div className="mt-2 grid grid-cols-2 gap-1.5">
                {world?.agents.map((a) => (
                  <button
                    key={a.id}
                    type="button"
                    onClick={() => {
                      setSelectedAgent(a);
                      setCameraMode("follow");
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
                    <div className="truncate text-[10px] text-zinc-400">{a.state}</div>
                  </button>
                ))}
              </div>
            </div>

            {selectedAgent && (
              <div className="border-b border-zinc-800/80 bg-obsidian-950/60 p-3 text-[11px]">
                <div className="font-mono font-bold text-zinc-100">
                  {selectedAgent.name} — {selectedAgent.role}
                </div>
                <p className="mt-0.5 text-zinc-400">{selectedAgent.description}</p>
                <div className="mt-1.5 font-mono text-[10px] text-cyan-300">
                  {locationMap.get(selectedAgent.current_location_id)?.name ?? selectedAgent.current_location_id}
                </div>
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
