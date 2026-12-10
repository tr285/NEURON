import { NEURON_COLORS, neuronGlassStyle } from "../../lib/neuronTheme";

export type ThinkingStage =
  | "understand"
  | "think"
  | "research"
  | "plan"
  | "execute"
  | "verify"
  | "review"
  | "deliver"
  | "learn";

const STAGE_LABELS: Record<ThinkingStage, string> = {
  understand: "Understand",
  think: "Think",
  research: "Research",
  plan: "Plan",
  execute: "Execute",
  verify: "Verify",
  review: "Review",
  deliver: "Deliver",
  learn: "Learn",
};

const STAGE_ACCENTS: Record<ThinkingStage, keyof typeof NEURON_COLORS> = {
  understand: "cyan",
  think: "violet",
  research: "indigo",
  plan: "electricBlue",
  execute: "emerald",
  verify: "amber",
  review: "cyan",
  deliver: "emerald",
  learn: "violet",
};

interface ThinkingCycleVizProps {
  currentStage: ThinkingStage | null;
  stageProgress: Record<ThinkingStage, number>; // 0..1 per stage
  onSelectStage?: (stage: ThinkingStage) => void;
}

export function ThinkingCycleViz({
  currentStage,
  stageProgress,
  onSelectStage,
}: ThinkingCycleVizProps) {
  const stages: ThinkingStage[] = [
    "understand",
    "think",
    "research",
    "plan",
    "execute",
    "verify",
    "review",
    "deliver",
    "learn",
  ];

  const activeIndex = currentStage ? stages.indexOf(currentStage) : -1;

  return (
    <div
      style={{
        ...neuronGlassStyle(),
        position: "fixed",
        left: 20,
        top: 80,
        width: 300,
        padding: 16,
        zIndex: 50,
        pointerEvents: "auto",
        fontFamily:
          "-apple-system, BlinkMacSystemFont, SF Pro Text, Inter, Segoe UI, sans-serif",
      }}
    >
      <div style={{ color: NEURON_COLORS.cyan }}>
        <div
          style={{
            fontSize: 10,
            textTransform: "uppercase",
            letterSpacing: 0.1,
            marginBottom: 12,
            color: NEURON_COLORS.textSecondary,
            display: "flex",
            alignItems: "center",
            gap: 6,
          }}
        >
          <span style={{ width: 6, height: 6, borderRadius: "50%", background: NEURON_COLORS.cyan, boxShadow: `0 0 8px ${NEURON_COLORS.cyan}` }} />
          Thinking Cycle
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          {stages.map((stage, idx) => {
            const isActive = idx === activeIndex;
            const isDone = idx < activeIndex;
            const progress = stageProgress[stage];
            const accent = NEURON_COLORS[STAGE_ACCENTS[stage]];
            const done = isDone || progress >= 1;
            return (
              <button
                key={stage}
                type="button"
                onClick={() => onSelectStage?.(stage)}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 10,
                  padding: "8px 10px",
                  borderRadius: 8,
                  border: `1px solid ${isActive ? accent : NEURON_COLORS.borderMuted}`,
                  background: isActive
                    ? `rgba(${accent === "#38bdf8" ? "56,189,248" : "0,0,0"},0.15)`
                    : done
                    ? `rgba(52, 217, 153, 0.10)`
                    : "transparent",
                  color: isActive ? accent : done ? NEURON_COLORS.emerald : NEURON_COLORS.textSecondary,
                  fontSize: 12.5,
                  fontWeight: isActive ? 600 : 400,
                  cursor: "pointer",
                  transition: "all 0.2s ease",
                  textAlign: "left",
                }}
              >
                <span style={{ fontSize: 10, color: NEURON_COLORS.textMuted, minWidth: 26 }}>
                  {idx + 1}
                </span>
                <span style={{ flex: 1 }}>{STAGE_LABELS[stage]}</span>
                <div
                  style={{
                    width: 64,
                    height: 6,
                    background: "rgba(255,255,255,0.06)",
                    borderRadius: 3,
                    overflow: "hidden",
                    position: "relative",
                  }}
                >
                  <div
                    style={{
                      width: `${Math.round(progress * 100)}%`,
                      height: "100%",
                      background: done ? NEURON_COLORS.emerald : accent,
                      boxShadow: done ? `0 0 10px ${NEURON_COLORS.emerald}` : `0 0 10px ${accent}`,
                      transition: "width 0.3s ease",
                    }}
                  />
                  {done && (
                    <div
                      style={{
                        position: "absolute",
                        right: 2,
                        top: -6,
                        fontSize: 9,
                        color: NEURON_COLORS.emerald,
                      }}
                    >
                      ✓
                    </div>
                  )}
                </div>
              </button>
            );
          })}
        </div>
        {currentStage && (
          <div
            style={{
              marginTop: 14,
              paddingTop: 12,
              borderTop: `1px solid ${NEURON_COLORS.borderMuted}`,
              fontSize: 11,
              color: NEURON_COLORS.textSecondary,
              lineHeight: 1.5,
            }}
          >
            Current stage: <span style={{ color: NEURON_COLORS.cyan, fontWeight: 600 }}>{STAGE_LABELS[currentStage]}</span>
          </div>
        )}
      </div>
    </div>
  );
}
