"""Autonomous Thinking Engine — explicit 8-step reasoning cycle for NEURON employees.

Every employee follows this workflow before reporting completion:

    UNDERSTAND → THINK → RESEARCH → PLAN → EXECUTE → VERIFY → REVIEW → DELIVER → LEARN

Each step produces a concise DecisionRecord (summary + evidence + confidence).
No hidden chain-of-thought is exposed; only auditable decision summaries are stored.

An employee must NOT report a task as completed unless VERIFY + REVIEW pass.
"""
from __future__ import annotations

import json
import time
import uuid
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class ThinkingStep(str, Enum):
    UNDERSTAND = "understand"
    THINK = "think"
    RESEARCH = "research"
    PLAN = "plan"
    EXECUTE = "execute"
    VERIFY = "verify"
    REVIEW = "review"
    DELIVER = "deliver"
    LEARN = "learn"


class CycleStatus(str, Enum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"
    FAILED = "failed"


@dataclass
class DecisionRecord:
    """Concise, auditable output of a single thinking step."""

    step: str
    employee_id: str
    task_id: str
    summary: str  # human-readable one-line decision summary
    evidence: dict[str, Any]  # what was inspected / relied upon
    confidence: float  # 0.0 - 1.0
    decision: str  # the actual decision / conclusion
    blockers: list[str] = field(default_factory=list)
    next_step: str | None = None
    created_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["step"] = self.step.value if isinstance(self.step, ThinkingStep) else self.step
        return d


@dataclass
class ThinkingCycleResult:
    """Full cycle output for one task."""

    cycle_id: str
    employee_id: str
    task_id: str
    status: CycleStatus
    steps: list[DecisionRecord] = field(default_factory=list)
    final_deliverable: str = ""
    verification_passed: bool = False
    review_passed: bool = False
    total_latency_ms: float = 0.0
    created_at: float = field(default_factory=time.time)
    completed_at: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "cycle_id": self.cycle_id,
            "employee_id": self.employee_id,
            "task_id": self.task_id,
            "status": self.status.value,
            "steps": [s.to_dict() for s in self.steps],
            "final_deliverable": self.final_deliverable,
            "verification_passed": self.verification_passed,
            "review_passed": self.review_passed,
            "total_latency_ms": self.total_latency_ms,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
        }

    def current_step(self) -> ThinkingStep | None:
        """Return the last step executed, or None if cycle hasn't started."""
        if not self.steps:
            return None
        return ThinkingStep(self.steps[-1].step)

    def step_completed(self, step: ThinkingStep) -> bool:
        return any(s.step == step.value for s in self.steps)

    def blocker_for(self, step: ThinkingStep) -> str | None:
        for s in self.steps:
            if s.step == step.value and s.blockers:
                return "; ".join(s.blockers)
        return None


