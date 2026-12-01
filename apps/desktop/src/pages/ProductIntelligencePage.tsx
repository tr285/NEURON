import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  Check,
  Compass,
  FlaskConical,
  Layers,
  RefreshCw,
  Rocket,
  Sparkles,
  X,
} from "lucide-react";
import {
  actOnProductRecommendation,
  analyzeProductFull,
  approveExperiment,
  fetchCodingProjects,
  fetchProductOverview,
  promoteRecommendation,
} from "../lib/api";
import type { ProjectSummary } from "../lib/types";

export function ProductIntelligencePage() {
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [activeProjectId, setActiveProjectId] = useState("");
  const [analysis, setAnalysis] = useState<Awaited<ReturnType<typeof analyzeProductFull>> | null>(null);
  const [overview, setOverview] = useState<Awaited<ReturnType<typeof fetchProductOverview>> | null>(null);
  const [busy, setBusy] = useState(false);

  const loadOverview = useCallback(async (pid: string) => {
    if (!pid) return;
    const data = await fetchProductOverview(pid);
    setOverview(data);
  }, []);

  useEffect(() => {
    void fetchCodingProjects().then((list) => {
      setProjects(list);
      if (list.length > 0 && !activeProjectId) {
        setActiveProjectId(list[0].id);
      }
    });
  }, [activeProjectId]);

  useEffect(() => {
    if (activeProjectId) {
      void loadOverview(activeProjectId);
    }
  }, [activeProjectId, loadOverview]);

  async function handleAnalyze() {
    if (!activeProjectId) return;
    setBusy(true);
    try {
      const res = await analyzeProductFull(activeProjectId);
      setAnalysis(res);
      await loadOverview(activeProjectId);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-cyan-500/20 bg-obsidian-900/80 p-4">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-cyan-500/15 ring-1 ring-cyan-400/40">
            <Sparkles className="h-5 w-5 text-cyan-300" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-zinc-100">
              Phase 14 — Autonomous Product Intelligence & Evolution
            </h2>
            <p className="text-xs text-zinc-400">
              Evidence-backed product discovery, UX & architecture health, metrics, and evolution roadmap
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={activeProjectId}
            onChange={(e) => setActiveProjectId(e.target.value)}
            className="rounded-lg border border-zinc-700 bg-obsidian-950 px-3 py-1.5 text-xs text-zinc-100"
          >
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={() => void handleAnalyze()}
            disabled={!activeProjectId || busy}
            className="flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3.5 py-1.5 text-xs font-semibold text-obsidian-950 hover:bg-cyan-400 disabled:opacity-50"
          >
            <RefreshCw className="h-3.5 w-3.5" /> {busy ? "Analyzing..." : "Analyze Product"}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {/* Product Overview & Feature Map */}
        <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-2">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase text-cyan-300">
            <Compass className="h-4 w-4" /> Product Overview & Feature Map
          </div>
          <p className="text-xs text-zinc-200">{overview?.product_model.purpose ?? "Run analysis to build product model."}</p>
          <div className="text-[11px] text-zinc-400">
            Confirmed Facts: {overview?.product_model.confirmed_facts.length ?? 0} • Inferred: {overview?.product_model.inferred_details.length ?? 0}
          </div>
          <div className="max-h-36 overflow-y-auto space-y-1">
            {(overview?.product_model.features ?? []).map((f, i) => (
              <div key={i} className="rounded bg-obsidian-950 px-2.5 py-1 text-xs text-zinc-300">
                <span className="text-cyan-300">{f.name}</span> — {f.files.join(", ")}
              </div>
            ))}
          </div>
        </div>

        {/* Product Metrics */}
        <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-2">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase text-cyan-300">
            <BarChart3 className="h-4 w-4" /> Product Metrics (Provenance)
          </div>
          <div className="text-xs text-zinc-300">
            Source: {overview?.metrics.source_name ?? "Not configured"} • Freshness: {overview?.metrics.freshness ?? "unavailable"}
          </div>
          <div className="text-[11px] text-amber-300">
            Unavailable Metrics: {(overview?.metrics.unavailable_metrics ?? []).join(", ") || "None"}
          </div>
        </div>

        {/* UX Intelligence & Architecture Health */}
        <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-2">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase text-cyan-300">
            <Layers className="h-4 w-4" /> UX Intelligence & Architecture Health
          </div>
          {analysis ? (
            <div className="space-y-1 text-xs text-zinc-300">
              <div>UX Inspected Files: {analysis.ux_intelligence.inspected_files_count} • Findings: {analysis.ux_intelligence.findings.length}</div>
              <div className="text-[11px] text-zinc-400">{analysis.ux_intelligence.limitation}</div>
              <div>Technical Debt Score: <span className="text-amber-300">{analysis.architecture_evolution.technical_debt_score}/100</span></div>
            </div>
          ) : (
            <p className="text-xs text-zinc-500">Click Analyze Product to inspect UX and architecture evolution.</p>
          )}
        </div>

        {/* Experiments */}
        <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-2">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase text-cyan-300">
            <FlaskConical className="h-4 w-4" /> Experiments
          </div>
          {(overview?.experiments ?? []).length === 0 ? (
            <p className="text-xs text-zinc-500">No experiments defined.</p>
          ) : (
            overview?.experiments.map((exp) => (
              <div key={exp.id} className="flex items-center justify-between rounded bg-obsidian-950 p-2 text-xs">
                <div>
                  <div className="text-zinc-200">{exp.name} ({exp.status})</div>
                  <div className="text-[11px] text-zinc-400">Significant: {exp.statistically_significant ? "Yes" : "No"}</div>
                </div>
                {!exp.approved && (
                  <button
                    type="button"
                    onClick={() => void approveExperiment(exp.id).then(() => loadOverview(activeProjectId))}
                    className="rounded bg-emerald-500/20 px-2 py-1 text-[11px] text-emerald-300"
                  >
                    Approve
                  </button>
                )}
              </div>
            ))
          )}
        </div>
      </div>

      {/* Recommendations & Evolution Roadmap */}
      <div className="rounded-xl border border-zinc-800 bg-obsidian-900/70 p-4 space-y-3">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase text-cyan-300">
          <Activity className="h-4 w-4" /> Prioritized Recommendations & Evolution Roadmap
        </div>
        {(overview?.recommendations ?? []).length === 0 ? (
          <p className="text-xs text-zinc-500">No recommendations yet. Click Analyze Product to discover opportunities.</p>
        ) : (
          <div className="space-y-2">
            {overview?.recommendations.map((rec) => (
              <div key={rec.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-obsidian-950 p-3 text-xs">
                <div>
                  <div className="font-medium text-zinc-100">
                    [{rec.priority_score}] {rec.title}
                  </div>
                  <div className="text-[11px] text-zinc-400">
                    Status: {rec.status} • Evidence: {rec.evidence.join(", ") || "N/A"}
                  </div>
                </div>
                <div className="flex items-center gap-1.5">
                  {rec.status === "pending" && (
                    <>
                      <button
                        type="button"
                        onClick={() => void actOnProductRecommendation(rec.id, "accept").then(() => loadOverview(activeProjectId))}
                        className="flex items-center gap-1 rounded bg-emerald-500/20 px-2 py-1 text-[11px] text-emerald-300"
                      >
                        <Check className="h-3 w-3" /> Accept
                      </button>
                      <button
                        type="button"
                        onClick={() => void actOnProductRecommendation(rec.id, "reject").then(() => loadOverview(activeProjectId))}
                        className="flex items-center gap-1 rounded bg-rose-500/20 px-2 py-1 text-[11px] text-rose-300"
                      >
                        <X className="h-3 w-3" /> Reject
                      </button>
                    </>
                  )}
                  {rec.status === "accepted" && !rec.linked_milestone_id && (
                    <button
                      type="button"
                      onClick={() => void promoteRecommendation(rec.id).then(() => loadOverview(activeProjectId))}
                      className="flex items-center gap-1 rounded bg-cyan-500/20 px-2 py-1 text-[11px] text-cyan-300"
                    >
                      <Rocket className="h-3 w-3" /> Create Phase 13 Task
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
