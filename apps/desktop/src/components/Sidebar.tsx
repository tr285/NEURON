import {
  Activity,
  Brain,
  Building2,
  Cpu,
  Database,
  FileText,
  FolderGit2,
  FolderTree,
  GitFork,
  Globe,
  Layers,
  PanelTop,
  Radio,
  Settings,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Terminal,
  UserCircle,
} from "lucide-react";
import { toggleFloatingWindow } from "../lib/tauri";
import type { NavSection } from "../lib/types";

interface SidebarProps {
  active: NavSection;
  onSelect: (section: NavSection) => void;
  backendStatus: "healthy" | "degraded" | "offline" | "loading";
}

interface NavItem {
  id: NavSection;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

const NAV_ITEMS: NavItem[] = [
  { id: "overview", label: "Overview", icon: Activity },
  { id: "coding", label: "Autonomous Coding", icon: Terminal },
  { id: "product", label: "Product Intel", icon: Sparkles },
  { id: "organization", label: "Organization", icon: Layers },
  { id: "company", label: "Company HQ", icon: Building2 },
  { id: "director", label: "Director Mode", icon: ShieldAlert },
  { id: "mac_twin", label: "Mac Twin & Cmd", icon: Terminal },
  { id: "world", label: "Living World", icon: Globe },
  { id: "brain", label: "Neural Core", icon: Brain },
  { id: "projects", label: "Projects", icon: FolderGit2 },
  { id: "explorer", label: "Explorer", icon: FolderTree },
  { id: "memory", label: "Memory", icon: Database },
  { id: "graph", label: "Knowledge Graph", icon: GitFork },
  { id: "intelligence", label: "Intelligence", icon: Cpu },
  { id: "cnn", label: "Neural Model Lab", icon: Layers },
  { id: "reports", label: "Reports", icon: FileText },
  { id: "antigravity", label: "Antigravity", icon: Sparkles },
  { id: "activity", label: "Activity", icon: Radio },
  { id: "account", label: "Account", icon: UserCircle },
  { id: "admin", label: "Super Admin", icon: ShieldCheck },
  { id: "settings", label: "Settings", icon: Settings },
];

export function Sidebar({ active, onSelect, backendStatus }: SidebarProps) {
  const statusColor =
    backendStatus === "healthy"
      ? "bg-emerald-400"
      : backendStatus === "degraded"
        ? "bg-amber-400"
        : backendStatus === "loading"
          ? "bg-cyan-400 animate-pulse"
          : "bg-rose-500";

  const statusText =
    backendStatus === "healthy"
      ? "Backend Online"
      : backendStatus === "degraded"
        ? "Degraded"
        : backendStatus === "loading"
          ? "Connecting..."
          : "Backend Offline";

  return (
    <aside className="flex h-full w-60 shrink-0 flex-col border-r border-zinc-800/80 bg-obsidian-900/95 select-none">
      <div className="flex items-center justify-between border-b border-zinc-800/80 px-4 py-4">
        <div className="flex items-center gap-3 min-w-0">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-cyan-500/15 ring-1 ring-cyan-500/30">
            <Brain className="h-4 w-4 text-cyan-400" />
          </div>
          <div className="min-w-0">
            <div className="text-sm font-semibold tracking-wide text-zinc-100">
              NEURON
            </div>
            <div className="truncate text-[11px] text-zinc-500">
              Control Center
            </div>
          </div>
        </div>
        <button
          type="button"
          onClick={() => void toggleFloatingWindow()}
          title="Toggle Quick Brain Floating Window (⌥Space)"
          className="rounded-md border border-zinc-800 bg-obsidian-950 p-1.5 text-zinc-400 hover:border-cyan-500/40 hover:text-cyan-300"
        >
          <PanelTop className="h-3.5 w-3.5" />
        </button>
      </div>

      <nav className="flex-1 space-y-0.5 overflow-y-auto px-2.5 py-3">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = active === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelect(item.id)}
              className={`group flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-[13px] font-medium transition-colors ${
                isActive
                  ? "bg-zinc-800/90 text-zinc-100 ring-1 ring-cyan-500/30"
                  : "text-zinc-400 hover:bg-zinc-800/40 hover:text-zinc-200"
              }`}
            >
              <Icon
                className={`h-4 w-4 transition-colors ${
                  isActive
                    ? "text-cyan-400"
                    : "text-zinc-500 group-hover:text-zinc-300"
                }`}
              />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="border-t border-zinc-800/80 px-4 py-3">
        <div className="flex items-center justify-between text-xs">
          <span className="flex items-center gap-2 text-zinc-300">
            <span className={`h-2 w-2 rounded-full ${statusColor}`} />
            <span>{statusText}</span>
          </span>
          <span className="font-mono text-[10px] text-zinc-500">⌥Space</span>
        </div>
      </div>
    </aside>
  );
}
