import { useEffect, useState } from "react";
import { Code2, FileText, Search, ShieldAlert } from "lucide-react";
import {
  fetchFileDetails,
  fetchProjectFiles,
  fetchProjects,
  searchFiles,
} from "../lib/api";
import type {
  FileDetails,
  FileSearchHit,
  IndexedFile,
  ProjectSummary,
} from "../lib/types";

export function ExplorerPage() {
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<string>("");
  const [files, setFiles] = useState<IndexedFile[]>([]);
  const [query, setQuery] = useState("");
  const [searchHits, setSearchHits] = useState<FileSearchHit[] | null>(null);
  const [selectedFile, setSelectedFile] = useState<FileDetails | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void (async () => {
      try {
        const list = await fetchProjects();
        setProjects(list);
        if (list.length > 0) {
          setSelectedProjectId(list[0].id);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load projects");
      }
    })();
  }, []);

  useEffect(() => {
    if (!selectedProjectId) return;
    void (async () => {
      try {
        const list = await fetchProjectFiles(selectedProjectId);
        setFiles(list);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load files");
      }
    })();
  }, [selectedProjectId]);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) {
      setSearchHits(null);
      return;
    }
    try {
      const hits = await searchFiles(query.trim(), selectedProjectId || undefined);
      setSearchHits(hits);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed");
    }
  };

  const handleInspectFile = async (fileId: string) => {
    try {
      const details = await fetchFileDetails(fileId);
      setSelectedFile(details);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load file details");
    }
  };

  const displayedItems = searchHits ?? files;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold tracking-tight text-zinc-100">
            Code Explorer
          </h1>
          <p className="text-xs text-zinc-400">
            FTS5-indexed files, extracted AST/Tree-sitter symbols, and module imports
          </p>
        </div>

        <select
          value={selectedProjectId}
          onChange={(e) => {
            setSelectedProjectId(e.target.value);
            setSearchHits(null);
            setSelectedFile(null);
          }}
          className="rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-1.5 text-xs text-zinc-200 focus:border-indigo-500 focus:outline-none"
        >
          {projects.length === 0 && <option value="">No projects registered</option>}
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name} ({p.file_count} files)
            </option>
          ))}
        </select>
      </div>

      <form onSubmit={(e) => void handleSearch(e)} className="flex gap-2">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-zinc-500" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search symbols, filenames, or indexed excerpts via SQLite FTS5..."
            className="w-full rounded-lg border border-zinc-800 bg-obsidian-900 py-2 pl-9 pr-3 text-xs text-zinc-100 placeholder:text-zinc-500 focus:border-indigo-500 focus:outline-none"
          />
        </div>
        <button
          type="submit"
          className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-medium text-white hover:bg-indigo-500"
        >
          Search
        </button>
        {searchHits && (
          <button
            type="button"
            onClick={() => {
              setQuery("");
              setSearchHits(null);
            }}
            className="rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-2 text-xs text-zinc-300"
          >
            Clear
          </button>
        )}
      </form>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2 text-xs text-rose-200">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {/* File List */}
        <div className="max-h-[540px] divide-y divide-zinc-800/70 overflow-y-auto rounded-xl border border-zinc-800/80 bg-obsidian-900/70">
          {displayedItems.length === 0 ? (
            <div className="p-6 text-center text-xs text-zinc-500">
              No indexed files to display.
            </div>
          ) : (
            displayedItems.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => void handleInspectFile(item.id)}
                className={`flex w-full items-start justify-between gap-3 px-4 py-3 text-left transition-colors hover:bg-zinc-800/40 ${
                  selectedFile?.id === item.id ? "bg-zinc-800/60" : ""
                }`}
              >
                <div className="min-w-0 space-y-0.5">
                  <div className="flex items-center gap-2">
                    <FileText className="h-3.5 w-3.5 shrink-0 text-zinc-400" />
                    <span className="truncate font-mono text-xs text-zinc-200">
                      {item.relative_path}
                    </span>
                  </div>
                  <div className="truncate text-[11px] text-zinc-500">
                    {item.summary}
                  </div>
                </div>
                <span className="shrink-0 rounded bg-zinc-800 px-1.5 py-0.5 font-mono text-[10px] text-zinc-400">
                  {item.language ?? item.indexing_status}
                </span>
              </button>
            ))
          )}
        </div>

        {/* Inspector */}
        <div className="max-h-[540px] overflow-y-auto rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4">
          {!selectedFile ? (
            <div className="flex h-40 items-center justify-center text-xs text-zinc-500">
              Select a file to inspect symbols, imports, and metadata.
            </div>
          ) : (
            <div className="space-y-4">
              <div>
                <div className="flex items-center gap-2">
                  <Code2 className="h-4 w-4 text-indigo-400" />
                  <span className="font-mono text-xs font-semibold text-zinc-100">
                    {selectedFile.relative_path}
                  </span>
                </div>
                <p className="mt-1 text-xs text-zinc-400">{selectedFile.summary}</p>
              </div>

              {selectedFile.secret_detected === 1 && (
                <div className="flex items-center gap-2 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-xs text-amber-200">
                  <ShieldAlert className="h-4 w-4 shrink-0" />
                  <span>Content excluded due to sensitive filename or secret pattern.</span>
                </div>
              )}

              {selectedFile.parse_error && (
                <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 font-mono text-[11px] text-rose-200">
                  {selectedFile.parse_error}
                </div>
              )}

              <div>
                <h3 className="text-[11px] font-semibold uppercase tracking-wider text-zinc-400">
                  Symbols ({selectedFile.symbols.length})
                </h3>
                <div className="mt-2 space-y-1">
                  {selectedFile.symbols.map((s, idx) => (
                    <div
                      key={`${s.qualified_name}-${idx}`}
                      className="flex items-center justify-between rounded bg-obsidian-950 px-2.5 py-1.5 font-mono text-[11px]"
                    >
                      <span className="truncate text-zinc-200">
                        <span className="text-indigo-400">{s.symbol_type}</span>{" "}
                        {s.qualified_name}
                      </span>
                      <span className="ml-2 shrink-0 text-zinc-500">
                        L{s.start_line}-{s.end_line}
                      </span>
                    </div>
                  ))}
                  {selectedFile.symbols.length === 0 && (
                    <div className="text-[11px] text-zinc-500">No symbols extracted.</div>
                  )}
                </div>
              </div>

              <div>
                <h3 className="text-[11px] font-semibold uppercase tracking-wider text-zinc-400">
                  Imports ({selectedFile.imports.length})
                </h3>
                <div className="mt-2 space-y-1">
                  {selectedFile.imports.map((imp, idx) => (
                    <div
                      key={`${imp.module_name}-${idx}`}
                      className="flex items-center justify-between rounded bg-obsidian-950 px-2.5 py-1.5 font-mono text-[11px]"
                    >
                      <span className="truncate text-zinc-300">{imp.module_name}</span>
                      <span className="ml-2 text-zinc-500">L{imp.line_number}</span>
                    </div>
                  ))}
                  {selectedFile.imports.length === 0 && (
                    <div className="text-[11px] text-zinc-500">No imports detected.</div>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
