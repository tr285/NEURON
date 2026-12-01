import { useCallback, useEffect, useState } from "react";
import {
  Archive,
  Database,
  History,
  Plus,
  RefreshCw,
  Search,
  Trash2,
} from "lucide-react";
import {
  createMemory,
  deleteMemory,
  fetchMemories,
  fetchMemoryHistory,
  fetchProjects,
  searchMemories,
  updateMemory,
} from "../lib/api";
import type { MemoryItem, MemoryVersion, ProjectSummary } from "../lib/types";

const CATEGORIES = [
  "all",
  "project",
  "file",
  "decision",
  "error_solution",
  "history",
  "user_approved",
];

const STATUSES = ["all", "active", "outdated", "superseded", "archived"];

export function MemoryPage() {
  const [memories, setMemories] = useState<MemoryItem[]>([]);
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [projectId, setProjectId] = useState("");
  const [category, setCategory] = useState("all");
  const [status, setStatus] = useState("all");
  const [query, setQuery] = useState("");
  const [newTitle, setNewTitle] = useState("");
  const [newContent, setNewContent] = useState("");
  const [selected, setSelected] = useState<MemoryItem | null>(null);
  const [history, setHistory] = useState<MemoryVersion[]>([]);
  const [editContent, setEditContent] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [projs, mems] = await Promise.all([
        fetchProjects(),
        query.trim()
          ? searchMemories(
              query.trim(),
              projectId || undefined,
              category === "all" ? undefined : category
            )
          : fetchMemories({
              project_id: projectId || undefined,
              category: category === "all" ? undefined : category,
              lifecycle_status: status === "all" ? undefined : status,
            }),
      ]);
      setProjects(projs);
      setMemories(mems);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load memories");
    } finally {
      setLoading(false);
    }
  }, [projectId, category, status, query]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim() || !newContent.trim()) return;
    try {
      await createMemory({
        title: newTitle.trim(),
        content: newContent.trim(),
        project_id: projectId || null,
        category: "user_approved",
        importance: 0.7,
      });
      setNewTitle("");
      setNewContent("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save memory");
    }
  };

  const handleSelect = async (m: MemoryItem) => {
    setSelected(m);
    setEditContent(m.content);
    try {
      const hist = await fetchMemoryHistory(m.id);
      setHistory(hist);
    } catch {
      setHistory([]);
    }
  };

  const handleUpdate = async () => {
    if (!selected) return;
    try {
      const updated = await updateMemory(selected.id, {
        content: editContent,
        change_reason: "desktop_edit",
      });
      setSelected(updated);
      await load();
      setHistory(await fetchMemoryHistory(updated.id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update memory");
    }
  };

  const handleArchive = async (id: string) => {
    try {
      await updateMemory(id, { lifecycle_status: "archived", change_reason: "archived_by_user" });
      if (selected?.id === id) setSelected(null);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to archive memory");
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await deleteMemory(id);
      if (selected?.id === id) setSelected(null);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete memory");
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold tracking-tight text-zinc-100">
            Memory Explorer
          </h1>
          <p className="text-xs text-zinc-400">
            Provenance-backed project, decision, error/solution, and user-approved memories
          </p>
        </div>
        <button
          type="button"
          onClick={() => void load()}
          className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-1.5 text-xs text-zinc-200 hover:border-zinc-700"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-2">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-zinc-500" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Hybrid FTS5 + keyword memory search..."
            className="w-full rounded-lg border border-zinc-800 bg-obsidian-900 py-2 pl-9 pr-3 text-xs text-zinc-100 placeholder:text-zinc-500 focus:border-indigo-500 focus:outline-none"
          />
        </div>
        <select
          value={projectId}
          onChange={(e) => setProjectId(e.target.value)}
          className="rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-2 text-xs text-zinc-200"
        >
          <option value="">All Projects</option>
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-2 text-xs text-zinc-200"
        >
          {CATEGORIES.map((c) => (
            <option key={c} value={c}>
              Category: {c}
            </option>
          ))}
        </select>
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-2 text-xs text-zinc-200"
        >
          {STATUSES.map((s) => (
            <option key={s} value={s}>
              Status: {s}
            </option>
          ))}
        </select>
      </div>

      {/* Add User-Approved Memory */}
      <form
        onSubmit={(e) => void handleCreate(e)}
        className="grid grid-cols-1 gap-2 rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4 sm:grid-cols-3"
      >
        <input
          type="text"
          value={newTitle}
          onChange={(e) => setNewTitle(e.target.value)}
          placeholder="Memory title (e.g. Auth Token Policy)"
          className="rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-1.5 text-xs text-zinc-100 focus:border-indigo-500 focus:outline-none"
        />
        <input
          type="text"
          value={newContent}
          onChange={(e) => setNewContent(e.target.value)}
          placeholder="Persistent note or architectural fact..."
          className="rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-1.5 text-xs text-zinc-100 focus:border-indigo-500 focus:outline-none"
        />
        <button
          type="submit"
          disabled={!newTitle.trim() || !newContent.trim()}
          className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-1.5 text-xs font-medium text-white hover:bg-indigo-500 disabled:bg-zinc-800 disabled:text-zinc-500"
        >
          <Plus className="h-3.5 w-3.5" />
          Save Memory
        </button>
      </form>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2 text-xs text-rose-200">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {/* List */}
        <div className="max-h-[480px] divide-y divide-zinc-800/70 overflow-y-auto rounded-xl border border-zinc-800/80 bg-obsidian-900/70">
          {memories.length === 0 ? (
            <div className="p-8 text-center text-xs text-zinc-500">
              No memories found matching the current filters.
            </div>
          ) : (
            memories.map((m) => (
              <div
                key={m.id}
                onClick={() => void handleSelect(m)}
                className={`cursor-pointer p-3.5 transition-colors hover:bg-zinc-800/40 ${
                  selected?.id === m.id ? "bg-zinc-800/60" : ""
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2 min-w-0">
                    <Database className="h-3.5 w-3.5 shrink-0 text-indigo-400" />
                    <span className="truncate text-xs font-semibold text-zinc-100">
                      {m.title}
                    </span>
                  </div>
                  <div className="flex shrink-0 items-center gap-1.5">
                    <span className="rounded bg-zinc-800 px-1.5 py-0.5 font-mono text-[10px] text-zinc-300">
                      {m.category}
                    </span>
                    <span
                      className={`rounded px-1.5 py-0.5 font-mono text-[10px] ${
                        m.lifecycle_status === "active"
                          ? "bg-emerald-500/15 text-emerald-300"
                          : "bg-amber-500/15 text-amber-300"
                      }`}
                    >
                      {m.lifecycle_status}
                    </span>
                  </div>
                </div>
                <p className="mt-1 line-clamp-2 text-[11px] text-zinc-400">
                  {m.content}
                </p>
                <div className="mt-1.5 flex items-center gap-3 text-[10px] text-zinc-500">
                  <span>v{m.version}</span>
                  <span>Updated {new Date(m.updated_at).toLocaleString()}</span>
                </div>
              </div>
            ))
          )}
        </div>

        {/* Detail / Edit / History */}
        <div className="max-h-[480px] overflow-y-auto rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4">
          {!selected ? (
            <div className="flex h-40 items-center justify-center text-xs text-zinc-500">
              Select a memory to inspect provenance, edit, or view version history.
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h2 className="text-sm font-semibold text-zinc-100">
                    {selected.title}
                  </h2>
                  <p className="text-[11px] text-zinc-500">
                    {selected.category} • {selected.lifecycle_status} • v{selected.version}
                  </p>
                </div>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => void handleArchive(selected.id)}
                    className="rounded border border-zinc-800 px-2 py-1 text-[11px] text-zinc-300 hover:border-zinc-700"
                    title="Archive"
                  >
                    <Archive className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleDelete(selected.id)}
                    className="rounded border border-zinc-800 px-2 py-1 text-[11px] text-rose-400 hover:border-rose-500/40"
                    title="Delete"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>

              <textarea
                rows={4}
                value={editContent}
                onChange={(e) => setEditContent(e.target.value)}
                className="w-full rounded-lg border border-zinc-800 bg-obsidian-950 p-2.5 text-xs text-zinc-200 focus:border-indigo-500 focus:outline-none"
              />
              <button
                type="button"
                onClick={() => void handleUpdate()}
                className="rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-500"
              >
                Save Revision
              </button>

              <div>
                <h3 className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-zinc-400">
                  <History className="h-3.5 w-3.5" />
                  Version History ({history.length})
                </h3>
                <div className="mt-2 space-y-1.5">
                  {history.map((h) => (
                    <div
                      key={h.id}
                      className="rounded border border-zinc-800 bg-obsidian-950 p-2 text-[11px]"
                    >
                      <div className="flex justify-between font-mono text-zinc-400">
                        <span>
                          v{h.version} ({h.lifecycle_status})
                        </span>
                        <span>{h.change_reason}</span>
                      </div>
                      <div className="mt-1 text-zinc-300">{h.content}</div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
