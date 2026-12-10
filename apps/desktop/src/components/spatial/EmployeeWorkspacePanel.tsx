import { Play, Pause, RefreshCw, MessageSquare } from "lucide-react";
import {
  neuronGlassStyle,
  NEURON_COLORS,
  NEURON_LAYOUT,
  neuronCardStyle,
} from "../../lib/neuronTheme";
import {
  deriveEmployeeStatus,
  STATUS_ACCENTS,
  isExecutingStatus,
  type EmployeeStatus,
} from "../../lib/employeeStatus";
import type { CompanyEmployee } from "../../lib/api";

const STATUS_LABEL_MAP: Record<EmployeeStatus, string> = {
  available: "Available",
  assigned: "Assigned",
  analyzing: "Analyzing",
  researching: "Researching",
  planning: "Planning",
  executing: "Executing",
  verifying: "Verifying",
  reviewing: "Reviewing",
  waiting: "Waiting",
  blocked: "Blocked",
  paused: "Paused",
  failed: "Failed",
  offline: "Offline",
};

export function EmployeeWorkspacePanel({
  employee,
  onClose,
  onPauseResume,
  onReassign,
}: EmployeeWorkspacePanelProps) {
  if (!employee) return null;

  const status = deriveEmployeeStatus(
    employee.status,
    employee.current_task_id,
    employee.is_paused,
  );
  const statusLabel = STATUS_LABEL_MAP[status];
  const accent = STATUS_ACCENTS[status];

  const skills = Array.isArray(employee.skills) ? employee.skills : [];
  const tools = Array.isArray(employee.tools_allowlist) ? employee.tools_allowlist : [];

  return (
    <aside
      style={{
        ...neuronGlassStyle(),
        position: "fixed",
        right: 20,
        top: 80,
        width: NEURON_LAYOUT.panelWidth,
        height: "calc(100vh - 100px)",
        maxHeight: "calc(100vh - 100px)",
        display: "flex",
        flexDirection: "column",
        zIndex: 50,
        pointerEvents: "auto",
        fontFamily:
          "-apple-system, BlinkMacSystemFont, SF Pro Text, Inter, Segoe UI, sans-serif",
        overflow: "hidden",
      }}
    >
      <div style={{ ...neuronCardStyle(), padding: 16, borderBottom: `1px solid ${NEURON_COLORS.borderMuted}`, flex: "0 0 auto" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 10 }}>
          <div
            style={{
              width: 32,
              height: 32,
              borderRadius: 8,
              background: `linear-gradient(135deg, #38bdf8, #a78bfa)`,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontWeight: 800,
              fontSize: 14,
              color: "#05070b",
            }}
          >
            {employee.employee_code?.slice(-3) ?? employee.id.slice(-3)}
          </div>
          <div style={{ flex: 1, minWidth: 0 }}>
            <div style={{ fontSize: 14, fontWeight: 700, color: NEURON_COLORS.textPrimary, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
              {employee.name}
            </div>
            <div style={{ fontSize: 11, color: NEURON_COLORS.textSecondary, textTransform: "uppercase", letterSpacing: 0.05 }}>
              {employee.role}
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            style={{
              width: 28,
              height: 28,
              borderRadius: 6,
              border: `1px solid ${NEURON_COLORS.borderMuted}`,
              background: "transparent",
              color: NEURON_COLORS.textSecondary,
              cursor: "pointer",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            ✕
          </button>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 10 }}>
          <div style={{ fontSize: 11, fontWeight: 600, textTransform: "uppercase", letterSpacing: 0.08, color: NEURON_COLORS.textMuted }}>Department</div>
          <span style={{ fontSize: 12, color: NEURON_COLORS.textPrimary }}>{employee.department_name}</span>
          <div style={{ width: 6, height: 6, borderRadius: "50%", background: accent, boxShadow: `0 0 10px ${accent}` }} />
          <div style={{ fontSize: 11, fontWeight: 600, textTransform: "uppercase", letterSpacing: 0.08, color: NEURON_COLORS.textMuted }}>Status</div>
          <span style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 11, fontWeight: 600, color: accent }}>
            <div style={{ width: 8, height: 8, borderRadius: "50%", background: accent, animation: isExecutingStatus(status) ? "pulse 2s infinite" : "none" }} />
            {statusLabel}
          </span>
        </div>
        {employee.current_task_id && (
          <div style={{ marginTop: 8, padding: 8, borderRadius: 6, background: "rgba(56,189,248,0.08)", border: `1px solid ${NEURON_COLORS.borderGlass}`, fontSize: 11, color: NEURON_COLORS.textSecondary }}>
            <span style={{ color: NEURON_COLORS.cyan, fontWeight: 600 }}>Current Task:</span> {employee.current_task_id}
          </div>
        )}
      </div>
      <div style={{ overflowY: "auto", flex: 1, padding: 16 }}>
        <div style={{ marginBottom: 16 }}>
          <div style={{ fontSize: 11, fontWeight: 600, textTransform: "uppercase", letterSpacing: 0.08, color: NEURON_COLORS.textMuted, marginBottom: 8 }}>
            Assigned Model
          </div>
          <div style={{ ...neuronCardStyle(), padding: 10, display: "flex", alignItems: "center", gap: 10 }}>
            <div style={{ width: 30, height: 30, borderRadius: 8, background: "rgba(56,189,248,0.15)", display: "flex", alignItems: "center", justifyContent: "center", color: NEURON_COLORS.cyan, fontSize: 12, fontWeight: 700 }}>
              M
            </div>
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{ fontSize: 12.5, fontWeight: 600, color: NEURON_COLORS.textPrimary }}>
                OpenRouter (Free Tier)
              </div>
              <div style={{ fontSize: 10.5, color: NEURON_COLORS.textMuted }}>
                Primary: specialist routing • Fallback: enabled
              </div>
            </div>
          </div>
        </div>
        <div style={{ marginBottom: 16 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <div style={{ fontSize: 11, fontWeight: 600, textTransform: "uppercase", letterSpacing: 0.08, color: NEURON_COLORS.textMuted }}>Professional Skills</div>
            <span style={{ fontSize: 10, color: NEURON_COLORS.textSecondary }}>{skills.length}</span>
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
            {skills.slice(0, 8).map((skill, idx) => (
              <span
                key={idx}
                style={{
                  fontSize: 10.5,
                  padding: "4px 8px",
                  borderRadius: 6,
                  background: "rgba(56,189,248,0.10)",
                  color: NEURON_COLORS.cyan,
                  border: `1px solid ${NEURON_COLORS.borderGlass}`,
                }}
              >
                {skill}
              </span>
            ))}
            {skills.length > 8 && (
              <span style={{ fontSize: 10, color: NEURON_COLORS.textMuted }}>+{skills.length - 8} more</span>
            )}
          </div>
        </div>
        <div style={{ marginBottom: 16 }}>
          <div style={{ fontSize: 11, fontWeight: 600, textTransform: "uppercase", letterSpacing: 0.08, color: NEURON_COLORS.textMuted, marginBottom: 8 }}>
            Tool Permissions
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
            {tools.slice(0, 8).map((tool, idx) => (
              <span
                key={idx}
                style={{
                  fontSize: 10.5,
                  padding: "4px 8px",
                  borderRadius: 6,
                  background: "rgba(129,140,248,0.10)",
                  color: NEURON_COLORS.indigo,
                  border: `1px solid ${NEURON_COLORS.borderGlass}`,
                }}
              >
                {tool}
              </span>
            ))}
            {tools.length > 8 && (
              <span style={{ fontSize: 10, color: NEURON_COLORS.textMuted }}>+{tools.length - 8} more</span>
            )}
          </div>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10, marginBottom: 16 }}>
          <div style={{ ...neuronCardStyle(), padding: 12 }}>
            <div style={{ fontSize: 10, color: NEURON_COLORS.textMuted, textTransform: "uppercase", letterSpacing: 0.08 }}>Completed</div>
            <div style={{ fontSize: 18, fontWeight: 700, color: NEURON_COLORS.emerald }}>{employee.tasks_completed}</div>
          </div>
          <div style={{ ...neuronCardStyle(), padding: 12 }}>
            <div style={{ fontSize: 10, color: NEURON_COLORS.textMuted, textTransform: "uppercase", letterSpacing: 0.08 }}>Failed</div>
            <div style={{ fontSize: 18, fontWeight: 700, color: NEURON_COLORS.rose }}>{employee.tasks_failed}</div>
          </div>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          {onPauseResume && (
            <button
              type="button"
              onClick={() => onPauseResume(employee)}
              style={{
                ...neuronCardStyle(),
                padding: "10px 12px",
                display: "flex",
                alignItems: "center",
                gap: 8,
                cursor: "pointer",
                fontSize: 12,
                fontWeight: 500,
                color: NEURON_COLORS.textPrimary,
                borderLeft: `3px solid ${accent}`,
              }}
            >
              {status === "paused" ? <Play size={14} strokeWidth={2.5} /> : <Pause size={14} strokeWidth={2.5} />}
              <span style={{ flex: 1 }}>{status === "paused" ? "Resume" : "Pause"}</span>
            </button>
          )}
          {onReassign && (
            <button
              type="button"
              onClick={() => onReassign(employee)}
              style={{
                ...neuronCardStyle(),
                padding: "10px 12px",
                display: "flex",
                alignItems: "center",
                gap: 8,
                cursor: "pointer",
                fontSize: 12,
                fontWeight: 500,
                color: NEURON_COLORS.textPrimary,
                borderLeft: `3px solid ${NEURON_COLORS.violet}`,
              }}
            >
              <RefreshCw size={14} strokeWidth={2.5} />
              <span style={{ flex: 1 }}>Reassign Task</span>
            </button>
          )}
          <button
            type="button"
            onClick={() => {}}
            style={{
              ...neuronCardStyle(),
              padding: "10px 12px",
              display: "flex",
              alignItems: "center",
              gap: 8,
              cursor: "pointer",
              fontSize: 12,
              fontWeight: 500,
              color: NEURON_COLORS.textSecondary,
              opacity: 0.6,
            }}
          >
            <MessageSquare size={14} strokeWidth={2.5} />
            <span style={{ flex: 1 }}>Open Collaboration</span>
          </button>
        </div>
      </div>
    </aside>
  );
}

interface EmployeeWorkspacePanelProps {
  employee: CompanyEmployee | null;
  onClose: () => void;
  onPauseResume?: (emp: CompanyEmployee) => void;
  onReassign?: (emp: CompanyEmployee) => void;
}

