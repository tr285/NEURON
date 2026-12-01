import { useState } from "react";
import {
  Activity,
  ChevronDown,
  ChevronUp,
  ClipboardList,
  MessageSquare,
  Monitor,
  Users,
  Volume2,
  Workflow,
} from "lucide-react";
import { fetchOrionManagerReport } from "../../lib/api";
import type {
  CollectiveObjectiveDetail,
  OrionManagerReport,
  WorldAgent,
  WorldMessage,
  WorkstationSession,
} from "../../lib/types";

interface BottomActivityDockProps {
  agents: WorldAgent[];
  messages: WorldMessage[];
  events: Array<{ id: string; event_type: string; summary: string }>;
  workstations: WorkstationSession[];
  latestObjective: CollectiveObjectiveDetail | null;
}

type DockTab =
  | "activity"
  | "team"
  | "comms"
  | "workstations"
  | "timeline"
  | "manager";

export function BottomActivityDock({
  agents,
  messages,
  events,
  workstations,
  latestObjective,
}: BottomActivityDockProps) {
  const [expanded, setExpanded] = useState(false);
  const [tab, setTab] = useState<DockTab>("team");
  const [managerReport, setManagerReport] = useState<OrionManagerReport | null>(null);
  const [loadingReport, setLoadingReport] = useState(false);

  const handleAskOrion = async (speak: boolean) => {
    setLoadingReport(true);
    try {
      const rep = await fetchOrionManagerReport(
        "ORION, give me the current laboratory status report.",
        speak
      );
      setManagerReport(rep);
    } finally {
      setLoadingReport(false);
    }
  };

  const tabs: Array<{ id: DockTab; label: string; icon: React.ComponentType<{ className?: string }> }> = [
    { id: "activity", label: "Live Activity", icon: Activity },
    { id: "team", label: "Team Status", icon: Users },
    { id: "comms", label: "Communications", icon: MessageSquare },
    { id: "workstations", label: "Workstations", icon: Monitor },
    { id: "timeline", label: "Execution Timeline", icon: Workflow },
    { id: "manager", label: "Manager Report", icon: ClipboardList },
  ];

  return (
    <div className="z-10 border-t border-zinc-800/80 bg-obsidian-900/95 backdrop-blur">
      {/* Compact Tab Bar */}
      <div className="flex items-center justify-between px-3 py-1.5 text-[11px]">
        <div className="flex flex-wrap items-center gap-1">
          {tabs.map((t) => {
            const Icon = t.icon;
            const active = expanded && tab === t.id;
            return (
              <button
                key={t.id}
                type="button"
                onClick={() => {
                  if (expanded && tab === t.id) {
                    setExpanded(false);
                  } else {
                    setTab(t.id);
                    setExpanded(true);
                  }
                }}
                className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 transition ${
                  active
                    ? "bg-cyan-500/20 text-cyan-200 border border-cyan-500/40"
                    : "text-zinc-400 hover:bg-zinc-800/70 hover:text-zinc-200"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                <span>{t.label}</span>
              </button>
            );
          })}
        </div>
        <button
          type="button"
          onClick={() => setExpanded((e) => !e)}
          className="inline-flex items-center gap-1 rounded px-2 py-1 text-[10px] text-zinc-400 hover:text-zinc-200"
        >
          {expanded ? (
            <>
              <ChevronDown className="h-3.5 w-3.5" /> Collapse
            </>
          ) : (
            <>
              <ChevronUp className="h-3.5 w-3.5" /> Expand Dock
            </>
          )}
        </button>
      </div>

      {/* Expandable Dock Content */}
      {expanded && (
        <div className="h-44 overflow-y-auto border-t border-zinc-800/80 bg-obsidian-950/90 px-4 py-3 text-xs">
          {tab === "activity" && (
            <div className="space-y-1.5">
              {events.length === 0 ? (
                <p className="text-zinc-500">No recent laboratory events recorded.</p>
              ) : (
                events.slice(0, 12).map((ev) => (
                  <div key={ev.id} className="flex items-center justify-between rounded border border-zinc-800/80 bg-obsidian-900/70 px-2.5 py-1.5">
                    <span className="text-zinc-200">{ev.summary}</span>
                    <span className="font-mono text-[10px] text-cyan-300">{ev.event_type}</span>
                  </div>
                ))
              )}
            </div>
          )}

          {tab === "team" && (
            <div className="grid grid-cols-2 gap-2 md:grid-cols-3">
              {agents.map((ag) => (
                <div key={ag.id} className="rounded border border-zinc-800/80 bg-obsidian-900/70 p-2">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold" style={{ color: ag.avatar_color }}>
                      {ag.name} · {ag.role}
                    </span>
                    <span className="font-mono text-[10px] text-zinc-300">{ag.state}</span>
                  </div>
                  <div className="mt-0.5 truncate text-[10px] text-zinc-400">{ag.status_message}</div>
                </div>
              ))}
            </div>
          )}

          {tab === "comms" && (
            <div className="space-y-1.5">
              {messages.slice(0, 10).map((m) => (
                <div key={m.id} className="rounded border border-zinc-800/80 bg-obsidian-900/70 px-2.5 py-1.5">
                  <span className="font-semibold text-cyan-300">
                    {m.sender_id.replace("agent-", "").toUpperCase()}
                  </span>{" "}
                  →{" "}
                  <span className="text-zinc-400">
                    {m.receiver_id ? m.receiver_id.replace("agent-", "").toUpperCase() : "ALL"}:
                  </span>{" "}
                  <span className="text-zinc-200">{m.message_content}</span>
                </div>
              ))}
            </div>
          )}

          {tab === "workstations" && (
            <div className="grid grid-cols-1 gap-2 md:grid-cols-3">
              {workstations.map((w) => (
                <div key={w.agent_id} className="rounded border border-zinc-800/80 bg-obsidian-900/70 p-2">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-cyan-300">{w.agent_name} Desk</span>
                    <span className="font-mono text-[10px] text-emerald-300">{w.task_status}</span>
                  </div>
                  <div className="mt-0.5 truncate text-[11px] text-zinc-200">{w.current_task}</div>
                  <div className="truncate text-[10px] text-zinc-400">{w.active_operation}</div>
                </div>
              ))}
            </div>
          )}

          {tab === "timeline" && (
            <div className="space-y-1.5">
              {!latestObjective ? (
                <p className="text-zinc-500">No collective objective executed yet. Dispatch one below or in Director Mode.</p>
              ) : (
                latestObjective.tasks.map((t) => (
                  <div key={t.id} className="flex items-center justify-between rounded border border-zinc-800/80 bg-obsidian-900/70 px-2.5 py-1.5">
                    <span className="text-zinc-200">{t.title}</span>
                    <span className="font-mono text-[10px] text-cyan-300">
                      {t.assigned_agent_id.replace("agent-", "").toUpperCase()} • {t.status}
                    </span>
                  </div>
                ))
              )}
            </div>
          )}

          {tab === "manager" && (
            <div className="space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  disabled={loadingReport}
                  onClick={() => void handleAskOrion(false)}
                  className="rounded bg-cyan-500 px-3 py-1 text-[11px] font-semibold text-obsidian-950 hover:bg-cyan-400 disabled:opacity-50"
                >
                  {loadingReport ? "Generating..." : "Ask ORION for Status Report"}
                </button>
                <button
                  type="button"
                  disabled={loadingReport}
                  onClick={() => void handleAskOrion(true)}
                  className="inline-flex items-center gap-1 rounded border border-cyan-500/40 bg-cyan-500/10 px-3 py-1 text-[11px] text-cyan-200 hover:bg-cyan-500/20"
                >
                  <Volume2 className="h-3.5 w-3.5" /> Speak Status Report
                </button>
              </div>
              {managerReport && (
                <div className="rounded border border-cyan-500/30 bg-cyan-500/5 p-2.5 text-[11px] text-zinc-200">
                  <div className="font-semibold text-cyan-300">
                    ORION Summary ({managerReport.generated_at})
                  </div>
                  <p className="mt-1">{managerReport.spoken_summary}</p>
                  <div className="mt-1 font-mono text-[10px] text-zinc-400">
                    Completed: {managerReport.counts.completed_tasks} • Active: {managerReport.counts.active_tasks} • Blocked:{" "}
                    {managerReport.counts.blocked_tasks} • Review: {managerReport.review_decision}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
