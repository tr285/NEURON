import { useCallback, useEffect, useState } from "react";
import { Building2, Crown, MessageSquare, Play, RefreshCw, Users, Volume2 } from "lucide-react";
import {
  createAndRunOrgMeeting,
  fetchOrgMeetingDetail,
  fetchOrganizationOverview,
  requestYashManagerReport,
  triggerEmployeeAction,
} from "../lib/api";
import type { OrgEmployee, OrgMeeting, OrgOverviewResponse } from "../lib/types";

type FilterKey =
  | "all"
  | "human"
  | "ai_agent"
  | "Executive"
  | "Management"
  | "Development"
  | "Analysis"
  | "Recruitment";

const FILTERS: Array<{ key: FilterKey; label: string }> = [
  { key: "all", label: "All Employees" },
  { key: "human", label: "Human Employees" },
  { key: "ai_agent", label: "AI Agents" },
  { key: "Management", label: "Management" },
  { key: "Development", label: "Development" },
  { key: "Analysis", label: "Analysis" },
  { key: "Recruitment", label: "Recruitment" },
  { key: "Executive", label: "Executive" },
];

export function OrganizationPage() {
  const [filter, setFilter] = useState<FilterKey>("all");
  const [data, setData] = useState<OrgOverviewResponse | null>(null);
  const [selectedMeeting, setSelectedMeeting] = useState<OrgMeeting | null>(null);
  const [reportText, setReportText] = useState<string>("");
  const [speakTts, setSpeakTts] = useState(false);
  const [meetingTitle, setMeetingTitle] = useState("Operations & Technical Sync");
  const [meetingType, setMeetingType] = useState<"operations" | "executive" | "technical" | "recruitment">("operations");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async (f: FilterKey = filter) => {
    const params: { employee_type?: string; department?: string } = {};
    if (f === "human" || f === "ai_agent") params.employee_type = f;
    else if (f !== "all") params.department = f;
    const res = await fetchOrganizationOverview(params);
    setData(res);
    if (res.executive_reports[0] && !reportText) {
      setReportText(res.executive_reports[0].report_text);
    }
  }, [filter, reportText]);

  useEffect(() => {
    void load(filter);
  }, [filter, load]);

  const handleAction = async (emp: OrgEmployee, action: "work" | "idle" | "complete" | "review") => {
    setBusy(true);
    try {
      await triggerEmployeeAction(emp.id, { action });
      await load(filter);
    } finally {
      setBusy(false);
    }
  };

  const handleManagerReport = async () => {
    setBusy(true);
    try {
      const rep = await requestYashManagerReport("Yash, give me the organization status.", speakTts);
      setReportText(rep.report_text);
      await load(filter);
    } finally {
      setBusy(false);
    }
  };

  const handleRunMeeting = async () => {
    setBusy(true);
    try {
      const mtg = await createAndRunOrgMeeting({
        title: meetingTitle,
        meeting_type: meetingType,
        called_by_id: meetingType === "executive" ? "emp-tukaram" : "emp-yash",
        participant_ids: ["emp-tukaram", "emp-yash", "emp-vaishu", "emp-shrushti", "emp-harshal", "agent-orion"],
        agenda: "Review engineering progress, analytics metrics, recruitment pipeline, and approvals.",
      });
      setSelectedMeeting(mtg);
      await load(filter);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5 p-6 text-zinc-100">
      {/* Header & Counts */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/30">
            <Building2 className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-base font-semibold">NEURON Digital Organization</h2>
            <p className="text-xs text-zinc-400">
              {data ? `${data.counts.humans} Human Leadership & Team · ${data.counts.ai_agents} AI Agents · ${data.counts.total} Shown` : "Loading organization..."}
            </p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {FILTERS.map((f) => (
            <button
              key={f.key}
              type="button"
              onClick={() => setFilter(f.key)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                filter === f.key
                  ? "bg-cyan-500/20 text-cyan-300 ring-1 ring-cyan-500/40"
                  : "border border-zinc-800 bg-obsidian-950 text-zinc-400 hover:text-zinc-200"
              }`}
            >
              {f.label}
            </button>
          ))}
          <button
            type="button"
            onClick={() => void load(filter)}
            className="rounded-lg border border-zinc-800 bg-obsidian-950 p-1.5 text-zinc-400 hover:text-cyan-300"
            title="Refresh"
          >
            <RefreshCw className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* Organization Grid (Human vs AI Distinct) */}
      <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
        {(data?.employees ?? []).map((emp) => {
          const isHuman = emp.employee_type === "human";
          const isCeo = emp.name === "TUKARAM";
          return (
            <div
              key={emp.id}
              className={`rounded-xl border p-4 transition ${
                isCeo
                  ? "border-amber-500/40 bg-amber-950/15"
                  : isHuman
                  ? "border-emerald-500/25 bg-obsidian-900/75"
                  : "border-cyan-500/20 bg-obsidian-950/80"
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    {isCeo && <Crown className="h-4 w-4 text-amber-400" />}
                    <span className="text-sm font-semibold text-white">{emp.name}</span>
                    <span
                      className={`rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase ${
                        isHuman ? "bg-emerald-500/15 text-emerald-300" : "bg-cyan-500/15 text-cyan-300"
                      }`}
                    >
                      {isHuman ? "Human" : "AI Agent"}
                    </span>
                  </div>
                  <div className="mt-0.5 text-xs text-zinc-400">
                    {emp.role} · <span className="text-zinc-300">{emp.department}</span>
                  </div>
                </div>
                <span className="rounded bg-zinc-800 px-2 py-0.5 text-[10px] text-zinc-300">
                  {emp.world_state ?? emp.availability}
                </span>
              </div>

              <div className="mt-2.5 space-y-1 text-xs text-zinc-400">
                <div>Reports to: <span className="text-zinc-200">{emp.reports_to_name ?? "Board / Founder"}</span></div>
                <div>Workstation: <span className="font-mono text-[11px] text-zinc-300">{emp.workstation_location_id}</span></div>
                <div className="truncate text-zinc-300">Activity: {emp.current_activity}</div>
              </div>

              {isHuman && (
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {(["work", "review", "complete", "idle"] as const).map((act) => (
                    <button
                      key={act}
                      type="button"
                      disabled={busy}
                      onClick={() => void handleAction(emp, act)}
                      className="rounded border border-zinc-700/80 bg-obsidian-950 px-2 py-1 text-[11px] capitalize text-zinc-300 hover:border-cyan-500/50 hover:text-cyan-300 disabled:opacity-50"
                    >
                      {act}
                    </button>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Executive Report (TUKARAM <- YASH) & Meetings */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="rounded-xl border border-amber-500/30 bg-obsidian-900/75 p-4">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Crown className="h-4 w-4 text-amber-400" />
              <h3 className="text-sm font-semibold">CEO Executive Briefing (TUKARAM ← YASH)</h3>
            </div>
            <label className="flex items-center gap-1.5 text-xs text-zinc-400">
              <input
                type="checkbox"
                checked={speakTts}
                onChange={(e) => setSpeakTts(e.target.checked)}
                className="rounded border-zinc-700"
              />
              <Volume2 className="h-3.5 w-3.5" /> TTS
            </label>
          </div>
          <p className="mt-1 text-xs text-zinc-400">
            Prompt: &ldquo;Yash, give me the organization status.&rdquo;
          </p>
          <button
            type="button"
            disabled={busy}
            onClick={() => void handleManagerReport()}
            className="mt-3 inline-flex items-center gap-1.5 rounded-lg bg-amber-500/20 px-3 py-1.5 text-xs font-medium text-amber-200 ring-1 ring-amber-500/40 hover:bg-amber-500/30 disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" /> Request Organization Status from YASH
          </button>
          <pre className="mt-3 max-h-56 overflow-auto whitespace-pre-wrap rounded-lg border border-zinc-800 bg-obsidian-950 p-3 font-mono text-[11px] text-zinc-200">
            {reportText || "Click above to generate a live grounded status report from YASH."}
          </pre>
        </div>

        {/* Meetings & Collaboration */}
        <div className="rounded-xl border border-zinc-800 bg-obsidian-900/75 p-4">
          <div className="flex items-center gap-2">
            <Users className="h-4 w-4 text-cyan-400" />
            <h3 className="text-sm font-semibold">Operations & Executive Meetings</h3>
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            <input
              value={meetingTitle}
              onChange={(e) => setMeetingTitle(e.target.value)}
              className="min-w-[180px] flex-1 rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-1.5 text-xs text-zinc-100"
              placeholder="Meeting title"
            />
            <select
              value={meetingType}
              onChange={(e) => setMeetingType(e.target.value as "operations" | "executive" | "technical" | "recruitment")}
              className="rounded-lg border border-zinc-800 bg-obsidian-950 px-2.5 py-1.5 text-xs text-zinc-200"
            >
              <option value="operations">Operations (YASH)</option>
              <option value="executive">Executive (TUKARAM)</option>
              <option value="technical">Technical</option>
              <option value="recruitment">Recruitment</option>
            </select>
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleRunMeeting()}
              className="rounded-lg bg-cyan-500/20 px-3 py-1.5 text-xs font-medium text-cyan-200 ring-1 ring-cyan-500/40 hover:bg-cyan-500/30 disabled:opacity-50"
            >
              Call & Run Meeting
            </button>
          </div>

          <div className="mt-3 space-y-2">
            {(data?.meetings ?? []).slice(0, 3).map((m) => (
              <button
                key={m.id}
                type="button"
                onClick={() => void fetchOrgMeetingDetail(m.id).then(setSelectedMeeting)}
                className="flex w-full items-center justify-between rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-2 text-left text-xs hover:border-cyan-500/40"
              >
                <div>
                  <div className="font-medium text-zinc-200">{m.title}</div>
                  <div className="text-[11px] text-zinc-400">
                    {m.meeting_type} · called by {m.called_by_name ?? m.called_by_id} · {m.status}
                  </div>
                </div>
                <MessageSquare className="h-3.5 w-3.5 text-zinc-500" />
              </button>
            ))}
          </div>

          {selectedMeeting?.messages && (
            <div className="mt-3 max-h-48 space-y-1.5 overflow-auto rounded-lg border border-zinc-800 bg-obsidian-950 p-3 text-xs">
              <div className="font-semibold text-cyan-300">
                Transcript — {selectedMeeting.title} ({selectedMeeting.participants?.length ?? 0} seated)
              </div>
              {selectedMeeting.messages.map((msg) => (
                <div key={msg.id} className="text-zinc-300">
                  <span className="font-semibold text-white">{msg.speaker_name}:</span> {msg.content}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Simulated Recruitment Pipeline (HARSHAL) & Recent Comms */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="rounded-xl border border-zinc-800 bg-obsidian-900/75 p-4">
          <h3 className="text-sm font-semibold">Recruitment Pipeline (HARSHAL — Simulated Test Data)</h3>
          <div className="mt-2 space-y-2">
            {(data?.recruitment_candidates ?? []).map((c) => (
              <div key={c.id} className="rounded-lg border border-zinc-800 bg-obsidian-950 p-2.5 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-medium text-sky-300">{c.candidate_label}</span>
                  <span className="rounded bg-zinc-800 px-1.5 py-0.5 text-[10px] text-zinc-300">{c.stage}</span>
                </div>
                <div className="mt-1 text-zinc-400">{c.target_role} — {c.feedback_summary}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-zinc-800 bg-obsidian-900/75 p-4">
          <h3 className="text-sm font-semibold">Recent Organization Communications</h3>
          <div className="mt-2 max-h-48 space-y-2 overflow-auto">
            {(data?.recent_communications ?? []).map((cm) => (
              <div key={cm.id} className="rounded-lg border border-zinc-800 bg-obsidian-950 p-2 text-xs">
                <div className="font-medium text-zinc-200">
                  {cm.sender_name ?? "SYSTEM"} → {cm.receiver_name ?? "ALL"}
                </div>
                <div className="mt-0.5 line-clamp-2 text-zinc-400">{cm.message_content}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
