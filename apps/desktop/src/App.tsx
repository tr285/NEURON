import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { CommandBar } from "./components/spatial/CommandBar";
import { HQShell } from "./components/spatial/HQShell";
import { ModelObservatory } from "./components/spatial/ModelObservatory";
import { EmployeeWorkspacePanel } from "./components/spatial/EmployeeWorkspacePanel";
import { ThinkingCycleViz, type ThinkingStage } from "./components/spatial/ThinkingCycleViz";
import { ActivityPage } from "./pages/ActivityPage";
import { AccountPage } from "./pages/AccountPage";
import { AdminPage } from "./pages/AdminPage";
import { AntigravityPage } from "./pages/AntigravityPage";
import { BrainPage } from "./pages/BrainPage";
import { DirectorModePage } from "./pages/DirectorModePage";
import { ExplorerPage } from "./pages/ExplorerPage";
import { FloatingWindow } from "./pages/FloatingWindow";
import { IntelligencePage } from "./pages/IntelligencePage";
import { KnowledgeGraphPage } from "./pages/KnowledgeGraphPage";
import { MacTwinCommandPage } from "./pages/MacTwinCommandPage";
import { MemoryPage } from "./pages/MemoryPage";
import { OverviewPage } from "./pages/OverviewPage";
import { ProjectsPage } from "./pages/ProjectsPage";
import { ReportsPage } from "./pages/ReportsPage";
import { SettingsPage } from "./pages/SettingsPage";
import {
  createEventsWebSocket,
  dispatchCompanyObjective,
  fetchCompanyDashboard,
  fetchCompanyEmployees,
  fetchOverview,
  fetchWorldState,
  pauseCompanyEmployee,
  resumeCompanyEmployee,
  runFreeModelInference,
} from "./lib/api";
import { AuthProvider } from "./components/world/core/AuthContext";
import { getRuntimeCapabilities } from "./lib/runtime/runtime";
import { getDiagnostics, recordDiagnostic, subscribeDiagnostics } from "./lib/runtime/diagnostics";
import { lazyWithRetry } from "./lib/runtime/lazyWithRetry";
import type { NavSection, OverviewResponse } from "./lib/types";
import type { CompanyEmployee } from "./lib/api";
import { ReliableWebSocket } from "./lib/wsReliability";
import { type RenderQuality } from "./components/spatial/HQShell";
import { applyNeuronTheme, neuronCardStyle, NEURON_COLORS } from "./lib/neuronTheme";

const LivingWorldPage = lazyWithRetry(
  () => import("./pages/LivingWorldWrapper").then((m) => ({ default: m.LivingWorldWrapper })),
  "LivingWorldWrapper"
);
const OrganizationPage = lazyWithRetry(
  () => import("./pages/OrganizationPage").then((m) => ({ default: m.OrganizationPage })),
  "OrganizationPage"
);
const CompanyPage = lazyWithRetry(
  () => import("./pages/CompanyPage").then((m) => ({ default: m.CompanyPage })),
  "CompanyPage"
);
const NeuralModelLabPage = lazyWithRetry(
  () => import("./pages/NeuralModelLabPage").then((m) => ({ default: m.NeuralModelLabPage })),
  "NeuralModelLabPage"
);
const AutonomousCodingPage = lazyWithRetry(
  () => import("./pages/AutonomousCodingPage").then((m) => ({ default: m.AutonomousCodingPage })),
  "AutonomousCodingPage"
);
const ProductIntelligencePage = lazyWithRetry(
  () => import("./pages/ProductIntelligencePage").then((m) => ({ default: m.ProductIntelligencePage })),
  "ProductIntelligencePage"
);
const ExecutiveCommandPage = lazyWithRetry(
  () => import("./pages/ExecutiveCommandPage").then((m) => ({ default: m.ExecutiveCommandPage })),
  "ExecutiveCommandPage"
);

export function App() {
  const isFloating =
    typeof window !== "undefined" &&
    new URLSearchParams(window.location.search).get("window") === "floating";

  if (isFloating) {
    return <FloatingWindow />;
  }

  return <SpatialControlCenter />;
}

