import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  Bot,
  CheckCircle2,
  Code2,
  Cpu,
  FolderGit2,
  GitBranch,
  KeyRound,
  Play,
  RefreshCw,
  RotateCcw,
  ShieldCheck,
  Terminal,
  XCircle,
} from "lucide-react";
import {
  analyzeProjectImpact,
  approveCodingTask,
  cancelCodingTask,
  createCodingTask,
  fetchAvailableModels,
  fetchCodingCommandHistory,
  fetchCodingProjects,
  fetchCodingTaskLogs,
  fetchCodingTasks,
  fetchEngineeringBuilds,
  fetchEngineeringCoverage,
  fetchEngineeringPerformance,
  fetchEngineeringProgress,
  fetchEngineeringReleases,
  fetchEngineeringSecurity,
  fetchOnlineProviders,
  fetchProjectArchitecture,
  fetchProjectDependencyGraph,
  fetchProjectPersistentMemory,
  fetchRepositoryMap,
  indexCodingProject,
  rollbackCodingTask,
  saveProviderKey,
  searchProjectSemantic,
  testOnlineProvider,
  toggleOnlineProvider,
} from "../lib/api";
import type {
  CodingCommandHistoryItem,
  CodingTaskLog,
  CodingTaskRecord,
  OnlineModelCapability,
  OnlineProviderInfo,
  ProjectArchitectureReport,
  ProjectImpactReport,
  ProjectPersistentMemory,
  ProjectSemanticSearchResult,
  ProjectSummary,
  RepositoryMapData,
} from "../lib/types";
import { recordDiagnostic } from "../lib/runtime/diagnostics";

type WorkspaceTab = "workspace" | "intel" | "engineering" | "diff" | "terminal" | "providers" | "history";

