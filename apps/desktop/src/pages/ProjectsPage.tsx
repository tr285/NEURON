import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  FolderGit2,
  Pause,
  Play,
  Plus,
  RefreshCw,
  Trash2,
} from "lucide-react";
import {
  deleteProject,
  fetchProjectErrors,
  fetchProjectHealth,
  fetchProjectInsights,
  fetchProjects,
  pauseProject,
  registerProject,
  resumeProject,
  runProjectMaintenance,
  triggerProjectIndex,
} from "../lib/api";
import type {
  IndexingError,
  IndexingJob,
  ProjectHealth,
  ProjectInsight,
  ProjectSummary,
} from "../lib/types";

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function ProjectsPage() {
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [rootPath, setRootPath] = useState("");
  const [projectName, setProjectName] = useState("");
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [lastJob, setLastJob] = useState<IndexingJob | null>(null);
  const [selectedErrors, setSelectedErrors] = useState<{
    projectId: string;
    items: IndexingError[];
  } | null>(null);
  const [healthInfo, setHealthInfo] = useState<ProjectHealth | null>(null);
  const [insightsInfo, setInsightsInfo] = useState<ProjectInsight[] | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await fetchProjects();
      setProjects(data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load projects");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!rootPath.trim()) return;
    setBusyId("register");
    setError(null);
    try {
      await registerProject(rootPath.trim(), projectName.trim() || undefined);
      setRootPath("");
      setProjectName("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to register project");
    } finally {
      setBusyId(null);
    }
  };

  const handleIndex = async (projectId: string, force = false) => {
    setBusyId(projectId);
    setError(null);
    try {
      const job = await triggerProjectIndex(projectId, force, true);
      setLastJob(job);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Indexing failed");
    } finally {
      setBusyId(null);
    }
  };

  const handleTogglePause = async (project: ProjectSummary) => {
    setBusyId(project.id);
    setError(null);
    try {
      if (project.status === "paused") {
        await resumeProject(project.id);
      } else {
        await pauseProject(project.id);
      }
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update status");
    } finally {
      setBusyId(null);
    }
  };

  const handleRemove = async (projectId: string) => {
    setBusyId(projectId);
    setError(null);
    try {
      await deleteProject(projectId);
      if (selectedErrors?.projectId === projectId) {
        setSelectedErrors(null);
      }
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to remove project");
    } finally {
      setBusyId(null);
    }
  };

  const handleShowErrors = async (projectId: string) => {
    try {
      const items = await fetchProjectErrors(projectId);
      setSelectedErrors({ projectId, items });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load errors");
    }
  };

  const handleMaintain = async (projectId: string) => {
    setBusyId(projectId);
    setError(null);
    try {
      await runProjectMaintenance(projectId);
      const [h, ins] = await Promise.all([
        fetchProjectHealth(projectId),
        fetchProjectInsights(projectId),
      ]);
      setHealthInfo(h);
      setInsightsInfo(ins);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Maintenance failed");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-lg font-semibold tracking-tight text-zinc-100">
            Approved Projects
          </h1>
          <p className="text-xs text-zinc-400">
            Register authorized local directories for read-only discovery and incremental indexing
          </p>
        </div>
        <button
          type="button"
          onClick={() => void load()}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-1.5 text-xs font-medium text-zinc-200 hover:border-zinc-700 hover:bg-obsidian-800"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {/* Add Project Form */}
      <form
        onSubmit={(e) => void handleRegister(e)}
        className="flex flex-col gap-3 rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4 sm:flex-row sm:items-end"
      >
        <div className="flex-1 space-y-1">
          <label className="text-[11px] font-medium text-zinc-400">
            Project Directory Path
          </label>
          <input
            type="text"
            value={rootPath}
            onChange={(e) => setRootPath(e.target.value)}
            placeholder="/Users/tukaramgore/Projects/my-app"
            className="w-full rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-1.5 font-mono text-xs text-zinc-100 placeholder:text-zinc-600 focus:border-indigo-500 focus:outline-none"
          />
        </div>
        <div className="w-full space-y-1 sm:w-48">
          <label className="text-[11px] font-medium text-zinc-400">
            Display Name (optional)
          </label>
          <input
            type="text"
            value={projectName}
            onChange={(e) => setProjectName(e.target.value)}
            placeholder="my-app"
            className="w-full rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-1.5 text-xs text-zinc-100 placeholder:text-zinc-600 focus:border-indigo-500 focus:outline-none"
          />
        </div>
        <button
          type="submit"
          disabled={busyId === "register" || !rootPath.trim()}
          className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-1.5 text-xs font-medium text-white hover:bg-indigo-500 disabled:cursor-not-allowed disabled:bg-zinc-800 disabled:text-zinc-500"
        >
          <Plus className="h-3.5 w-3.5" />
          Add Project
        </button>
      </form>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-200">
          {error}
        </div>
      )}

      {lastJob && (
        <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-200">
          Last index job ({lastJob.status}): {lastJob.total_files} total —{" "}
          {lastJob.new_files} new, {lastJob.modified_files} modified,{" "}
          {lastJob.unchanged_files} unchanged, {lastJob.renamed_files} renamed,{" "}
          {lastJob.deleted_files} deleted ({lastJob.error_count} errors).
        </div>
      )}

      {/* Project List */}
      {projects.length === 0 && !loading ? (
        <div className="rounded-xl border border-dashed border-zinc-800 bg-obsidian-900/40 p-8 text-center text-xs text-zinc-400">
          No approved project directories registered yet.
        </div>
      ) : (
        <div className="space-y-3">
          {projects.map((p) => (
            <div
              key={p.id}
              className="rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4"
            >
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div className="min-w-0 space-y-1">
                  <div className="flex items-center gap-2">
                    <FolderGit2 className="h-4 w-4 text-indigo-400" />
                    <span className="text-sm font-semibold text-zinc-100">
                      {p.name}
                    </span>
                    <span
                      className={`rounded px-1.5 py-0.5 text-[10px] font-medium uppercase ${
                        p.status === "active"
                          ? "bg-emerald-500/15 text-emerald-300"
                          : "bg-amber-500/15 text-amber-300"
                      }`}
                    >
                      {p.status}
                    </span>
                    {p.primary_language && (
                      <span className="rounded bg-zinc-800 px-1.5 py-0.5 font-mono text-[10px] text-zinc-300">
                        {p.primary_language}
                      </span>
                    )}
                  </div>
                  <div className="truncate font-mono text-[11px] text-zinc-400">
                    {p.root_path}
                  </div>
                  <div className="flex flex-wrap gap-3 pt-1 text-[11px] text-zinc-500 tabular-nums">
                    <span>{p.file_count} files</span>
                    <span>{formatBytes(p.total_size_bytes)}</span>
                    <span>
                      Last indexed:{" "}
                      {p.last_indexed_at
                        ? new Date(p.last_indexed_at).toLocaleString()
                        : "Never"}
                    </span>
                    {p.error_count > 0 && (
                      <button
                        type="button"
                        onClick={() => void handleShowErrors(p.id)}
                        className="inline-flex items-center gap-1 text-amber-400 hover:underline"
                      >
                        <AlertTriangle className="h-3 w-3" />
                        {p.error_count} errors
                      </button>
                    )}
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    disabled={busyId === p.id || p.status === "paused"}
                    onClick={() => void handleIndex(p.id, false)}
                    className="inline-flex items-center gap-1 rounded-lg bg-indigo-600/90 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-500 disabled:cursor-not-allowed disabled:bg-zinc-800 disabled:text-zinc-500"
                  >
                    <RefreshCw
                      className={`h-3 w-3 ${busyId === p.id ? "animate-spin" : ""}`}
                    />
                    Index
                  </button>
                  <button
                    type="button"
                    disabled={busyId === p.id}
                    onClick={() => void handleMaintain(p.id)}
                    className="rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1.5 text-xs text-cyan-300 hover:bg-cyan-500/20"
                  >
                    Maintain & Health
                  </button>
                  <button
                    type="button"
                    disabled={busyId === p.id}
                    onClick={() => void handleTogglePause(p)}
                    className="inline-flex items-center gap-1 rounded-lg border border-zinc-800 bg-obsidian-950 px-2.5 py-1.5 text-xs text-zinc-300 hover:border-zinc-700"
                  >
                    {p.status === "paused" ? (
                      <>
                        <Play className="h-3 w-3 text-emerald-400" />
                        Resume
                      </>
                    ) : (
                      <>
                        <Pause className="h-3 w-3 text-amber-400" />
                        Pause
                      </>
                    )}
                  </button>
                  <button
                    type="button"
                    disabled={busyId === p.id}
                    onClick={() => void handleRemove(p.id)}
                    className="inline-flex items-center gap-1 rounded-lg border border-zinc-800 bg-obsidian-950 px-2.5 py-1.5 text-xs text-rose-400 hover:border-rose-500/40"
                  >
                    <Trash2 className="h-3 w-3" />
                    Remove
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {healthInfo && (
        <div className="rounded-xl border border-cyan-500/30 bg-obsidian-900/90 p-4 space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-cyan-300">
              Project Health: {healthInfo.health_score}/100
            </span>
            <button type="button" onClick={() => { setHealthInfo(null); setInsightsInfo(null); }} className="text-xs text-zinc-400">
              Close
            </button>
          </div>
          <p className="font-mono text-[11px] text-zinc-300">{healthInfo.summary}</p>
          {insightsInfo && insightsInfo.length > 0 && (
            <div className="space-y-1 pt-2">
              {insightsInfo.map((ins) => (
                <div key={ins.id} className="rounded border border-zinc-800 bg-obsidian-950 p-2 text-[11px]">
                  <span className="font-mono text-amber-300">[{ins.severity}] {ins.category}:</span>{" "}
                  <span className="text-zinc-200">{ins.description}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {selectedErrors && (
        <div className="rounded-xl border border-amber-500/30 bg-obsidian-900/90 p-4 space-y-2">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-semibold text-amber-300">
              Indexing & Parser Diagnostics ({selectedErrors.items.length})
            </h2>
            <button
              type="button"
              onClick={() => setSelectedErrors(null)}
              className="text-xs text-zinc-400 hover:text-zinc-200"
            >
              Close
            </button>
          </div>
          <div className="max-h-56 space-y-1.5 overflow-y-auto">
            {selectedErrors.items.map((err) => (
              <div
                key={err.id}
                className="rounded border border-zinc-800 bg-obsidian-950 px-3 py-2 text-[11px]"
              >
                <div className="font-mono text-zinc-300">
                  [{err.error_type}] {err.file_path}
                </div>
                <div className="text-zinc-400">{err.message}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
