import { useCallback, useEffect, useState } from "react";
import { Download, FileText, Plus, RefreshCw } from "lucide-react";
import {
  createTechnicalReport,
  fetchProjects,
  fetchReports,
  getReportExportUrl,
} from "../lib/api";
import type { ProjectSummary, TechnicalReport } from "../lib/types";

const REPORT_TYPES = [
  "project_overview",
  "architecture_analysis",
  "codebase_analysis",
  "dependency_analysis",
  "technical_debt_analysis",
  "error_analysis",
  "security_observations",
  "development_progress",
  "change_summaries",
  "project_handover",
];

export function ReportsPage() {
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [projectId, setProjectId] = useState("");
  const [reportType, setReportType] = useState("project_overview");
  const [reports, setReports] = useState<TechnicalReport[]>([]);
  const [selected, setSelected] = useState<TechnicalReport | null>(null);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [projs, reps] = await Promise.all([
        fetchProjects(),
        fetchReports(projectId || undefined),
      ]);
      setProjects(projs);
      if (!projectId && projs.length > 0) {
        setProjectId(projs[0].id);
      }
      setReports(reps);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load reports");
    }
  }, [projectId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleGenerate = async () => {
    if (!projectId) return;
    setGenerating(true);
    try {
      const rep = await createTechnicalReport({
        project_id: projectId,
        report_type: reportType,
        format: "markdown",
      });
      setSelected(rep);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate report");
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold tracking-tight text-zinc-100">
            Technical Reports
          </h1>
          <p className="text-xs text-zinc-400">
            Evidence-grounded engineering reports with Markdown, HTML, and PDF export
          </p>
        </div>
        <button
          type="button"
          onClick={() => void load()}
          className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-1.5 text-xs text-zinc-200"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </button>
      </div>

      {/* Generator Bar */}
      <div className="flex flex-wrap items-center gap-2 rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4">
        <select
          value={projectId}
          onChange={(e) => setProjectId(e.target.value)}
          className="rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-1.5 text-xs text-zinc-200"
        >
          {projects.length === 0 && <option value="">No projects registered</option>}
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>

        <select
          value={reportType}
          onChange={(e) => setReportType(e.target.value)}
          className="rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-1.5 text-xs text-zinc-200"
        >
          {REPORT_TYPES.map((rt) => (
            <option key={rt} value={rt}>
              {rt.replace(/_/g, " ")}
            </option>
          ))}
        </select>

        <button
          type="button"
          disabled={!projectId || generating}
          onClick={() => void handleGenerate()}
          className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-1.5 text-xs font-medium text-white hover:bg-indigo-500 disabled:bg-zinc-800 disabled:text-zinc-500"
        >
          <Plus className="h-3.5 w-3.5" />
          {generating ? "Generating..." : "Generate Report"}
        </button>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2 text-xs text-rose-200">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="max-h-[500px] divide-y divide-zinc-800/70 overflow-y-auto rounded-xl border border-zinc-800/80 bg-obsidian-900/70">
          {reports.length === 0 ? (
            <div className="p-6 text-center text-xs text-zinc-500">
              No reports generated yet.
            </div>
          ) : (
            reports.map((r) => (
              <button
                key={r.id}
                type="button"
                onClick={() => setSelected(r)}
                className={`w-full p-3.5 text-left hover:bg-zinc-800/40 ${
                  selected?.id === r.id ? "bg-zinc-800/60" : ""
                }`}
              >
                <div className="flex items-center gap-2">
                  <FileText className="h-3.5 w-3.5 text-indigo-400" />
                  <span className="truncate text-xs font-semibold text-zinc-100">
                    {r.title}
                  </span>
                </div>
                <div className="mt-1 flex items-center justify-between text-[10px] text-zinc-500">
                  <span>{r.report_type}</span>
                  <span>{new Date(r.created_at).toLocaleString()}</span>
                </div>
              </button>
            ))
          )}
        </div>

        <div className="lg:col-span-2 max-h-[500px] overflow-y-auto rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4">
          {!selected ? (
            <div className="flex h-40 items-center justify-center text-xs text-zinc-500">
              Select a report to view or export.
            </div>
          ) : (
            <div className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-zinc-800 pb-3">
                <h2 className="text-sm font-semibold text-zinc-100">
                  {selected.title}
                </h2>
                <div className="flex items-center gap-2">
                  {(["markdown", "html", "pdf"] as const).map((fmt) => (
                    <a
                      key={fmt}
                      href={getReportExportUrl(selected.id, fmt)}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded border border-zinc-700 bg-obsidian-950 px-2.5 py-1 text-[11px] text-zinc-200 hover:border-indigo-500"
                    >
                      <Download className="h-3 w-3" />
                      {fmt.toUpperCase()}
                    </a>
                  ))}
                </div>
              </div>
              <pre className="whitespace-pre-wrap font-mono text-[11px] leading-relaxed text-zinc-300">
                {selected.content}
              </pre>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
