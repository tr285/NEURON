import { Suspense, useCallback, useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { Sidebar } from "./components/Sidebar";
import { TopBar } from "./components/TopBar";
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
  fetchDashboardSummary,
  fetchNotifications,
  fetchOverview,
  fetchWorldState,
} from "./lib/api";
import { getRuntimeCapabilities } from "./lib/runtime/runtime";
import { getDiagnostics, recordDiagnostic, subscribeDiagnostics } from "./lib/runtime/diagnostics";
import { lazyWithRetry } from "./lib/runtime/lazyWithRetry";
import type { NavSection, OverviewResponse } from "./lib/types";

const LivingWorldPage = lazyWithRetry(
  () => import("./pages/LivingWorldPage").then((m) => ({ default: m.LivingWorldPage })),
  "LivingWorldPage"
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

export function App() {
  const isFloating =
    typeof window !== "undefined" &&
    new URLSearchParams(window.location.search).get("window") === "floating";

  if (isFloating) {
    return <FloatingWindow />;
  }

  return <MainControlCenter />;
}

function MainControlCenter() {
  const runtimeCaps = getRuntimeCapabilities();
  const [active, setActive] = useState<NavSection>("overview");
  const [overview, setOverview] = useState<OverviewResponse | null>(null);
  const [projectCount, setProjectCount] = useState(0);
  const [activeAgents, setActiveAgents] = useState(0);
  const [unreadNotifications, setUnreadNotifications] = useState(0);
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
      const [data, summary, world, notifs] = await Promise.all([
        fetchOverview(),
        fetchDashboardSummary().catch(() => null),
        fetchWorldState().catch(() => null),
        fetchNotifications().catch(() => []),
      ]);
      setOverview(data);
      if (summary) setProjectCount(summary.counts.projects);
      if (world) {
        setActiveAgents(world.agents.filter((a) => a.state !== "Idle").length);
      }
      setUnreadNotifications(notifs.filter((n) => n.status === "unread").length);
      setError(null);
      setLastUpdated(new Date().toLocaleTimeString());
      recordDiagnostic("info", `Backend overview synced (${data.health.status})`);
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
  }, [loadOverview]);

  const backendStatus = loading && !overview
    ? "loading"
    : overview
      ? overview.health.status
      : "offline";

  const sectionTitles: Record<NavSection, string> = {
    overview: "Overview",
    coding: "Autonomous Coding Engine",
    product: "Product Intelligence & Evolution",
    organization: "Organization & Leadership",
    company: "NEURON TITAN X — Virtual AI Company",
    director: "Human Director Mode",
    mac_twin: "Mac Digital Twin & Command Center",
    world: "Living World",
    brain: "Neural Core",
    projects: "Projects",
    explorer: "Code Explorer",
    memory: "Memory Explorer",
    graph: "Knowledge Graph",
    intelligence: "Context Intelligence",
    cnn: "Neural Model Lab",
    reports: "Technical Reports",
    antigravity: "Antigravity MCP Control Center",
    activity: "Live Activity & Notifications",
    account: "Account & Profile",
    admin: "Super Admin Console",
    settings: "Settings",
  };

  const isFullScreenWorld = active === "world";

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-obsidian-950 text-zinc-100">
      <Sidebar
        active={active}
        onSelect={setActive}
        backendStatus={backendStatus}
      />

      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <TopBar
          title={sectionTitles[active]}
          projectCount={projectCount}
          activeAgents={activeAgents}
          unreadNotifications={unreadNotifications}
          backendStatus={backendStatus}
          onNavigate={setActive}
        />

        <main className={isFullScreenWorld ? "flex-1 overflow-hidden" : "flex-1 overflow-y-auto px-8 py-6"}>
          <div className={isFullScreenWorld ? "h-full w-full" : "mx-auto max-w-7xl"}>
            {error && !isFullScreenWorld && (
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
            {showDiagnostics && !isFullScreenWorld && (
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
                className={isFullScreenWorld ? "h-full w-full" : ""}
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
    </div>
  </div>
  );
}

export default App;
