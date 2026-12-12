"""Living World Visual Integration — Real Work Activity to 3D Visualization."""

from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable

from backend.core.events import EventBus, EventVisibility


@dataclass
class WorkActivity:
    """Real work activity from autonomous employees."""
    activity_id: str
    employee_id: str
    employee_name: str
    department_id: str
    floor_number: int
    activity_type: str  # coding, testing, building, researching, meeting, idle
    description: str
    progress: float = 0.0  # 0.0 - 1.0
    tools_used: list[str] = field(default_factory=list)
    artifacts: list[str] = field(default_factory=list)
    start_time: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    end_time: str | None = None
    status: str = "active"  # active, completed, failed


@dataclass
class DepartmentActivitySummary:
    """Aggregated activity for a department."""
    department_id: str
    floor_number: int
    active_employees: int
    total_employees: int
    activities: list[WorkActivity] = field(default_factory=list)
    build_status: str | None = None  # building, success, failed, idle
    test_status: str | None = None   # running, passed, failed, idle
    deploy_status: str | None = None # deploying, success, failed, idle
    security_alerts: int = 0
    last_update: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class LivingWorldVisualState:
    """Complete visual state for Living World 3D frontend.
    
    Matches the contract expected by WorkActivityVisual.tsx:
    - departments: dict with department_id -> activity summary
    - global: aggregate state
    """
    departments: dict[str, DepartmentActivitySummary] = field(default_factory=dict)
    global_state: dict[str, Any] = field(default_factory=lambda: {
        "total_active": 0,
        "total_employees": 0,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })


class LivingWorldVisualBridge:
    """
    Bridges real autonomous work activity to Living World 3D visualization.
    
    Maintains visual state for the 3D headquarters. Updated via API calls
    when company events occur (task started, completed, etc.).
    Emits real-time events to EventBus for WebSocket streaming.
    """

    def __init__(self, event_bus: EventBus | None = None, user_scope: str = "default") -> None:
        self._activities: dict[str, WorkActivity] = {}
        self._department_summaries: dict[str, DepartmentActivitySummary] = {}
        self._callbacks: list[Callable[[dict[str, Any]], None]] = []
        self._lock = threading.Lock()
        self._running = False
        self._poll_thread: threading.Thread | None = None
        self._event_bus = event_bus
        self._user_scope = user_scope

        # Initialize department summaries from catalog
        self._init_department_summaries()

    def _init_department_summaries(self) -> None:
        """Initialize department summaries from catalog."""
        from backend.company.catalog import COMPANY_DEPARTMENTS

        for dept in COMPANY_DEPARTMENTS:
            dept_id = dept["id"]
            floor = dept["floor_number"]
            role_count = len(dept["roles"])
            self._department_summaries[dept_id] = DepartmentActivitySummary(
                department_id=dept_id,
                floor_number=floor,
                active_employees=0,
                total_employees=role_count,
            )

    def record_task_started(self, employee_id: str, employee_name: str, department_id: str,
                            floor_number: int, task_title: str) -> None:
        """Record a task started event."""
        activity_type = self._infer_activity_type(task_title, department_id)
        activity = self._record_activity(
            employee_id=employee_id,
            employee_name=employee_name,
            department_id=department_id,
            floor_number=floor_number,
            activity_type=activity_type,
            description=f"Started: {task_title}",
            status="active",
        )
        self._update_dept_summary(department_id, active_delta=1)
        self._notify_callbacks()
        self._emit_work_activity(activity, "employee_task_started")
        self._emit_dept_update(department_id)

    def record_task_completed(self, employee_id: str, department_id: str, task_id: str, success: bool = True) -> None:
        """Record a task completed event."""
        activity = self._complete_activity(employee_id, task_id, success)
        self._update_dept_summary(department_id, active_delta=-1)
        self._notify_callbacks()
        if activity:
            self._emit_work_activity(activity, "employee_task_completed")
            self._emit_dept_update(department_id)

    def record_task_waiting_approval(self, employee_id: str, employee_name: str, department_id: str,
                                      floor_number: int, task_title: str) -> None:
        """Record a task waiting for approval."""
        activity = self._record_activity(
            employee_id=employee_id,
            employee_name=employee_name,
            department_id=department_id,
            floor_number=floor_number,
            activity_type="waiting_approval",
            description=f"Waiting approval: {task_title}",
            status="waiting",
        )
        self._notify_callbacks()
        self._emit_work_activity(activity, "employee_task_waiting_approval")
        self._emit_dept_update(department_id)

    def _infer_activity_type(self, task_title: str, dept_id: str) -> str:
        """Infer activity type from task title and department."""
        title_lower = task_title.lower()

        if any(k in title_lower for k in ["test", "qa", "verify", "validate", "regression"]):
            return "testing"
        if any(k in title_lower for k in ["build", "compile", "docker", "deploy", "release"]):
            return "building"
        if any(k in title_lower for k in ["research", "evaluate", "experiment", "benchmark", "model"]):
            return "researching"
        if any(k in title_lower for k in ["security", "audit", "scan", "vuln", "threat"]):
            return "security"
        if any(k in title_lower for k in ["design", "ui", "ux", "prototype", "mockup", "3d", "asset"]):
            return "designing"
        if any(k in title_lower for k in ["data", "etl", "pipeline", "sql", "analytics", "warehouse"]):
            return "data_engineering"
        if any(k in title_lower for k in ["meeting", "sync", "review", "planning", "standup"]):
            return "meeting"
        if any(k in title_lower for k in ["code", "implement", "develop", "refactor", "debug", "fix"]):
            return "coding"

        # Department-based fallback
        dept_activities = {
            "dept-engineering": "coding",
            "dept-ai-research": "researching",
            "dept-data": "data_engineering",
            "dept-security": "security",
            "dept-qa": "testing",
            "dept-operations": "building",
            "dept-product-design": "designing",
            "dept-marketing": "meeting",
            "dept-sales": "meeting",
            "dept-finance": "meeting",
            "dept-hr-support": "meeting",
            "dept-executive": "meeting",
        }
        return dept_activities.get(dept_id, "working")

    def _record_activity(self, employee_id: str, employee_name: str, department_id: str,
                         floor_number: int, activity_type: str, description: str, status: str) -> WorkActivity:
        """Record a new work activity and return it for event emission."""
        activity = WorkActivity(
            activity_id=f"act-{employee_id}-{int(time.time() * 1000)}",
            employee_id=employee_id,
            employee_name=employee_name,
            department_id=department_id,
            floor_number=floor_number,
            activity_type=activity_type,
            description=description,
            status=status,
        )
        self._activities[activity.activity_id] = activity

        # Update department summary
        if department_id in self._department_summaries:
            summary = self._department_summaries[department_id]
            summary.activities.append(activity)
            # Keep only recent activities
            if len(summary.activities) > 50:
                summary.activities = summary.activities[-50:]
            summary.last_update = datetime.now(timezone.utc).isoformat()
        
        return activity

    def _complete_activity(self, employee_id: str, task_id: str, success: bool) -> None:
        """Mark activity as completed."""
        for activity in self._activities.values():
            if activity.employee_id == employee_id and activity.status == "active":
                activity.end_time = datetime.now(timezone.utc).isoformat()
                activity.status = "completed" if success else "failed"
                activity.progress = 1.0
                break

    def _update_dept_summary(self, dept_id: str, active_delta: int = 0) -> None:
        """Update department activity summary."""
        if dept_id in self._department_summaries:
            summary = self._department_summaries[dept_id]
            summary.active_employees = max(0, summary.active_employees + active_delta)
            summary.last_update = datetime.now(timezone.utc).isoformat()

    def update_build_status(self, dept_id: str, status: str) -> None:
        """Update build status for department (called from build tools)."""
        with self._lock:
            if dept_id in self._department_summaries:
                self._department_summaries[dept_id].build_status = status
                self._department_summaries[dept_id].last_update = datetime.now(timezone.utc).isoformat()
        self._notify_callbacks()
        self._emit_dept_update(dept_id)

    def update_test_status(self, dept_id: str, status: str) -> None:
        """Update test status for department."""
        with self._lock:
            if dept_id in self._department_summaries:
                self._department_summaries[dept_id].test_status = status
                self._department_summaries[dept_id].last_update = datetime.now(timezone.utc).isoformat()
        self._notify_callbacks()

    def update_deploy_status(self, dept_id: str, status: str) -> None:
        """Update deployment status for department."""
        with self._lock:
            if dept_id in self._department_summaries:
                self._department_summaries[dept_id].deploy_status = status
                self._department_summaries[dept_id].last_update = datetime.now(timezone.utc).isoformat()
        self._notify_callbacks()

    def update_security_alerts(self, dept_id: str, count: int) -> None:
        """Update security alert count."""
        with self._lock:
            if dept_id in self._department_summaries:
                self._department_summaries[dept_id].security_alerts = count
                self._department_summaries[dept_id].last_update = datetime.now(timezone.utc).isoformat()
        self._notify_callbacks()

    def register_callback(self, callback: Callable[[dict[str, Any]], None]) -> None:
        """Register callback for visual state updates."""
        self._callbacks.append(callback)

    def _notify_callbacks(self) -> None:
        """Notify all callbacks with current visual state."""
        state = self.get_visual_state()
        for callback in self._callbacks:
            try:
                callback(state)
            except Exception:
                pass

    def _emit_work_activity(self, activity: WorkActivity, event_type: str) -> None:
        """Emit work activity event to EventBus for WebSocket streaming."""
        if not self._event_bus:
            return
        try:
            self._event_bus.emit(
                event_type=event_type,
                source_entity=activity.employee_id,
                target_entity=activity.department_id,
                operation_status="active" if activity.status == "active" else activity.status,
                metadata={
                    "activity_id": activity.activity_id,
                    "employee_id": activity.employee_id,
                    "employee_name": activity.employee_name,
                    "department_id": activity.department_id,
                    "floor_number": activity.floor_number,
                    "activity_type": activity.activity_type,
                    "description": activity.description,
                    "progress": activity.progress,
                    "status": activity.status,
                    "tools_used": activity.tools_used,
                    "artifacts": activity.artifacts,
                    "start_time": activity.start_time,
                    "end_time": activity.end_time,
                },
                visibility=EventVisibility.USER,
                user_scope=self._user_scope,
            )
        except Exception:
            pass

    def _emit_dept_update(self, dept_id: str) -> None:
        """Emit department update event to EventBus."""
        if not self._event_bus or dept_id not in self._department_summaries:
            return
        try:
            summary = self._department_summaries[dept_id]
            self._event_bus.emit(
                event_type="company_department_activity_update",
                source_entity=dept_id,
                operation_status="updated",
                metadata={
                    "department_id": dept_id,
                    "floor_number": summary.floor_number,
                    "active_employees": summary.active_employees,
                    "total_employees": summary.total_employees,
                    "build_status": summary.build_status,
                    "test_status": summary.test_status,
                    "deploy_status": summary.deploy_status,
                    "security_alerts": summary.security_alerts,
                    "last_update": summary.last_update,
                },
                visibility=EventVisibility.USER,
                user_scope=self._user_scope,
            )
        except Exception:
            pass

    def get_visual_state(self) -> dict[str, Any]:
        """Get current visual state for 3D rendering."""
        with self._lock:
            return {
                "departments": {
                    dept_id: {
                        "department_id": summary.department_id,
                        "floor_number": summary.floor_number,
                        "active_employees": summary.active_employees,
                        "total_employees": summary.total_employees,
                        "activity_count": len(summary.activities),
                        "recent_activities": [
                            {
                                "activity_id": a.activity_id,
                                "employee_name": a.employee_name,
                                "activity_type": a.activity_type,
                                "description": a.description,
                                "progress": a.progress,
                                "status": a.status,
                                "tools_used": a.tools_used,
                            }
                            for a in summary.activities[-10:]
                        ],
                        "build_status": summary.build_status,
                        "test_status": summary.test_status,
                        "deploy_status": summary.deploy_status,
                        "security_alerts": summary.security_alerts,
                        "last_update": summary.last_update,
                    }
                    for dept_id, summary in self._department_summaries.items()
                },
                "global": {
                    "total_active": sum(s.active_employees for s in self._department_summaries.values()),
                    "total_employees": sum(s.total_employees for s in self._department_summaries.values()),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                },
            }

    def get_floor_activity(self, floor_number: int) -> dict[str, Any]:
        """Get activity for a specific floor."""
        with self._lock:
            floor_depts = [
                (dept_id, summary) for dept_id, summary in self._department_summaries.items()
                if summary.floor_number == floor_number
            ]

            return {
                "floor_number": floor_number,
                "departments": {
                    dept_id: {
                        "department_id": summary.department_id,
                        "active_employees": summary.active_employees,
                        "total_employees": summary.total_employees,
                        "build_status": summary.build_status,
                        "test_status": summary.test_status,
                        "deploy_status": summary.deploy_status,
                        "security_alerts": summary.security_alerts,
                    }
                    for dept_id, summary in floor_depts
                },
            }


