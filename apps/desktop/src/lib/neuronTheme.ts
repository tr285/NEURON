/**
 * NEURON TITAN X — THE LIVING INTELLIGENCE UNIVERSE
 * Design system tokens. Single source of truth for colors, materials, motion,
 * and spatial layout. All UI derives from here.
 */
import type { CSSProperties } from "react";

// ============================================================================
// COLOR PALETTE — Deep obsidian spatial environment with controlled highlights
// ============================================================================
export const NEURON_COLORS = {
  obsidian: "#07090f",
  obsidianSoft: "#0c101b",
  obsidianCard: "#111726",
  obsidianElevated: "#171f33",
  borderMuted: "#1f2937",
  borderGlass: "rgba(72, 221, 245, 0.10)",
  borderActive: "rgba(56, 189, 248, 0.45)",
  textPrimary: "#f4f7fb",
  textSecondary: "#8a97a8",
  textMuted: "#475569",
  cyan: "#38bdf8",
  electricBlue: "#48DDF5",
  violet: "#a78bfa",
  amber: "#fbbf24",
  emerald: "#34d399",
  rose: "#fb7185",
  indigo: "#818cf8",
  success: "#34d399",
  warning: "#fbbf24",
  error: "#fb7185",
  info: "#38bdf8",
} as const;

// ============================================================================
// MATERIALS — glass / emissive / surface descriptions (Three.js friendly)
// ============================================================================
export const NEURON_MATERIALS = {
  glass: {
    color: "#0a1424",
    opacity: 0.22,
    roughness: 0.08,
    metalness: 0.15,
    transmission: 0.4,
    thickness: 0.5,
  },
  glassPanel: {
    color: "#0c101b",
    opacity: 0.6,
    roughness: 0.12,
    metalness: 0.3,
  },
  emissivePanel: {
    color: "#050a12",
    emissive: "#38bdf8",
    emissiveIntensity: 0.35,
    roughness: 0.1,
    metalness: 0.2,
  },
  obsidianFloor: {
    color: "#07090f",
    roughness: 0.14,
    metalness: 0.6,
  },
  neuralWire: {
    color: "#38bdf8",
    emissive: "#38bdf8",
    emissiveIntensity: 1.2,
  },
} as const;

// ============================================================================
// MOTION — purposeful, restrained, reduced-motion respecting
// ============================================================================
export const NEURON_MOTION = {
  fast: { type: "spring", stiffness: 400, damping: 28 },
  smooth: { type: "spring", stiffness: 220, damping: 22 },
  gentle: { type: "spring", stiffness: 120, damping: 18 },
  fade: { duration: 0.2 },
  slide: { duration: 0.25, ease: [0.23, 1, 0.32, 1] },
} as const;

// ============================================================================
// LAYOUT — spatial shell dimensions
// ============================================================================
export const NEURON_LAYOUT = {
  shellWidth: 260,
  headerHeight: 64,
  panelWidth: 420,
  cardRadius: 16,
  glassRadius: 24,
} as const;

// ============================================================================
// CSS custom properties applied to document root
// ============================================================================
export const NEURON_CSS_VARS: Record<string, string> = {
  "--neuron-bg": NEURON_COLORS.obsidian,
  "--neuron-bg-soft": NEURON_COLORS.obsidianSoft,
  "--neuron-card": NEURON_COLORS.obsidianCard,
  "--neuron-card-elevated": NEURON_COLORS.obsidianElevated,
  "--neuron-border-muted": NEURON_COLORS.borderMuted,
  "--neuron-border-glass": NEURON_COLORS.borderGlass,
  "--neuron-border-active": NEURON_COLORS.borderActive,
  "--neuron-text-primary": NEURON_COLORS.textPrimary,
  "--neuron-text-secondary": NEURON_COLORS.textSecondary,
  "--neuron-text-muted": NEURON_COLORS.textMuted,
  "--neuron-cyan": NEURON_COLORS.cyan,
  "--neuron-electric-blue": NEURON_COLORS.electricBlue,
  "--neuron-violet": NEURON_COLORS.violet,
  "--neuron-amber": NEURON_COLORS.amber,
  "--neuron-emerald": NEURON_COLORS.emerald,
  "--neuron-rose": NEURON_COLORS.rose,
  "--neuron-shell-width": `${NEURON_LAYOUT.shellWidth}px`,
  "--neuron-header-height": `${NEURON_LAYOUT.headerHeight}px`,
  "--neuron-panel-width": `${NEURON_LAYOUT.panelWidth}px`,
  "--neuron-card-radius": `${NEURON_LAYOUT.cardRadius}px`,
  "--neuron-glass-radius": `${NEURON_LAYOUT.glassRadius}px`,
};

// ============================================================================
// Helpers
// ============================================================================
export function applyNeuronTheme() {
  if (typeof document === "undefined") return;
  const root = document.documentElement;
  Object.entries(NEURON_CSS_VARS).forEach(([k, v]) => {
    root.style.setProperty(k, v);
  });
  root.style.colorScheme = "dark";
}

export function neuronGlassStyle(extra?: CSSProperties): CSSProperties {
  return {
    background: `rgba(12, 16, 27, 0.62)`,
    backdropFilter: "blur(20px) saturate(1.2)",
    WebkitBackdropFilter: "blur(20px) saturate(1.2)",
    border: `1px solid ${NEURON_COLORS.borderGlass}`,
    borderRadius: NEURON_LAYOUT.glassRadius,
    boxShadow: "0 8px 32px rgba(0,0,0,0.5)",
    ...extra,
  };
}

export function neuronCardStyle(extra?: CSSProperties): CSSProperties {
  return {
    background: NEURON_COLORS.obsidianCard,
    border: `1px solid ${NEURON_COLORS.borderMuted}`,
    borderRadius: NEURON_LAYOUT.cardRadius,
    ...extra,
  };
}

export type NeuronAccent = "cyan" | "electricBlue" | "violet" | "amber" | "emerald" | "rose" | "indigo";

export function neuronAccentColor(a: NeuronAccent): string {
  return NEURON_COLORS[a];
}

