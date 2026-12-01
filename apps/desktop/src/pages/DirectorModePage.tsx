import { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  Globe,
  MessageSquare,
  Pause,
  Play,
  ShieldAlert,
  ShieldCheck,
  Square,
  Workflow,
  XCircle,
} from "lucide-react";
import {
  cancelCollectiveObjective,
  createCollectiveObjective,
  decideCollectiveApproval,
  fetchCollectiveObjectiveDetail,
  fetchCollectiveObjectives,
  fetchProjects,
  fetchWorldState,
  investigateCollectiveConflict,
  pauseCollectiveObjective,
  resumeCollectiveObjective,
} from "../lib/api";
import type {
  CollectiveObjective,
  CollectiveObjectiveDetail,
  ProjectSummary,
  WorldAgent,
} from "../lib/types";

interface DirectorModePageProps {
  onOpenWorld?: () => void;
}

const AGENT_OPTIONS = [
  { id: "agent-orion", label: "ORION", role: "Coordinator" },
  { id: "agent-atlas", label: "ATLAS", role: "Researcher" },
  { id: "agent-nova", label: "NOVA", role: "Developer" },
  { id: "agent-echo", label: "ECHO", role: "Analyst" },
  { id: "agent-sage", label: "SAGE", role: "Memory Keeper" },
  { id: "agent-aegis", label: "AEGIS", role: "Reviewer" },
];

