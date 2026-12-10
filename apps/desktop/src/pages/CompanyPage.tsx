import { useCallback, useEffect, useState } from "react";
import {
  Building2,
  CheckCircle2,
  Crown,
  Layers,
  MessageSquare,
  Pause,
  Play,
  RefreshCw,
  Search,
  ShieldAlert,
  Sparkles,
  Volume2,
  VolumeX,
} from "lucide-react";
import {
  approveCompanyTask,
  cancelCompanyTask,
  createCompanyLearning,
  deleteCompanyLearning,
  dispatchCompanyObjective,
  exportCompanySftDataset,
  fetchCompanyAuditLogs,
  fetchCompanyDashboard,
  fetchCompanyEmployeeDetail,
  fetchCompanyEmployees,
  fetchCompanyLearning,
  fetchCompanyMessages,
  fetchCompanyProjectDetail,
  fetchCompanyProjects,
  fetchCompanyProposals,
  fetchCompanyTrainingStatus,
  holdCeoAllHands,
  interruptCompanyVoice,
  pauseCompanyEmployee,
  resumeCompanyEmployee,
  reviewCompanyProposal,
  speakCompanyVoice,
  trainAllCompanyEmployees,
  trainCompanyEmployee,
  type CompanyDashboard,
  type CompanyEmployee,
  type CompanyLearningRecord,
  type CompanyProject,
  type CompanyProposal,
  type CompanyTrainingStatus,
} from "../lib/api";
import { recordDiagnostic } from "../lib/runtime/diagnostics";

type TabId = "overview" | "directory" | "projects" | "comms" | "learning" | "audit";