# Global bridge instance (initialized in main.py)
living_world_bridge: LivingWorldVisualBridge | None = None


def init_living_world_bridge() -> LivingWorldVisualBridge:
    """Initialize the global living world bridge."""
    global living_world_bridge
    living_world_bridge = LivingWorldVisualBridge()
    return living_world_bridge


def get_living_world_bridge() -> LivingWorldVisualBridge | None:
    """Get the global living world bridge."""
    return living_world_bridge


def get_simulated_activity(departments: list[dict[str, Any]]) -> dict[str, Any]:
    """Generate simulated activity data for fallback/demo."""
    import random

    activity_types = [
        "coding", "testing", "building", "researching", "security",
        "designing", "data_engineering", "meeting", "waiting_approval", "working",
    ]
    employee_names = [
        "Aarav Sharma", "Elena Vance", "Marcus Patel", "Priya Kowalski", "Liam Nair",
        "Sofia Andersson", "Hiroshi Tanaka", "Aisha Hassan", "Diego Morales", "Natalie Chen",
    ]

    result = {}
    for dept in departments:
        dept_id = dept.get("id", "unknown")
        role_count = len(dept.get("roles", []))

        is_active = random.random() > 0.4
        num_activities = random.randint(1, 3) if is_active else 0

        result[dept_id] = {
            "active_employees": random.randint(1, 5) if is_active else 0,
            "total_employees": role_count,
            "build_status": "building" if random.random() > 0.8 else ("success" if random.random() > 0.5 else None),
            "test_status": "running" if random.random() > 0.7 else ("passed" if random.random() > 0.6 else None),
            "deploy_status": "deploying" if random.random() > 0.85 else ("success" if random.random() > 0.5 else None),
            "security_alerts": random.randint(1, 3) if random.random() > 0.95 else 0,
            "recent_activities": [
                {
                    "activity_type": random.choice(activity_types),
                    "employee_name": random.choice(employee_names),
                    "description": f"Working on {dept.get('name', 'tasks').lower()}",
                    "progress": random.random(),
                    "tools_used": random.sample(["vscode", "git", "terminal", "docker", "k8s"], k=random.randint(1, 3)),
                }
                for _ in range(num_activities)
            ],
        }
    return result