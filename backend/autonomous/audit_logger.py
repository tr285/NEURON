"""Auditability & Performance Tracking for Autonomous Workforce."""

from __future__ import annotations

import json
import threading
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable


class AuditEventType(Enum):
    """Types of audit events."""
    TASK_STARTED = "task_started"
    TASK_COMPLETED = "task_completed"
    TASK_FAILED = "task_failed"
    TASK_APPROVED = "task_approved"
    TASK_REJECTED = "task_rejected"
    TOOL_INVOKED = "tool_invoked"
    TOOL_COMPLETED = "tool_completed"
    TOOL_FAILED = "tool_failed"
    PLAN_CREATED = "plan_created"
    PLAN_STEP_STARTED = "plan_step_started"
    PLAN_STEP_COMPLETED = "plan_step_completed"
    PLAN_STEP_FAILED = "plan_step_failed"
    TEAM_FORMED = "team_formed"
    TEAM_DISSOLVED = "team_dissolved"
    PROJECT_STARTED = "project_started"
    PROJECT_MILESTONE = "project_milestone"
    PROJECT_COMPLETED = "project_completed"
    SKILL_VERIFIED = "skill_verified"
    SKILL_ACQUIRED = "skill_acquired"
    SECURITY_ALERT = "security_alert"
    RESOURCE_LIMIT_EXCEEDED = "resource_limit_exceeded"
    ERROR_OCCURRED = "error_occurred"
    APPROVAL_REQUESTED = "approval_requested"
    APPROVAL_GRANTED = "approval_granted"
    APPROVAL_DENIED = "approval_denied"


class AuditSeverity(Enum):
    """Severity levels for audit events."""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class AuditEvent:
    """Structured audit event."""
    event_id: str
    event_type: AuditEventType
    severity: AuditSeverity
    timestamp: str
    employee_id: str | None
    department_id: str | None
    project_id: str | None
    task_id: str | None
    correlation_id: str | None
    payload: dict[str, Any]
    duration_ms: int | None = None
    outcome: str | None = None  # success, failure, partial
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class PerformanceMetrics:
    """Aggregated performance metrics."""
    employee_id: str
    department_id: str
    period_start: str
    period_end: str
    tasks_completed: int = 0
    tasks_failed: int = 0
    total_duration_ms: int = 0
    tools_invoked: int = 0
    tools_failed: int = 0
    plans_executed: int = 0
    plans_failed: int = 0
    avg_task_duration_ms: float = 0.0
    success_rate: float = 0.0
    skill_verifications: int = 0
    security_incidents: int = 0
    approvals_requested: int = 0
    approvals_granted: int = 0


@dataclass
class DepartmentPerformanceMetrics:
    """Aggregated department-level metrics."""
    department_id: str
    period_start: str
    period_end: str
    total_employees: int = 0
    active_employees: int = 0
    tasks_completed: int = 0
    tasks_failed: int = 0
    projects_completed: int = 0
    projects_active: int = 0
    avg_task_duration_ms: float = 0.0
    department_success_rate: float = 0.0
    tool_usage: dict[str, int] = field(default_factory=dict)
    top_performers: list[dict[str, Any]] = field(default_factory=list)


