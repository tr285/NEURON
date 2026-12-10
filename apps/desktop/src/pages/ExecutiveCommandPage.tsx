import { useCallback, useEffect, useMemo, useState } from "react";
import { Users, Briefcase, Clock, AlertCircle, Send, RefreshCw } from "lucide-react";
import {
  neuronGlassStyle,
  NEURON_COLORS,
  neuronCardStyle,
} from "../lib/neuronTheme";
import {
  fetchCompanyDashboard,
  fetchCompanyEmployees,
  fetchCompanyProjects,
  dispatchCompanyObjective,
  decideCollectiveApproval,
  fetchCollectiveApprovals,
} from "../lib/api";
import type { CompanyDashboard, CompanyDepartment, CompanyEmployee, CompanyProject } from "../lib/api";

interface MetricCardProps {
  label: string;
  value: number | string;
  accent: string;
  sub?: string;
  icon: React.ComponentType<any>;
}
function MetricCard({ label, value, accent, sub, icon: Icon }: MetricCardProps) {
  return (
    <div style={{ ...neuronCardStyle(), padding: 16, borderRadius: 12, borderLeft: `4px solid ${accent}` }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
        <div>
          <div style={{ fontSize: 10, fontWeight: 600, textTransform: "uppercase", letterSpacing: 0.08, color: NEURON_COLORS.textMuted, marginBottom: 6 }}>{label}</div>
          <div style={{ fontSize: 26, fontWeight: 700, color: NEURON_COLORS.textPrimary }}>{value}</div>
          {sub && <div style={{ fontSize: 9.5, color: accent, fontWeight: 600, marginTop: 2 }}>{sub}</div>}
        </div>
        <div style={{ width: 32, height: 32, borderRadius: 8, background: `rgba(56,189,248,0.10)`, color: accent, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 16 }}>
          <Icon size={16} strokeWidth={2} />
        </div>
      </div>
    </div>
  );
}

interface DeptCardProps { dept: CompanyDepartment; empCount: number; activeCount: number; onClick: () => void; }
function DeptCard({ dept, empCount, activeCount, onClick }: DeptCardProps) {
  return (
    <div style={{ ...neuronCardStyle(), padding: 12, borderRadius: 10, cursor: "pointer", display: "flex", alignItems: "center", justifyContent: "space-between", transition: "all 0.2s ease" }} onMouseEnter={(e) => { e.currentTarget.style.borderColor = NEURON_COLORS.borderActive; e.currentTarget.style.background = "rgba(56,189,248,0.05)"; }} onMouseLeave={(e) => { e.currentTarget.style.borderColor = NEURON_COLORS.borderMuted; e.currentTarget.style.background = "transparent"; }} onClick={onClick}>
      <div>
        <div style={{ fontSize: 11, fontWeight: 600, color: NEURON_COLORS.textPrimary, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{dept.name}</div>
        <div style={{ fontSize: 9, color: NEURON_COLORS.textSecondary }}>{dept.name} • Floor {dept.floor_number}</div>
      </div>
      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <span style={{ fontSize: 10, fontWeight: 600, color: activeCount > 0 ? NEURON_COLORS.emerald : NEURON_COLORS.textMuted }}>{activeCount} active</span>
        <span style={{ fontSize: 10, color: NEURON_COLORS.textMuted }}>{empCount} employees</span>
      </div>
    </div>
  );
}

interface ApprovalItemProps { title: string; employee: string; reason: string; onApprove: () => void; onReject: () => void; }
function ApprovalItem({ title, employee, reason, onApprove, onReject }: ApprovalItemProps) {
  return (
    <div style={{ ...neuronCardStyle(), padding: 12, borderRadius: 8, display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 8 }}>
      <div style={{ flex: 1, minWidth: 0 }}>
        <div style={{ fontSize: 11, fontWeight: 600, color: NEURON_COLORS.textPrimary, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{title}</div>
        <div style={{ fontSize: 9, color: NEURON_COLORS.textSecondary, marginTop: 1 }}>Requested by {employee} • {reason}</div>
      </div>
      <div style={{ display: "flex", gap: 6 }}>
        <button type="button" onClick={onApprove} style={{ padding: "6px 10px", borderRadius: 6, border: `1px solid ${NEURON_COLORS.emerald}`, background: "rgba(52,211,153,0.10)", color: NEURON_COLORS.emerald, fontSize: 10, fontWeight: 600, cursor: "pointer" }}>Approve</button>
        <button type="button" onClick={onReject} style={{ padding: "6px 10px", borderRadius: 6, border: `1px solid ${NEURON_COLORS.rose}`, background: "rgba(251,113,133,0.10)", color: NEURON_COLORS.rose, fontSize: 10, fontWeight: 600, cursor: "pointer" }}>Reject</button>
      </div>
    </div>
  );
}
export function ExecutiveCommandPage() {
  const [dashboard, setDashboard] = useState<CompanyDashboard | null>(null);
  const [employees, setEmployees] = useState<CompanyEmployee[]>([]);
  const [projects, setProjects] = useState<CompanyProject[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [commandInput, setCommandInput] = useState("");
  const [commandHistory, setCommandHistory] = useState<Array<{ text: string; status: "pending" | "done" | "error"; result?: string }>>([]);
  const [pendingApprovals, setPendingApprovals] = useState<Array<{ id: string; title: string; employee: string; reason: string }>>([]);
  const [decisionLoading, setDecisionLoading] = useState<Set<string>>(new Set());
  const [blockedTasks, setBlockedTasks] = useState<Array<{ id: string; title: string; employee: string; reason: string }>>([]);

  const load = useCallback(async () => {
    try {
      const [dash, emps, projs, collApprovals] = await Promise.all([
        fetchCompanyDashboard(),
        fetchCompanyEmployees({ limit: 120 }),
        fetchCompanyProjects(20),
        fetchCollectiveApprovals().catch(() => ({ approvals: [] })),
      ]);
      setDashboard(dash);
      setEmployees(emps);
      setProjects(projs);
      const collective: Map<string, { id: string; title: string; employee: string; reason: string }> = new Map();
      (collApprovals.approvals || []).forEach((a) => {
        collective.set(a.id, {
          id: a.id,
          title: a.objective_id || a.id,
          employee: 'System',
          reason: 'Collective approval pending',
        });
      });
      const approvals: Array<{ id: string; title: string; employee: string; reason: string }> = [];
      const blocked: Array<{ id: string; title: string; employee: string; reason: string }> = [];
      (emps || []).forEach((e) => {
        if (e.status === "blocked" && e.current_task_id) {
          blocked.push({ id: e.current_task_id, title: `Task ${e.current_task_id}`, employee: e.name, reason: e.status });
        }
        if (e.status === "waiting") {
          const existing = collective.get(e.id);
          if (existing) {
            approvals.push(existing);
            collective.delete(e.id);
          } else {
            approvals.push({ id: e.id, title: `Task ${e.current_task_id || "pending"}`, employee: e.name, reason: "Awaiting approval" });
          }
        }
      });
      // Add any remaining collective approvals not matched to employees
      collective.forEach((a) => {
        approvals.push(a);
      });
      setPendingApprovals(approvals);
      setBlockedTasks(blocked);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard");
    }
  }, []);

  useEffect(() => { void load(); }, [load]);

  const depts = useMemo(() => {
    const map = new Map<string, { empCount: number; activeCount: number }>();
    (employees || []).forEach((e) => {
      const existing = map.get(e.department_id) || { empCount: 0, activeCount: 0 };
      existing.empCount += 1;
      if (e.status === "executing" || e.status === "verifying" || e.status === "reviewing") {
        existing.activeCount += 1;
      }
      map.set(e.department_id, existing);
    });
    return (dashboard?.departments || []).map((d) => ({ ...d, empCount: map.get(d.id)?.empCount ?? 0, activeCount: map.get(d.id)?.activeCount ?? 0 }));
  }, [dashboard, employees]);

  const handleCommand = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!commandInput.trim()) return;
    const text = commandInput.trim();
    setCommandInput("");
    setCommandHistory((prev) => [...prev, { text, status: "pending" }]);
    try {
      const result = await dispatchCompanyObjective(text, `Command: ${text}`, true, { auto_learn: true });
      setCommandHistory((prev) => prev.map((h) => h.text === text ? { ...h, status: "done", result: JSON.stringify(result).slice(0, 200) } : h));
      void load();
    } catch (err) {
      setCommandHistory((prev) => prev.map((h) => h.text === text ? { ...h, status: "error", result: err instanceof Error ? err.message : String(err) } : h));
    }
  };

  const handleApprove = async (approvalId: string) => {
    if (decisionLoading.has(approvalId)) return;
    setDecisionLoading((prev) => new Set([...prev, approvalId]));
    try {
      await decideCollectiveApproval(approvalId, true);
      setPendingApprovals((prev) => prev.filter((a) => a.id !== approvalId));
      void load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Approval failed");
    } finally {
      setDecisionLoading((prev) => {
        const next = new Set(prev);
        next.delete(approvalId);
        return next;
      });
    }
  };

  const handleReject = async (approvalId: string) => {
    if (decisionLoading.has(approvalId)) return;
    setDecisionLoading((prev) => new Set([...prev, approvalId]));
    try {
      await decideCollectiveApproval(approvalId, false);
      setPendingApprovals((prev) => prev.filter((a) => a.id !== approvalId));
      void load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Rejection failed");
    } finally {
      setDecisionLoading((prev) => {
        const next = new Set(prev);
        next.delete(approvalId);
        return next;
      });
    }
  };

  const deptCount = dashboard?.departments?.length || 0;
  const empTotal = dashboard?.employees.total || employees.length;
  const empActive = dashboard?.employees.active || 0;
  const empBlocked = dashboard?.employees.blocked || 0;
  const projTotal = dashboard?.projects_total || projects.length;
  const tasks = dashboard?.tasks;
  const tasksCompleted = tasks?.completed || 0;

  return (
    <div style={{ ...neuronGlassStyle({ background: `rgba(7, 9, 15, 0.72)` }), padding: 24, zIndex: 45, pointerEvents: "auto", fontFamily: "-apple-system, BlinkMacSystemFont, SF Pro Text, Inter, Segoe UI, sans-serif", overflow: "auto" }}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 24 }}>
          <div style={{ fontSize: 20, fontWeight: 700, letterSpacing: -0.5, color: NEURON_COLORS.textPrimary }}>Executive Command Chamber</div>
          <div style={{ fontSize: 11, color: NEURON_COLORS.textSecondary, marginTop: 2 }}>NEURON TITAN X — Organizational Command Center</div>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <button type="button" onClick={() => void load()} style={{ ...neuronCardStyle(), padding: "8px 12px", display: "flex", alignItems: "center", gap: 6, cursor: "pointer", fontSize: 11, fontWeight: 600, color: NEURON_COLORS.cyan, border: `1px solid ${NEURON_COLORS.borderGlass}` }}>
            <RefreshCw size={14} strokeWidth={2} />
            Refresh
          </button>
        </div>

      {error && <div style={{ padding: 12, borderRadius: 8, border: `1px solid ${NEURON_COLORS.rose}33`, background: "rgba(251,113,133,0.08)", color: NEURON_COLORS.rose, fontSize: 11 }}>{error}</div>}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 12, marginBottom: 20 }}>
        <MetricCard label="Total Employees" value={empTotal} accent={NEURON_COLORS.cyan} sub={`${empActive} active • ${empBlocked} blocked`} icon={Users} />
        <MetricCard label="Departments" value={deptCount} accent={NEURON_COLORS.violet} sub="12 specialized floors" icon={Briefcase} />
        <MetricCard label="Active Projects" value={projTotal} accent={NEURON_COLORS.emerald} sub={`${tasksCompleted} completed`} icon={Clock} />
        <MetricCard label="Pending Approvals" value={pendingApprovals.length} accent={pendingApprovals.length > 0 ? NEURON_COLORS.amber : NEURON_COLORS.emerald} sub={`${blockedTasks.length} blocked`} icon={AlertCircle} />
      </div>
      <div style={{ marginBottom: 20 }}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
          <div style={{ fontSize: 11, fontWeight: 600, textTransform: "uppercase", letterSpacing: 0.08, color: NEURON_COLORS.textMuted }}>Department Activity</div>
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))", gap: 10 }}>
          {depts.map((d) => (
            <DeptCard key={d.id} dept={d} empCount={d.empCount} activeCount={d.activeCount} onClick={() => {}} />
          ))}
        </div>
      </div>
      <div style={{ marginBottom: 20 }}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
          <div style={{ fontSize: 11, fontWeight: 600, textTransform: "uppercase", letterSpacing: 0.08, color: NEURON_COLORS.textMuted }}>Active Projects</div>
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          {(projects || []).slice(0, 6).map((p) => (
            <div key={p.id} style={{ ...neuronCardStyle(), padding: 12, display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10 }}>
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ fontSize: 11.5, fontWeight: 600, color: NEURON_COLORS.textPrimary, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{p.title}</div>
                <div style={{ fontSize: 9.5, color: NEURON_COLORS.textSecondary, marginTop: 2 }}>{p.objective.slice(0, 80)}{p.objective.length > 80 ? "…" : ""}</div>
              </div>
              <div style={{ fontSize: 10, fontWeight: 600, color: p.status === "completed" ? NEURON_COLORS.emerald : p.status === "failed" ? NEURON_COLORS.rose : NEURON_COLORS.cyan, padding: "4px 8px", borderRadius: 6, background: p.status === "completed" ? "rgba(52,211,153,0.10)" : p.status === "failed" ? "rgba(251,113,133,0.10)" : "rgba(56,189,248,0.10)", border: `1px solid ${p.status === "completed" ? NEURON_COLORS.emerald : p.status === "failed" ? NEURON_COLORS.rose : NEURON_COLORS.cyan}33` }}>{p.status}</div>
            </div>
          ))}
          {(projects || []).length === 0 && (
            <div style={{ ...neuronCardStyle(), padding: 20, textAlign: "center", color: NEURON_COLORS.textMuted, fontSize: 11 }}>No active projects.</div>
          )}
        </div>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginBottom: 20 }}>
        <div style={{ ...neuronCardStyle(), padding: 16, borderRadius: 10 }}>
          <div style={{ fontSize: 11, fontWeight: 600, textTransform: "uppercase", letterSpacing: 0.08, color: NEURON_COLORS.textMuted, marginBottom: 12 }}>Pending Approvals</div>
          {pendingApprovals.length === 0 ? (
            <div style={{ fontSize: 11, color: NEURON_COLORS.textMuted, textAlign: "center", padding: "20px 0" }}>No pending approvals.</div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {pendingApprovals.map((a) => (
                <ApprovalItem key={a.id} title={a.title} employee={a.employee} reason={a.reason} onApprove={() => handleApprove(a.id)} onReject={() => handleReject(a.id)} />
              ))}
            </div>
          )}
        </div>
        <div style={{ ...neuronCardStyle(), padding: 16, borderRadius: 10 }}>
          <div style={{ fontSize: 11, fontWeight: 600, textTransform: "uppercase", letterSpacing: 0.08, color: NEURON_COLORS.textMuted, marginBottom: 12 }}>Blocked Tasks</div>
          {blockedTasks.length === 0 ? (
            <div style={{ fontSize: 11, color: NEURON_COLORS.textMuted, textAlign: "center", padding: "20px 0" }}>No blocked tasks.</div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {blockedTasks.map((t) => (
                <div key={t.id} style={{ ...neuronCardStyle(), padding: 10, fontSize: 10.5 }}>
                  <div style={{ fontWeight: 600, color: NEURON_COLORS.textPrimary, marginBottom: 2 }}>{t.title}</div>
                  <div style={{ color: NEURON_COLORS.textSecondary }}>{t.employee} — {t.reason}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
      <div style={{ ...neuronCardStyle(), padding: 20, borderRadius: 12, border: `1px solid ${NEURON_COLORS.borderGlass}` }}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 16 }}>
          <div style={{ fontSize: 11, fontWeight: 600, textTransform: "uppercase", letterSpacing: 0.08, color: NEURON_COLORS.textMuted }}>Universal Commander</div>
          <div style={{ fontSize: 9, color: NEURON_COLORS.textMuted }}>Natural-language task dispatch</div>
        </div>
        <form onSubmit={handleCommand} style={{ display: "flex", gap: 8, marginBottom: 16 }}>
          <input type="text" value={commandInput} onChange={(e) => setCommandInput(e.target.value)} placeholder="e.g., Build a new e-commerce platform…" style={{ flex: 1, ...neuronCardStyle(), padding: "10px 12px", fontSize: 11, color: NEURON_COLORS.textPrimary, border: `1px solid ${NEURON_COLORS.borderGlass}`, outline: "none" }} />
          <button type="submit" disabled={!commandInput.trim()} style={{ ...neuronCardStyle(), padding: "10px 16px", cursor: commandInput.trim() ? "pointer" : "not-allowed", fontSize: 11, fontWeight: 600, color: NEURON_COLORS.textPrimary, background: commandInput.trim() ? `rgba(56,189,248,0.10)` : "rgba(100,116,139,0.08)", border: commandInput.trim() ? `1px solid ${NEURON_COLORS.cyan}` : `1px solid ${NEURON_COLORS.borderMuted}` }}>
            <Send size={14} strokeWidth={2} />
          </button>
        </form>
        <div style={{ display: "flex", flexDirection: "column", gap: 6, maxHeight: 200, overflowY: "auto" }}>
          {commandHistory.length === 0 ? (
            <div style={{ fontSize: 10, color: NEURON_COLORS.textMuted, textAlign: "center", padding: "20px 0" }}>No commands yet. Type a request above.</div>
          ) : (
            commandHistory.map((h, i) => (
              <div key={i} style={{ ...neuronCardStyle(), padding: 10, fontSize: 10.5, borderLeft: `3px solid ${h.status === "done" ? NEURON_COLORS.emerald : h.status === "error" ? NEURON_COLORS.rose : NEURON_COLORS.cyan}` }}>
                <div style={{ fontWeight: 600, color: NEURON_COLORS.textPrimary, marginBottom: 2 }}>{h.text}</div>
                <div style={{ fontSize: 9, color: NEURON_COLORS.textSecondary, marginBottom: 4 }}>{h.status === "done" ? "✓ Completed" : h.status === "error" ? "✗ Failed" : "⏳ Pending"}</div>
                {h.result && (
                  <div style={{ fontSize: 9, color: NEURON_COLORS.textMuted, whiteSpace: "pre-wrap", maxHeight: 60, overflow: "hidden" }}>{h.result}</div>
                )}
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}