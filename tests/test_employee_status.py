"""Tests for the canonical EmployeeStatus machine (Phase G, Step 2)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from backend.company.employee_status import (  # noqa: E402
    BUSY_STATUSES,
    EXECUTION_STATUSES,
    EmployeeStatus,
    EmployeeStatusContext,
    EmployeeStatusMachine,
    LEGAL_TRANSITIONS,
    STALENESS_TTL_SECONDS,
)


def test_execution_statuses_are_busy() -> None:
    """An employee in an execution status is considered busy (not available)."""
    for status in EXECUTION_STATUSES:
        assert status in BUSY_STATUSES


def test_all_statuses_have_legal_transitions() -> None:
    """Every status must define at least one legal transition (even OFFLINE)."""
    for status in EmployeeStatus:
        assert status in LEGAL_TRANSITIONS, f"Missing transitions for {status}"


def test_available_to_assigned_transition() -> None:
    m = EmployeeStatusMachine(
        EmployeeStatusContext(employee_id="emp-1", current_status=EmployeeStatus.AVAILABLE)
    )
    t = m.transition(EmployeeStatus.ASSIGNED, reason="Task assigned", task_id="task-1")
    assert m.ctx.current_status == EmployeeStatus.ASSIGNED
    assert m.ctx.current_task_id == "task-1"
    assert t.to_status == EmployeeStatus.ASSIGNED
    assert len(m.ctx.transition_history) == 1


def test_executing_requires_task_id() -> None:
    m = EmployeeStatusMachine(
        EmployeeStatusContext(
            employee_id="emp-1",
            current_status=EmployeeStatus.PLANNING,
        )
    )
    with pytest.raises(ValueError, match="without a current_task_id"):
        m.transition(EmployeeStatus.EXECUTING, reason="Starting work")


def test_waiting_requires_reason() -> None:
    m = EmployeeStatusMachine(
        EmployeeStatusContext(employee_id="emp-1", current_status=EmployeeStatus.EXECUTING, current_task_id="task-1")
    )
    with pytest.raises(ValueError, match="WAITING status requires a reason"):
        m.transition(EmployeeStatus.WAITING, reason="", task_id="task-1")


def test_blocked_requires_reason() -> None:
    m = EmployeeStatusMachine(
        EmployeeStatusContext(employee_id="emp-1", current_status=EmployeeStatus.EXECUTING, current_task_id="task-1")
    )
    with pytest.raises(ValueError, match="BLOCKED status requires a reason"):
        m.transition(EmployeeStatus.BLOCKED, reason="", task_id="task-1")


def test_execution_status_is_executing() -> None:
    m = EmployeeStatusMachine(
        EmployeeStatusContext(employee_id="emp-1", current_status=EmployeeStatus.EXECUTING, current_task_id="task-1")
    )
    assert m.is_executing() is True
    assert m.is_busy() is True
    assert m.is_available() is False


def test_available_status_not_busy() -> None:
    m = EmployeeStatusMachine(
        EmployeeStatusContext(employee_id="emp-1", current_status=EmployeeStatus.AVAILABLE)
    )
    assert m.is_executing() is False
    assert m.is_busy() is False
    assert m.is_available() is True


def test_invalid_transition_rejected() -> None:
    m = EmployeeStatusMachine(
        EmployeeStatusContext(employee_id="emp-1", current_status=EmployeeStatus.AVAILABLE)
    )
    with pytest.raises(ValueError, match="Invalid status transition"):
        m.transition(EmployeeStatus.EXECUTING, reason="skip steps", task_id="task-1")


def test_staleness_detection() -> None:
    old = datetime.now(timezone.utc) - timedelta(seconds=STALENESS_TTL_SECONDS + 60)
    ctx = EmployeeStatusContext(
        employee_id="emp-1",
        current_status=EmployeeStatus.EXECUTING,
        current_task_id="task-1",
        updated_at=old.isoformat(),
    )
    m = EmployeeStatusMachine(ctx)
    assert m.is_stale() is True


def test_recover_stale_moves_to_offline() -> None:
    old = datetime.now(timezone.utc) - timedelta(seconds=STALENESS_TTL_SECONDS + 60)
    ctx = EmployeeStatusContext(
        employee_id="emp-1",
        current_status=EmployeeStatus.EXECUTING,
        current_task_id="task-1",
        updated_at=old.isoformat(),
    )
    m = EmployeeStatusMachine(ctx)
    result = m.recover_stale()
    assert result.current_status == EmployeeStatus.OFFLINE
    assert "stale" in result.transition_history[-1].reason


def test_transition_history_preserved() -> None:
    m = EmployeeStatusMachine(
        EmployeeStatusContext(employee_id="emp-1")
    )
    m.transition(EmployeeStatus.ASSIGNED, reason="assigned", task_id="t1")
    m.transition(EmployeeStatus.ANALYZING, reason="analyzing")
    assert len(m.ctx.transition_history) == 2
    assert m.ctx.transition_history[0].from_status == EmployeeStatus.AVAILABLE
    assert m.ctx.transition_history[0].to_status == EmployeeStatus.ASSIGNED
    assert m.ctx.transition_history[1].from_status == EmployeeStatus.ASSIGNED
    assert m.ctx.transition_history[1].to_status == EmployeeStatus.ANALYZING
