import { useCallback, useEffect, useMemo, useState } from "react";
import {
  GitFork,
  Maximize2,
  RefreshCw,
  Search,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import {
  fetchGraph,
  fetchNodeRelationships,
  fetchProjects,
  syncProjectGraph,
} from "../lib/api";
import type { GraphData, GraphNode, ProjectSummary } from "../lib/types";

const ENTITY_COLORS: Record<string, string> = {
  Project: "#818cf8",
  File: "#38bdf8",
  Class: "#34d399",
  Function: "#a78bfa",
  Module: "#fbbf24",
  Decision: "#f472b6",
  Error: "#fb7185",
  Solution: "#2dd4bf",
};

export function KnowledgeGraphPage() {
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [projectId, setProjectId] = useState("");
  const [entityType, setEntityType] = useState("");
  const [search, setSearch] = useState("");
  const [graph, setGraph] = useState<GraphData>({ nodes: [], edges: [] });
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [neighborhood, setNeighborhood] = useState<GraphData | null>(null);
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [dragging, setDragging] = useState<{ x: number; y: number } | null>(null);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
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
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load graph");
    }
  }, [projectId, entityType, search]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSync = async () => {
    if (!projectId) return;
    setSyncing(true);
    try {
      await syncProjectGraph(projectId);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to sync graph");
    } finally {
      setSyncing(false);
    }
  };

  const handleSelectNode = async (node: GraphNode) => {
    setSelectedNode(node);
    try {
      const rels = await fetchNodeRelationships(node.id, 1);
      setNeighborhood({ nodes: rels.nodes, edges: rels.edges });
    } catch {
      setNeighborhood(null);
    }
  };

  // Deterministic circular/layered layout
  const positions = useMemo(() => {
    const map = new Map<string, { x: number; y: number }>();
    const count = graph.nodes.length;
    if (count === 0) return map;
    const cx = 400;
    const cy = 240;
    graph.nodes.forEach((n, idx) => {
      if (n.entity_type === "Project") {
        map.set(n.id, { x: cx, y: cy });
        return;
      }
      const angle = (idx / count) * Math.PI * 2;
      const radius = 120 + (idx % 3) * 48;
      map.set(n.id, {
        x: cx + Math.cos(angle) * radius,
        y: cy + Math.sin(angle) * radius,
      });
    });
    return map;
  }, [graph.nodes]);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold tracking-tight text-zinc-100">
            Knowledge Graph
          </h1>
          <p className="text-xs text-zinc-400">
            SQLite-backed entities and evidence-verified relationships
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={projectId}
            onChange={(e) => setProjectId(e.target.value)}
            className="rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-1.5 text-xs text-zinc-200"
          >
            <option value="">All Projects</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
          <button
            type="button"
            disabled={!projectId || syncing}
            onClick={() => void handleSync()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-500 disabled:bg-zinc-800 disabled:text-zinc-500"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${syncing ? "animate-spin" : ""}`} />
            Sync Graph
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
            placeholder="Filter nodes by name or description..."
            className="w-full rounded-lg border border-zinc-800 bg-obsidian-900 py-2 pl-9 pr-3 text-xs text-zinc-100 focus:border-indigo-500 focus:outline-none"
          />
        </div>
        <select
          value={entityType}
          onChange={(e) => setEntityType(e.target.value)}
          className="rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-2 text-xs text-zinc-200"
        >
          <option value="">All Entity Types</option>
          {["Project", "File", "Class", "Function", "Module", "Decision", "Error", "Solution"].map(
            (t) => (
              <option key={t} value={t}>
                {t}
              </option>
            )
          )}
        </select>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2 text-xs text-rose-200">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        {/* Interactive SVG Canvas */}
        <div className="relative lg:col-span-2 h-[480px] overflow-hidden rounded-xl border border-zinc-800/80 bg-obsidian-900/70">
          <div className="absolute right-3 top-3 z-10 flex items-center gap-1 rounded-lg border border-zinc-800 bg-obsidian-950/90 p-1">
            <button
              type="button"
              onClick={() => setZoom((z) => Math.min(2.5, z + 0.2))}
              className="rounded p-1 text-zinc-400 hover:bg-zinc-800 hover:text-zinc-200"
              title="Zoom In"
            >
              <ZoomIn className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={() => setZoom((z) => Math.max(0.4, z - 0.2))}
              className="rounded p-1 text-zinc-400 hover:bg-zinc-800 hover:text-zinc-200"
              title="Zoom Out"
            >
              <ZoomOut className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={() => {
                setZoom(1);
                setPan({ x: 0, y: 0 });
              }}
              className="rounded p-1 text-zinc-400 hover:bg-zinc-800 hover:text-zinc-200"
              title="Reset View"
            >
              <Maximize2 className="h-3.5 w-3.5" />
            </button>
          </div>

          {graph.nodes.length === 0 ? (
            <div className="flex h-full flex-col items-center justify-center p-6 text-center text-xs text-zinc-500">
              <GitFork className="mb-2 h-6 w-6 text-zinc-600" />
              No graph nodes stored yet. Select an indexed project and click Sync Graph.
            </div>
          ) : (
            <svg
              className="h-full w-full cursor-grab active:cursor-grabbing"
              onMouseDown={(e) => setDragging({ x: e.clientX - pan.x, y: e.clientY - pan.y })}
              onMouseMove={(e) => {
                if (dragging) {
                  setPan({ x: e.clientX - dragging.x, y: e.clientY - dragging.y });
                }
              }}
              onMouseUp={() => setDragging(null)}
              onMouseLeave={() => setDragging(null)}
            >
              <g transform={`translate(${pan.x}, ${pan.y}) scale(${zoom})`}>
                {graph.edges.map((edge) => {
                  const s = positions.get(edge.source_entity_id);
                  const t = positions.get(edge.target_entity_id);
                  if (!s || !t) return null;
                  return (
                    <line
                      key={edge.id}
                      x1={s.x}
                      y1={s.y}
                      x2={t.x}
                      y2={t.y}
                      stroke="#3f3f46"
                      strokeWidth={1.2}
                    />
                  );
                })}
                {graph.nodes.map((node) => {
                  const pos = positions.get(node.id);
                  if (!pos) return null;
                  const isSel = selectedNode?.id === node.id;
                  const fill = ENTITY_COLORS[node.entity_type] ?? "#a1a1aa";
                  return (
                    <g
                      key={node.id}
                      transform={`translate(${pos.x}, ${pos.y})`}
                      onClick={(e) => {
                        e.stopPropagation();
                        void handleSelectNode(node);
                      }}
                      className="cursor-pointer"
                    >
                      <circle
                        r={isSel ? 11 : 8}
                        fill={fill}
                        stroke={isSel ? "#ffffff" : "#18181b"}
                        strokeWidth={isSel ? 2 : 1.5}
                      />
                      <text
                        y={20}
                        textAnchor="middle"
                        className="fill-zinc-300 text-[10px] font-mono select-none"
                      >
                        {node.name.slice(0, 22)}
                      </text>
                    </g>
                  );
                })}
              </g>
            </svg>
          )}
        </div>

        {/* Node Inspector */}
        <div className="h-[480px] overflow-y-auto rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4">
          {!selectedNode ? (
            <div className="flex h-full items-center justify-center text-xs text-zinc-500">
              Click any node to inspect its source evidence and connected entities.
            </div>
          ) : (
            <div className="space-y-4">
              <div>
                <span className="rounded bg-zinc-800 px-2 py-0.5 font-mono text-[10px] text-indigo-300">
                  {selectedNode.entity_type}
                </span>
                <h2 className="mt-2 break-all font-mono text-xs font-semibold text-zinc-100">
                  {selectedNode.name}
                </h2>
                <p className="mt-1 text-xs text-zinc-400">
                  {selectedNode.description || "No description"}
                </p>
                {selectedNode.source_ref && (
                  <p className="mt-1 font-mono text-[10px] text-zinc-500">
                    Source: {selectedNode.source_ref}
                  </p>
                )}
              </div>

              <div>
                <h3 className="text-[11px] font-semibold uppercase tracking-wider text-zinc-400">
                  Connected Relationships ({neighborhood?.edges.length ?? 0})
                </h3>
                <div className="mt-2 space-y-1.5">
                  {neighborhood?.edges.map((e) => {
                    const otherId =
                      e.source_entity_id === selectedNode.id
                        ? e.target_entity_id
                        : e.source_entity_id;
                    const other = neighborhood.nodes.find((n) => n.id === otherId);
                    return (
                      <button
                        key={e.id}
                        type="button"
                        onClick={() => other && void handleSelectNode(other)}
                        className="w-full rounded border border-zinc-800 bg-obsidian-950 p-2 text-left text-[11px] hover:border-zinc-700"
                      >
                        <div className="font-mono text-indigo-400">
                          {e.relationship_type} → {other?.name ?? otherId}
                        </div>
                        <div className="mt-0.5 text-zinc-500">{e.source_evidence}</div>
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
