import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Brain,
  Maximize2,
  Minimize2,
  RefreshCw,
  Search,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import {
  createEventsWebSocket,
  fetchGraph,
  fetchNodeRelationships,
  fetchProjects,
  syncProjectGraph,
} from "../lib/api";
import type {
  GraphData,
  GraphNode,
  LiveEvent,
  ProjectSummary,
} from "../lib/types";
import { recordDiagnostic } from "../lib/runtime/diagnostics";

const ENTITY_COLORS: Record<string, string> = {
  Project: "#22d3ee",
  File: "#38bdf8",
  Class: "#34d399",
  Function: "#818cf8",
  Module: "#fbbf24",
  Decision: "#f472b6",
  Error: "#fb7185",
  Solution: "#2dd4bf",
};

export function BrainPage() {
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [projectId, setProjectId] = useState("");
  const [entityType, setEntityType] = useState("");
  const [search, setSearch] = useState("");
  const [graph, setGraph] = useState<GraphData>({ nodes: [], edges: [] });
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [neighborhood, setNeighborhood] = useState<GraphData | null>(null);
  const [highlightedNames, setHighlightedNames] = useState<Set<string>>(new Set());
  const [brainState, setBrainState] = useState<string>("Idle");
  const [wsConnected, setWsConnected] = useState(false);
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [dragging, setDragging] = useState<{ x: number; y: number } | null>(null);
  const [fullscreen, setFullscreen] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const lastSeqRef = useRef(0);

  const load = useCallback(async () => {
    const [projs, g] = await Promise.all([
      fetchProjects(),
      fetchGraph({
        project_id: projectId || undefined,
        entity_type: entityType || undefined,
        search: search.trim() || undefined,
      }),
    ]);
    setProjects(projs);
    setGraph(g);
  }, [projectId, entityType, search]);

  useEffect(() => {
    void load().catch((err) => {
      recordDiagnostic("warn", `Brain page load failed: ${err instanceof Error ? err.message : "Unknown"}`);
    });
  }, [load]);

  // Live WebSocket subscription driving real neural state highlights
  useEffect(() => {
    let ws: WebSocket | null = null;
    let timer: number | null = null;
    let closed = false;

    const connect = () => {
      if (closed) return;
      ws = createEventsWebSocket(lastSeqRef.current);
      ws.onopen = () => setWsConnected(true);
      ws.onclose = () => {
        setWsConnected(false);
        if (!closed) {
          timer = window.setTimeout(connect, 3000);
        }
      };
      ws.onmessage = (msg) => {
        try {
          const ev = JSON.parse(msg.data) as LiveEvent;
          lastSeqRef.current = Math.max(lastSeqRef.current, ev.seq);
          const stateMap: Record<string, string> = {
            indexing_started: "Indexing",
            indexing_completed: "Completed",
            context_prepared: "Context preparation",
            mcp_handshake: "Connecting",
          };
          setBrainState(stateMap[ev.event_type] ?? ev.event_type);

          const paths = ev.metadata?.file_paths;
          if (Array.isArray(paths)) {
            setHighlightedNames(new Set(paths.map(String)));
          }
          if (ev.event_type === "indexing_completed") {
            void load();
          }
        } catch {
          // ignore malformed frames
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

  const handleSync = async () => {
    if (!projectId) return;
    setSyncing(true);
    setBrainState("Connecting");
    try {
      await syncProjectGraph(projectId);
      await load();
      setBrainState("Completed");
    } finally {
      setSyncing(false);
    }
  };

  const handleSelectNode = async (node: GraphNode) => {
    setSelectedNode(node);
    const rels = await fetchNodeRelationships(node.id, 1);
    setNeighborhood({ nodes: rels.nodes, edges: rels.edges });
  };

  const positions = useMemo(() => {
    const map = new Map<string, { x: number; y: number }>();
    const count = graph.nodes.length;
    const cx = 420;
    const cy = 240;
    graph.nodes.forEach((n, idx) => {
      if (n.entity_type === "Project") {
        map.set(n.id, { x: cx, y: cy });
        return;
      }
      const angle = (idx / Math.max(1, count)) * Math.PI * 2;
      const radius = 120 + (idx % 3) * 52;
      map.set(n.id, {
        x: cx + Math.cos(angle) * radius,
        y: cy + Math.sin(angle) * radius,
      });
    });
    return map;
  }, [graph.nodes]);

  return (
    <div className={fullscreen ? "fixed inset-0 z-50 bg-obsidian-950 p-6 flex flex-col gap-4" : "space-y-4"}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-lg font-semibold tracking-tight text-zinc-100">
            <Brain className="h-5 w-5 text-cyan-400" />
            Live Neural Brain
          </h1>
          <div className="mt-0.5 flex items-center gap-2 text-xs text-zinc-400">
            <span>State: <strong className="text-cyan-300">{brainState}</strong></span>
            <span>•</span>
            <span className={wsConnected ? "text-emerald-400" : "text-zinc-500"}>
              {wsConnected ? "Live WS Connected" : "WS Reconnecting"}
            </span>
            <span>•</span>
            <span>{graph.nodes.length} nodes / {graph.edges.length} edges</span>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={projectId}
            onChange={(e) => setProjectId(e.target.value)}
            className="rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-1.5 text-xs text-zinc-200"
          >
            <option value="">All Projects</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>
          <button
            type="button"
            disabled={!projectId || syncing}
            onClick={() => void handleSync()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-cyan-500 disabled:bg-zinc-800 disabled:text-zinc-500"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${syncing ? "animate-spin" : ""}`} />
            Sync Brain
          </button>
          <button
            type="button"
            onClick={() => setFullscreen((f) => !f)}
            className="rounded-lg border border-zinc-800 bg-obsidian-900 p-1.5 text-zinc-300 hover:border-cyan-500/40"
            title="Toggle Fullscreen"
          >
            {fullscreen ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
          </button>
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-zinc-500" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search neural entities..."
            className="w-full rounded-lg border border-zinc-800 bg-obsidian-900 py-2 pl-9 pr-3 text-xs text-zinc-100 focus:border-cyan-500 focus:outline-none"
          />
        </div>
        <select
          value={entityType}
          onChange={(e) => setEntityType(e.target.value)}
          className="rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-2 text-xs text-zinc-200"
        >
          <option value="">All Types</option>
          {["Project", "File", "Class", "Function", "Module", "Decision", "Error", "Solution"].map((t) => (
            <option key={t} value={t}>{t}</option>
          ))}
        </select>
      </div>

      <div className="grid flex-1 grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="relative lg:col-span-2 min-h-[460px] overflow-hidden rounded-xl border border-zinc-800/80 bg-obsidian-900/70">
          <div className="absolute right-3 top-3 z-10 flex items-center gap-1 rounded-lg border border-zinc-800 bg-obsidian-950/90 p-1">
            <button type="button" onClick={() => setZoom((z) => Math.min(2.5, z + 0.2))} className="rounded p-1 text-zinc-400 hover:bg-zinc-800">
              <ZoomIn className="h-3.5 w-3.5" />
            </button>
            <button type="button" onClick={() => setZoom((z) => Math.max(0.4, z - 0.2))} className="rounded p-1 text-zinc-400 hover:bg-zinc-800">
              <ZoomOut className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={() => { setZoom(1); setPan({ x: 0, y: 0 }); }}
              className="rounded px-2 py-1 text-[10px] text-zinc-400 hover:bg-zinc-800"
            >
              Reset
            </button>
          </div>

          {graph.nodes.length === 0 ? (
            <div className="flex h-full items-center justify-center p-8 text-xs text-zinc-500">
              No neural entities stored yet. Register & index a project, then click Sync Brain.
            </div>
          ) : (
            <svg
              className="h-full w-full cursor-grab active:cursor-grabbing"
              onMouseDown={(e) => setDragging({ x: e.clientX - pan.x, y: e.clientY - pan.y })}
              onMouseMove={(e) => dragging && setPan({ x: e.clientX - dragging.x, y: e.clientY - dragging.y })}
              onMouseUp={() => setDragging(null)}
              onMouseLeave={() => setDragging(null)}
            >
              <g transform={`translate(${pan.x}, ${pan.y}) scale(${zoom})`}>
                {graph.edges.map((edge) => {
                  const s = positions.get(edge.source_entity_id);
                  const t = positions.get(edge.target_entity_id);
                  if (!s || !t) return null;
                  return <line key={edge.id} x1={s.x} y1={s.y} x2={t.x} y2={t.y} stroke="#272b38" strokeWidth={1.2} />;
                })}
                {graph.nodes.map((node) => {
                  const pos = positions.get(node.id);
                  if (!pos) return null;
                  const isSel = selectedNode?.id === node.id;
                  const isLit = highlightedNames.has(node.name);
                  const fill = ENTITY_COLORS[node.entity_type] ?? "#94a3b8";
                  return (
                    <g
                      key={node.id}
                      transform={`translate(${pos.x}, ${pos.y})`}
                      onClick={(e) => { e.stopPropagation(); void handleSelectNode(node); }}
                      className="cursor-pointer"
                    >
                      {isLit && <circle r={16} fill="none" stroke="#22d3ee" strokeWidth={1.5} strokeOpacity={0.7} />}
                      <circle r={isSel ? 11 : 8} fill={fill} stroke={isSel ? "#fff" : "#09090b"} strokeWidth={1.5} />
                      <text y={20} textAnchor="middle" className="fill-zinc-300 font-mono text-[10px] select-none">
                        {node.name.slice(0, 22)}
                      </text>
                    </g>
                  );
                })}
              </g>
            </svg>
          )}
        </div>

        <div className="min-h-[460px] overflow-y-auto rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4">
          {!selectedNode ? (
            <div className="flex h-full items-center justify-center text-xs text-zinc-500">
              Select a neural node to inspect evidence and relationships.
            </div>
          ) : (
            <div className="space-y-3">
              <span className="rounded bg-zinc-800 px-2 py-0.5 font-mono text-[10px] text-cyan-300">
                {selectedNode.entity_type}
              </span>
              <h2 className="break-all font-mono text-xs font-semibold text-zinc-100">{selectedNode.name}</h2>
              <p className="text-xs text-zinc-400">{selectedNode.description || "No description"}</p>
              <div className="space-y-1.5 pt-2">
                {neighborhood?.edges.map((e) => {
                  const otherId = e.source_entity_id === selectedNode.id ? e.target_entity_id : e.source_entity_id;
                  const other = neighborhood.nodes.find((n) => n.id === otherId);
                  return (
                    <button
                      key={e.id}
                      type="button"
                      onClick={() => other && void handleSelectNode(other)}
                      className="w-full rounded border border-zinc-800 bg-obsidian-950 p-2 text-left text-[11px] hover:border-cyan-500/40"
                    >
                      <div className="font-mono text-cyan-400">{e.relationship_type} → {other?.name ?? otherId}</div>
                      <div className="text-zinc-500">{e.source_evidence}</div>
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
