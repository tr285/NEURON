"""Task State Machine for NEURON TITAN X employees.

Defines valid state transitions for employee tasks:

    CREATED → ASSIGNED → ANALYZING → RESEARCHING → PLANNING → EXECUTING
        → TESTING → REVIEWING → [BLOCKED | WAITING_FOR_APPROVAL | COMPLETED | FAILED]

Prevents:
  * Duplicate assignments
  * Conflicting file edits (same file, two employees, same time)
  * Infinite agent loops (retry limits)
  * Skipping required steps (can't COMPLETE without VERIFY + REVIEW)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class TaskState(str, Enum):
    CREATED = "created"
    ASSIGNED = "assigned"
    ANALYZING = "analyzing"
    RESEARCHING = "researching"
    PLANNING = "planning"
    EXECUTING = "executing"
    TESTING = "testing"
    REVIEWING = "reviewing"
    BLOCKED = "blocked"
    WAITING_FOR_APPROVAL = "waiting_for_approval"
    COMPLETED = "completed"
    FAILED = "failed"


VALID_TRANSITIONS: dict[TaskState, set[TaskState]] = {
    TaskState.CREATED: {TaskState.ASSIGNED, TaskState.FAILED},
    TaskState.ASSIGNED: {TaskState.ANALYZING, TaskState.BLOCKED, TaskState.FAILED},
    TaskState.ANALYZING: {TaskState.RESEARCHING, TaskState.PLANNING, TaskState.BLOCKED, TaskState.FAILED},
    TaskState.RESEARCHING: {TaskState.PLANNING, TaskState.EXECUTING, TaskState.BLOCKED, TaskState.FAILED},
    TaskState.PLANNING: {TaskState.EXECUTING, TaskState.BLOCKED, TaskState.FAILED},
    TaskState.EXECUTING: {TaskState.TESTING, TaskState.BLOCKED, TaskState.WAITING_FOR_APPROVAL, TaskState.FAILED},
    TaskState.TESTING: {TaskState.REVIEWING, TaskState.BLOCKED, TaskState.FAILED},
    TaskState.REVIEWING: {TaskState.COMPLETED, TaskState.EXECUTING, TaskState.BLOCKED, TaskState.FAILED},
    TaskState.BLOCKED: {TaskState.ANALYZING, TaskState.EXECUTING, TaskState.FAILED, TaskState.CREATED},
    TaskState.WAITING_FOR_APPROVAL: {TaskState.EXECUTING, TaskState.BLOCKED, TaskState.FAILED, TaskState.CREATED},
    TaskState.COMPLETED: set(),
    TaskState.FAILED: {TaskState.CREATED, TaskState.ASSIGNED},
}

VERIFICATION_REQUIRED: set[TaskState] = {TaskState.COMPLETED}
RETRYABLE_FROM_FAILED: set[TaskState] = {TaskState.CREATED, TaskState.ASSIGNED}
MAX_RETRIES = 3


@dataclass
class TaskStateTransition:
    """Record of a single state transition."""

    task_id: str
    employee_id: str
    from_state: TaskState
    to_state: TaskState
    reason: str
    evidence: dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=__import__("time").time)

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "employee_id": self.employee_id,
            "from_state": self.from_state.value,
            "to_state": self.to_state.value,
            "reason": self.reason,
            "evidence": self.evidence,
            "created_at": self.created_at,
        }


@dataclass
class TaskStateContext:
    """Mutable context for a task's lifecycle."""

    task_id: str
    employee_id: str
    current_state: TaskState = TaskState.CREATED
    retry_count: int = 0
    max_retries: int = MAX_RETRIES
    transitions: list[TaskStateTransition] = field(default_factory=list)
    file_locks: dict[str, str] = field(default_factory=dict)
    verification_passed: bool = False
    review_passed: bool = False
    created_at: float = field(default_factory=__import__("time").time)
    updated_at: float = field(default_factory=__import__("time").time)

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "employee_id": self.employee_id,
            "current_state": self.current_state.value,
            "retry_count": self.retry_count,
            "max_retries": self.max_retries,
            "transitions": [t.to_dict() for t in self.transitions],
            "file_locks": dict(self.file_locks),
            "verification_passed": self.verification_passed,
            "review_passed": self.review_passed,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }




class TaskStateMachine:
    """Enforces valid task state transitions and tracks lifecycle."""

    def __init__(self, context: TaskStateContext | None = None) -> None:
        self.ctx = context or TaskStateContext(task_id="", employee_id="")

    def can_transition(self, to_state: TaskState) -> bool:
        allowed = VALID_TRANSITIONS.get(self.ctx.current_state, set())
        return to_state in allowed

    def transition(
        self,
        to_state: TaskState,
        employee_id: str,
        reason: str = "",
        evidence: dict[str, Any] | None = None,
    ) -> TaskStateTransition:
        if not self.can_transition(to_state):
            raise ValueError(
                f"Invalid transition {self.ctx.current_state.value} → {to_state.value} "
                f"for task {self.ctx.task_id}"
            )

        if to_state == TaskState.COMPLETED:
            if not (self.ctx.verification_passed and self.ctx.review_passed):
                raise ValueError(
                    f"Cannot complete task {self.ctx.task_id}: "
                    f"verification={self.ctx.verification_passed}, review={self.ctx.review_passed}"
                )

        if to_state in RETRYABLE_FROM_FAILED and self.ctx.current_state == TaskState.FAILED:
            self.ctx.retry_count += 1
            if self.ctx.retry_count > self.ctx.max_retries:
                raise ValueError(
                    f"Task {self.ctx.task_id} exceeded max retries ({self.ctx.max_retries})"
                )

        from_state = self.ctx.current_state
        transition = TaskStateTransition(
            task_id=self.ctx.task_id,
            employee_id=employee_id,
            from_state=from_state,
            to_state=to_state,
            reason=reason,
            evidence=evidence or {},
        )
        self.ctx.transitions.append(transition)
        self.ctx.current_state = to_state
        self.ctx.updated_at = __import__("time").time()
        return transition

    def acquire_file_lock(self, file_path: str, employee_id: str) -> bool:
        if file_path in self.ctx.file_locks:
            if self.ctx.file_locks[file_path] == employee_id:
                return True
            return False
        self.ctx.file_locks[file_path] = employee_id
        return True

    def release_file_lock(self, file_path: str, employee_id: str) -> bool:
        if self.ctx.file_locks.get(file_path) == employee_id:
            del self.ctx.file_locks[file_path]
            return True
        return False

    def is_file_locked(self, file_path: str) -> bool:
        return file_path in self.ctx.file_locks

    def file_lock_holder(self, file_path: str) -> str | None:
        return self.ctx.file_locks.get(file_path)

    def set_verification(self, passed: bool, evidence: dict[str, Any] | None = None) -> None:
        self.ctx.verification_passed = passed
        if evidence and self.ctx.transitions:
            self.ctx.transitions[-1].evidence.update(evidence)

    def set_review(self, passed: bool, evidence: dict[str, Any] | None = None) -> None:
        self.ctx.review_passed = passed
        if evidence and self.ctx.transitions:
            self.ctx.transitions[-1].evidence.update(evidence)

    def can_complete(self) -> bool:
        return (
            self.ctx.current_state == TaskState.REVIEWING
            and self.ctx.verification_passed
            and self.ctx.review_passed
        )

