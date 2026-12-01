import { useCallback, useEffect, useState } from "react";
import { Check, Copy, Cpu, RefreshCw } from "lucide-react";
import {
  fetchIntelligenceCache,
  fetchIntelligenceMetrics,
  fetchProjects,
  invalidateIntelligenceCache,
  prepareTaskContext,
} from "../lib/api";
import type {
  CacheStats,
  ContextPackage,
  IntelligenceMetrics,
  ProjectSummary,
} from "../lib/types";

export function IntelligencePage() {
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [projectId, setProjectId] = useState("");
  const [taskInput, setTaskInput] = useState("");
  const [budget, setBudget] = useState(4000);
  const [pkg, setPkg] = useState<ContextPackage | null>(null);
  const [metrics, setMetrics] = useState<IntelligenceMetrics | null>(null);
  const [cacheStats, setCacheStats] = useState<CacheStats | null>(null);
  const [preparing, setPreparing] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadStats = useCallback(async () => {
    try {
      const [projs, m, c] = await Promise.all([
        fetchProjects(),
        fetchIntelligenceMetrics(),
        fetchIntelligenceCache(),
      ]);
      setProjects(projs);
      setMetrics(m);
      setCacheStats(c);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load intelligence analytics");
    }
  }, []);

  useEffect(() => {
    void loadStats();
  }, [loadStats]);

  const handlePrepare = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!taskInput.trim()) return;
    setPreparing(true);
    setError(null);
    try {
      const res = await prepareTaskContext({
        task: taskInput.trim(),
        project_id: projectId || null,
        context_budget: budget,
        use_cache: true,
      });
      setPkg(res);
      await loadStats();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Context preparation failed");
    } finally {
      setPreparing(false);
    }
  };

  const handleInvalidate = async () => {
    await invalidateIntelligenceCache(projectId || undefined);
    await loadStats();
  };

  const handleCopy = async () => {
    if (!pkg) return;
    await navigator.clipboard.writeText(JSON.stringify(pkg, null, 2));
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1800);
  };

  const hitRate =
    metrics && metrics.total_preparations > 0
      ? ((metrics.cache_hits / metrics.total_preparations) * 100).toFixed(1)
      : "0.0";

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold tracking-tight text-zinc-100">
            Context Intelligence & Analytics
          </h1>
          <p className="text-xs text-zinc-400">
            Task-aware context preparation, estimated token budgets, and cache efficiency
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => void handleInvalidate()}
            className="rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-1.5 text-xs text-zinc-300 hover:border-zinc-700"
          >
            Invalidate Cache
          </button>
          <button
            type="button"
            onClick={() => void loadStats()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-1.5 text-xs text-zinc-200"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
        </div>
      </div>

      {metrics && cacheStats && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <div className="rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4">
            <div className="text-xs text-zinc-400">Packages Generated</div>
            <div className="mt-1 font-mono text-xl font-semibold tabular-nums text-zinc-100">
              {metrics.total_preparations}
            </div>
            <div className="mt-1 text-[11px] text-zinc-500">
              Cache Hit Rate: {hitRate}% ({cacheStats.valid_entries} valid)
            </div>
          </div>
          <div className="rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4">
            <div className="text-xs text-zinc-400">Avg Estimated Tokens</div>
            <div className="mt-1 font-mono text-xl font-semibold tabular-nums text-zinc-100">
              {Math.round(metrics.avg_selected_tokens)}
            </div>
            <div className="mt-1 text-[11px] text-zinc-500">
              Baseline full project: ~{Math.round(metrics.avg_full_project_tokens)}
            </div>
          </div>
          <div className="rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4">
            <div className="text-xs text-zinc-400">Avg Retrieval Latency</div>
            <div className="mt-1 font-mono text-xl font-semibold tabular-nums text-zinc-100">
              {metrics.avg_retrieval_latency_ms} ms
            </div>
          </div>
          <div className="rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4">
            <div className="text-xs text-zinc-400">Avg Prep Latency</div>
            <div className="mt-1 font-mono text-xl font-semibold tabular-nums text-zinc-100">
              {metrics.avg_preparation_latency_ms} ms
            </div>
          </div>
        </div>
      )}

      <form
        onSubmit={(e) => void handlePrepare(e)}
        className="space-y-3 rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4"
      >
        <div className="flex items-center gap-2 text-xs font-semibold text-zinc-200">
          <Cpu className="h-4 w-4 text-cyan-400" />
          <span>Prepare Grounded Context Package</span>
        </div>
        <div className="flex flex-col gap-2 sm:flex-row">
          <select
            value={projectId}
            onChange={(e) => setProjectId(e.target.value)}
            className="rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-2 text-xs text-zinc-200"
          >
            <option value="">Auto-detect Project</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>
          <input
            type="text"
            value={taskInput}
            onChange={(e) => setTaskInput(e.target.value)}
            placeholder="Describe your development task..."
            className="flex-1 rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-2 text-xs text-zinc-100 focus:border-cyan-500 focus:outline-none"
          />
          <input
            type="number"
            min={256}
            max={32000}
            value={budget}
            onChange={(e) => setBudget(Number(e.target.value) || 4000)}
            className="w-24 rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-2 font-mono text-xs text-zinc-200"
          />
          <button
            type="submit"
            disabled={preparing || !taskInput.trim()}
            className="rounded-lg bg-cyan-600 px-4 py-2 text-xs font-medium text-white hover:bg-cyan-500 disabled:bg-zinc-800 disabled:text-zinc-500"
          >
            {preparing ? "Preparing..." : "Prepare Context"}
          </button>
        </div>
      </form>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2 text-xs text-rose-200">
          {error}
        </div>
      )}

      {pkg && (
        <div className="space-y-4 rounded-xl border border-cyan-500/30 bg-obsidian-900/80 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-zinc-800 pb-3">
            <div>
              <div className="flex items-center gap-2">
                <span className="rounded bg-cyan-500/20 px-2 py-0.5 font-mono text-[10px] text-cyan-300">
                  {pkg.intent.category}
                </span>
                <span className="font-mono text-[11px] text-zinc-400">
                  ~{pkg.estimated_token_count} / {pkg.context_budget} est. tokens ({pkg.context_reduction_percent}% reduction)
                </span>
                <span className="rounded bg-zinc-800 px-1.5 py-0.5 font-mono text-[10px] text-zinc-300">
                  {pkg.freshness_status}
                </span>
              </div>
              <p className="mt-1 text-xs text-zinc-400">{pkg.project_summary}</p>
            </div>
            <button
              type="button"
              onClick={() => void handleCopy()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-700 bg-obsidian-950 px-3 py-1.5 text-xs text-zinc-200"
            >
              {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
              {copied ? "Copied" : "Copy Package"}
            </button>
          </div>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
            <div className="rounded-lg border border-zinc-800 bg-obsidian-950 p-3">
              <div className="text-[11px] font-semibold text-zinc-400">Files ({pkg.relevant_files.length})</div>
              <div className="mt-2 space-y-1">
                {pkg.relevant_files.map((f) => (
                  <div key={f.id} className="truncate font-mono text-[11px] text-zinc-200">{f.relative_path}</div>
                ))}
              </div>
            </div>
            <div className="rounded-lg border border-zinc-800 bg-obsidian-950 p-3">
              <div className="text-[11px] font-semibold text-zinc-400">Decisions ({pkg.decisions.length})</div>
              <div className="mt-2 space-y-1">
                {pkg.decisions.map((d) => (
                  <div key={d.id} className="truncate text-[11px] text-zinc-200">{d.title}</div>
                ))}
              </div>
            </div>
            <div className="rounded-lg border border-zinc-800 bg-obsidian-950 p-3">
              <div className="text-[11px] font-semibold text-zinc-400">Memories ({pkg.relevant_memories.length})</div>
              <div className="mt-2 space-y-1">
                {pkg.relevant_memories.map((m) => (
                  <div key={m.id} className="truncate text-[11px] text-zinc-200">{m.title}</div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
