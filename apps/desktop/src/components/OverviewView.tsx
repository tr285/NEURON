import { RefreshCw, Database, Cpu, HardDrive, Activity, ShieldCheck } from "lucide-react";
import type { OverviewResponse } from "../api/client";

interface OverviewViewProps {
  overview: OverviewResponse | null;
  loading: boolean;
  error: string | null;
  onRefresh: () => void;
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function formatUptime(seconds: number): string {
  if (seconds < 60) return `${Math.floor(seconds)}s`;
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  if (mins < 60) return `${mins}m ${secs}s`;
  const hrs = Math.floor(mins / 60);
  return `${hrs}h ${mins % 60}m`;
}

export function OverviewView({ overview, loading, error, onRefresh }: OverviewViewProps) {
  if (loading && !overview) {
    return (
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h1 className="text-xl font-semibold tracking-tight text-zinc-100">Overview</h1>
        </div>
        <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-6">
          <p className="text-sm text-zinc-400">Connecting to NEURON local backend...</p>
          <progress className="mt-3 h-1.5 w-48 overflow-hidden rounded-full accent-indigo-500" />
        </div>
      </div>
    );
  }

  if (error && !overview) {
    return (
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h1 className="text-xl font-semibold tracking-tight text-zinc-100">Overview</h1>
          <button
            type="button"
            onClick={onRefresh}
            className="inline-flex items-center gap-2 rounded-lg border border-zinc-700 bg-zinc-800/80 px-3 py-1.5 text-xs font-medium text-zinc-200 transition hover:bg-zinc-700/80"
          >
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            Retry
          </button>
        </div>
        <div
          role="alert"
          className="rounded-xl border border-rose-500/30 bg-rose-950/20 p-5 text-sm text-rose-200"
        >
          <p className="font-medium">Backend unreachable</p>
          <p className="mt-1 text-xs text-rose-300/80">{error}</p>
          <p className="mt-2 font-mono-code text-xs text-zinc-400">
            Expected endpoint: http://127.0.0.1:8765/api/v1/overview
          </p>
        </div>
      </div>
    );
  }

  if (!overview) return null;

  const { health, resources, database } = overview;
  const isHealthy = health.status === "healthy";

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-zinc-100">Overview</h1>
          <p className="mt-0.5 text-xs text-zinc-400">
            Live telemetry from local FastAPI backend &amp; SQLite WAL engine
          </p>
        </div>
        <button
          type="button"
          onClick={onRefresh}
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-1.5 text-xs font-medium text-zinc-200 transition hover:border-zinc-700 hover:bg-zinc-800 disabled:opacity-50"
        >
          <RefreshCw
            className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`}
            aria-hidden="true"
          />
          Refresh
        </button>
      </div>

      {/* Status & Resource Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/60 p-4">
          <div className="flex items-center justify-between text-xs text-zinc-400">
            <span>Backend Status</span>
            <Activity className="h-4 w-4 text-zinc-500" aria-hidden="true" />
          </div>
          <div className="mt-2 flex items-center gap-2">
            <span
              className={`h-2 w-2 rounded-full ${
                isHealthy ? "bg-emerald-400" : "bg-amber-400"
              }`}
              aria-hidden="true"
            />
            <span className="text-lg font-semibold capitalize text-zinc-100">
              {health.status}
            </span>
          </div>
          <p className="mt-1 font-mono-code text-[11px] text-zinc-500">
            v{health.version} · uptime {formatUptime(resources.uptime_seconds)}
          </p>
        </div>

        <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/60 p-4">
          <div className="flex items-center justify-between text-xs text-zinc-400">
            <span>CPU Usage</span>
            <Cpu className="h-4 w-4 text-zinc-500" aria-hidden="true" />
          </div>
          <p className="mt-2 text-lg font-semibold text-zinc-100">
            {resources.cpu_percent.toFixed(1)}%
          </p>
          <p className="mt-1 font-mono-code text-[11px] text-zinc-500">
            NEURON proc: {resources.process_cpu_percent.toFixed(1)}% · {resources.architecture}
          </p>
        </div>

        <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/60 p-4">
          <div className="flex items-center justify-between text-xs text-zinc-400">
            <span>Memory Usage</span>
            <HardDrive className="h-4 w-4 text-zinc-500" aria-hidden="true" />
          </div>
          <p className="mt-2 text-lg font-semibold text-zinc-100">
            {resources.memory_percent.toFixed(1)}%
          </p>
          <p className="mt-1 font-mono-code text-[11px] text-zinc-500">
            Proc RSS: {resources.process_memory_mb.toFixed(1)} MB / {(resources.memory_total_mb / 1024).toFixed(1)} GB
          </p>
        </div>

        <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/60 p-4">
          <div className="flex items-center justify-between text-xs text-zinc-400">
            <span>SQLite Database</span>
            <Database className="h-4 w-4 text-zinc-500" aria-hidden="true" />
          </div>
          <p className="mt-2 text-lg font-semibold text-zinc-100">
            {formatBytes(database.database_size_bytes)}
          </p>
          <p className="mt-1 font-mono-code text-[11px] text-zinc-500">
            WAL: {database.journal_mode.toUpperCase()} · v{database.schema_version}
          </p>
        </div>
      </div>

      {/* Security & Environment Summary */}
      <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/40 p-5">
        <div className="flex items-center gap-2 text-sm font-medium text-zinc-200">
          <ShieldCheck className="h-4 w-4 text-indigo-400" aria-hidden="true" />
          <h2>System &amp; Boundary Status</h2>
        </div>
        <dl className="mt-4 grid grid-cols-1 gap-3 text-xs sm:grid-cols-3">
          <div className="rounded-lg border border-zinc-800/70 bg-zinc-950/50 p-3">
            <dt className="text-zinc-500">Execution Mode</dt>
            <dd className="mt-1 font-mono-code text-zinc-200">
              {health.offline_mode ? "Offline-First (Localhost)" : "Networked"}
            </dd>
          </div>
          <div className="rounded-lg border border-zinc-800/70 bg-zinc-950/50 p-3">
            <dt className="text-zinc-500">macOS / Silicon</dt>
            <dd className="mt-1 font-mono-code text-zinc-200">
              macOS {resources.os_version} ({resources.architecture})
            </dd>
          </div>
          <div className="rounded-lg border border-zinc-800/70 bg-zinc-950/50 p-3">
            <dt className="text-zinc-500">Disk Free</dt>
            <dd className="mt-1 font-mono-code text-zinc-200">
              {resources.disk_free_gb.toFixed(1)} GB / {resources.disk_total_gb.toFixed(1)} GB
            </dd>
          </div>
        </dl>
      </div>

      {/* Real SQLite Table Counts */}
      <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/40 p-5">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-medium text-zinc-200">Database Schema Inventory</h2>
          <span className="font-mono-code text-[11px] text-emerald-400">
            {database.integrity_ok ? "PRAGMA quick_check: ok" : "Integrity check failed"}
          </span>
        </div>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-zinc-800 text-zinc-400">
                <th scope="col" className="pb-2 font-medium">Table</th>
                <th scope="col" className="pb-2 text-right font-medium">Rows</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-800/50">
              {Object.entries(database.table_counts).map(([tableName, count]) => (
                <tr key={tableName} className="text-zinc-300">
                  <td className="py-2 font-mono-code">{tableName}</td>
                  <td className="py-2 text-right font-mono-code text-zinc-400">{count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