export function AutonomousCodingPage() {
  const [tab, setTab] = useState<WorkspaceTab>("workspace");
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [activeProjectId, setActiveProjectId] = useState<string>("");
  const [repoMap, setRepoMap] = useState<RepositoryMapData | null>(null);
  const [providers, setProviders] = useState<OnlineProviderInfo[]>([]);
  const [models, setModels] = useState<OnlineModelCapability[]>([]);
  const [selectedModel, setSelectedModel] = useState<string>("");
  const [tasks, setTasks] = useState<CodingTaskRecord[]>([]);
  const [activeTask, setActiveTask] = useState<CodingTaskRecord | null>(null);
  const [logs, setLogs] = useState<CodingTaskLog[]>([]);
  const [cmdHistory, setCmdHistory] = useState<CodingCommandHistoryItem[]>([]);

  const [prompt, setPrompt] = useState("");
  const [mode, setMode] = useState<"controlled" | "autonomous">("controlled");
  const [testCommand, setTestCommand] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [keyDrafts, setKeyDrafts] = useState<Record<string, string>>({});
  const [cfAccountId, setCfAccountId] = useState("");
  const [providerMsg, setProviderMsg] = useState<string | null>(null);
  const [archReport, setArchReport] = useState<ProjectArchitectureReport | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResult, setSearchResult] = useState<ProjectSemanticSearchResult | null>(null);
  const [impactInput, setImpactInput] = useState("");
  const [impactReport, setImpactReport] = useState<ProjectImpactReport | null>(null);
  const [graphStats, setGraphStats] = useState<{ nodes: number; edges: number } | null>(null);
  const [projMemory, setProjMemory] = useState<ProjectPersistentMemory | null>(null);
  const [engSummary, setEngSummary] = useState<{
    progress?: { total: number; completed: number; blocked: number; completion_percent: number };
    coverage?: { total_public_functions: number; covered_functions: number; coverage_percent: number };
    security?: { secure: boolean; confirmed_vulnerabilities: unknown[]; potential_risks: unknown[] };
    perfCount?: number;
    buildsCount?: number;
    releasesCount?: number;
  } | null>(null);

  const loadBase = useCallback(async () => {
    try {
      const [projs, provs, mods, taskList, cmds] = await Promise.all([
        fetchCodingProjects(),
        fetchOnlineProviders(),
        fetchAvailableModels(),
        fetchCodingTasks(),
        fetchCodingCommandHistory(),
      ]);
      setProjects(projs);
      if (!activeProjectId && projs.length > 0) {
        setActiveProjectId(projs[0].id);
      }
      setProviders(provs);
      setModels(mods);
      setTasks(taskList);
      if (!activeTask && taskList.length > 0) {
        setActiveTask(taskList[0]);
      }
      setCmdHistory(cmds);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load coding workspace");
    }
  }, [activeProjectId, activeTask]);

  useEffect(() => {
    void loadBase();
  }, [loadBase]);

  useEffect(() => {
    if (!activeProjectId) return;
    void fetchRepositoryMap(activeProjectId)
      .then(setRepoMap)
      .catch((err) => { setRepoMap(null); recordDiagnostic("warn", `Repository map failed: ${err instanceof Error ? err.message : "Unknown"}`); });
    void fetchProjectArchitecture(activeProjectId)
      .then(setArchReport)
      .catch((err) => { setArchReport(null); recordDiagnostic("warn", `Project architecture failed: ${err instanceof Error ? err.message : "Unknown"}`); });
    void fetchProjectDependencyGraph(activeProjectId)
      .then((res) => setGraphStats({ nodes: res.graph.nodes.length, edges: res.graph.edges.length }))
      .catch((err) => { setGraphStats(null); recordDiagnostic("warn", `Dependency graph failed: ${err instanceof Error ? err.message : "Unknown"}`); });
    void fetchProjectPersistentMemory(activeProjectId)
      .then(setProjMemory)
      .catch((err) => { setProjMemory(null); recordDiagnostic("warn", `Project memory failed: ${err instanceof Error ? err.message : "Unknown"}`); });

    const loadEngineering = async () => {
      const results = await Promise.allSettled([
        fetchEngineeringProgress(activeProjectId),
        fetchEngineeringCoverage(activeProjectId),
        fetchEngineeringSecurity(activeProjectId),
        fetchEngineeringPerformance(activeProjectId),
        fetchEngineeringBuilds(activeProjectId),
        fetchEngineeringReleases(activeProjectId),
      ]);

      const progress = results[0].status === "fulfilled" ? results[0].value : undefined;
      const coverage = results[1].status === "fulfilled" ? results[1].value : undefined;
      const security = results[2].status === "fulfilled" ? results[2].value : undefined;
      const perf = results[3].status === "fulfilled" ? results[3].value : undefined;
      const builds = results[4].status === "fulfilled" ? results[4].value : [];
      const releases = results[5].status === "fulfilled" ? results[5].value : [];

      results.forEach((r, i) => {
        if (r.status === "rejected") {
          const names = ["progress", "coverage", "security", "performance", "builds", "releases"];
          recordDiagnostic("warn", `Engineering ${names[i]} failed: ${r.reason instanceof Error ? r.reason.message : "Unknown"}`);
        }
      });

      setEngSummary({
        progress,
        coverage,
        security,
        perfCount: perf ? perf.code_findings.length + perf.db_query_findings.length : 0,
        buildsCount: builds.length,
        releasesCount: releases.length,
      });
    };
    void loadEngineering();
  }, [activeProjectId]);

  useEffect(() => {
    if (!activeTask?.id) return;
    void fetchCodingTaskLogs(activeTask.id)
      .then(setLogs)
      .catch((err) => { setLogs([]); recordDiagnostic("warn", `Task logs failed: ${err instanceof Error ? err.message : "Unknown"}`); });
    void fetchCodingCommandHistory(activeTask.id)
      .then(setCmdHistory)
      .catch((err) => { recordDiagnostic("warn", `Command history failed: ${err instanceof Error ? err.message : "Unknown"}`); });
  }, [activeTask?.id, activeTask?.status]);

  async function handleStartTask() {
    if (!activeProjectId || !prompt.trim()) return;
    setBusy(true);
    setError(null);
    try {
      const chosen = models.find((m) => `${m.provider_name}:${m.model_id}` === selectedModel);
      const created = await createCodingTask({
        project_id: activeProjectId,
        prompt: prompt.trim(),
        mode,
        preferred_provider: chosen?.provider_name,
        preferred_model: chosen?.model_id,
        test_command: testCommand.trim() || undefined,
        auto_approve: mode === "autonomous",
      });
      setActiveTask(created);
      setPrompt("");
      await loadBase();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Task creation failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleApprove() {
    if (!activeTask) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await approveCodingTask(activeTask.id);
      setActiveTask(updated);
      await loadBase();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Approval execution failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleCancel() {
    if (!activeTask) return;
    const updated = await cancelCodingTask(activeTask.id);
    setActiveTask(updated);
    await loadBase();
  }

  async function handleRollback() {
    if (!activeTask) return;
    setBusy(true);
    try {
      await rollbackCodingTask(activeTask.id);
      await loadBase();
    } finally {
      setBusy(false);
    }
  }

  async function handleIndexProject() {
    if (!activeProjectId) return;
    setBusy(true);
    try {
      const res = await indexCodingProject(activeProjectId);
      setRepoMap(res.repository_map);
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveKey(providerName: string) {
    const key = keyDrafts[providerName]?.trim();
    if (!key) return;
    await saveProviderKey(providerName, key, providerName === "cloudflare" ? cfAccountId : undefined);
    setKeyDrafts((prev) => ({ ...prev, [providerName]: "" }));
    setProviderMsg(`Saved API key for ${providerName} in macOS Keychain.`);
    await loadBase();
  }

  async function handleTestProvider(providerName: string) {
    const res = await testOnlineProvider(providerName);
    setProviderMsg(
      res.healthy
        ? `${providerName}: Healthy (${res.latency_ms} ms)`
        : `${providerName}: ${res.reason ?? "Unavailable"}`
    );
    await loadBase();
  }

  const previews = activeTask?.plan?.previews ?? [];
  const verification = activeTask?.verification;

  return (
    <div className="space-y-6">
      {/* Header & Workspace Tabs */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-cyan-500/20 bg-obsidian-900/80 p-4">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-cyan-500/15 ring-1 ring-cyan-400/40">
            <Code2 className="h-5 w-5 text-cyan-300" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-zinc-100">
              Phase 10 — Cloud Autonomous Coding Engine
            </h2>
            <p className="text-xs text-zinc-400">
              Zero local LLM downloads • Free-tier cloud routing • Controlled multi-file patching
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {(
            [
              ["workspace", "Workspace"],
              ["intel", "Repo Intelligence"],
              ["engineering", "Project Engineering"],
              ["diff", "Diff Viewer"],
              ["terminal", "Terminal & Tests"],
              ["providers", "Providers & Quota"],
              ["history", "Execution History"],
            ] as const
          ).map(([id, label]) => (
            <button
              key={id}
              type="button"
              onClick={() => setTab(id)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                tab === id
                  ? "bg-cyan-500/20 text-cyan-200 ring-1 ring-cyan-400/40"
                  : "bg-obsidian-950 text-zinc-400 hover:text-zinc-200"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-950/30 px-4 py-2.5 text-xs text-rose-200">
          {error}
        </div>
      )}

      {tab === "workspace" && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          {/* Left Column: Active Project + Repository Explorer + Model Selection */}
          <div className="space-y-4 lg:col-span-4">
            <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-3">
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-zinc-300">
                  <FolderGit2 className="h-4 w-4 text-cyan-400" /> Active Project
                </span>
                <button
                  type="button"
                  onClick={() => void handleIndexProject()}
                  disabled={!activeProjectId || busy}
                  className="flex items-center gap-1 rounded bg-cyan-500/15 px-2.5 py-1 text-[11px] text-cyan-300 hover:bg-cyan-500/25 disabled:opacity-50"
                >
                  <RefreshCw className="h-3 w-3" /> Index
                </button>
              </div>
              <select
                value={activeProjectId}
                onChange={(e) => setActiveProjectId(e.target.value)}
                className="w-full rounded-lg border border-zinc-700 bg-obsidian-950 px-3 py-2 text-xs text-zinc-100"
              >
                {projects.length === 0 && <option value="">No registered projects</option>}
                {projects.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>

              <div>
                <label className="mb-1 block text-[11px] text-zinc-400">Model Selection (Free Tier)</label>
                <select
                  value={selectedModel}
                  onChange={(e) => setSelectedModel(e.target.value)}
                  className="w-full rounded-lg border border-zinc-700 bg-obsidian-950 px-3 py-2 text-xs text-zinc-100"
                >
                  <option value="">Auto-Route by Complexity</option>
                  {models.map((m) => (
                    <option
                      key={`${m.provider_name}:${m.model_id}`}
                      value={`${m.provider_name}:${m.model_id}`}
                    >
                      {m.provider_name} / {m.display_name}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* Repository Explorer */}
            <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-2">
              <div className="text-xs font-semibold uppercase tracking-wider text-zinc-300">
                Repository Explorer
              </div>
              {repoMap ? (
                <div className="space-y-2 text-xs text-zinc-400">
                  <div>Files scanned: <span className="text-zinc-200">{repoMap.total_files}</span> (excluded sensitive: {repoMap.excluded_sensitive_count})</div>
                  <div>Frameworks: <span className="text-cyan-300">{repoMap.frameworks.join(", ") || "None detected"}</span></div>
                  <div>Endpoints: <span className="text-zinc-200">{repoMap.api_endpoints.length}</span> • DB Tables: <span className="text-zinc-200">{repoMap.database_tables.length}</span></div>
                  <div className="flex flex-wrap gap-1 pt-1">
                    {Object.entries(repoMap.languages).map(([lang, count]) => (
                      <span key={lang} className="rounded bg-obsidian-950 px-2 py-0.5 text-[11px] text-zinc-300 ring-1 ring-zinc-800">
                        {lang}: {count}
                      </span>
                    ))}
                  </div>
                </div>
              ) : (
                <p className="text-xs text-zinc-500">Select a project to inspect architecture.</p>
              )}
            </div>

            {/* Agent Activity */}
            <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-2">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-zinc-300">
                <Bot className="h-4 w-4 text-cyan-400" /> Multi-Agent Collective
              </div>
              <div className="grid grid-cols-2 gap-2">
                {["agent-orion", "agent-atlas", "agent-nova", "agent-echo", "agent-sage", "agent-aegis"].map((aid) => {
                  const st = activeTask?.agent_states?.[aid] ?? "idle";
                  return (
                    <div key={aid} className="flex items-center justify-between rounded-lg bg-obsidian-950 px-2.5 py-1.5 text-[11px] ring-1 ring-zinc-800">
                      <span className="font-medium text-zinc-200">{aid.replace("agent-", "").toUpperCase()}</span>
                      <span className={st === "active" ? "text-cyan-400 animate-pulse" : st === "done" ? "text-emerald-400" : "text-zinc-500"}>
                        {st}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Right Column: Coding Chat + Task Planner + Code Changes + Logs */}
          <div className="space-y-4 lg:col-span-8">
            {/* Coding Chat */}
            <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-zinc-300">
                  Coding Chat & Task Dispatcher
                </span>
                <select
                  value={mode}
                  onChange={(e) => setMode(e.target.value as "controlled" | "autonomous")}
                  className="rounded border border-zinc-700 bg-obsidian-950 px-2 py-1 text-[11px] text-zinc-200"
                >
                  <option value="controlled">Controlled Mode (Approval Gate)</option>
                  <option value="autonomous">Autonomous Mode</option>
                </select>
              </div>
              <textarea
                rows={3}
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder="Describe the feature, refactor, or bug fix for NEURON to plan, patch, and verify..."
                className="w-full rounded-lg border border-zinc-700 bg-obsidian-950 p-3 text-xs text-zinc-100 placeholder-zinc-500"
              />
              <div className="flex flex-wrap items-center gap-2">
                <input
                  type="text"
                  value={testCommand}
                  onChange={(e) => setTestCommand(e.target.value)}
                  placeholder="Optional test command (e.g. python3 -m pytest -q)"
                  className="flex-1 rounded-lg border border-zinc-700 bg-obsidian-950 px-3 py-1.5 text-xs text-zinc-100"
                />
                <button
                  type="button"
                  onClick={() => void handleStartTask()}
                  disabled={busy || !activeProjectId || !prompt.trim()}
                  className="flex items-center gap-1.5 rounded-lg bg-cyan-500 px-4 py-1.5 text-xs font-semibold text-obsidian-950 hover:bg-cyan-400 disabled:opacity-50"
                >
                  <Play className="h-3.5 w-3.5" /> {busy ? "Working..." : "Run Task"}
                </button>
              </div>
            </div>

            {/* Task Planner & Code Changes */}
            {activeTask && (
              <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <div className="text-xs font-semibold text-zinc-100">
                      Task Status: <span className="text-cyan-300">{activeTask.status}</span>
                    </div>
                    <div className="text-[11px] text-zinc-400">
                      Model: {activeTask.selected_provider ?? "—"} / {activeTask.selected_model ?? "—"}
                      {activeTask.git_branch && (
                        <span className="ml-2 inline-flex items-center gap-1 text-emerald-300">
                          <GitBranch className="h-3 w-3" /> {activeTask.git_branch}
                        </span>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    {activeTask.status === "awaiting_approval" && (
                      <button
                        type="button"
                        onClick={() => void handleApprove()}
                        disabled={busy}
                        className="flex items-center gap-1 rounded bg-emerald-500/20 px-3 py-1 text-xs text-emerald-300 ring-1 ring-emerald-500/40 hover:bg-emerald-500/30"
                      >
                        <ShieldCheck className="h-3.5 w-3.5" /> Approve & Verify
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => void handleRollback()}
                      disabled={busy}
                      className="flex items-center gap-1 rounded bg-amber-500/15 px-3 py-1 text-xs text-amber-300 ring-1 ring-amber-500/30"
                    >
                      <RotateCcw className="h-3.5 w-3.5" /> Rollback
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleCancel()}
                      className="flex items-center gap-1 rounded bg-rose-500/15 px-3 py-1 text-xs text-rose-300 ring-1 ring-rose-500/30"
                    >
                      <XCircle className="h-3.5 w-3.5" /> Cancel
                    </button>
                  </div>
                </div>

                {activeTask.error_message && (
                  <div className="rounded bg-rose-950/40 p-2.5 text-xs text-rose-200">
                    {activeTask.error_message}
                  </div>
                )}

                {activeTask.plan?.summary && (
                  <div className="rounded-lg bg-obsidian-950 p-3 text-xs text-zinc-300 space-y-2">
                    <div className="font-semibold text-zinc-100">Feature Plan & Implementation Progress</div>
                    <p>{activeTask.plan.summary}</p>
                    {activeTask.plan.steps && activeTask.plan.steps.length > 0 && (
                      <ul className="list-disc pl-5 space-y-0.5 text-zinc-400">
                        {activeTask.plan.steps.map((s, idx) => (
                          <li key={idx}>{s}</li>
                        ))}
                      </ul>
                    )}
                    {(activeTask.verification as Record<string, unknown>)?.code_review != null && (
                      <div className="rounded border border-zinc-800 bg-obsidian-900/70 p-2 text-[11px]">
                        <span className="font-semibold text-emerald-300">SAGE + AEGIS Code Review:</span>{" "}
                        {((activeTask.verification as { code_review?: { approved?: boolean; confirmed_vulnerabilities?: unknown[]; possible_risks?: unknown[] } }).code_review?.approved)
                          ? "Approved (0 confirmed vulnerabilities)"
                          : `Flagged (${((activeTask.verification as { code_review?: { confirmed_vulnerabilities?: unknown[] } }).code_review?.confirmed_vulnerabilities ?? []).length} vulnerability)`}
                      </div>
                    )}
                  </div>
                )}

                {/* Code Changes */}
                {previews.length > 0 && (
                  <div className="space-y-1">
                    <div className="text-[11px] font-semibold uppercase text-zinc-400">Code Changes</div>
                    <div className="flex flex-wrap gap-2">
                      {previews.map((p, idx) => (
                        <button
                          key={idx}
                          type="button"
                          onClick={() => setTab("diff")}
                          className="rounded bg-obsidian-950 px-2.5 py-1 text-xs text-cyan-300 ring-1 ring-zinc-800 hover:ring-cyan-500/40"
                        >
                          [{p.action}] {p.file_path}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {/* Live Agent Logs */}
                <div className="rounded-lg bg-obsidian-950 p-3 max-h-48 overflow-y-auto space-y-1 font-mono text-[11px]">
                  {logs.length === 0 ? (
                    <div className="text-zinc-500">No agent logs yet.</div>
                  ) : (
                    logs.map((l) => (
                      <div key={l.id} className="text-zinc-300">
                        <span className="text-cyan-400">[{l.agent_id}]</span> {l.message}
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {tab === "intel" && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-3">
            <div className="text-xs font-semibold uppercase text-cyan-300">Architecture Visualization</div>
            {archReport ? (
              <div className="grid grid-cols-2 gap-2 text-xs text-zinc-300">
                <div>Frontend: <span className="text-zinc-100">{archReport.frontend_framework}</span></div>
                <div>Backend: <span className="text-zinc-100">{archReport.backend_framework}</span></div>
                <div>Database: <span className="text-zinc-100">{archReport.database}</span></div>
                <div>API: <span className="text-zinc-100">{archReport.api_architecture}</span></div>
                <div>Testing: <span className="text-zinc-100">{archReport.testing_framework}</span></div>
                <div>Build: <span className="text-zinc-100">{archReport.build_system}</span></div>
              </div>
            ) : (
              <p className="text-xs text-zinc-500">Select a project to inspect architecture.</p>
            )}
            {graphStats && (
              <div className="rounded bg-obsidian-950 px-3 py-2 text-xs text-zinc-300">
                Dependency Graph: <span className="text-cyan-300">{graphStats.nodes}</span> nodes • <span className="text-cyan-300">{graphStats.edges}</span> edges
              </div>
            )}
          </div>

          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-3">
            <div className="text-xs font-semibold uppercase text-cyan-300">Semantic Code Search</div>
            <div className="flex gap-2">
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search symbols, functions, routes, errors..."
                className="flex-1 rounded border border-zinc-700 bg-obsidian-950 px-3 py-1.5 text-xs text-zinc-100"
              />
              <button
                type="button"
                onClick={() => activeProjectId && searchQuery.trim() && void searchProjectSemantic(activeProjectId, searchQuery).then(setSearchResult)}
                className="rounded bg-cyan-500/20 px-3 py-1.5 text-xs text-cyan-200"
              >
                Search
              </button>
            </div>
            {searchResult && (
              <div className="max-h-40 overflow-y-auto space-y-1 text-xs text-zinc-300">
                {searchResult.files.map((f) => (
                  <div key={f.id} className="rounded bg-obsidian-950 px-2 py-1">[file] {f.relative_path}</div>
                ))}
                {searchResult.symbols.map((s, idx) => (
                  <div key={idx} className="rounded bg-obsidian-950 px-2 py-1">[{s.symbol_type}] {s.name} ({s.relative_path}:{s.start_line})</div>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-3">
            <div className="text-xs font-semibold uppercase text-cyan-300">Change Impact Analysis</div>
            <div className="flex gap-2">
              <input
                type="text"
                value={impactInput}
                onChange={(e) => setImpactInput(e.target.value)}
                placeholder="Comma-separated file paths (e.g. backend/api/routes.py)"
                className="flex-1 rounded border border-zinc-700 bg-obsidian-950 px-3 py-1.5 text-xs text-zinc-100"
              />
              <button
                type="button"
                onClick={() => activeProjectId && impactInput.trim() && void analyzeProjectImpact(activeProjectId, impactInput.split(",").map((s) => s.trim()).filter(Boolean)).then(setImpactReport)}
                className="rounded bg-amber-500/20 px-3 py-1.5 text-xs text-amber-200"
              >
                Analyze
              </button>
            </div>
            {impactReport && (
              <div className="space-y-1 text-xs text-zinc-300">
                <div>Risk Level: <span className="font-semibold text-amber-300">{impactReport.risk_level}</span></div>
                <div>Indirectly Affected: {impactReport.indirectly_affected_files.join(", ") || "None"}</div>
                <div>Required Tests: {impactReport.required_regression_tests.join(", ") || "None"}</div>
              </div>
            )}
          </div>

          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-2">
            <div className="text-xs font-semibold uppercase text-cyan-300">Persistent Project Memory</div>
            <div className="max-h-44 overflow-y-auto space-y-1.5 text-xs">
              {(projMemory?.memories ?? []).length === 0 ? (
                <p className="text-zinc-500">No project intelligence memories recorded yet. Click Index to populate.</p>
              ) : (
                projMemory?.memories.map((m) => (
                  <div key={m.id} className="rounded bg-obsidian-950 p-2 text-zinc-300">
                    <div className="font-medium text-zinc-100">{m.title}</div>
                    <div className="text-[11px] text-zinc-400">{m.memory_type}</div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {tab === "engineering" && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-2">
            <div className="text-xs font-semibold uppercase text-cyan-300">Project Progress</div>
            <div className="text-2xl font-bold text-zinc-100">{engSummary?.progress?.completion_percent ?? 0}%</div>
            <div className="text-xs text-zinc-400">
              Milestones: {engSummary?.progress?.completed ?? 0}/{engSummary?.progress?.total ?? 0} • Blocked: {engSummary?.progress?.blocked ?? 0}
            </div>
          </div>
          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-2">
            <div className="text-xs font-semibold uppercase text-cyan-300">Test Coverage</div>
            <div className="text-2xl font-bold text-emerald-300">{engSummary?.coverage?.coverage_percent ?? 100}%</div>
            <div className="text-xs text-zinc-400">
              Covered Functions: {engSummary?.coverage?.covered_functions ?? 0}/{engSummary?.coverage?.total_public_functions ?? 0}
            </div>
          </div>
          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-2">
            <div className="text-xs font-semibold uppercase text-cyan-300">AEGIS Security Report</div>
            <div className={`text-lg font-semibold ${engSummary?.security?.secure !== false ? "text-emerald-300" : "text-rose-400"}`}>
              {engSummary?.security?.secure !== false ? "Clean (0 Confirmed)" : "Vulnerabilities Flagged"}
            </div>
            <div className="text-xs text-zinc-400">
              Confirmed: {engSummary?.security?.confirmed_vulnerabilities?.length ?? 0} • Potential Risks: {engSummary?.security?.potential_risks?.length ?? 0}
            </div>
          </div>
          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-2">
            <div className="text-xs font-semibold uppercase text-cyan-300">Build History & Releases</div>
            <div className="text-xs text-zinc-300">Recorded Builds: {engSummary?.buildsCount ?? 0}</div>
            <div className="text-xs text-zinc-300">Release Candidates: {engSummary?.releasesCount ?? 0}</div>
          </div>
          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-2">
            <div className="text-xs font-semibold uppercase text-cyan-300">Performance Analysis</div>
            <div className="text-xs text-zinc-300">Code & Query Findings: {engSummary?.perfCount ?? 0}</div>
          </div>
        </div>
      )}

      {tab === "diff" && (
        <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-4">
          <h3 className="text-sm font-semibold text-zinc-100">Diff Viewer</h3>
          {previews.length === 0 ? (
            <p className="text-xs text-zinc-500">No diffs available for the selected task.</p>
          ) : (
            previews.map((p, idx) => (
              <div key={idx} className="rounded-lg border border-zinc-800 bg-obsidian-950 overflow-hidden">
                <div className="border-b border-zinc-800 px-3 py-2 text-xs font-medium text-cyan-300">
                  {p.action.toUpperCase()} — {p.file_path}
                </div>
                <pre className="overflow-x-auto p-3 text-[11px] text-zinc-300">{p.unified_diff}</pre>
              </div>
            ))
          )}
        </div>
      )}

      {tab === "terminal" && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-3">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase text-zinc-300">
              <CheckCircle2 className="h-4 w-4 text-emerald-400" /> Test & Verification Results
            </div>
            {verification?.summary ? (
              <div className="space-y-2 text-xs">
                <div className="flex gap-3">
                  <span className="text-emerald-400">Passed: {verification.summary.passed}</span>
                  <span className="text-rose-400">Failed: {verification.summary.failed}</span>
                  <span className="text-amber-400">Skipped: {verification.summary.skipped}</span>
                  <span className="text-zinc-400">Unverified: {verification.summary.unverified}</span>
                </div>
                {verification.test_output && (
                  <pre className="max-h-64 overflow-auto rounded bg-obsidian-950 p-3 font-mono text-[11px] text-zinc-300">
                    {verification.test_output}
                  </pre>
                )}
              </div>
            ) : (
              <p className="text-xs text-zinc-500">Run and approve a task to view verification results.</p>
            )}
          </div>

          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-3">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase text-zinc-300">
              <Terminal className="h-4 w-4 text-cyan-400" /> Terminal Output
            </div>
            <div className="space-y-2 max-h-72 overflow-y-auto">
              {cmdHistory.length === 0 ? (
                <p className="text-xs text-zinc-500">No commands executed yet.</p>
              ) : (
                cmdHistory.map((c) => (
                  <div key={c.id} className="rounded bg-obsidian-950 p-2.5 font-mono text-[11px] text-zinc-300">
                    <div className="text-cyan-300">$ {c.command} (exit {c.exit_code ?? "blocked"}, {c.duration_ms}ms)</div>
                    {c.stdout && <pre className="mt-1 text-zinc-400 whitespace-pre-wrap">{c.stdout}</pre>}
                    {c.stderr && <pre className="mt-1 text-rose-300 whitespace-pre-wrap">{c.stderr}</pre>}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {tab === "providers" && (
        <div className="space-y-4">
          {providerMsg && (
            <div className="rounded-lg border border-cyan-500/30 bg-cyan-950/30 px-4 py-2 text-xs text-cyan-200">
              {providerMsg}
            </div>
          )}
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {providers.map((p) => (
              <div key={p.id} className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Cpu className="h-4 w-4 text-cyan-400" />
                    <span className="text-sm font-semibold uppercase text-zinc-100">{p.name}</span>
                    <span className={`rounded px-2 py-0.5 text-[10px] ${p.health_status === "healthy" ? "bg-emerald-500/20 text-emerald-300" : "bg-zinc-800 text-zinc-400"}`}>
                      {p.health_status}
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => void toggleOnlineProvider(p.name, !p.enabled).then(loadBase)}
                    className={`rounded px-2.5 py-1 text-[11px] ${p.enabled ? "bg-cyan-500/20 text-cyan-200" : "bg-zinc-800 text-zinc-400"}`}
                  >
                    {p.enabled ? "Enabled" : "Disabled"}
                  </button>
                </div>

                {/* Usage & Quota Monitoring */}
                <div className="grid grid-cols-3 gap-2 text-center text-[11px] rounded-lg bg-obsidian-950 p-2">
                  <div><div className="text-zinc-500">Requests</div><div className="text-zinc-200">{p.requests_count}</div></div>
                  <div><div className="text-zinc-500">Errors</div><div className="text-zinc-200">{p.error_count}</div></div>
                  <div><div className="text-zinc-500">Avg Latency</div><div className="text-zinc-200">{p.avg_latency_ms}ms</div></div>
                </div>

                {/* Keychain API key entry */}
                <div className="flex gap-2">
                  <input
                    type="password"
                    value={keyDrafts[p.name] ?? ""}
                    onChange={(e) => setKeyDrafts((prev) => ({ ...prev, [p.name]: e.target.value }))}
                    placeholder={p.has_api_key ? "Key stored in Keychain (enter to update)" : "Enter API key..."}
                    className="flex-1 rounded border border-zinc-700 bg-obsidian-950 px-2.5 py-1.5 text-xs text-zinc-100"
                  />
                  <button
                    type="button"
                    onClick={() => void handleSaveKey(p.name)}
                    className="flex items-center gap-1 rounded bg-cyan-500/20 px-2.5 py-1.5 text-xs text-cyan-200"
                  >
                    <KeyRound className="h-3.5 w-3.5" /> Save
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleTestProvider(p.name)}
                    className="rounded bg-zinc-800 px-2.5 py-1.5 text-xs text-zinc-200 hover:bg-zinc-700"
                  >
                    Test Connection
                  </button>
                </div>

                {p.name === "cloudflare" && (
                  <input
                    type="text"
                    value={cfAccountId}
                    onChange={(e) => setCfAccountId(e.target.value)}
                    placeholder="Cloudflare Account ID"
                    className="w-full rounded border border-zinc-700 bg-obsidian-950 px-2.5 py-1.5 text-xs text-zinc-100"
                  />
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === "history" && (
        <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-3">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase text-zinc-300">
            <Activity className="h-4 w-4 text-cyan-400" /> Execution History
          </div>
          <div className="space-y-2">
            {tasks.map((t) => (
              <button
                key={t.id}
                type="button"
                onClick={() => {
                  setActiveTask(t);
                  setTab("workspace");
                }}
                className="flex w-full items-center justify-between rounded-lg bg-obsidian-950 px-3 py-2.5 text-left text-xs hover:ring-1 hover:ring-cyan-500/40"
              >
                <div className="truncate pr-4 text-zinc-200">{t.prompt}</div>
                <span className="shrink-0 rounded bg-zinc-800 px-2 py-0.5 text-[11px] text-cyan-300">
                  {t.status}
                </span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