function SpatialControlCenter() {
  applyNeuronTheme();
  const runtimeCaps = getRuntimeCapabilities();
  const [active, setActive] = useState<NavSection>("overview");
  const [selectedEmployee, setSelectedEmployee] = useState<CompanyEmployee | null>(null);
  const [thinkingStage, setThinkingStage] = useState<ThinkingStage | null>(null);
  const [employees, setEmployees] = useState<CompanyEmployee[]>([]);
  const [thinkingProgress] = useState<Record<ThinkingStage, number>>({
    understand: 0, think: 0, research: 0, plan: 0, execute: 0, verify: 0, review: 0, deliver: 0, learn: 0,
  });
  const [observatoryOpen, setObservatoryOpen] = useState(false);
  const reliableWsRef = useRef<ReliableWebSocket | null>(null);
  const [renderQuality, setRenderQuality] = useState<RenderQuality>("high");
  const [overview, setOverview] = useState<OverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);
  const [showDiagnostics, setShowDiagnostics] = useState(false);
  const [diagLogs, setDiagLogs] = useState(() => getDiagnostics());

  useEffect(() => {
    return subscribeDiagnostics(() => setDiagLogs(getDiagnostics()));
  }, []);

  const loadOverview = useCallback(async () => {
    setLoading(true);
    try {
      const [data, worldState, companyDash, empList] = await Promise.allSettled([
        fetchOverview(),
        fetchWorldState(),
        fetchCompanyDashboard(),
        fetchCompanyEmployees({ limit: 120 }),
      ]);

      if (data.status === "fulfilled") {
        setOverview(data.value);
        setLastUpdated(new Date().toLocaleTimeString());
        recordDiagnostic("info", `Backend overview synced (${data.value.health.status})`);
      } else {
        const msg = data.reason instanceof Error ? data.reason.message : "Failed to fetch overview";
        setError(msg);
        recordDiagnostic("warn", `Backend overview failed: ${msg}`);
      }

      if (worldState.status === "fulfilled") {
        // worldState available for future use
      } else {
        recordDiagnostic("warn", `World state fetch failed: ${worldState.reason instanceof Error ? worldState.reason.message : "Unknown"}`);
      }

      if (companyDash.status === "fulfilled") {
        // companyDash available for future use
      } else {
        recordDiagnostic("warn", `Company dashboard fetch failed: ${companyDash.reason instanceof Error ? companyDash.reason.message : "Unknown"}`);
      }

      if (empList.status === "fulfilled") {
        setEmployees(empList.value ?? []);
      } else {
        setEmployees([]);
        recordDiagnostic("warn", `Employee list fetch failed: ${empList.reason instanceof Error ? empList.reason.message : "Unknown"}`);
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Backend request failed";
      setError(msg);
      recordDiagnostic("warn", `Backend connection issue: ${msg}`);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadOverview();

    const ws = new ReliableWebSocket({
      url: createEventsWebSocket(0).url,
      initialLastSeq: 0,
      onMessage: (parsed) => {
        const ev = parsed as {
          event_type?: string;
          seq?: number;
          metadata?: Record<string, unknown>;
        };
        if (ev.event_type && (ev.event_type.startsWith("company_") || ev.event_type.startsWith("task_"))) {
          void loadOverview();
          const empId = ev.metadata?.employee_id as string | undefined;
          if (empId && employees.length > 0) {
            const emp = employees.find((e) => e.id === empId);
            if (emp) setSelectedEmployee(emp);
          }
        }
      },
      onReconcile: loadOverview,
    });
    ws.connect();
    reliableWsRef.current = ws;

    return () => {
      ws.disconnect();
      reliableWsRef.current = null;
    };
  }, [loadOverview, employees]);

  const handlePauseResume = async (emp: CompanyEmployee) => {
    const isPaused = Boolean(emp.is_paused);
    const confirmed = window.confirm(
      `${isPaused ? "Resume" : "Pause"} employee "${emp.name}" (${emp.role})?`
    );
    if (!confirmed) return;
    try {
      if (isPaused) {
        await resumeCompanyEmployee(emp.id);
        recordDiagnostic("info", `Resumed employee ${emp.name} (${emp.id})`);
      } else {
        await pauseCompanyEmployee(emp.id);
        recordDiagnostic("info", `Paused employee ${emp.name} (${emp.id})`);
      }
      await loadOverview();
      setSelectedEmployee(null);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Action failed";
      setError(msg);
      recordDiagnostic("warn", `Employee action failed: ${msg}`);
    }
  };

  const handleReassign = async (emp: CompanyEmployee) => {
    const confirmed = window.confirm(
      `Reassign employee "${emp.name}" (${emp.role}) to a new task?`
    );
    if (!confirmed) return;
    try {
      await dispatchCompanyObjective(
        `Reassignment of ${emp.name} (${emp.role})`,
        `Reassign ${emp.name}`,
        true,
        { auto_learn: true }
      );
      recordDiagnostic("info", `Reassignment requested for employee ${emp.name} (${emp.id})`);
      await loadOverview();
      setSelectedEmployee(null);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Reassign failed";
      setError(msg);
      recordDiagnostic("warn", `Reassign failed: ${msg}`);
    }
  };

  const backendStatus = loading && !overview
    ? "loading"
    : overview
      ? overview.health.status
      : "offline";

  return (
    <AuthProvider>
      <HQShell quality={renderQuality} onQualityChange={setRenderQuality}>
        <CommandBar active={active} onSelect={setActive} backendStatus={backendStatus} />
        <main className="flex-1 overflow-y-auto p-6">
          <div className="mx-auto max-w-7xl">
            {error && (
              <div className="mb-4 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-500/30 bg-amber-950/30 px-4 py-2 text-xs text-amber-200">
                <span>
                  Backend offline or unreachable ({error}) • Runtime: {runtimeCaps.mode}
                </span>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => void loadOverview()}
                    className="rounded bg-amber-500/20 px-2.5 py-1 text-[11px] font-medium text-amber-100 hover:bg-amber-500/30"
                  >
                    Retry Connection
                  </button>
                  <button
                    type="button"
                    onClick={() => setShowDiagnostics((v) => !v)}
                    className="rounded border border-zinc-700 px-2 py-1 text-[11px] text-zinc-300"
                  >
                    Diagnostics ({diagLogs.length})
                  </button>
                </div>
              </div>
            )}
            {showDiagnostics && (
              <div className="mb-4 rounded-lg border border-zinc-800 bg-obsidian-900/90 p-3 text-[11px] text-zinc-300">
                <div className="mb-1 flex items-center justify-between font-semibold text-cyan-300">
                  <span>Runtime Diagnostics ({runtimeCaps.mode})</span>
                  <button type="button" onClick={() => setShowDiagnostics(false)} className="text-zinc-400">
                    Close
                  </button>
                </div>
                <div className="max-h-32 overflow-y-auto font-mono space-y-0.5">
                  {diagLogs.length === 0 ? (
                    <div className="text-zinc-500">No diagnostic events recorded.</div>
                  ) : (
                    diagLogs.map((d) => (
                      <div key={d.id}>
                        [{d.level}] {d.message}
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}
            <AnimatePresence mode="wait">
              <motion.div
                key={active}
                initial={{ opacity: 0, y: 4 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -4 }}
                transition={{ duration: 0.14 }}
              >
                <ErrorBoundary key={`eb-${active}`} title={`Section '${active}' Recovery`}>
                <Suspense
                  fallback={
                    <div className="flex min-h-[240px] items-center justify-center text-xs text-cyan-300">
                      Loading NEURON module...
                    </div>
                  }
                >
                {active === "world" ? (
                <LivingWorldPage />
              ) : active === "command" ? (
                <ExecutiveCommandPage />
              ) : active === "coding" ? (
                <AutonomousCodingPage />
              ) : active === "product" ? (
                <ProductIntelligencePage />
              ) : active === "organization" ? (
                <OrganizationPage />
              ) : active === "company" ? (
                <CompanyPage />
              ) : active === "director" ? (
                <DirectorModePage onOpenWorld={() => setActive("world")} />
              ) : active === "mac_twin" ? (
                <MacTwinCommandPage />
              ) : active === "overview" ? (
                <OverviewPage
                  overview={overview}
                  loading={loading}
                  error={error}
                  lastUpdated={lastUpdated}
                  onRefresh={() => void loadOverview()}
                />
              ) : active === "brain" ? (
                <BrainPage />
              ) : active === "projects" ? (
                <ProjectsPage />
              ) : active === "explorer" ? (
                <ExplorerPage />
              ) : active === "memory" ? (
                <MemoryPage />
              ) : active === "graph" ? (
                <KnowledgeGraphPage />
              ) : active === "intelligence" ? (
                <IntelligencePage />
              ) : active === "cnn" ? (
                <NeuralModelLabPage />
              ) : active === "reports" ? (
                <ReportsPage />
              ) : active === "antigravity" ? (
                <AntigravityPage />
              ) : active === "activity" ? (
                <ActivityPage />
              ) : active === "account" ? (
                <AccountPage />
              ) : active === "admin" ? (
                <AdminPage />
              ) : (
                <SettingsPage />
              )}
                </Suspense>
              </ErrorBoundary>
            </motion.div>
          </AnimatePresence>
        </div>
        </main>
        {selectedEmployee && (
          <EmployeeWorkspacePanel
            employee={selectedEmployee}
            onClose={() => setSelectedEmployee(null)}
            onPauseResume={handlePauseResume}
            onReassign={handleReassign}
          />
        )}
        {(active === "coding" || active === "company") && (
          <ThinkingCycleViz
            currentStage={thinkingStage}
            stageProgress={thinkingProgress}
            onSelectStage={setThinkingStage}
          />
        )}
        {observatoryOpen && (
          <ModelObservatory
            onRunInference={async (provider, model) => {
              try {
                const res = await runFreeModelInference({
                  prompt: "Say hello from NEURON TITAN X workforce.",
                  provider_name: provider,
                  model_id: model,
                  max_tokens: 64,
                });
                recordDiagnostic(
                  "info",
                  `Inference via ${provider}/${model}: ${res.text?.slice(0, 80)}`
                );
              } catch (err) {
                recordDiagnostic(
                  "warn",
                  `Inference failed via ${provider}/${model}: ${err instanceof Error ? err.message : String(err)}`
                );
              }
            }}
          />
        )}
        <button
          type="button"
          onClick={() => setObservatoryOpen((o) => !o)}
          style={{
            ...neuronCardStyle(),
            position: "fixed",
            bottom: 20,
            right: 20,
            padding: "10px 14px",
            zIndex: 60,
            cursor: "pointer",
            fontSize: 11,
            fontWeight: 600,
            color: NEURON_COLORS.cyan,
            border: `1px solid ${NEURON_COLORS.borderGlass}`,
          }}
        >
          {observatoryOpen ? "Hide Observatory" : "Model Observatory"}
        </button>
      </HQShell>
  </AuthProvider>
  );
}

export default App;
