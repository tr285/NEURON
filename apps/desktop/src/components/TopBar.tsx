import { Bell, PanelTop, ShieldCheck, Users } from "lucide-react";
import { toggleFloatingWindow } from "../lib/tauri";
import type { NavSection } from "../lib/types";

interface TopBarProps {
  title: string;
  projectCount: number;
  activeAgents: number;
  unreadNotifications: number;
  backendStatus: "healthy" | "degraded" | "offline" | "loading";
  onNavigate: (section: NavSection) => void;
}

export function TopBar({
  title,
  projectCount,
  activeAgents,
  unreadNotifications,
  backendStatus,
  onNavigate,
}: TopBarProps) {
  return (
    <header className="flex h-12 shrink-0 items-center justify-between border-b border-zinc-800/80 bg-obsidian-900/90 px-5 backdrop-blur select-none">
      <div className="flex items-center gap-3">
        <h2 className="text-sm font-semibold tracking-tight text-zinc-100">
          {title}
        </h2>
        <span className="rounded-md border border-zinc-800 bg-obsidian-950 px-2 py-0.5 font-mono text-[10px] text-zinc-400">
          {projectCount} {projectCount === 1 ? "project" : "projects"}
        </span>
      </div>

      <div className="flex items-center gap-2.5 text-[11px]">
        <div className="hidden sm:flex items-center gap-1.5 rounded-md border border-zinc-800/80 bg-obsidian-950/80 px-2.5 py-1 text-zinc-300">
          <Users className="h-3.5 w-3.5 text-cyan-400" />
          <span className="tabular-nums">{activeAgents} active agents</span>
        </div>

        <div className="flex items-center gap-1.5 rounded-md border border-zinc-800/80 bg-obsidian-950/80 px-2.5 py-1 text-zinc-300">
          <ShieldCheck
            className={`h-3.5 w-3.5 ${
              backendStatus === "healthy"
                ? "text-emerald-400"
                : backendStatus === "degraded"
                  ? "text-amber-400"
                  : "text-rose-400"
            }`}
          />
          <span className="capitalize">{backendStatus}</span>
        </div>

        <button
          type="button"
          onClick={() => onNavigate("activity")}
          className="relative inline-flex items-center gap-1.5 rounded-md border border-zinc-800/80 bg-obsidian-950/80 px-2.5 py-1 text-zinc-300 transition-colors hover:border-cyan-500/40 hover:text-zinc-100"
          title="Proactive Notifications & Activity"
        >
          <Bell className="h-3.5 w-3.5 text-cyan-400" />
          <span className="tabular-nums">{unreadNotifications}</span>
        </button>

        <button
          type="button"
          onClick={() => void toggleFloatingWindow()}
          className="inline-flex items-center gap-1.5 rounded-md border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1 font-medium text-cyan-300 transition-colors hover:bg-cyan-500/20"
          title="Toggle Quick Brain Floating Window (⌥Space)"
        >
          <PanelTop className="h-3.5 w-3.5" />
          <span className="hidden md:inline">Quick Brain</span>
        </button>
      </div>
    </header>
  );
}
