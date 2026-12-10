import { useMemo } from "react";
import { LayoutDashboard, Home, Users, Briefcase, Zap, Brain, LayoutGrid, Network, Wand2, Monitor, Settings } from "lucide-react";
import { applyNeuronTheme, neuronGlassStyle, neuronCardStyle, NEURON_COLORS, NEURON_LAYOUT, NEURON_MOTION } from "../../lib/neuronTheme";
import { AnimatePresence, motion } from "framer-motion";
import type { NavSection } from "../../lib/types";

const NAV_ITEMS: Array<{ id: NavSection; label: string; icon: React.ComponentType<any> }> = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "command", label: "Command Chamber", icon: Zap },
  { id: "world", label: "Living HQ", icon: Home },
  { id: "company", label: "Workforce", icon: Users },
  { id: "projects", label: "Project Universe", icon: Briefcase },
  { id: "coding", label: "Coding Engine", icon: Zap },
  { id: "brain", label: "Neural Core", icon: Brain },
  { id: "memory", label: "Memory", icon: LayoutGrid },
  { id: "graph", label: "Knowledge Graph", icon: Network },
  { id: "intelligence", label: "Intelligence", icon: Wand2 },
  { id: "cnn", label: "Model Lab", icon: Monitor },
  { id: "settings", label: "Settings", icon: Settings },
];

const ICONS: Record<string, React.ComponentType<any>> = {
  overview: LayoutDashboard,
  command: Zap,
  world: Home,
  company: Users,
  projects: Briefcase,
  coding: Zap,
  brain: Brain,
  memory: LayoutGrid,
  graph: Network,
  intelligence: Wand2,
  cnn: Monitor,
  settings: Settings,
};

export interface CommandBarProps {
  active: NavSection;
  onSelect: (id: NavSection) => void;
  backendStatus: string;
}

export function CommandBar({ active, onSelect, backendStatus }: CommandBarProps) {
  applyNeuronTheme();
  const items = useMemo(() => NAV_ITEMS, []);

  return (
    <nav aria-label="NEURON command navigation" style={{ ...neuronGlassStyle(), width: NEURON_LAYOUT.shellWidth, height: "100vh", position: "fixed", left: 0, top: 0, zIndex: 40, display: "flex", flexDirection: "column" }}>
      <div style={{ padding: 20, display: "flex", alignItems: "center", gap: 10 }}>
        <div style={{ width: 28, height: 28, borderRadius: 8, background: `linear-gradient(135deg, ${NEURON_COLORS.cyan}, ${NEURON_COLORS.violet})`, boxShadow: `0 0 20px ${NEURON_COLORS.cyan}44`, display: "flex", alignItems: "center", justifyContent: "center" }}>
          <span style={{ fontSize: 14, fontWeight: 800, color: "#05070b" }}>N</span>
        </div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ fontSize: 15, fontWeight: 700, letterSpacing: -0.5, color: NEURON_COLORS.textPrimary, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>NEURON TITAN X</div>
          <div style={{ fontSize: 10, color: NEURON_COLORS.textMuted, marginTop: 2, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>Living Intelligence Universe</div>
        </div>
      </div>

      <div style={{ flex: 1, overflowY: "auto", padding: 12 }}>
        <AnimatePresence>
          {items.map((item) => {
            const IsActive = active === item.id;
            const Icon = ICONS[item.id] || item.icon;
            return (
              <motion.div key={item.id} initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -8 }} transition={NEURON_MOTION.fade} style={{ ...(IsActive ? { background: `rgba(56, 189, 248, 0.10)`, borderRight: `3px solid ${NEURON_COLORS.cyan}`, color: NEURON_COLORS.cyan } : { background: "transparent", color: NEURON_COLORS.textSecondary }), cursor: "pointer", borderRadius: NEURON_LAYOUT.cardRadius, padding: "10px 14px", display: "flex", alignItems: "center", gap: 12, fontSize: 12.5, fontWeight: 500, transition: "all 0.2s ease", userSelect: "none" }} onClick={() => onSelect(item.id)}>
                <Icon size={16} strokeWidth={2} />
                <span style={{ whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis", flex: 1, minWidth: 0 }}>{item.label}</span>
                <div style={{ width: 6, height: 6, borderRadius: "50%", background: IsActive ? NEURON_COLORS.cyan : "transparent", boxShadow: IsActive ? `0 0 10px ${NEURON_COLORS.cyan}` : "none", transition: "all 0.2s ease" }} />
              </motion.div>
            );
          })}
        </AnimatePresence>
      </div>

      <div style={{ padding: 16, borderTop: `1px solid ${NEURON_COLORS.borderMuted}` }}>
        <div style={{ fontSize: 10, textTransform: "uppercase", letterSpacing: 0.08, color: NEURON_COLORS.textMuted, marginBottom: 10 }}>System</div>
        <div style={{ ...neuronCardStyle(), padding: "10px 12px", display: "flex", alignItems: "center", gap: 10, cursor: "pointer", fontSize: 12, color: NEURON_COLORS.textSecondary }} onClick={() => onSelect("settings")}>
          <Settings size={14} strokeWidth={2} />
          <span style={{ flex: 1 }}>Settings</span>
          <span style={{ fontSize: 10, padding: "2px 6px", borderRadius: 6, background: backendStatus === "healthy" ? "rgba(52, 217, 153, 0.15)" : "rgba(251, 113, 133, 0.15)", color: backendStatus === "healthy" ? NEURON_COLORS.emerald : NEURON_COLORS.rose, border: `1px solid ${backendStatus === "healthy" ? NEURON_COLORS.emerald : NEURON_COLORS.rose}33` }}>{backendStatus === "healthy" ? "Online" : "Offline"}</span>
        </div>
      </div>
    </nav>
  );
}
