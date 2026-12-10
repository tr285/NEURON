import { useEffect, useState } from "react";
import { Brain, Check, Copy, Maximize2, Pin, Search } from "lucide-react";
import { fetchProjects, prepareTaskContext, searchMemories } from "../lib/api";
import { setFloatingAlwaysOnTop, showMainWindow, toggleFloatingWindow } from "../lib/tauri";
import type { ContextPackage, MemoryItem, ProjectSummary } from "../lib/types";
import { recordDiagnostic } from "../lib/runtime/diagnostics";

export function FloatingWindow() {
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [projectId, setProjectId] = useState("");
  const [input, setInput] = useState("");
  const [alwaysOnTop, setAlwaysOnTop] = useState(true);
  const [pkg, setPkg] = useState<ContextPackage | null>(null);
  const [memories, setMemories] = useState<MemoryItem[]>([]);
  const [copied, setCopied] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    void fetchProjects()
      .then((list) => {
        setProjects(list);
        if (list.length > 0) setProjectId(list[0].id);
      })
      .catch((err) => {
        recordDiagnostic("warn", `Floating window projects fetch failed: ${err instanceof Error ? err.message : "Unknown"}`);
      });
  }, []);

  const handleAskOrContext = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    setBusy(true);
    try {
      const [ctx, mems] = await Promise.all([
        prepareTaskContext({ task: input.trim(), project_id: projectId || null, context_budget: 2500 }),
        searchMemories(input.trim(), projectId || undefined),
      ]);
      setPkg(ctx);
      setMemories(mems.slice(0, 4));
    } finally {
      setBusy(false);
    }
  };

  const handleTogglePin = async () => {
    const next = !alwaysOnTop;
    setAlwaysOnTop(next);
    await setFloatingAlwaysOnTop(next);
  };

  const handleCopy = async () => {
    if (!pkg) return;
    await navigator.clipboard.writeText(JSON.stringify(pkg, null, 2));
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1600);
  };

  return (
    <div className="flex h-screen w-screen flex-col bg-obsidian-950 text-zinc-100">
      <header className="flex items-center justify-between border-b border-zinc-800/80 bg-obsidian-900 px-3 py-2.5">
        <div className="flex items-center gap-2">
          <Brain className="h-4 w-4 text-cyan-400" />
          <span className="text-xs font-semibold tracking-wide">NEURON Quick Brain</span>
        </div>
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => void handleTogglePin()}
            title="Toggle Always-on-Top"
            className={`rounded p-1 ${alwaysOnTop ? "bg-cyan-500/20 text-cyan-300" : "text-zinc-500"}`}
          >
            <Pin className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => void showMainWindow()}
            title="Expand to Full Dashboard"
            className="rounded p-1 text-zinc-400 hover:bg-zinc-800 hover:text-zinc-200"
          >
            <Maximize2 className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => void toggleFloatingWindow()}
            className="rounded px-1.5 py-0.5 text-[10px] text-zinc-400 hover:bg-zinc-800"
          >
            Hide
          </button>
        </div>
      </header>

      <div className="flex-1 space-y-3 overflow-y-auto p-3">
        <select
          value={projectId}
          onChange={(e) => setProjectId(e.target.value)}
          className="w-full rounded-lg border border-zinc-800 bg-obsidian-900 px-2.5 py-1.5 text-xs text-zinc-200"
        >
          <option value="">Auto-detect Project</option>
          {projects.map((p) => (
            <option key={p.id} value={p.id}>{p.name} ({p.file_count} files)</option>
          ))}
        </select>

        <form onSubmit={(e) => void handleAskOrContext(e)} className="flex gap-1.5">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-zinc-500" />
            <input
              autoFocus
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask NEURON or prepare task context..."
              className="w-full rounded-lg border border-zinc-800 bg-obsidian-900 py-1.5 pl-8 pr-2 text-xs text-zinc-100 focus:border-cyan-500 focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={busy || !input.trim()}
            className="rounded-lg bg-cyan-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-cyan-500 disabled:bg-zinc-800"
          >
            {busy ? "..." : "Go"}
          </button>
        </form>

        {pkg && (
          <div className="space-y-2 rounded-lg border border-cyan-500/30 bg-obsidian-900 p-3 text-xs">
            <div className="flex items-center justify-between">
              <span className="font-mono text-[10px] text-cyan-300">
                {pkg.intent.category} • ~{pkg.estimated_token_count} tokens
              </span>
              <button
                type="button"
                onClick={() => void handleCopy()}
                className="inline-flex items-center gap-1 rounded border border-zinc-700 px-2 py-0.5 text-[10px] text-zinc-200"
              >
                {copied ? <Check className="h-3 w-3 text-emerald-400" /> : <Copy className="h-3 w-3" />}
                {copied ? "Copied" : "Copy"}
              </button>
            </div>
            <div className="text-[11px] text-zinc-400">{pkg.project_summary}</div>
            <div className="space-y-1 pt-1">
              {pkg.relevant_files.slice(0, 5).map((f) => (
                <div key={f.id} className="truncate font-mono text-[11px] text-zinc-200">
                  {f.relative_path}
                </div>
              ))}
            </div>
          </div>
        )}

        {memories.length > 0 && (
          <div className="space-y-1.5">
            <div className="text-[10px] font-semibold uppercase tracking-wider text-zinc-500">
              Matching Memories
            </div>
            {memories.map((m) => (
              <div key={m.id} className="rounded-lg border border-zinc-800 bg-obsidian-900 p-2 text-[11px]">
                <div className="font-semibold text-zinc-200">{m.title}</div>
                <div className="line-clamp-2 text-zinc-400">{m.content}</div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