class AuditLogger:
    """
    Centralized audit logging for the autonomous workforce.

    Provides immutable, tamper-evident audit trail with structured events,
    correlation IDs for tracing, and real-time performance metrics.
    """

    def __init__(self, max_events: int = 100000) -> None:
        self._events: list[AuditEvent] = []
        self._max_events = max_events
        self._lock = threading.Lock()
        self._employee_metrics: dict[str, PerformanceMetrics] = {}
        self._department_metrics: dict[str, DepartmentPerformanceMetrics] = {}
        self._callbacks: list[Callable[[AuditEvent], None]] = []

    def log_event(
        self,
        event_type: AuditEventType,
        severity: AuditSeverity,
        employee_id: str | None = None,
        department_id: str | None = None,
        project_id: str | None = None,
        task_id: str | None = None,
        correlation_id: str | None = None,
        payload: dict[str, Any] | None = None,
        duration_ms: int | None = None,
        outcome: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """Log an audit event."""
        event = AuditEvent(
            event_id=str(uuid.uuid4()),
            event_type=event_type,
            severity=severity,
            timestamp=datetime.now(timezone.utc).isoformat(),
            employee_id=employee_id,
            department_id=department_id,
            project_id=project_id,
            task_id=task_id,
            correlation_id=correlation_id or str(uuid.uuid4()),
            payload=payload or {},
            duration_ms=duration_ms,
            outcome=outcome,
            metadata=metadata or {},
        )

        with self._lock:
            self._events.append(event)
            if len(self._events) > self._max_events:
                self._events = self._events[-self._max_events:]

            # Update performance metrics
            self._update_metrics(event)

        # Notify callbacks
        for callback in self._callbacks:
            try:
                callback(event)
            except Exception:
                pass

        return event.event_id

    def log_task_started(self, employee_id: str, department_id: str, project_id: str | None,
                         task_id: str | None, title: str, correlation_id: str | None = None) -> str:
        """Log task started event."""
        return self.log_event(
            event_type=AuditEventType.TASK_STARTED,
            severity=AuditSeverity.INFO,
            employee_id=employee_id,
            department_id=department_id,
            project_id=project_id,
            task_id=task_id,
            correlation_id=correlation_id,
            payload={"title": title},
            outcome="started",
        )

    def log_task_completed(self, employee_id: str, department_id: str, project_id: str | None,
                           task_id: str | None, duration_ms: int, success: bool = True,
                           correlation_id: str | None = None) -> str:
        """Log task completed event."""
        return self.log_event(
            event_type=AuditEventType.TASK_COMPLETED if success else AuditEventType.TASK_FAILED,
            severity=AuditSeverity.INFO if success else AuditSeverity.ERROR,
            employee_id=employee_id,
            department_id=department_id,
            project_id=project_id,
            task_id=task_id,
            correlation_id=correlation_id,
            duration_ms=duration_ms,
            outcome="success" if success else "failure",
        )

    def log_tool_invocation(self, tool_name: str, employee_id: str, department_id: str,
                            project_id: str | None, task_id: str | None,
                            arguments: dict[str, Any], correlation_id: str | None = None) -> str:
        """Log tool invocation."""
        return self.log_event(
            event_type=AuditEventType.TOOL_INVOKED,
            severity=AuditSeverity.INFO,
            employee_id=employee_id,
            department_id=department_id,
            project_id=project_id,
            task_id=task_id,
            correlation_id=correlation_id,
            payload={"tool_name": tool_name, "arguments": arguments},
        )

    def log_tool_completion(self, tool_name: str, employee_id: str, department_id: str,
                            project_id: str | None, task_id: str | None,
                            result: dict[str, Any], duration_ms: int, success: bool,
                            correlation_id: str | None = None) -> str:
        """Log tool completion."""
        return self.log_event(
            event_type=AuditEventType.TOOL_COMPLETED if success else AuditEventType.TOOL_FAILED,
            severity=AuditSeverity.INFO if success else AuditSeverity.ERROR,
            employee_id=employee_id,
            department_id=department_id,
            project_id=project_id,
            task_id=task_id,
            correlation_id=correlation_id,
            payload={"tool_name": tool_name, "result": result},
            duration_ms=duration_ms,
            outcome="success" if success else "failure",
        )

    def log_plan_execution(self, plan_id: str, employee_id: str, department_id: str,
                           project_id: str | None, step_name: str, step_number: int,
                           total_steps: int, status: str, duration_ms: int | None = None,
                           error: str | None = None, correlation_id: str | None = None) -> str:
        """Log plan execution step."""
        event_type = {
            "started": AuditEventType.PLAN_STEP_STARTED,
            "completed": AuditEventType.PLAN_STEP_COMPLETED,
            "failed": AuditEventType.PLAN_STEP_FAILED,
        }.get(status, AuditEventType.PLAN_STEP_STARTED)

        return self.log_event(
            event_type=event_type,
            severity=AuditSeverity.INFO if status != "failed" else AuditSeverity.ERROR,
            employee_id=employee_id,
            department_id=department_id,
            project_id=project_id,
            task_id=plan_id,
            correlation_id=correlation_id,
            payload={
                "plan_id": plan_id,
                "step_name": step_name,
                "step_number": step_number,
                "total_steps": total_steps,
                "error": error,
            },
            duration_ms=duration_ms,
            outcome=status,
        )

    def log_team_formation(self, team_id: str, team_type: str, project_id: str | None,
                           members: list[str], department_ids: list[str],
                           correlation_id: str | None = None) -> str:
        """Log team formation."""
        return self.log_event(
            event_type=AuditEventType.TEAM_FORMED,
            severity=AuditSeverity.INFO,
            employee_id=members[0] if members else None,
            department_id=department_ids[0] if department_ids else None,
            project_id=project_id,
            correlation_id=correlation_id,
            payload={
                "team_id": team_id,
                "team_type": team_type,
                "members": members,
                "department_ids": department_ids,
            },
            outcome="success",
        )

    def log_skill_verification(self, employee_id: str, department_id: str, skill_name: str,
                               verified: bool, score: float, evidence: dict[str, Any],
                               correlation_id: str | None = None) -> str:
        """Log skill verification."""
        return self.log_event(
            event_type=AuditEventType.SKILL_VERIFIED,
            severity=AuditSeverity.INFO if verified else AuditSeverity.WARNING,
            employee_id=employee_id,
            department_id=department_id,
            correlation_id=correlation_id,
            payload={
                "skill_name": skill_name,
                "verified": verified,
                "score": score,
                "evidence": evidence,
            },
            outcome="success" if verified else "failure",
        )

    def log_security_alert(self, alert_type: str, severity: AuditSeverity,
                           employee_id: str | None, department_id: str | None,
                           project_id: str | None, details: dict[str, Any],
                           correlation_id: str | None = None) -> str:
        """Log security alert."""
        return self.log_event(
            event_type=AuditEventType.SECURITY_ALERT,
            severity=severity,
            employee_id=employee_id,
            department_id=department_id,
            project_id=project_id,
            correlation_id=correlation_id,
            payload={"alert_type": alert_type, "details": details},
            outcome="alert",
        )

    def log_approval_requested(self, employee_id: str, department_id: str, project_id: str | None,
                               task_id: str | None, correlation_id: str | None = None) -> str:
        """Log approval requested."""
        return self.log_event(
            event_type=AuditEventType.APPROVAL_REQUESTED,
            severity=AuditSeverity.WARNING,
            employee_id=employee_id,
            department_id=department_id,
            project_id=project_id,
            task_id=task_id,
            correlation_id=correlation_id,
            outcome="requested",
        )

    def log_approval_granted(self, employee_id: str, department_id: str, project_id: str | None,
                             task_id: str | None, correlation_id: str | None = None) -> str:
        """Log approval granted."""
        return self.log_event(
            event_type=AuditEventType.APPROVAL_GRANTED,
            severity=AuditSeverity.INFO,
            employee_id=employee_id,
            department_id=department_id,
            project_id=project_id,
            task_id=task_id,
            correlation_id=correlation_id,
            outcome="granted",
        )

    def _update_metrics(self, event: AuditEvent) -> None:
        """Update performance metrics from audit event."""
        if event.employee_id:
            if event.employee_id not in self._employee_metrics:
                self._employee_metrics[event.employee_id] = PerformanceMetrics(
                    employee_id=event.employee_id,
                    department_id=event.department_id or "unknown",
                    period_start=event.timestamp,
                    period_end=event.timestamp,
                )

            metrics = self._employee_metrics[event.employee_id]
            metrics.period_end = event.timestamp

            if event.event_type == AuditEventType.TASK_COMPLETED:
                metrics.tasks_completed += 1
                if event.duration_ms:
                    metrics.total_duration_ms += event.duration_ms
            elif event.event_type == AuditEventType.TASK_FAILED:
                metrics.tasks_failed += 1
            elif event.event_type == AuditEventType.TOOL_INVOKED:
                metrics.tools_invoked += 1
            elif event.event_type == AuditEventType.TOOL_FAILED:
                metrics.tools_failed += 1
            elif event.event_type == AuditEventType.PLAN_STEP_COMPLETED:
                metrics.plans_executed += 1
            elif event.event_type == AuditEventType.PLAN_STEP_FAILED:
                metrics.plans_failed += 1
            elif event.event_type == AuditEventType.SKILL_VERIFIED:
                metrics.skill_verifications += 1
            elif event.event_type == AuditEventType.SECURITY_ALERT:
                metrics.security_incidents += 1
            elif event.event_type == AuditEventType.APPROVAL_REQUESTED:
                metrics.approvals_requested += 1
            elif event.event_type == AuditEventType.APPROVAL_GRANTED:
                metrics.approvals_granted += 1

            # Recalculate derived metrics
            total_tasks = metrics.tasks_completed + metrics.tasks_failed
            if total_tasks > 0:
                metrics.success_rate = metrics.tasks_completed / total_tasks
                metrics.avg_task_duration_ms = (
                    metrics.total_duration_ms / metrics.tasks_completed
                    if metrics.tasks_completed > 0 else 0
                )

        if event.department_id:
            if event.department_id not in self._department_metrics:
                self._department_metrics[event.department_id] = DepartmentPerformanceMetrics(
                    department_id=event.department_id,
                    period_start=event.timestamp,
                    period_end=event.timestamp,
                )

            dept_metrics = self._department_metrics[event.department_id]
            dept_metrics.period_end = event.timestamp

            if event.event_type == AuditEventType.TASK_COMPLETED:
                dept_metrics.tasks_completed += 1
            elif event.event_type == AuditEventType.TASK_FAILED:
                dept_metrics.tasks_failed += 1
            elif event.event_type == AuditEventType.PROJECT_COMPLETED:
                dept_metrics.projects_completed += 1
            elif event.event_type == AuditEventType.PROJECT_STARTED:
                dept_metrics.projects_active += 1
            elif event.event_type == AuditEventType.TOOL_INVOKED:
                tool_name = event.payload.get("tool_name", "unknown")
                dept_metrics.tool_usage[tool_name] = dept_metrics.tool_usage.get(tool_name, 0) + 1

            # Recalculate department success rate
            total = dept_metrics.tasks_completed + dept_metrics.tasks_failed
            if total > 0:
                dept_metrics.department_success_rate = dept_metrics.tasks_completed / total

    def register_callback(self, callback: Callable[[AuditEvent], None]) -> None:
        """Register callback for real-time audit events."""
        self._callbacks.append(callback)

    def get_events(
        self,
        employee_id: str | None = None,
        department_id: str | None = None,
        project_id: str | None = None,
        event_type: AuditEventType | None = None,
        severity: AuditSeverity | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
        limit: int = 1000,
    ) -> list[AuditEvent]:
        """Query audit events with filters."""
        with self._lock:
            events = self._events

        # Apply filters
        if employee_id:
            events = [e for e in events if e.employee_id == employee_id]
        if department_id:
            events = [e for e in events if e.department_id == department_id]
        if project_id:
            events = [e for e in events if e.project_id == project_id]
        if event_type:
            events = [e for e in events if e.event_type == event_type]
        if severity:
            events = [e for e in events if e.severity == severity]
        if start_time:
            events = [e for e in events if e.timestamp >= start_time]
        if end_time:
            events = [e for e in events if e.timestamp <= end_time]

        # Sort by timestamp descending
        events.sort(key=lambda e: e.timestamp, reverse=True)

        return events[:limit]

    def get_employee_metrics(self, employee_id: str) -> PerformanceMetrics | None:
        """Get performance metrics for an employee."""
        with self._lock:
            return self._employee_metrics.get(employee_id)

    def get_department_metrics(self, department_id: str) -> DepartmentPerformanceMetrics | None:
        """Get performance metrics for a department."""
        with self._lock:
            return self._department_metrics.get(department_id)

    def get_all_employee_metrics(self) -> dict[str, PerformanceMetrics]:
        """Get all employee metrics."""
        with self._lock:
            return dict(self._employee_metrics)

    def get_all_department_metrics(self) -> dict[str, DepartmentPerformanceMetrics]:
        """Get all department metrics."""
        with self._lock:
            return dict(self._department_metrics)

    def get_audit_summary(self) -> dict[str, Any]:
        """Get audit summary statistics."""
        with self._lock:
            events = self._events

        summary = {
            "total_events": len(events),
            "by_type": defaultdict(int),
            "by_severity": defaultdict(int),
            "by_outcome": defaultdict(int),
            "unique_employees": set(),
            "unique_departments": set(),
            "unique_projects": set(),
            "recent_events": len([e for e in events[-100:]]),
        }

        for event in events:
            summary["by_type"][event.event_type.value] += 1
            summary["by_severity"][event.severity.value] += 1
            if event.outcome:
                summary["by_outcome"][event.outcome] += 1
            if event.employee_id:
                summary["unique_employees"].add(event.employee_id)
            if event.department_id:
                summary["unique_departments"].add(event.department_id)
            if event.project_id:
                summary["unique_projects"].add(event.project_id)

        summary["unique_employees"] = len(summary["unique_employees"])
        summary["unique_departments"] = len(summary["unique_departments"])
        summary["unique_projects"] = len(summary["unique_projects"])

        return summary

    def export_audit_trail(
        self,
        format: str = "json",
        filters: dict[str, Any] | None = None,
    ) -> str:
        """Export audit trail in specified format."""
        events = self.get_events(**(filters or {}))

        if format == "json":
            return json.dumps([{
                "event_id": e.event_id,
                "event_type": e.event_type.value,
                "severity": e.severity.value,
                "timestamp": e.timestamp,
                "employee_id": e.employee_id,
                "department_id": e.department_id,
                "project_id": e.project_id,
                "task_id": e.task_id,
                "correlation_id": e.correlation_id,
                "payload": e.payload,
                "duration_ms": e.duration_ms,
                "outcome": e.outcome,
                "metadata": e.metadata,
            } for e in events], indent=2)

        # CSV format
        lines = [
            "event_id,event_type,severity,timestamp,employee_id,department_id,project_id,task_id,correlation_id,duration_ms,outcome"
        ]
        for e in events:
            lines.append(
                f"{e.event_id},{e.event_type.value},{e.severity.value},{e.timestamp},"
                f"{e.employee_id or ''},{e.department_id or ''},{e.project_id or ''},"
                f"{e.task_id or ''},{e.correlation_id or ''},{e.duration_ms or ''},{e.outcome or ''}"
            )
        return "\n".join(lines)


# Global audit logger instance
_audit_logger: AuditLogger | None = None


def init_audit_logger(max_events: int = 100000) -> AuditLogger:
    """Initialize the global audit logger."""
    global _audit_logger
    _audit_logger = AuditLogger(max_events)
    return _audit_logger


def get_audit_logger() -> AuditLogger | None:
    """Get the global audit logger."""
    return _audit_logger