export function DirectorModePage({ onOpenWorld }: DirectorModePageProps) {
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [objectives, setObjectives] = useState<CollectiveObjective[]>([]);
  const [detail, setDetail] = useState<CollectiveObjectiveDetail | null>(null);
  const [agents, setAgents] = useState<WorldAgent[]>([]);

  const [objectiveText, setObjectiveText] = useState("");
  const [projectId, setProjectId] = useState("");
  const [executionMode, setExecutionMode] = useState<"supervised" | "collaborative" | "autonomous_readonly">("supervised");
  const [priority, setPriority] = useState<"low" | "normal" | "high" | "critical">("normal");
  const [permissionLevel, setPermissionLevel] = useState(2);
  const [selectedAgents, setSelectedAgents] = useState<string[]>(AGENT_OPTIONS.map((a) => a.id));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    try {
      const [projs, objs, ws] = await Promise.all([
        fetchProjects(),
        fetchCollectiveObjectives(),
        fetchWorldState(),
      ]);
      setProjects(projs);
      setObjectives(objs.objectives);
      setAgents(ws.agents);
      if (objs.objectives.length > 0 && !detail) {
        const d = await fetchCollectiveObjectiveDetail(objs.objectives[0].id);
        setDetail(d);
      }
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load Director Mode");
    }
  }, [detail]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleStartObjective = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!objectiveText.trim() || busy) return;
    setBusy(true);
    setError(null);
    try {
      const created = await createCollectiveObjective({
        objective_text: objectiveText.trim(),
        project_id: projectId || null,
        execution_mode: executionMode,
        priority,
        permission_level: permissionLevel,
        selected_agents: selectedAgents,
        auto_start: true,
      });
      setDetail(created);
      setObjectiveText("");
      const [objs, ws] = await Promise.all([fetchCollectiveObjectives(), fetchWorldState()]);
      setObjectives(objs.objectives);
      setAgents(ws.agents);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Objective execution failed");
    } finally {
      setBusy(false);
    }
  };

  const refreshDetail = async (id: string) => {
    const [d, objs, ws] = await Promise.all([
      fetchCollectiveObjectiveDetail(id),
      fetchCollectiveObjectives(),
      fetchWorldState(),
    ]);
    setDetail(d);
    setObjectives(objs.objectives);
    setAgents(ws.agents);
  };

  const handleApproval = async (approvalId: string, approved: boolean) => {
    setBusy(true);
    try {
      const updated = await decideCollectiveApproval(approvalId, approved);
      setDetail(updated);
      const [objs, ws] = await Promise.all([fetchCollectiveObjectives(), fetchWorldState()]);
      setObjectives(objs.objectives);
      setAgents(ws.agents);
    } finally {
      setBusy(false);
    }
  };

  const toggleAgent = (id: string) => {
    setSelectedAgents((prev) =>
      prev.includes(id) ? (prev.length > 1 ? prev.filter((x) => x !== id) : prev) : [...prev, id]
    );
  };

  const obj = detail?.objective;
  const pendingApprovals = (detail?.approvals ?? []).filter((a) => a.status === "pending");

  return (
    <div className="space-y-5">
      {/* A. Objective Panel */}
      <section className="rounded-xl border border-zinc-800/80 bg-obsidian-900/80 p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-lg font-semibold text-zinc-100">Human Director Command Center</h1>
            <p className="text-xs text-zinc-400">
              Issue a natural-language objective; ORION decomposes dependencies and coordinates all 6 digital human agents.
            </p>
          </div>
          {onOpenWorld && (
            <button
              type="button"
              onClick={onOpenWorld}
              className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-3 py-1.5 text-xs font-medium text-cyan-300 hover:bg-cyan-500/20"
            >
              <Globe className="h-3.5 w-3.5" />
              Open 3D Living World
            </button>
          )}
        </div>

        {error && (
          <div className="mt-3 rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
            {error}
          </div>
        )}

        <form onSubmit={handleStartObjective} className="mt-4 space-y-3">
          <div className="flex flex-wrap gap-2">
            <input
              type="text"
              value={objectiveText}
              onChange={(e) => setObjectiveText(e.target.value)}
              placeholder='e.g. "Analyze my entire NEURON architecture and identify weaknesses"'
              className="min-w-[260px] flex-1 rounded-lg border border-zinc-800 bg-obsidian-950 px-3.5 py-2 text-xs text-zinc-100 placeholder-zinc-500 outline-none focus:border-cyan-500"
            />
            <select
              value={projectId}
              onChange={(e) => setProjectId(e.target.value)}
              className="rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-2 text-xs text-zinc-200 outline-none"
            >
              <option value="">Auto-detect Project</option>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
            <select
              value={executionMode}
              onChange={(e) => setExecutionMode(e.target.value as typeof executionMode)}
              className="rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-2 text-xs text-zinc-200 outline-none"
            >
              <option value="supervised">Supervised Mode</option>
              <option value="collaborative">Collaborative Mode</option>
              <option value="autonomous_readonly">Autonomous Read-Only</option>
            </select>
            <select
              value={priority}
              onChange={(e) => setPriority(e.target.value as typeof priority)}
              className="rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-2 text-xs text-zinc-200 outline-none"
            >
              <option value="low">Priority: Low</option>
              <option value="normal">Priority: Normal</option>
              <option value="high">Priority: High</option>
              <option value="critical">Priority: Critical</option>
            </select>
            <select
              value={permissionLevel}
              onChange={(e) => setPermissionLevel(Number(e.target.value))}
              className="rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-2 text-xs text-zinc-200 outline-none"
            >
              <option value={1}>Perm: Level 1 (Read-Only)</option>
              <option value={2}>Perm: Level 2 (Internal)</option>
              <option value={3}>Perm: Level 3 (Approval Gated)</option>
            </select>
            <button
              type="submit"
              disabled={busy || !objectiveText.trim()}
              className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-obsidian-950 hover:bg-cyan-400 disabled:opacity-50"
            >
              <Play className="h-3.5 w-3.5" />
              {busy ? "Executing..." : "Start Objective"}
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-[11px]">
            <span className="text-zinc-500">Agents:</span>
            {AGENT_OPTIONS.map((a) => {
              const active = selectedAgents.includes(a.id);
              return (
                <button
                  key={a.id}
                  type="button"
                  onClick={() => toggleAgent(a.id)}
                  className={`rounded-md border px-2 py-0.5 transition ${
                    active
                      ? "border-cyan-500/50 bg-cyan-500/15 text-cyan-200"
                      : "border-zinc-800 bg-obsidian-950 text-zinc-500"
                  }`}
                >
                  {a.label} ({a.role})
                </button>
              );
            })}
          </div>
        </form>
      </section>

      {/* Objective Selector & Controls */}
      {objectives.length > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-zinc-800/80 bg-obsidian-900/70 px-4 py-2.5 text-xs">
          <div className="flex items-center gap-2">
            <span className="text-zinc-400">Active Objective:</span>
            <select
              value={obj?.id ?? ""}
              onChange={(e) => void refreshDetail(e.target.value)}
              className="max-w-md rounded border border-zinc-800 bg-obsidian-950 px-2.5 py-1 text-zinc-100 outline-none"
            >
              {objectives.map((o) => (
                <option key={o.id} value={o.id}>
                  [{o.status.toUpperCase()}] {o.objective_text.slice(0, 72)}
                </option>
              ))}
            </select>
            {obj && (
              <span className="rounded bg-obsidian-950 px-2 py-0.5 font-mono text-[10px] text-cyan-300">
                {obj.progress}% • {obj.execution_mode}
              </span>
            )}
          </div>
          {obj && (
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => void pauseCollectiveObjective(obj.id).then(setDetail)}
                className="inline-flex items-center gap-1 rounded border border-zinc-700 px-2.5 py-1 text-[11px] text-zinc-300 hover:border-amber-400"
              >
                <Pause className="h-3 w-3" /> Pause
              </button>
              <button
                type="button"
                onClick={() => void resumeCollectiveObjective(obj.id).then(setDetail)}
                className="inline-flex items-center gap-1 rounded border border-zinc-700 px-2.5 py-1 text-[11px] text-zinc-300 hover:border-emerald-400"
              >
                <Play className="h-3 w-3" /> Resume
              </button>
              <button
                type="button"
                onClick={() => void cancelCollectiveObjective(obj.id).then(setDetail)}
                className="inline-flex items-center gap-1 rounded border border-zinc-700 px-2.5 py-1 text-[11px] text-rose-300 hover:border-rose-400"
              >
                <Square className="h-3 w-3" /> Cancel
              </button>
            </div>
          )}
        </div>
      )}

      {/* E. Approval Center */}
      {pendingApprovals.length > 0 && (
        <section className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-4">
          <div className="flex items-center gap-2 text-xs font-semibold text-amber-300">
            <ShieldAlert className="h-4 w-4" />
            Approval Center ({pendingApprovals.length} pending Level 3 operation)
          </div>
          <div className="mt-2 space-y-2">
            {pendingApprovals.map((ap) => (
              <div
                key={ap.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-500/30 bg-obsidian-950/80 p-3 text-xs"
              >
                <div>
                  <div className="font-medium text-zinc-100">
                    {ap.agent_id} requested <span className="font-mono text-amber-300">{ap.action_name}</span>
                  </div>
                  <div className="text-[11px] text-zinc-400">{ap.risk_explanation}</div>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void handleApproval(ap.id, true)}
                    className="inline-flex items-center gap-1 rounded bg-emerald-500 px-3 py-1 text-[11px] font-semibold text-obsidian-950 hover:bg-emerald-400"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" /> Approve & Resume
                  </button>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void handleApproval(ap.id, false)}
                    className="inline-flex items-center gap-1 rounded border border-rose-500/50 bg-rose-500/15 px-3 py-1 text-[11px] text-rose-200 hover:bg-rose-500/25"
                  >
                    <XCircle className="h-3.5 w-3.5" /> Reject
                  </button>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        {/* B. Execution Plan (DAG Tasks) */}
        <section className="rounded-xl border border-zinc-800/80 bg-obsidian-900/80 p-4 lg:col-span-2">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-zinc-300">
              <Workflow className="h-4 w-4 text-cyan-400" />
              Execution Plan ({detail?.tasks.length ?? 0} tasks)
            </h2>
            {detail?.plan && (
              <span className="text-[11px] text-zinc-500">{detail.plan.plan_summary}</span>
            )}
          </div>
          <div className="mt-3 space-y-2">
            {(detail?.tasks ?? []).length === 0 ? (
              <p className="text-xs text-zinc-500">Submit an objective above to generate a dependency-linked plan.</p>
            ) : (
              detail?.tasks.map((t) => (
                <div
                  key={t.id}
                  className="rounded-lg border border-zinc-800/80 bg-obsidian-950/80 p-3 text-xs"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium text-zinc-100">{t.title}</span>
                    <span
                      className={`rounded px-2 py-0.5 font-mono text-[10px] ${
                        t.status === "Completed"
                          ? "bg-emerald-500/15 text-emerald-300"
                          : t.status === "Awaiting Approval"
                          ? "bg-amber-500/20 text-amber-300"
                          : t.status === "Blocked" || t.status === "Failed"
                          ? "bg-rose-500/20 text-rose-300"
                          : "bg-cyan-500/15 text-cyan-300"
                      }`}
                    >
                      {t.status}
                    </span>
                  </div>
                  <div className="mt-1 flex flex-wrap items-center gap-3 text-[11px] text-zinc-400">
                    <span>Agent: <strong className="text-zinc-200">{t.assigned_agent_id.replace("agent-", "").toUpperCase()}</strong></span>
                    <span>Cap: <code className="text-cyan-300">{t.required_capability}</code></span>
                    <span>Perm: L{t.required_permission_level}</span>
                    <span>Deps: {t.dependencies.length}</span>
                  </div>
                </div>
              ))
            )}
          </div>
        </section>

        {/* C. Live World Agent Locations */}
        <section className="rounded-xl border border-zinc-800/80 bg-obsidian-900/80 p-4">
          <h2 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-zinc-300">
            <Globe className="h-4 w-4 text-cyan-400" />
            Live World Agents
          </h2>
          <div className="mt-3 space-y-2">
            {agents.map((ag) => (
              <div
                key={ag.id}
                className="flex items-center justify-between rounded-lg border border-zinc-800/80 bg-obsidian-950/80 px-3 py-2 text-xs"
              >
                <div>
                  <div className="font-semibold" style={{ color: ag.avatar_color }}>
                    {ag.name} <span className="font-normal text-zinc-400">· {ag.role}</span>
                  </div>
                  <div className="text-[10px] text-zinc-500">{ag.current_location_id}</div>
                </div>
                <span className="rounded bg-zinc-900 px-2 py-0.5 font-mono text-[10px] text-zinc-300">
                  {ag.state}
                </span>
              </div>
            ))}
          </div>
        </section>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {/* D. Communication Center */}
        <section className="rounded-xl border border-zinc-800/80 bg-obsidian-900/80 p-4">
          <h2 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-zinc-300">
            <MessageSquare className="h-4 w-4 text-cyan-400" />
            Communication Center ({detail?.messages.length ?? 0})
          </h2>
          <div className="mt-3 max-h-72 space-y-2 overflow-y-auto pr-1">
            {(detail?.messages ?? []).map((m) => (
              <div key={m.id} className="rounded-lg border border-zinc-800/80 bg-obsidian-950/80 p-2.5 text-xs">
                <div className="flex items-center justify-between text-[10px] text-zinc-400">
                  <span className="font-semibold text-cyan-300">
                    {m.sender_id.replace("agent-", "").toUpperCase()} →{" "}
                    {m.receiver_id ? m.receiver_id.replace("agent-", "").toUpperCase() : "ALL"}
                  </span>
                  <span className="font-mono">{m.message_type}</span>
                </div>
                <p className="mt-1 text-zinc-200">{m.message_content}</p>
              </div>
            ))}
          </div>
        </section>

        {/* F. Final Results, Evidence & AEGIS Review */}
        <section className="rounded-xl border border-zinc-800/80 bg-obsidian-900/80 p-4">
          <h2 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-zinc-300">
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
            Final Results & AEGIS Review
          </h2>
          {obj?.final_report?.summary && (
            <div className="mt-3 rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-100">
              <div className="font-semibold">Consolidated Summary</div>
              <p className="mt-1">{obj.final_report.summary}</p>
              {obj.metrics?.duration_ms !== undefined && (
                <div className="mt-1.5 font-mono text-[10px] text-emerald-300">
                  Duration: {obj.metrics.duration_ms} ms • Model calls: {obj.metrics.model_requests ?? 0} • Cache hits: {obj.metrics.cache_hits ?? 0}
                </div>
              )}
            </div>
          )}

          {(detail?.reviews ?? []).map((rev) => (
            <div key={rev.id} className="mt-2 rounded-lg border border-zinc-800 bg-obsidian-950/80 p-2.5 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-amber-300">AEGIS Review</span>
                <span className="font-mono text-[10px] uppercase text-emerald-300">{rev.decision}</span>
              </div>
              <p className="mt-1 text-zinc-300">{rev.comments}</p>
            </div>
          ))}

          {(detail?.conflicts ?? []).map((c) => (
            <div key={c.id} className="mt-2 rounded-lg border border-amber-500/30 bg-amber-500/5 p-2.5 text-xs">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-amber-200">{c.description}</span>
                <span className="font-mono text-[10px] uppercase text-amber-300">{c.status}</span>
              </div>
              <p className="mt-1 text-[11px] text-zinc-400">{c.resolution_summary}</p>
              {c.status === "unresolved" && (
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void investigateCollectiveConflict(c.id).then(setDetail)}
                  className="mt-1.5 rounded border border-amber-500/40 bg-amber-500/15 px-2.5 py-0.5 text-[10px] text-amber-200 hover:bg-amber-500/25"
                >
                  Clarify &amp; Re-investigate
                </button>
              )}
            </div>
          ))}

          <div className="mt-3 max-h-48 space-y-1.5 overflow-y-auto pr-1">
            {(detail?.findings ?? []).map((f) => (
              <div key={f.id} className="rounded border border-zinc-800/80 bg-obsidian-950/60 p-2 text-[11px]">
                <div className="flex items-center justify-between">
                  <span className="font-medium text-zinc-200">{f.title}</span>
                  <span
                    className={`font-mono text-[10px] ${
                      f.verification_status === "verified" ? "text-emerald-300" : "text-amber-300"
                    }`}
                  >
                    {f.verification_status} ({f.evidence_refs.length} refs)
                  </span>
                </div>
                <p className="mt-0.5 text-zinc-400">{f.content}</p>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