class ThinkingCycleManager:
    """Orchestrates the 8-step thinking cycle for one employee task.

    Responsibilities:
      * Track which steps have been completed
      * Enforce ordering (can't VERIFY before EXECUTE, etc.)
      * Store DecisionRecords (auditable summaries, not hidden CoT)
      * Gate completion on VERIFY + REVIEW passing
    """

    REQUIRED_ORDER: tuple[ThinkingStep, ...] = (
        ThinkingStep.UNDERSTAND,
        ThinkingStep.THINK,
        ThinkingStep.RESEARCH,
        ThinkingStep.PLAN,
        ThinkingStep.EXECUTE,
        ThinkingStep.VERIFY,
        ThinkingStep.REVIEW,
        ThinkingStep.DELIVER,
        ThinkingStep.LEARN,
    )

    GATE_STEPS: tuple[ThinkingStep, ...] = (ThinkingStep.VERIFY, ThinkingStep.REVIEW)

    def __init__(self, employee_id: str, task_id: str) -> None:
        self.employee_id = employee_id
        self.task_id = task_id
        self.cycle_id = f"cycle-{uuid.uuid4().hex[:12]}"
        self.result = ThinkingCycleResult(
            cycle_id=self.cycle_id,
            employee_id=employee_id,
            task_id=task_id,
            status=CycleStatus.IN_PROGRESS,
        )
        self._step_index = 0
        self._started_at = time.time()

    def can_proceed_to(self, step: ThinkingStep) -> bool:
        try:
            target_idx = self.REQUIRED_ORDER.index(step)
        except ValueError:
            return False
        for i in range(target_idx):
            if not self.result.step_completed(self.REQUIRED_ORDER[i]):
                return False
        return True

    def next_expected_step(self) -> ThinkingStep | None:
        for step in self.REQUIRED_ORDER:
            if not self.result.step_completed(step):
                return step
        return None

    def is_complete(self) -> bool:
        return self.result.status == CycleStatus.COMPLETED

    def is_blocked(self) -> bool:
        return self.result.status == CycleStatus.BLOCKED

    def record_step(
        self,
        step: ThinkingStep,
        *,
        summary: str,
        evidence: dict[str, Any] | None = None,
        confidence: float = 0.5,
        decision: str = "",
        blockers: list[str] | None = None,
        next_step: ThinkingStep | None = None,
    ) -> DecisionRecord:
        if not self.can_proceed_to(step):
            prereqs = [
                s.value
                for s in self.REQUIRED_ORDER
                if self.REQUIRED_ORDER.index(s) < self.REQUIRED_ORDER.index(step)
                and not self.result.step_completed(s)
            ]
            raise ValueError(
                f"Cannot record step '{step.value}': incomplete prerequisites: {prereqs}"
            )

        record = DecisionRecord(
            step=step,
            employee_id=self.employee_id,
            task_id=self.task_id,
            summary=summary,
            evidence=evidence or {},
            confidence=max(0.0, min(1.0, confidence)),
            decision=decision,
            blockers=list(blockers or []),
            next_step=next_step.value if next_step else None,
        )
        self.result.steps.append(record)

        try:
            idx = self.REQUIRED_ORDER.index(step)
            if idx >= self._step_index:
                self._step_index = idx + 1
        except ValueError:
            pass

        return record

    def gate_passed(self) -> bool:
        for gate_step in self.GATE_STEPS:
            if not self.result.step_completed(gate_step):
                return False
            rec = self._last_record_for(gate_step)
            if rec and rec.confidence < 0.5:
                return False
        return True

    def _last_record_for(self, step: ThinkingStep) -> DecisionRecord | None:
        for s in reversed(self.result.steps):
            if s.step == step.value:
                return s
        return None

    def complete(
        self,
        *,
        final_deliverable: str,
        verification_passed: bool,
        review_passed: bool,
    ) -> ThinkingCycleResult:
        self.result.final_deliverable = final_deliverable
        self.result.verification_passed = verification_passed
        self.result.review_passed = review_passed
        self.result.completed_at = time.time()
        self.result.total_latency_ms = round(
            (self.result.completed_at - self._started_at) * 1000.0, 1
        )

        if not (verification_passed and review_passed):
            self.result.status = CycleStatus.BLOCKED
            raise ValueError(
                "Cycle cannot complete: VERIFY and REVIEW must both pass "
                f"(verify={verification_passed}, review={review_passed})."
            )

        self.result.status = CycleStatus.COMPLETED
        return self.result

    def fail(self, reason: str) -> ThinkingCycleResult:
        self.result.status = CycleStatus.FAILED
        self.result.completed_at = time.time()
        self.result.total_latency_ms = round(
            (self.result.completed_at - self._started_at) * 1000.0, 1
        )
        self.record_step(
            ThinkingStep.LEARN,
            summary=f"Task failed: {reason}",
            evidence={"failure_reason": reason},
            confidence=1.0,
            decision="Record failure for future learning",
            blockers=[reason],
        )
        return self.result

    def block(self, reason: str) -> ThinkingCycleResult:
        self.result.status = CycleStatus.BLOCKED
        self.result.completed_at = time.time()
        self.result.total_latency_ms = round(
            (self.result.completed_at - self._started_at) * 1000.0, 1
        )
        return self.result


