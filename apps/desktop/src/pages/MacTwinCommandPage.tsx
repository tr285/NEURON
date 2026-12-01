import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  CheckCircle2,
  Mic,
  MicOff,
  Pause,
  Play,
  Plus,
  RefreshCw,
  ShieldAlert,
  SkipForward,
  Square,
  Terminal,
  Volume2,
  VolumeX,
  XCircle,
} from "lucide-react";
import {
  controlMacCommand,
  executeComputerControlAction,
  fetchComputerControlStatus,
  fetchMacCommands,
  fetchMacMetadata,
  fetchMacMonitoringStatus,
  fetchVoiceSettings,
  registerMacSource,
  setMacMonitoringState,
  submitMacCommand,
  toggleComputerControl,
  updateMacSourceStatus,
  updateVoiceSettings,
} from "../lib/api";
import type {
  ComputerControlStatus,
  MacCommandItem,
  MacSourceItem,
  VoiceSettings,
} from "../lib/types";

export function MacTwinCommandPage() {
  const [monitoringState, setMonitoringState] = useState("stopped");
  const [sources, setSources] = useState<MacSourceItem[]>([]);
  const [events, setEvents] = useState<Array<{ id: string; event_type: string; summary: string; created_at: string }>>([]);
  const [apps, setApps] = useState<Array<{ name: string; path: string }>>([]);
  const [procs, setProcs] = useState<Array<{ pid: number; cpu_percent: number; mem_percent: number; command: string }>>([]);
  const [commands, setCommands] = useState<MacCommandItem[]>([]);
  const [voice, setVoice] = useState<VoiceSettings | null>(null);
  const [compCtrl, setCompCtrl] = useState<ComputerControlStatus | null>(null);

  const [newSourceName, setNewSourceName] = useState("");
  const [newSourcePath, setNewSourcePath] = useState("");
  const [commandInput, setCommandInput] = useState("");
  const [listening, setListening] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    try {
      const [mon, meta, cmds, voc, cc] = await Promise.all([
        fetchMacMonitoringStatus(),
        fetchMacMetadata(),
        fetchMacCommands(),
        fetchVoiceSettings(),
        fetchComputerControlStatus(),
      ]);
      setMonitoringState(mon.state);
      setSources(mon.sources);
      setEvents(mon.events);
      setApps(meta.applications);
      setProcs(meta.processes);
      setCommands(cmds.commands);
      setVoice(voc);
      setCompCtrl(cc);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load Mac Twin & Command Center");
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleAddSource = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newSourceName.trim() || !newSourcePath.trim()) return;
    try {
      await registerMacSource({
        source_type: "directory",
        name: newSourceName.trim(),
        path_or_identifier: newSourcePath.trim(),
      });
      setNewSourceName("");
      setNewSourcePath("");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to register Mac source");
    }
  };

  const handleSubmitCommand = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!commandInput.trim()) return;
    try {
      await submitMacCommand(commandInput.trim(), true);
      setCommandInput("");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Command failed");
    }
  };

  const handlePushToTalk = () => {
    const SpeechRec =
      (window as unknown as { SpeechRecognition?: new () => unknown; webkitSpeechRecognition?: new () => unknown })
        .SpeechRecognition ||
      (window as unknown as { webkitSpeechRecognition?: new () => unknown }).webkitSpeechRecognition;
    if (!SpeechRec) {
      setError("Web SpeechRecognition is unavailable in this WebView; type commands below.");
      return;
    }
    const rec = new SpeechRec() as {
      lang: string;
      interimResults: boolean;
      onresult: (ev: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
      onerror: () => void;
      onend: () => void;
      start: () => void;
    };
    rec.lang = "en-US";
    rec.interimResults = false;
    setListening(true);
    rec.onresult = (ev) => {
      const transcript = ev.results[0]?.[0]?.transcript ?? "";
      if (transcript) setCommandInput(transcript);
    };
    rec.onerror = () => setListening(false);
    rec.onend = () => setListening(false);
    rec.start();
  };

  return (
    <div className="space-y-5">
      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-2 text-xs text-rose-200">
          {error}
        </div>
      )}

      {/* Mac Command Center + Push-to-Talk Voice */}
      <section className="rounded-xl border border-zinc-800/80 bg-obsidian-900/80 p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h1 className="flex items-center gap-2 text-lg font-semibold text-zinc-100">
              <Terminal className="h-5 w-5 text-cyan-400" />
              Mac Command Center
            </h1>
            <p className="text-xs text-zinc-400">
              Allowlisted, permission-checked natural-language & sequential command pipeline.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handlePushToTalk}
              className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium ${
                listening
                  ? "border-rose-500 bg-rose-500/20 text-rose-200"
                  : "border-zinc-700 bg-obsidian-950 text-zinc-200 hover:border-cyan-400"
              }`}
            >
              {listening ? <Mic className="h-3.5 w-3.5 animate-pulse text-rose-400" /> : <MicOff className="h-3.5 w-3.5 text-zinc-400" />}
              {listening ? "Listening..." : "Push-to-Talk"}
            </button>
            <button
              type="button"
              onClick={() => void loadAll()}
              className="inline-flex items-center gap-1 rounded-lg border border-zinc-800 bg-obsidian-950 px-2.5 py-1.5 text-xs text-zinc-300 hover:border-cyan-500/40"
            >
              <RefreshCw className="h-3.5 w-3.5" /> Refresh
            </button>
          </div>
        </div>

        <form onSubmit={handleSubmitCommand} className="mt-4 flex flex-wrap gap-2">
          <input
            type="text"
            value={commandInput}
            onChange={(e) => setCommandInput(e.target.value)}
            placeholder='e.g. "Show my running applications" or "Find Python files then pause agents"'
            className="min-w-[260px] flex-1 rounded-lg border border-zinc-800 bg-obsidian-950 px-3.5 py-2 text-xs text-zinc-100 placeholder-zinc-500 outline-none focus:border-cyan-500"
          />
          <button
            type="submit"
            disabled={!commandInput.trim()}
            className="rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-obsidian-950 hover:bg-cyan-400 disabled:opacity-50"
          >
            Run Command
          </button>
        </form>

        <div className="mt-4 space-y-2">
          {commands.slice(0, 5).map((cmd) => (
            <div key={cmd.id} className="rounded-lg border border-zinc-800/80 bg-obsidian-950/80 p-3 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-medium text-zinc-100">{cmd.raw_command}</span>
                <div className="flex items-center gap-2">
                  <span className="rounded bg-zinc-900 px-2 py-0.5 font-mono text-[10px] text-cyan-300">
                    {cmd.execution_status} • L{cmd.permission_level}
                  </span>
                  {cmd.requires_approval === 1 && cmd.approval_status === "pending" && (
                    <>
                      <button
                        type="button"
                        onClick={() => void controlMacCommand(cmd.id, "approve").then(() => loadAll())}
                        className="inline-flex items-center gap-1 rounded bg-emerald-500 px-2 py-0.5 text-[10px] font-semibold text-obsidian-950"
                      >
                        <CheckCircle2 className="h-3 w-3" /> Approve
                      </button>
                      <button
                        type="button"
                        onClick={() => void controlMacCommand(cmd.id, "reject").then(() => loadAll())}
                        className="inline-flex items-center gap-1 rounded bg-rose-500/20 px-2 py-0.5 text-[10px] text-rose-200"
                      >
                        <XCircle className="h-3 w-3" /> Reject
                      </button>
                    </>
                  )}
                  {cmd.execution_status === "pending" && (
                    <button
                      type="button"
                      onClick={() => void controlMacCommand(cmd.id, "skip").then(() => loadAll())}
                      className="inline-flex items-center gap-1 rounded border border-zinc-700 px-2 py-0.5 text-[10px] text-zinc-300"
                    >
                      <SkipForward className="h-3 w-3" /> Skip Step
                    </button>
                  )}
                </div>
              </div>
              {cmd.steps.length > 1 && (
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {cmd.steps.map((s) => (
                    <span
                      key={s.index}
                      className={`rounded border px-2 py-0.5 text-[10px] ${
                        s.status === "executed"
                          ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
                          : s.status === "skipped"
                          ? "border-zinc-700 bg-zinc-900 text-zinc-500"
                          : "border-zinc-800 bg-obsidian-900 text-zinc-300"
                      }`}
                    >
                      {s.index + 1}. {s.tool} ({s.status})
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      </section>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {/* Authorized Mac Sources & Opt-In Monitoring */}
        <section className="rounded-xl border border-zinc-800/80 bg-obsidian-900/80 p-4">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-zinc-300">
              <Activity className="h-4 w-4 text-cyan-400" />
              Opt-In Mac Digital Twin ({monitoringState.toUpperCase()})
            </h2>
            <div className="flex items-center gap-1.5 text-[11px]">
              <button
                type="button"
                onClick={() => void setMacMonitoringState("active").then(() => loadAll())}
                className="inline-flex items-center gap-1 rounded border border-emerald-500/40 bg-emerald-500/10 px-2 py-0.5 text-emerald-300"
              >
                <Play className="h-3 w-3" /> Start
              </button>
              <button
                type="button"
                onClick={() => void setMacMonitoringState("paused").then(() => loadAll())}
                className="inline-flex items-center gap-1 rounded border border-amber-500/40 bg-amber-500/10 px-2 py-0.5 text-amber-300"
              >
                <Pause className="h-3 w-3" /> Pause
              </button>
              <button
                type="button"
                onClick={() => void setMacMonitoringState("stopped").then(() => loadAll())}
                className="inline-flex items-center gap-1 rounded border border-zinc-700 px-2 py-0.5 text-zinc-300"
              >
                <Square className="h-3 w-3" /> Stop
              </button>
            </div>
          </div>

          <form onSubmit={handleAddSource} className="mt-3 flex flex-wrap gap-2">
            <input
              type="text"
              value={newSourceName}
              onChange={(e) => setNewSourceName(e.target.value)}
              placeholder="Source name"
              className="w-36 rounded border border-zinc-800 bg-obsidian-950 px-2.5 py-1.5 text-xs text-zinc-100 outline-none"
            />
            <input
              type="text"
              value={newSourcePath}
              onChange={(e) => setNewSourcePath(e.target.value)}
              placeholder="/Users/.../Projects/..."
              className="flex-1 rounded border border-zinc-800 bg-obsidian-950 px-2.5 py-1.5 text-xs text-zinc-100 outline-none"
            />
            <button
              type="submit"
              className="inline-flex items-center gap-1 rounded bg-cyan-500/20 px-3 py-1.5 text-xs text-cyan-200 hover:bg-cyan-500/30"
            >
              <Plus className="h-3.5 w-3.5" /> Authorize
            </button>
          </form>

          <div className="mt-3 max-h-48 space-y-1.5 overflow-y-auto pr-1">
            {sources.map((s) => (
              <div key={s.id} className="flex items-center justify-between rounded border border-zinc-800 bg-obsidian-950/80 px-2.5 py-1.5 text-xs">
                <div>
                  <div className="font-medium text-zinc-200">{s.name}</div>
                  <div className="font-mono text-[10px] text-zinc-500">{s.path_or_identifier}</div>
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="font-mono text-[10px] text-cyan-300">{s.status}</span>
                  {s.status !== "revoked" && (
                    <button
                      type="button"
                      onClick={() => void updateMacSourceStatus(s.id, "revoked").then(() => loadAll())}
                      className="rounded border border-rose-500/40 px-2 py-0.5 text-[10px] text-rose-300"
                    >
                      Revoke
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>

          <div className="mt-3 text-[11px] text-zinc-400">
            Discovered Apps: <strong className="text-zinc-200">{apps.length}</strong> • Sampled Processes:{" "}
            <strong className="text-zinc-200">{procs.length}</strong> • Activity Events:{" "}
            <strong className="text-zinc-200">{events.length}</strong>
          </div>
        </section>

        {/* Voice Layer & GUI Computer Control */}
        <section className="space-y-4">
          <div className="rounded-xl border border-zinc-800/80 bg-obsidian-900/80 p-4">
            <div className="flex items-center justify-between">
              <h2 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-zinc-300">
                {voice?.enabled ? <Volume2 className="h-4 w-4 text-cyan-400" /> : <VolumeX className="h-4 w-4 text-zinc-500" />}
                Agent Voice Layer ({voice?.macos_say_available ? "macOS say" : "Web Speech"})
              </h2>
              <button
                type="button"
                onClick={() => void updateVoiceSettings({ enabled: !(voice?.enabled ?? false) }).then(setVoice)}
                className={`rounded-md border px-3 py-1 text-xs font-medium ${
                  voice?.enabled
                    ? "border-cyan-500 bg-cyan-500/20 text-cyan-200"
                    : "border-zinc-700 bg-obsidian-950 text-zinc-400"
                }`}
              >
                {voice?.enabled ? "Voice ON" : "Voice OFF"}
              </button>
            </div>
            {voice && (
              <div className="mt-3 flex flex-wrap items-center gap-3 text-xs text-zinc-400">
                <span>Speed: {voice.rate_wpm} WPM</span>
                <input
                  type="range"
                  min={120}
                  max={260}
                  value={voice.rate_wpm}
                  onChange={(e) => void updateVoiceSettings({ rate_wpm: Number(e.target.value) }).then(setVoice)}
                  className="w-28 accent-cyan-400"
                />
              </div>
            )}
          </div>

          <div className="rounded-xl border border-zinc-800/80 bg-obsidian-900/80 p-4">
            <div className="flex items-center justify-between">
              <h2 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-zinc-300">
                <ShieldAlert className="h-4 w-4 text-amber-400" />
                GUI Computer Control ({compCtrl?.session.enabled ? "ACTIVE" : "DISABLED"})
              </h2>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => void toggleComputerControl(!(compCtrl?.session.enabled ?? false)).then(setCompCtrl)}
                  className={`rounded-md border px-3 py-1 text-xs font-medium ${
                    compCtrl?.session.enabled
                      ? "border-amber-500 bg-amber-500/20 text-amber-200"
                      : "border-zinc-700 bg-obsidian-950 text-zinc-300"
                  }`}
                >
                  {compCtrl?.session.enabled ? "Disable Control" : "Enable Control"}
                </button>
                {compCtrl?.session.enabled && (
                  <button
                    type="button"
                    onClick={() => void toggleComputerControl(false).then(setCompCtrl)}
                    className="rounded-md bg-rose-500 px-2.5 py-1 text-xs font-semibold text-white"
                  >
                    Stop Immediately
                  </button>
                )}
              </div>
            </div>
            <p className="mt-2 text-[11px] text-zinc-400">
              {compCtrl?.session.guidance ?? "Checking macOS Accessibility permission..."}
            </p>
            {compCtrl?.session.enabled && (
              <button
                type="button"
                onClick={() =>
                  void executeComputerControlAction({
                    action_type: "verify",
                    target_app: "NEURON",
                    target_control: "main_viewport",
                    user_approved: true,
                  }).then(setCompCtrl)
                }
                className="mt-2 rounded border border-cyan-500/40 bg-cyan-500/10 px-3 py-1 text-[11px] text-cyan-200"
              >
                Verify Active UI State (Audited)
              </button>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
