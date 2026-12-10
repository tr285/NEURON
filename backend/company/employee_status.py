"""Canonical employee status definition for NEURON TITAN X.

Single source of truth for employee lifecycle status. Distinguishes task
assignment from actual execution so an employee never appears to be working
simply because a task was assigned.

Canonical statuses:

    AVAILABLE → ASSIGNED → ANALYZING → RESEARCHING → PLANNING → EXECUTING
        → VERIFYING → REVIEWING → [WAITING | BLOCKED | PAUSED | FAILED | OFFLINE]

Every transition records a reason. Stale statuses are detected via TTL and
recovered after backend restart.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class EmployeeStatus(str, Enum):
    AVAILABLE = "available"
    ASSIGNED = "assigned"
    ANALYZING = "analyzing"
    RESEARCHING = "researching"
    PLANNING = "planning"
    EXECUTING = "executing"
    VERIFYING = "verifying"
    REVIEWING = "reviewing"
    WAITING = "waiting"
    BLOCKED = "blocked"
    PAUSED = "paused"
    FAILED = "failed"
    OFFLINE = "offline"


EXECUTION_STATUSES: frozenset[EmployeeStatus] = frozenset(
    {
        EmployeeStatus.EXECUTING,
        EmployeeStatus.VERIFYING,
        EmployeeStatus.REVIEWING,
    }
)

BUSY_STATUSES: frozenset[EmployeeStatus] = frozenset(
    {
        EmployeeStatus.ASSIGNED,
        EmployeeStatus.ANALYZING,
        EmployeeStatus.RESEARCHING,
        EmployeeStatus.PLANNING,
        EmployeeStatus.EXECUTING,
        EmployeeStatus.VERIFYING,
        EmployeeStatus.REVIEWING,
        EmployeeStatus.WAITING,
        EmployeeStatus.BLOCKED,
        EmployeeStatus.PAUSED,
    }
)

STALENESS_TTL_SECONDS = 300


LEGAL_TRANSITIONS: dict[EmployeeStatus, tuple[EmployeeStatus, ...]] = {
    EmployeeStatus.AVAILABLE: (EmployeeStatus.ASSIGNED,),
    EmployeeStatus.ASSIGNED: (
        EmployeeStatus.ANALYZING,
        EmployeeStatus.BLOCKED,
        EmployeeStatus.FAILED,
        EmployeeStatus.PAUSED,
    ),
    EmployeeStatus.ANALYZING: (
        EmployeeStatus.RESEARCHING,
        EmployeeStatus.PLANNING,
        EmployeeStatus.BLOCKED,
        EmployeeStatus.FAILED,
        EmployeeStatus.PAUSED,
    ),
    EmployeeStatus.RESEARCHING: (
        EmployeeStatus.PLANNING,
        EmployeeStatus.EXECUTING,
        EmployeeStatus.BLOCKED,
        EmployeeStatus.FAILED,
        EmployeeStatus.PAUSED,
    ),
    EmployeeStatus.PLANNING: (
        EmployeeStatus.EXECUTING,
        EmployeeStatus.BLOCKED,
        EmployeeStatus.FAILED,
        EmployeeStatus.PAUSED,
    ),
    EmployeeStatus.EXECUTING: (
        EmployeeStatus.VERIFYING,
        EmployeeStatus.BLOCKED,
        EmployeeStatus.FAILED,
        EmployeeStatus.PAUSED,
        EmployeeStatus.WAITING,
    ),
    EmployeeStatus.VERIFYING: (
        EmployeeStatus.REVIEWING,
        EmployeeStatus.EXECUTING,
        EmployeeStatus.BLOCKED,
        EmployeeStatus.FAILED,
        EmployeeStatus.PAUSED,
    ),
    EmployeeStatus.REVIEWING: (
        EmployeeStatus.AVAILABLE,
        EmployeeStatus.EXECUTING,
        EmployeeStatus.BLOCKED,
        EmployeeStatus.FAILED,
        EmployeeStatus.PAUSED,
    ),
    EmployeeStatus.WAITING: (
        EmployeeStatus.EXECUTING,
        EmployeeStatus.BLOCKED,
        EmployeeStatus.FAILED,
        EmployeeStatus.PAUSED,
    ),
    EmployeeStatus.BLOCKED: (
        EmployeeStatus.ANALYZING,
        EmployeeStatus.EXECUTING,
        EmployeeStatus.AVAILABLE,
        EmployeeStatus.FAILED,
        EmployeeStatus.PAUSED,
    ),
    EmployeeStatus.PAUSED: (
        EmployeeStatus.AVAILABLE,
        EmployeeStatus.BLOCKED,
        EmployeeStatus.FAILED,
    ),
    EmployeeStatus.FAILED: (
        EmployeeStatus.AVAILABLE,
        EmployeeStatus.ASSIGNED,
    ),
    EmployeeStatus.OFFLINE: (EmployeeStatus.AVAILABLE,),
}


@dataclass(frozen=True)
class StatusTransition:
    from_status: EmployeeStatus
    to_status: EmployeeStatus
    reason: str
    recorded_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "from_status": self.from_status.value,
            "to_status": self.to_status.value,
            "reason": self.reason,
            "recorded_at": self.recorded_at,
            "metadata": self.metadata,
        }


@dataclass(frozen=True)
class EmployeeStatusContext:
    employee_id: str
    current_status: EmployeeStatus = EmployeeStatus.AVAILABLE
    reason: str = ""
    updated_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    transition_history: tuple[StatusTransition, ...] = field(default_factory=tuple)
    current_task_id: str | None = None
    waiting_reason: str | None = None
    block_reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "employee_id": self.employee_id,
            "current_status": self.current_status.value,
            "reason": self.reason,
            "updated_at": self.updated_at,
            "transition_history": [t.to_dict() for t in self.transition_history],
            "current_task_id": self.current_task_id,
            "waiting_reason": self.waiting_reason,
            "block_reason": self.block_reason,
        }


class EmployeeStatusMachine:
    def __init__(self, context: EmployeeStatusContext | None = None) -> None:
        self.ctx = context or EmployeeStatusContext(employee_id="")

    def is_executing(self) -> bool:
        return self.ctx.current_status in EXECUTION_STATUSES

    def is_busy(self) -> bool:
        return self.ctx.current_status in BUSY_STATUSES

    def is_available(self) -> bool:
        return self.ctx.current_status == EmployeeStatus.AVAILABLE

    def is_stale(self, now: datetime | None = None) -> bool:
        if self.ctx.current_status == EmployeeStatus.OFFLINE:
            return False
        now = now or datetime.now(timezone.utc)
        updated = datetime.fromisoformat(self.ctx.updated_at)
        return (now - updated).total_seconds() > STALENESS_TTL_SECONDS

    def can_transition(self, to_status: EmployeeStatus) -> bool:
        allowed = LEGAL_TRANSITIONS.get(self.ctx.current_status, ())
        return to_status in allowed

    def transition(
        self,
        to_status: EmployeeStatus,
        reason: str = "",
        task_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> StatusTransition:
        if not self.can_transition(to_status):
            raise ValueError(
                f"Invalid status transition {self.ctx.current_status.value} → "
                f"{to_status.value} for employee {self.ctx.employee_id}"
            )

        if to_status in EXECUTION_STATUSES and not task_id:
            raise ValueError(
                f"Cannot transition to {to_status.value} without a current_task_id."
            )

        if to_status == EmployeeStatus.WAITING and not reason:
            raise ValueError("WAITING status requires a reason.")

        if to_status == EmployeeStatus.BLOCKED and not reason:
            raise ValueError("BLOCKED status requires a reason.")

        from_status = self.ctx.current_status
        transition = StatusTransition(
            from_status=from_status,
            to_status=to_status,
            reason=reason,
            metadata=metadata or {},
        )
        history = (*self.ctx.transition_history, transition)

        waiting_reason = self.ctx.waiting_reason
        block_reason = self.ctx.block_reason
        if to_status == EmployeeStatus.WAITING:
            waiting_reason = reason
        elif to_status == EmployeeStatus.BLOCKED:
            block_reason = reason
        elif to_status in (EmployeeStatus.AVAILABLE, EmployeeStatus.EXECUTING):
            waiting_reason = None
            block_reason = None

        self.ctx = EmployeeStatusContext(
            employee_id=self.ctx.employee_id,
            current_status=to_status,
            reason=reason,
            updated_at=datetime.now(timezone.utc).isoformat(),
            transition_history=history,
            current_task_id=task_id if task_id else self.ctx.current_task_id,
            waiting_reason=waiting_reason,
            block_reason=block_reason,
        )
        return transition

    def recover_stale(self) -> EmployeeStatusContext:
        """Move a stale employee to OFFLINE. Bypasses legal-transition checks."""
        if self.is_stale() and self.ctx.current_status != EmployeeStatus.OFFLINE:
            from_status = self.ctx.current_status
            transition = StatusTransition(
                from_status=from_status,
                to_status=EmployeeStatus.OFFLINE,
                reason="Status stale; no update within TTL",
                metadata={"recovery": True},
            )
            history = (*self.ctx.transition_history, transition)
            self.ctx = EmployeeStatusContext(
                employee_id=self.ctx.employee_id,
                current_status=EmployeeStatus.OFFLINE,
                reason="Status stale; no update within TTL",
                updated_at=datetime.now(timezone.utc).isoformat(),
                transition_history=history,
                current_task_id=self.ctx.current_task_id,
                waiting_reason=None,
                block_reason=None,
            )
        return self.ctx

