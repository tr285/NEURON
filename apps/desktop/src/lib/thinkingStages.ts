/**
 * Canonical thinking-stage definition for NEURON TITAN X employees.
 *
 * Frontend mirror of backend/cognitive/thinking_stages.py. Both must stay in
 * sync; the consistency test (tests/test_thinking_stages_consistency.py)
 * validates that frontend and backend cannot silently disagree about stage
 * order or legal transitions.
 *
 * Canonical workflow (9 stages):
 *
 *   UNDERSTAND → THINK → RESEARCH → PLAN → EXECUTE → VERIFY → REVIEW → DELIVER → LEARN
 */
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

export const STAGE_ORDER: ThinkingStage[] = [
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

export const STAGE_INDEX: Record<ThinkingStage, number> = {
  understand: 1,
  think: 2,
  research: 3,
  plan: 4,
  execute: 5,
  verify: 6,
  review: 7,
  deliver: 8,
  learn: 9,
};

export const STAGE_LABELS: Record<ThinkingStage, string> = {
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

export const GATE_STAGES: ThinkingStage[] = ["verify", "review"];

export const LEGAL_FORWARD: Record<ThinkingStage, ThinkingStage[]> = {
  understand: ["think"],
  think: ["research"],
  research: ["plan", "execute"],
  plan: ["execute"],
  execute: ["verify"],
  verify: ["review"],
  review: ["deliver"],
  deliver: ["learn"],
  learn: [],
};

export const RECOVERY_TRANSITIONS: string[] = [
  "blocked",
  "failed",
  "learn",
];

export const EXECUTION_STAGES: Set<ThinkingStage> = new Set([
  "execute",
  "verify",
  "review",
  "deliver",
]);

export interface StageDefinition {
  stage: ThinkingStage;
  position: number;
  label: string;
  isGate: boolean;
  isExecution: boolean;
  forwardTransitions: ThinkingStage[];
}

export function stageDefinition(stage: ThinkingStage): StageDefinition {
  return {
    stage,
    position: STAGE_INDEX[stage],
    label: STAGE_LABELS[stage],
    isGate: GATE_STAGES.includes(stage),
    isExecution: EXECUTION_STAGES.has(stage),
    forwardTransitions: LEGAL_FORWARD[stage],
  };
}

export function allStageDefinitions(): StageDefinition[] {
  return STAGE_ORDER.map(stageDefinition);
}

export function isLegalForwardTransition(
  fromStage: ThinkingStage,
  toStage: ThinkingStage,
): boolean {
  return LEGAL_FORWARD[fromStage].includes(toStage);
}

export function isRecoveryTransition(toStage: string): boolean {
  return RECOVERY_TRANSITIONS.includes(toStage as ThinkingStage);
}

export function nextStage(fromStage: ThinkingStage): ThinkingStage | null {
  const forward = LEGAL_FORWARD[fromStage];
  return forward.length > 0 ? forward[0] : null;
}

export function serializeForBackend(): Record<string, unknown> {
  return {
    stage_order: STAGE_ORDER,
    stage_index: STAGE_INDEX,
    stage_labels: STAGE_LABELS,
    gate_stages: GATE_STAGES,
    execution_stages: Array.from(EXECUTION_STAGES),
    legal_forward: Object.fromEntries(
      Object.entries(LEGAL_FORWARD).map(([k, v]) => [k, v])
    ),
    recovery_transitions: RECOVERY_TRANSITIONS,
  };
}

export function validateStageOrder(): string[] {
  const problems: string[] = [];
  const expectedCount = STAGE_ORDER.length;
  const positions = STAGE_ORDER.map((s) => STAGE_INDEX[s]);
  const expectedPositions = Array.from({ length: expectedCount }, (_, i) => i + 1);
  if (JSON.stringify(positions) !== JSON.stringify(expectedPositions)) {
    problems.push(
      `STAGE_ORDER positions are not 1..${expectedCount}: ${JSON.stringify(positions)}`
    );
  }
  // Every stage in STAGE_ORDER must have a label
  for (const s of STAGE_ORDER) {
    if (!(s in STAGE_LABELS)) {
      problems.push(`Missing label for stage: ${s}`);
    }
    if (!(s in STAGE_INDEX)) {
      problems.push(`Missing index for stage: ${s}`);
    }
  }
  return problems;
}
