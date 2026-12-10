"""Canonical thinking-stage definition for NEURON TITAN X employees.

Single source of truth used by backend and frontend so they cannot silently
disagree about stage order or legal transitions.

Canonical workflow (9 stages):

    UNDERSTAND → THINK → RESEARCH → PLAN → EXECUTE → VERIFY → REVIEW → DELIVER → LEARN
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any


class ThinkingStage(str, Enum):
    UNDERSTAND = "understand"
    THINK = "think"
    RESEARCH = "research"
    PLAN = "plan"
    EXECUTE = "execute"
    VERIFY = "verify"
    REVIEW = "review"
    DELIVER = "deliver"
    LEARN = "learn"


STAGE_ORDER: tuple[ThinkingStage, ...] = (
    ThinkingStage.UNDERSTAND,
    ThinkingStage.THINK,
    ThinkingStage.RESEARCH,
    ThinkingStage.PLAN,
    ThinkingStage.EXECUTE,
    ThinkingStage.VERIFY,
    ThinkingStage.REVIEW,
    ThinkingStage.DELIVER,
    ThinkingStage.LEARN,
)

STAGE_INDEX: dict[ThinkingStage, int] = {
    stage: idx + 1 for idx, stage in enumerate(STAGE_ORDER)
}

STAGE_LABELS: dict[ThinkingStage, str] = {
    ThinkingStage.UNDERSTAND: "Understand",
    ThinkingStage.THINK: "Think",
    ThinkingStage.RESEARCH: "Research",
    ThinkingStage.PLAN: "Plan",
    ThinkingStage.EXECUTE: "Execute",
    ThinkingStage.VERIFY: "Verify",
    ThinkingStage.REVIEW: "Review",
    ThinkingStage.DELIVER: "Deliver",
    ThinkingStage.LEARN: "Learn",
}

GATE_STAGES: tuple[ThinkingStage, ...] = (
    ThinkingStage.VERIFY,
    ThinkingStage.REVIEW,
)

LEGAL_FORWARD: dict[ThinkingStage, tuple[ThinkingStage, ...]] = {
    ThinkingStage.UNDERSTAND: (ThinkingStage.THINK,),
    ThinkingStage.THINK: (ThinkingStage.RESEARCH,),
    ThinkingStage.RESEARCH: (ThinkingStage.PLAN, ThinkingStage.EXECUTE),
    ThinkingStage.PLAN: (ThinkingStage.EXECUTE,),
    ThinkingStage.EXECUTE: (ThinkingStage.VERIFY,),
    ThinkingStage.VERIFY: (ThinkingStage.REVIEW,),
    ThinkingStage.REVIEW: (ThinkingStage.DELIVER,),
    ThinkingStage.DELIVER: (ThinkingStage.LEARN,),
    ThinkingStage.LEARN: (),
}

RECOVERY_TRANSITIONS: tuple[str, ...] = (
    "blocked",
    "failed",
    "learn",
)

# Stages that record an employee "working" vs "available" distinction.
EXECUTION_STAGES: frozenset[ThinkingStage] = frozenset(
    {
        ThinkingStage.EXECUTE,
        ThinkingStage.VERIFY,
        ThinkingStage.REVIEW,
        ThinkingStage.DELIVER,
    }
)

@dataclass(frozen=True)
class StageDefinition:
    stage: ThinkingStage
    position: int
    label: str
    is_gate: bool
    is_execution: bool
    forward_transitions: tuple[ThinkingStage, ...]


def stage_definition(stage: ThinkingStage) -> StageDefinition:
    return StageDefinition(
        stage=stage,
        position=STAGE_INDEX[stage],
        label=STAGE_LABELS[stage],
        is_gate=stage in GATE_STAGES,
        is_execution=stage in EXECUTION_STAGES,
        forward_transitions=LEGAL_FORWARD.get(stage, ()),
    )


def all_stage_definitions() -> tuple[StageDefinition, ...]:
    return tuple(stage_definition(s) for s in STAGE_ORDER)


def is_legal_forward_transition(
    from_stage: ThinkingStage, to_stage: ThinkingStage
) -> bool:
    return to_stage in LEGAL_FORWARD.get(from_stage, ())


def is_recovery_transition(to_stage: ThinkingStage) -> bool:
    return to_stage in RECOVERY_TRANSITIONS


def next_stage(from_stage: ThinkingStage) -> ThinkingStage | None:
    forward = LEGAL_FORWARD.get(from_stage, ())
    return forward[0] if forward else None


def validate_stage_order() -> list[str]:
    problems: list[str] = []
    expected_names = {s.name for s in ThinkingStage}
    label_names = {s.name for s in STAGE_LABELS}
    index_names = {s.name for s in STAGE_INDEX}
    if expected_names != label_names:
        problems.append(
            f"ThinkingStage enum ({sorted(expected_names)}) and STAGE_LABELS "
            f"({sorted(label_names)}) disagree."
        )
    if expected_names != index_names:
        problems.append(
            f"ThinkingStage enum ({sorted(expected_names)}) and STAGE_INDEX "
            f"({sorted(index_names)}) disagree."
        )
    positions = [STAGE_INDEX[s] for s in STAGE_ORDER]
    if positions != list(range(1, len(STAGE_ORDER) + 1)):
        problems.append(f"STAGE_ORDER positions are not 1..{len(STAGE_ORDER)}: {positions}")
    return problems


def serialize_for_frontend() -> dict[str, Any]:
    return {
        "stage_order": [s.value for s in STAGE_ORDER],
        "stage_index": {s.value: STAGE_INDEX[s] for s in STAGE_ORDER},
        "stage_labels": {s.value: STAGE_LABELS[s] for s in STAGE_ORDER},
        "gate_stages": [s.value for s in GATE_STAGES],
        "execution_stages": sorted(s.value for s in EXECUTION_STAGES),
        "legal_forward": {
            from_stage.value: [to.value for to in tos]
            for from_stage, tos in LEGAL_FORWARD.items()
        },
        "recovery_transitions": list(RECOVERY_TRANSITIONS),
    }