export function CompanyPage() {
  const [tab, setTab] = useState<TabId>("overview");
  const [dash, setDash] = useState<CompanyDashboard | null>(null);
  const [employees, setEmployees] = useState<CompanyEmployee[]>([]);
  const [selectedEmp, setSelectedEmp] = useState<CompanyEmployee | null>(null);
  const [projects, setProjects] = useState<CompanyProject[]>([]);
  const [selectedProject, setSelectedProject] = useState<CompanyProject | null>(null);
  const [messages, setMessages] = useState<Array<Record<string, unknown>>>([]);
  const [learning, setLearning] = useState<CompanyLearningRecord[]>([]);
  const [proposals, setProposals] = useState<CompanyProposal[]>([]);
  const [auditLogs, setAuditLogs] = useState<Array<Record<string, unknown>>>([]);
  const [trainingStatus, setTrainingStatus] = useState<CompanyTrainingStatus | null>(null);

  const [deptFilter, setDeptFilter] = useState<string>("");
  const [floorFilter, setFloorFilter] = useState<string>("");
  const [search, setSearch] = useState<string>("");
  const [objectiveInput, setObjectiveInput] = useState<string>("");
  const [commandMode, setCommandMode] = useState<"specialist" | "company">("specialist");
  const [commandProvider, setCommandProvider] = useState<string>("auto");
  const [autoLearn, setAutoLearn] = useState<boolean>(true);
  const [meetingTitle, setMeetingTitle] = useState<string>("Executive All-Hands Sync");
  const [meetingAgenda, setMeetingAgenda] = useState<string>(
    "Review active company deliverables and department readiness."
  );
  const [lessonTitle, setLessonTitle] = useState<string>("");
  const [lessonContent, setLessonContent] = useState<string>("");

  const [busy, setBusy] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    try {
      const [d, emps, projs, msgs, learn, props, logs, tStatus] = await Promise.allSettled([
        fetchCompanyDashboard(),
        fetchCompanyEmployees({
          department_id: deptFilter || undefined,
          floor_number: floorFilter !== "" ? Number(floorFilter) : undefined,
          search: search.trim() || undefined,
          limit: 120,
        }),
        fetchCompanyProjects(20),
        fetchCompanyMessages(undefined, 50),
        fetchCompanyLearning(),
        fetchCompanyProposals(),
        fetchCompanyAuditLogs(50),
        fetchCompanyTrainingStatus(),
      ]);

      if (d.status === "fulfilled") setDash(d.value);
      else { setDash(null); recordDiagnostic("warn", `Company dashboard failed: ${d.reason instanceof Error ? d.reason.message : "Unknown"}`); }

      if (emps.status === "fulfilled") setEmployees(emps.value);
      else { setEmployees([]); recordDiagnostic("warn", `Company employees failed: ${emps.reason instanceof Error ? emps.reason.message : "Unknown"}`); }

      if (projs.status === "fulfilled") setProjects(projs.value);
      else { setProjects([]); recordDiagnostic("warn", `Company projects failed: ${projs.reason instanceof Error ? projs.reason.message : "Unknown"}`); }

      if (msgs.status === "fulfilled") setMessages(msgs.value);
      else { setMessages([]); recordDiagnostic("warn", `Company messages failed: ${msgs.reason instanceof Error ? msgs.reason.message : "Unknown"}`); }

      if (learn.status === "fulfilled") setLearning(learn.value);
      else { setLearning([]); recordDiagnostic("warn", `Company learning failed: ${learn.reason instanceof Error ? learn.reason.message : "Unknown"}`); }

      if (props.status === "fulfilled") setProposals(props.value);
      else { setProposals([]); recordDiagnostic("warn", `Company proposals failed: ${props.reason instanceof Error ? props.reason.message : "Unknown"}`); }

      if (logs.status === "fulfilled") setAuditLogs(logs.value);
      else { setAuditLogs([]); recordDiagnostic("warn", `Company audit logs failed: ${logs.reason instanceof Error ? logs.reason.message : "Unknown"}`); }

      if (tStatus.status === "fulfilled") setTrainingStatus(tStatus.value);
      else { setTrainingStatus(null); recordDiagnostic("warn", `Company training status failed: ${tStatus.reason instanceof Error ? tStatus.reason.message : "Unknown"}`); }

      if (projs.status === "fulfilled" && projs.value.length > 0 && !selectedProject) {
        try {
          const detail = await fetchCompanyProjectDetail(projs.value[0].id);
          setSelectedProject(detail);
        } catch (err) {
          recordDiagnostic("warn", `Project detail fetch failed: ${err instanceof Error ? err.message : "Unknown"}`);
        }
      }

      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load TITAN X Company Dashboard");
      recordDiagnostic("warn", `Company dashboard load failed: ${err instanceof Error ? err.message : "Unknown"}`);
    }
  }, [deptFilter, floorFilter, search, selectedProject]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const inspectEmployee = async (empId: string) => {
    try {
      const detail = await fetchCompanyEmployeeDetail(empId);
      setSelectedEmp(detail);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load employee details");
    }
  };

  const handleDispatchObjective = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!objectiveInput.trim()) return;
    setBusy(true);
    try {
      const proj = await dispatchCompanyObjective(objectiveInput.trim(), undefined, true, {
        preferred_provider: commandProvider === "auto" ? undefined : commandProvider,
        mode: commandMode,
        auto_learn: autoLearn,
      });
      setSelectedProject(proj);
      setObjectiveInput("");
      setBanner(
        commandMode === "specialist"
          ? `Autonomous specialist completed command (${proj.summary || proj.status}).`
          : `CEO decomposed command into ${proj.tasks?.length ?? 0} department tasks (${proj.summary || proj.status}).`
      );
      setTab("projects");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Objective dispatch failed");
    } finally {
      setBusy(false);
    }
  };

  const handleApproveTask = async (taskId: string) => {
    setBusy(true);
    try {
      const proj = await approveCompanyTask(taskId);
      setSelectedProject(proj);
      setBanner(`Approved task ${taskId}; project status: ${proj.status}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Approval failed");
    } finally {
      setBusy(false);
    }
  };

  const handleCancelTask = async (taskId: string) => {
    setBusy(true);
    try {
      await cancelCompanyTask(taskId);
      if (selectedProject) {
        setSelectedProject(await fetchCompanyProjectDetail(selectedProject.id));
      }
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Cancel failed");
    } finally {
      setBusy(false);
    }
  };

  const handleAllHands = async () => {
    setBusy(true);
    try {
      const res = await holdCeoAllHands(
        meetingTitle.trim() || "Executive All-Hands",
        meetingAgenda.trim() || "Status sync"
      );
      setBanner(`CEO All-Hands completed (${res.messages_count} department reports posted).`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "All-hands failed");
    } finally {
      setBusy(false);
    }
  };

  const handleCreateLesson = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!lessonTitle.trim() || !lessonContent.trim()) return;
    setBusy(true);
    try {
      await createCompanyLearning({
        scope: "company",
        scope_id: "company",
        source_type: "verified_outcome",
        title: lessonTitle.trim(),
        lesson_content: lessonContent.trim(),
        trusted: true,
      });
      setLessonTitle("");
      setLessonContent("");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save learning record");
    } finally {
      setBusy(false);
    }
  };

  const empStats = dash?.employees;
  const taskStats = dash?.tasks;
  const pendingProposalsCount = proposals.filter((p) => p.status === "pending").length;
  const waitingTasks = (selectedProject?.tasks ?? []).filter((t) => t.status === "waiting_approval");

  return (
    <div className="flex h-full flex-col gap-4 overflow-y-auto p-6 text-zinc-100">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-zinc-800 bg-obsidian-900/90 p-4">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-amber-500/15 border border-amber-500/30">
            <Crown className="h-5 w-5 text-amber-400" />
          </div>
          <div>
            <h1 className="text-base font-bold tracking-tight text-zinc-100">
              NEURON PROJECT TITAN X — Virtual AI Company HQ
            </h1>
            <p className="text-xs text-zinc-400">
              {empStats?.total ?? 120} Specialized AI Employees • {dash?.departments.length ?? 12} Departments •{" "}
              {dash?.floors.length ?? 11} Floors (Ground + Floors 1–10)
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => void interruptCompanyVoice().then(() => setBanner("Voice queue interrupted."))}
            className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-700 bg-obsidian-950 px-3 py-1.5 text-xs text-zinc-200 hover:border-amber-500/40"
          >
            <VolumeX className="h-3.5 w-3.5 text-amber-400" />
            Interrupt Voice
          </button>
          <button
            type="button"
            onClick={() => void loadAll()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-3 py-1.5 text-xs font-medium text-cyan-200 hover:bg-cyan-500/20"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
        </div>
      </div>

      {banner && (
        <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-200 flex justify-between">
          <span>{banner}</span>
          <button type="button" onClick={() => setBanner(null)} className="text-emerald-400 hover:text-emerald-200">
            Dismiss
          </button>
        </div>
      )}
      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
          {error}
        </div>
      )}

      {/* KPI Strip */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
        {[
          { label: "Total Staff", value: empStats?.total ?? 0, color: "text-zinc-100" },
          { label: "Online", value: empStats?.online ?? 0, color: "text-emerald-400" },
          { label: "Active", value: empStats?.active ?? 0, color: "text-cyan-400" },
          { label: "Idle", value: empStats?.idle ?? 0, color: "text-zinc-300" },
          { label: "Blocked", value: empStats?.blocked ?? 0, color: "text-amber-400" },
          { label: "Approvals", value: taskStats?.pending_approvals ?? 0, color: "text-rose-400" },
          { label: "Proposals", value: pendingProposalsCount, color: "text-indigo-400" },
        ].map((kpi) => (
          <div key={kpi.label} className="rounded-lg border border-zinc-800 bg-obsidian-900/80 p-3">
            <div className="text-[11px] text-zinc-400">{kpi.label}</div>
            <div className={`mt-1 font-mono text-xl font-bold ${kpi.color}`}>{kpi.value}</div>
          </div>
        ))}
      </div>

      {/* Autonomous Command Center (Hugging Face + Multi-Provider + Auto Self-Learning) */}
      <form
        onSubmit={handleDispatchObjective}
        className="space-y-2 rounded-xl border border-amber-500/25 bg-obsidian-900/80 p-3"
      >
        <div className="flex flex-wrap items-center gap-2">
          <Sparkles className="h-4 w-4 text-amber-400 shrink-0" />
          <input
            type="text"
            value={objectiveInput}
            onChange={(e) => setObjectiveInput(e.target.value)}
            placeholder="Give any command (e.g. 'Audit our API security and propose fixes' or 'Design a caching layer with tests')..."
            className="flex-1 min-w-[240px] rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-1.5 text-xs text-zinc-100 placeholder:text-zinc-500 focus:border-amber-500/60 focus:outline-none"
          />
          <button
            type="submit"
            disabled={busy || !objectiveInput.trim()}
            className="rounded-lg bg-amber-500 px-4 py-1.5 text-xs font-semibold text-zinc-950 hover:bg-amber-400 disabled:opacity-50"
          >
            {busy ? "Working..." : "Run Autonomous Command"}
          </button>
        </div>
        <div className="flex flex-wrap items-center gap-3 text-[11px] text-zinc-400">
          <label className="inline-flex items-center gap-1.5">
            <span>Mode:</span>
            <select
              value={commandMode}
              onChange={(e) => setCommandMode(e.target.value as "specialist" | "company")}
              className="rounded border border-zinc-700 bg-obsidian-950 px-2 py-0.5 text-[11px] text-cyan-300"
            >
              <option value="specialist">Specialist Agent (Fast)</option>
              <option value="company">Full Company Team (9 Depts)</option>
            </select>
          </label>
          <label className="inline-flex items-center gap-1.5">
            <span>AI Model:</span>
            <select
              value={commandProvider}
              onChange={(e) => setCommandProvider(e.target.value)}
              className="rounded border border-zinc-700 bg-obsidian-950 px-2 py-0.5 text-[11px] text-cyan-300"
            >
              <option value="auto">Auto (Hugging Face first)</option>
              <option value="huggingface">Hugging Face</option>
              <option value="nvidia">NVIDIA NIM</option>
              <option value="openrouter">OpenRouter</option>
              <option value="gemini">Gemini</option>
              <option value="groq">Groq</option>
              <option value="cloudflare">Cloudflare</option>
            </select>
          </label>
          <label className="inline-flex items-center gap-1.5 cursor-pointer text-emerald-300/90">
            <input
              type="checkbox"
              checked={autoLearn}
              onChange={(e) => setAutoLearn(e.target.checked)}
              className="rounded border-zinc-700 bg-obsidian-950 accent-emerald-500"
            />
            <span>Auto Self-Learn after task</span>
          </label>
        </div>
      </form>

      {/* Tabs */}
      <div className="flex flex-wrap gap-1.5 border-b border-zinc-800 pb-2">
        {(
          [
            { id: "overview", label: "Floors & Departments", icon: Building2 },
            { id: "directory", label: `Employee Directory (${employees.length})`, icon: Layers },
            { id: "projects", label: `Projects & Approvals (${taskStats?.pending_approvals ?? 0})`, icon: ShieldAlert },
            { id: "comms", label: "Comms & All-Hands", icon: MessageSquare },
            { id: "learning", label: `Self-Learning (${learning.length})`, icon: Sparkles },
            { id: "audit", label: "Audit Log", icon: CheckCircle2 },
          ] as const
        ).map((t) => {
          const Icon = t.icon;
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id)}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                tab === t.id
                  ? "bg-cyan-500/20 text-cyan-200 border border-cyan-500/40"
                  : "text-zinc-400 hover:bg-zinc-900 hover:text-zinc-200"
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {t.label}
            </button>
          );
        })}
      </div>

      {/* Tab Content */}
      {tab === "overview" && (
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-3">
              12 Corporate Departments (10 Employees Each)
            </h2>
            <div className="grid gap-2 sm:grid-cols-2">
              {(dash?.departments ?? []).map((d) => (
                <button
                  key={d.id}
                  type="button"
                  onClick={() => {
                    setDeptFilter(d.id);
                    setFloorFilter("");
                    setTab("directory");
                  }}
                  className="rounded-lg border border-zinc-800 bg-obsidian-950/80 p-2.5 text-left hover:border-cyan-500/40"
                >
                  <div className="flex items-center justify-between text-xs font-semibold text-zinc-100">
                    <span>{d.name}</span>
                    <span className="font-mono text-[10px] text-cyan-300">F{d.floor_number}</span>
                  </div>
                  <div className="mt-1 text-[10px] text-zinc-400 line-clamp-1">{d.description}</div>
                  <div className="mt-1 font-mono text-[10px] text-zinc-500">
                    Staff: {d.employee_count ?? 10} • Active: {d.active_count ?? 0}
                  </div>
                </button>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-3">
              11-Floor Headquarters Directory (Ground + Floors 1–10)
            </h2>
            <div className="space-y-1.5">
              {(dash?.floors ?? []).map((f) => (
                <button
                  key={f.floor_number}
                  type="button"
                  onClick={() => {
                    setFloorFilter(String(f.floor_number));
                    setDeptFilter("");
                    setTab("directory");
                  }}
                  className="flex w-full items-center justify-between rounded-lg border border-zinc-800 bg-obsidian-950/80 px-3 py-2 text-left text-xs hover:border-amber-500/40"
                >
                  <div className="pr-3">
                    <span className="font-semibold text-zinc-100">{f.name}</span>
                    <div className="text-[10px] text-zinc-400 line-clamp-1">{f.description}</div>
                  </div>
                  <span className="font-mono text-[11px] text-amber-300 shrink-0">
                    {f.employee_count ?? 0} staff
                  </span>
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {tab === "directory" && (
        <div className="grid gap-4 lg:grid-cols-3">
          <div className="lg:col-span-2 space-y-3">
            <div className="flex flex-wrap gap-2">
              <div className="relative flex-1 min-w-[200px]">
                <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-zinc-500" />
                <input
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search 120 employees by name or role..."
                  className="w-full rounded-lg border border-zinc-800 bg-obsidian-950 pl-8 pr-3 py-1.5 text-xs text-zinc-100"
                />
              </div>
              <select
                value={deptFilter}
                onChange={(e) => setDeptFilter(e.target.value)}
                className="rounded-lg border border-zinc-800 bg-obsidian-950 px-2.5 py-1.5 text-xs text-zinc-200"
              >
                <option value="">All 12 Departments</option>
                {(dash?.departments ?? []).map((d) => (
                  <option key={d.id} value={d.id}>{d.name}</option>
                ))}
              </select>
              <select
                value={floorFilter}
                onChange={(e) => setFloorFilter(e.target.value)}
                className="rounded-lg border border-zinc-800 bg-obsidian-950 px-2.5 py-1.5 text-xs text-zinc-200"
              >
                <option value="">All 11 Floors</option>
                {(dash?.floors ?? []).map((f) => (
                  <option key={f.floor_number} value={String(f.floor_number)}>{f.name}</option>
                ))}
              </select>
            </div>

            <div className="grid gap-2 sm:grid-cols-2 max-h-[540px] overflow-y-auto pr-1">
              {employees.map((emp) => (
                <button
                  key={emp.id}
                  type="button"
                  onClick={() => void inspectEmployee(emp.id)}
                  className={`rounded-lg border p-2.5 text-left text-xs transition ${
                    selectedEmp?.id === emp.id
                      ? "border-cyan-500/60 bg-obsidian-800"
                      : "border-zinc-800 bg-obsidian-950/80 hover:border-zinc-700"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-zinc-100">
                      {emp.employee_code} • {emp.name}
                    </span>
                    <span
                      className={`rounded px-1.5 py-0.5 font-mono text-[10px] ${
                        emp.is_paused
                          ? "bg-amber-500/20 text-amber-300"
                          : emp.status === "working"
                          ? "bg-cyan-500/20 text-cyan-300"
                          : "bg-emerald-500/15 text-emerald-300"
                      }`}
                    >
                      {emp.is_paused ? "paused" : emp.status}
                    </span>
                  </div>
                  <div className="mt-0.5 text-[11px] text-cyan-300">{emp.role}</div>
                  <div className="mt-0.5 font-mono text-[10px] text-zinc-500">
                    F{emp.floor_number} • {emp.department_name} • Done: {emp.tasks_completed}
                  </div>
                </button>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/80 p-4 text-xs">
            {selectedEmp ? (
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="text-sm font-bold text-zinc-100">{selectedEmp.name}</div>
                    <div className="text-cyan-300">{selectedEmp.role}</div>
                    <div className="font-mono text-[10px] text-zinc-500">
                      {selectedEmp.employee_code} • Floor {selectedEmp.floor_number} • {selectedEmp.workstation_id}
                    </div>
                  </div>
                  <div className="flex gap-1">
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => {
                        setBusy(true);
                        void trainCompanyEmployee(selectedEmp.id, {
                          preferred_provider: commandProvider === "auto" ? undefined : commandProvider,
                          use_llm: true,
                          apply_playbook: true,
                        })
                          .then((r) => {
                            setBanner(
                              `Trained ${r.name}: ${r.mastery_tier} (${r.score}/100) via ${r.provider_used}/${r.model_used}.`
                            );
                            void inspectEmployee(selectedEmp.id);
                            void loadAll();
                          })
                          .catch((err) =>
                            setError(err instanceof Error ? err.message : "Agent training failed")
                          )
                          .finally(() => setBusy(false));
                      }}
                      className="rounded border border-emerald-500/40 bg-emerald-500/15 px-2 py-1 text-[10px] font-semibold text-emerald-300 hover:bg-emerald-500/25"
                      title="Run Frontier Training Benchmark & Upgrade Playbook"
                    >
                      Train Agent
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        void speakCompanyVoice(
                          selectedEmp.id,
                          `Hello, I am ${selectedEmp.name}, ${selectedEmp.role} on Floor ${selectedEmp.floor_number}.`,
                          "agent_conversation"
                        ).then((v) => setBanner(`Voice: ${v.voice_name} (${v.speaking_rate_wpm} WPM) — ${v.status}`))
                      }
                      className="rounded border border-zinc-700 bg-obsidian-950 p-1.5 text-cyan-300 hover:border-cyan-500/40"
                      title="Preview Employee Voice"
                    >
                      <Volume2 className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        void (selectedEmp.is_paused
                          ? resumeCompanyEmployee(selectedEmp.id)
                          : pauseCompanyEmployee(selectedEmp.id)
                        ).then(() => {
                          void inspectEmployee(selectedEmp.id);
                          void loadAll();
                        })
                      }
                      className="rounded border border-zinc-700 bg-obsidian-950 p-1.5 text-amber-300 hover:border-amber-500/40"
                      title={selectedEmp.is_paused ? "Resume Employee" : "Pause Employee"}
                    >
                      {selectedEmp.is_paused ? <Play className="h-3.5 w-3.5" /> : <Pause className="h-3.5 w-3.5" />}
                    </button>
                  </div>
                </div>
                <div className="rounded bg-obsidian-950 p-2 text-[11px] text-zinc-300">
                  <div className="font-semibold text-zinc-400 mb-1">Personality & Prompt</div>
                  <div className="mb-1 text-zinc-400">{selectedEmp.personality}</div>
                  {selectedEmp.system_prompt}
                </div>
                <div className="rounded bg-obsidian-950 p-2 font-mono text-[10px] text-zinc-400 space-y-1">
                  <div>Memory: {selectedEmp.memory_namespace}</div>
                  <div>Manager: {selectedEmp.manager_id ?? "Board / Super Admin"}</div>
                  <div>Skills: {selectedEmp.skills.join(", ")}</div>
                  <div>Tools: {selectedEmp.tools_allowlist.join(", ")}</div>
                  <div>
                    Voice: {selectedEmp.voice_profile?.voice_name} ({selectedEmp.voice_profile?.speaking_rate_wpm} WPM)
                  </div>
                </div>
                {selectedEmp.direct_reports && selectedEmp.direct_reports.length > 0 && (
                  <div>
                    <div className="font-semibold text-zinc-400 mb-1">
                      Direct Reports ({selectedEmp.direct_reports.length})
                    </div>
                    <div className="space-y-1 max-h-36 overflow-y-auto">
                      {selectedEmp.direct_reports.map((rep) => (
                        <div key={rep.id} className="rounded border border-zinc-800 bg-obsidian-950 p-1.5 text-[10px]">
                          <span className="font-semibold text-zinc-200">{rep.name}</span> —{" "}
                          <span className="text-cyan-300">{rep.role}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="text-zinc-500 py-8 text-center">
                Select any of the 120 AI employees to inspect their role, skills, memory namespace, voice profile, and direct reports.
              </div>
            )}
          </div>
        </div>
      )}

      {tab === "projects" && (
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-3">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
              Pending Approval Gates ({waitingTasks.length})
            </h2>
            {waitingTasks.length === 0 ? (
              <div className="text-xs text-zinc-500">No tasks currently awaiting Super Admin approval in selected project.</div>
            ) : (
              waitingTasks.map((t) => (
                <div key={t.id} className="rounded-lg border border-amber-500/40 bg-amber-500/5 p-3 text-xs space-y-2">
                  <div className="font-semibold text-amber-200">{t.title}</div>
                  <div className="text-[11px] text-zinc-300">{t.description}</div>
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => void handleApproveTask(t.id)}
                      className="rounded bg-emerald-500 px-3 py-1 text-[11px] font-semibold text-zinc-950 hover:bg-emerald-400"
                    >
                      Approve & Execute
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleCancelTask(t.id)}
                      className="rounded border border-rose-500/40 px-3 py-1 text-[11px] text-rose-300 hover:bg-rose-500/10"
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              ))
            )}

            <h2 className="text-xs font-semibold uppercase tracking-wider text-zinc-400 pt-2">
              Company Projects ({projects.length})
            </h2>
            <div className="space-y-1.5">
              {projects.map((p) => (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => void fetchCompanyProjectDetail(p.id).then(setSelectedProject)}
                  className="flex w-full items-center justify-between rounded-lg border border-zinc-800 bg-obsidian-950 p-2.5 text-left text-xs hover:border-cyan-500/40"
                >
                  <div>
                    <div className="font-semibold text-zinc-100">{p.title}</div>
                    <div className="text-[10px] text-zinc-400">{p.summary || p.objective}</div>
                  </div>
                  <span className="font-mono text-[10px] text-cyan-300">{p.status}</span>
                </button>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-2">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
              Project Execution DAG & Deliverables
            </h2>
            {selectedProject ? (
              <div className="space-y-2 text-xs">
                <div className="font-semibold text-zinc-100">{selectedProject.title} ({selectedProject.status})</div>
                <div className="text-[11px] text-zinc-400">{selectedProject.summary}</div>
                <div className="space-y-1.5 max-h-[420px] overflow-y-auto">
                  {(selectedProject.tasks ?? []).map((t) => (
                    <div key={t.id} className="rounded border border-zinc-800 bg-obsidian-950 p-2.5 text-[11px]">
                      <div className="flex justify-between font-semibold">
                        <span className="text-zinc-200">{t.title}</span>
                        <span className="font-mono text-[10px] text-cyan-300">{t.status}</span>
                      </div>
                      <div className="text-[10px] text-zinc-500">
                        Assignee: {t.assignee_name ? `${t.assignee_name} (${t.assignee_role})` : t.assigned_employee_id} • {t.department_id}
                      </div>
                      {(t.deliverable_text || t.result_summary) && (
                        <div className="mt-2 whitespace-pre-wrap rounded border border-emerald-500/20 bg-obsidian-900/80 p-2 text-[11px] text-emerald-200/95 max-h-64 overflow-y-auto">
                          {t.deliverable_text || t.result_summary}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="text-xs text-zinc-500">Dispatch an objective or select a project to inspect its task DAG.</div>
            )}
          </div>
        </div>
      )}

      {tab === "comms" && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-2 rounded-xl border border-zinc-800 bg-obsidian-900/80 p-3">
            <input
              type="text"
              value={meetingTitle}
              onChange={(e) => setMeetingTitle(e.target.value)}
              className="rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-1.5 text-xs text-zinc-100"
              placeholder="Meeting Title"
            />
            <input
              type="text"
              value={meetingAgenda}
              onChange={(e) => setMeetingAgenda(e.target.value)}
              className="flex-1 min-w-[200px] rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-1.5 text-xs text-zinc-100"
              placeholder="Meeting Agenda"
            />
            <button
              type="button"
              onClick={() => void handleAllHands()}
              disabled={busy}
              className="rounded-lg bg-cyan-500 px-3 py-1.5 text-xs font-semibold text-zinc-950 hover:bg-cyan-400"
            >
              Hold CEO All-Hands Meeting
            </button>
          </div>
          <div className="space-y-2 max-h-[460px] overflow-y-auto">
            {messages.map((m) => (
              <div key={String(m.id)} className="rounded-lg border border-zinc-800 bg-obsidian-950 p-3 text-xs">
                <div className="flex items-center justify-between text-[10px] text-zinc-400 font-mono">
                  <span>{String(m.sender_id)} → {String(m.channel_id)} ({String(m.purpose)})</span>
                  <span>{String(m.created_at)}</span>
                </div>
                <div className="mt-1 text-zinc-200">{String(m.content)}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === "learning" && (
        <div className="space-y-4">
          {/* Frontier Agent Training Academy */}
          <div className="rounded-xl border border-indigo-500/30 bg-obsidian-900/80 p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-xs font-semibold uppercase tracking-wider text-indigo-300">
                  Frontier Agent Training Academy (Claude / GPT / Antigravity Standards)
                </h2>
                <p className="text-[11px] text-zinc-400">
                  Distills Frontier Reasoning Playbooks into all 120 agents, grades performance on 5-dimension rubrics, and exports Hugging Face ChatML JSONL datasets for LoRA fine-tuning.
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => {
                    setBusy(true);
                    void trainAllCompanyEmployees({
                      preferred_provider: commandProvider === "auto" ? undefined : commandProvider,
                      use_llm: false,
                      apply_playbook: true,
                      limit: 120,
                    })
                      .then((r) => {
                        setBanner(
                          `Trained all ${r.trained_count} employees — Avg Score: ${r.avg_score}/100 (${r.mastery_tier}).`
                        );
                        void loadAll();
                      })
                      .catch((err) => setError(err instanceof Error ? err.message : "Batch training failed"))
                      .finally(() => setBusy(false));
                  }}
                  className="rounded-lg bg-indigo-500 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-400 disabled:opacity-50"
                >
                  {busy ? "Training..." : "Train All 120 Agents"}
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => {
                    setBusy(true);
                    void exportCompanySftDataset(80)
                      .then((r) =>
                        setBanner(
                          `Exported ${r.exported_examples} Hugging Face SFT examples (${r.format}) to ${r.path}`
                        )
                      )
                      .catch((err) => setError(err instanceof Error ? err.message : "SFT export failed"))
                      .finally(() => setBusy(false));
                  }}
                  className="rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-3 py-1.5 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/25 disabled:opacity-50"
                >
                  Export HF SFT Dataset (JSONL)
                </button>
              </div>
            </div>
            {trainingStatus && (
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 text-xs">
                <div className="rounded-lg border border-zinc-800 bg-obsidian-950 p-2.5">
                  <div className="text-[10px] text-zinc-400">Frontier Upgraded</div>
                  <div className="font-mono text-base font-bold text-emerald-300">
                    {trainingStatus.frontier_upgraded_count}/{trainingStatus.total_employees}
                  </div>
                </div>
                <div className="rounded-lg border border-zinc-800 bg-obsidian-950 p-2.5">
                  <div className="text-[10px] text-zinc-400">Avg Mastery Score</div>
                  <div className="font-mono text-base font-bold text-cyan-300">
                    {trainingStatus.avg_mastery_score}/100
                  </div>
                </div>
                <div className="rounded-lg border border-zinc-800 bg-obsidian-950 p-2.5">
                  <div className="text-[10px] text-zinc-400">Company Tier</div>
                  <div className="font-mono text-base font-bold text-indigo-300">
                    {trainingStatus.company_mastery_tier}
                  </div>
                </div>
                <div className="rounded-lg border border-zinc-800 bg-obsidian-950 p-2.5">
                  <div className="text-[10px] text-zinc-400">Training Runs</div>
                  <div className="font-mono text-base font-bold text-zinc-200">
                    {trainingStatus.total_training_runs}
                  </div>
                </div>
              </div>
            )}
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
          <div className="space-y-3 rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
              8-Stage Self-Learning Records ({learning.length})
            </h2>
            <form onSubmit={handleCreateLesson} className="space-y-2">
              <input
                type="text"
                value={lessonTitle}
                onChange={(e) => setLessonTitle(e.target.value)}
                placeholder="Verified Lesson Title"
                className="w-full rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-1.5 text-xs"
              />
              <textarea
                value={lessonContent}
                onChange={(e) => setLessonContent(e.target.value)}
                placeholder="Verified operational lesson..."
                rows={2}
                className="w-full rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-1.5 text-xs"
              />
              <button type="submit" className="rounded-lg bg-emerald-500 px-3 py-1.5 text-xs font-semibold text-zinc-950">
                Record Trusted Lesson
              </button>
            </form>
            <div className="space-y-1.5 max-h-80 overflow-y-auto">
              {learning.map((l) => (
                <div key={l.id} className="rounded border border-zinc-800 bg-obsidian-950 p-2.5 text-xs">
                  <div className="flex justify-between">
                    <span className="font-semibold text-zinc-100">{l.title} (v{l.version})</span>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-[10px] text-cyan-300">{l.stage}</span>
                      <button
                        type="button"
                        onClick={() => void deleteCompanyLearning(l.id).then(loadAll)}
                        className="text-[10px] text-rose-400 hover:text-rose-300"
                      >
                        Delete
                      </button>
                    </div>
                  </div>
                  <div className="mt-1 text-[11px] text-zinc-400">{l.lesson_content}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="space-y-3 rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-zinc-400">
              Instruction Change Proposals ({proposals.length})
            </h2>
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {proposals.map((p) => (
                <div key={p.id} className="rounded border border-zinc-800 bg-obsidian-950 p-3 text-xs space-y-1.5">
                  <div className="flex justify-between font-mono text-[10px]">
                    <span className="text-cyan-300">{p.employee_id}</span>
                    <span className="text-amber-300">{p.status}</span>
                  </div>
                  <div className="text-zinc-200">{p.proposed_instruction}</div>
                  <div className="text-[10px] text-zinc-400">Rationale: {p.rationale}</div>
                  {p.status === "pending" && (
                    <div className="flex gap-2 pt-1">
                      <button
                        type="button"
                        onClick={() => void reviewCompanyProposal(p.id, true).then(loadAll)}
                        className="rounded bg-emerald-500 px-2.5 py-1 text-[10px] font-semibold text-zinc-950"
                      >
                        Approve
                      </button>
                      <button
                        type="button"
                        onClick={() => void reviewCompanyProposal(p.id, false).then(loadAll)}
                        className="rounded border border-rose-500/40 px-2.5 py-1 text-[10px] text-rose-300"
                      >
                        Reject
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
        </div>
      )}

      {tab === "audit" && (
        <div className="space-y-1.5 max-h-[520px] overflow-y-auto">
          {auditLogs.map((log) => (
            <div key={String(log.id)} className="rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-2 text-xs font-mono flex justify-between gap-4">
              <span className="text-cyan-300">{String(log.action)}</span>
              <span className="text-zinc-300 truncate">{String(log.actor_id)} → {String(log.target_id)}</span>
              <span className="text-zinc-500 shrink-0">{String(log.created_at)}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
