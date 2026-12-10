import { useEffect, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Cpu,
  Database,
  HardDrive,
  MemoryStick,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import {
  fetchDashboardSummary,
  fetchIntelligenceCache,
  fetchIntelligenceMetrics,
} from "../lib/api";
import type {
  CacheStats,
  DashboardSummary,
  IntelligenceMetrics,
  OverviewResponse,
} from "../lib/types";
import { recordDiagnostic } from "../lib/runtime/diagnostics";

interface OverviewPageProps {
  overview: OverviewResponse | null;
  loading: boolean;
  error: string | null;
  lastUpdated: string | null;
  onRefresh: () => void;
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function formatUptime(seconds: number): string {
  if (seconds < 60) return `${Math.round(seconds)}s`;
  const mins = Math.floor(seconds / 60);
  const secs = Math.round(seconds % 60);
  if (mins < 60) return `${mins}m ${secs}s`;
  const hrs = Math.floor(mins / 60);
  return `${hrs}h ${mins % 60}m`;
}

export function OverviewPage({
  overview,
  loading,
  error,
  lastUpdated,
  onRefresh,
}: OverviewPageProps) {
  const [metrics, setMetrics] = useState<IntelligenceMetrics | null>(null);
  const [cacheStats, setCacheStats] = useState<CacheStats | null>(null);
  const [summary, setSummary] = useState<DashboardSummary | null>(null);

  useEffect(() => {
    const loadData = async () => {
      try {
        const [m, c, s] = await Promise.allSettled([
          fetchIntelligenceMetrics(),
          fetchIntelligenceCache(),
          fetchDashboardSummary(),
        ]);
        if (m.status === "fulfilled") setMetrics(m.value);
        else recordDiagnostic("warn", `Intelligence metrics failed: ${m.reason instanceof Error ? m.reason.message : "Unknown"}`);
        if (c.status === "fulfilled") setCacheStats(c.value);
        else recordDiagnostic("warn", `Intelligence cache failed: ${c.reason instanceof Error ? c.reason.message : "Unknown"}`);
        if (s.status === "fulfilled") setSummary(s.value);
        else recordDiagnostic("warn", `Dashboard summary failed: ${s.reason instanceof Error ? s.reason.message : "Unknown"}`);
      } catch (err) {
        recordDiagnostic("warn", `Dashboard data load failed: ${err instanceof Error ? err.message : "Unknown"}`);
      }
    };
    void loadData();
  }, [overview]);
  if (loading && !overview) {
    return (
      <div className="space-y-4">
        <div className="h-8 w-56 animate-pulse rounded-lg bg-zinc-800/60" />
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[0, 1, 2, 3].map((i) => (
            <div
              key={i}
              className="h-28 animate-pulse rounded-xl border border-zinc-800/80 bg-obsidian-900/60"
            />
          ))}
        </div>
      </div>
    );
  }

  if (error && !overview) {
    return (
      <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-6">
        <div className="flex items-start gap-3">
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-400" />
          <div className="space-y-2">
            <h2 className="text-sm font-semibold text-rose-200">
              Backend Connection Unavailable
            </h2>
            <p className="text-xs leading-relaxed text-rose-300/90">{error}</p>
            <p className="font-mono text-[11px] text-zinc-400">
              Start backend: .venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8765
            </p>
            <button
              type="button"
              onClick={onRefresh}
              className="mt-2 inline-flex items-center gap-1.5 rounded-lg bg-zinc-800 px-3 py-1.5 text-xs font-medium text-zinc-200 ring-1 ring-zinc-700 hover:bg-zinc-700"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Retry Connection
            </button>
          </div>
        </div>
      </div>
    );
  }

  if (!overview) return null;

  const { health, resources, database } = overview;

  return (
    <div className="space-y-6">
      {/* Header Row */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-lg font-semibold tracking-tight text-zinc-100">
            System Overview
          </h1>
          <p className="text-xs text-zinc-400">
            Live backend health, SQLite foundation, and Apple Silicon resource telemetry
          </p>
        </div>

        <div className="flex items-center gap-3">
          {lastUpdated && (
            <span className="font-mono text-[11px] text-zinc-500">
              Updated {lastUpdated}
            </span>
          )}
          <button
            type="button"
            onClick={onRefresh}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-1.5 text-xs font-medium text-zinc-200 transition-colors hover:border-zinc-700 hover:bg-obsidian-800 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-200">
          Last refresh warning: {error}
        </div>
      )}

      {/* Top Metric Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {/* Backend Status */}
        <div className="rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-zinc-400">Backend</span>
            {health.status === "healthy" ? (
              <CheckCircle2 className="h-4 w-4 text-emerald-400" />
            ) : (
              <AlertCircle className="h-4 w-4 text-amber-400" />
            )}
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-xl font-semibold capitalize text-zinc-100">
              {health.status}
            </span>
            <span className="font-mono text-[11px] text-zinc-500">
              v{health.version}
            </span>
          </div>
          <div className="mt-2 flex items-center gap-2 text-[11px] text-zinc-500">
            <ShieldCheck className="h-3.5 w-3.5 text-indigo-400" />
            <span>{health.offline_mode ? "Offline-First" : "Online"}</span>
            <span>•</span>
            <span className="tabular-nums">Up {formatUptime(resources.uptime_seconds)}</span>
          </div>
        </div>

        {/* CPU Usage */}
        <div className="rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-zinc-400">CPU Usage</span>
            <Cpu className="h-4 w-4 text-indigo-400" />
          </div>
          <div className="mt-2 text-xl font-semibold tabular-nums text-zinc-100">
            {resources.cpu_percent.toFixed(1)}%
          </div>
          <div className="mt-2 text-[11px] text-zinc-500 tabular-nums">
            Process: {resources.process_cpu_percent.toFixed(1)}% • {resources.architecture}
          </div>
        </div>

        {/* Memory Usage */}
        <div className="rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-zinc-400">Memory (RAM)</span>
            <MemoryStick className="h-4 w-4 text-sky-400" />
          </div>
          <div className="mt-2 text-xl font-semibold tabular-nums text-zinc-100">
            {resources.memory_percent.toFixed(1)}%
          </div>
          <div className="mt-2 text-[11px] text-zinc-500 tabular-nums">
            {Math.round(resources.memory_used_mb)} / {Math.round(resources.memory_total_mb)} MB (Proc{" "}
            {resources.process_memory_mb.toFixed(1)} MB)
          </div>
        </div>

        {/* Disk & DB Size */}
        <div className="rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-zinc-400">Storage & DB</span>
            <HardDrive className="h-4 w-4 text-violet-400" />
          </div>
          <div className="mt-2 text-xl font-semibold tabular-nums text-zinc-100">
            {formatBytes(database.database_size_bytes)}
          </div>
          <div className="mt-2 text-[11px] text-zinc-500 tabular-nums">
            Disk Free: {resources.disk_free_gb.toFixed(1)} / {resources.disk_total_gb.toFixed(0)} GB
          </div>
        </div>
      </div>

      {/* Database Foundation Panel */}
      <div className="rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-zinc-800/80 pb-4">
          <div className="flex items-center gap-2.5">
            <Database className="h-4 w-4 text-indigo-400" />
            <h2 className="text-sm font-semibold text-zinc-100">
              SQLite Database Foundation
            </h2>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-[11px]">
            <span className="rounded-md bg-zinc-800 px-2 py-0.5 font-mono text-zinc-300">
              journal: {database.journal_mode.toUpperCase()}
            </span>
            <span className="rounded-md bg-zinc-800 px-2 py-0.5 font-mono text-zinc-300">
              schema: v{database.schema_version}
            </span>
            <span
              className={`rounded-md px-2 py-0.5 font-mono ${
                database.integrity_ok
                  ? "bg-emerald-500/15 text-emerald-300"
                  : "bg-rose-500/15 text-rose-300"
              }`}
            >
              integrity: {database.integrity_ok ? "OK" : "FAILED"}
            </span>
          </div>
        </div>

        {/* Table Row Counts */}
        <div className="mt-4 grid grid-cols-2 gap-2.5 sm:grid-cols-3 lg:grid-cols-4">
          {Object.entries(database.table_counts).map(([table, count]) => (
            <div
              key={table}
              className="flex items-center justify-between rounded-lg border border-zinc-800/70 bg-obsidian-950/60 px-3 py-2"
            >
              <span className="truncate font-mono text-[11px] text-zinc-400">
                {table}
              </span>
              <span className="ml-2 font-mono text-xs font-semibold tabular-nums text-zinc-200">
                {count}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Environment Footer */}
      {summary && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-5 rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4 text-xs">
          <div>
            <div className="text-zinc-500">Projects / Files</div>
            <div className="mt-1 font-mono text-sm font-semibold tabular-nums text-zinc-100">
              {summary.counts.projects} / {summary.counts.files}
            </div>
          </div>
          <div>
            <div className="text-zinc-500">Memories / Decisions</div>
            <div className="mt-1 font-mono text-sm font-semibold tabular-nums text-zinc-100">
              {summary.counts.memories} / {summary.counts.decisions}
            </div>
          </div>
          <div>
            <div className="text-zinc-500">Graph Nodes / Edges</div>
            <div className="mt-1 font-mono text-sm font-semibold tabular-nums text-zinc-100">
              {summary.counts.entities} / {summary.counts.relationships}
            </div>
          </div>
          <div>
            <div className="text-zinc-500">Issues / Reports</div>
            <div className="mt-1 font-mono text-sm font-semibold tabular-nums text-zinc-100">
              {summary.counts.issues} / {summary.counts.reports}
            </div>
          </div>
          <div>
            <div className="text-zinc-500">Antigravity MCP</div>
            <div className="mt-1 font-mono text-sm font-semibold text-cyan-300">
              {summary.mcp.workspace_installed || summary.mcp.global_installed
                ? "Configured"
                : "Not Installed"}
            </div>
          </div>
        </div>
      )}

      {metrics && cacheStats && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4 text-xs">
          <div>
            <div className="text-zinc-500">Context Preparations</div>
            <div className="mt-1 font-mono text-sm font-semibold tabular-nums text-zinc-100">
              {metrics.total_preparations}
            </div>
          </div>
          <div>
            <div className="text-zinc-500">Avg Retrieval Latency</div>
            <div className="mt-1 font-mono text-sm font-semibold tabular-nums text-zinc-100">
              {metrics.avg_retrieval_latency_ms} ms
            </div>
          </div>
          <div>
            <div className="text-zinc-500">Avg Selected Tokens</div>
            <div className="mt-1 font-mono text-sm font-semibold tabular-nums text-zinc-100">
              {Math.round(metrics.avg_selected_tokens)}
            </div>
          </div>
          <div>
            <div className="text-zinc-500">Cache Hits / Valid</div>
            <div className="mt-1 font-mono text-sm font-semibold tabular-nums text-zinc-100">
              {cacheStats.total_hits} / {cacheStats.valid_entries}
            </div>
          </div>
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-zinc-800/60 bg-obsidian-900/40 px-4 py-3 text-[11px] text-zinc-500">
        <span>
          Host: <span className="font-mono text-zinc-300">macOS {resources.os_version} ({resources.architecture})</span>
        </span>
        <span>
          Environment: <span className="font-mono text-zinc-300">{health.environment}</span>
        </span>
        <span>
          Applied Migrations:{" "}
          <span className="font-mono text-zinc-300">
            {database.applied_migrations.join(", ") || "none"}
          </span>
        </span>
      </div>
    </div>
  );
}
