"""Resource-aware Intelligent Scheduler & Proactive Notification Engine."""

from __future__ import annotations

import json
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Literal

import psutil

from backend.autonomous.health import ProjectHealthEngine
from backend.autonomous.insights import ProactiveInsightEngine
from backend.autonomous.monitor import ProjectMonitorEngine
from backend.core.events import EventBus
from backend.core.exceptions import ResourceNotFoundError
from backend.graph.service import KnowledgeGraphEngine
from backend.memory.consolidation import MemoryConsolidationEngine
from backend.security.autonomous import AutonomousPermissionManager, PermissionLevel
from database.connection import DatabaseManager


class IntelligentScheduler:
    """Bounded-concurrency maintenance scheduler with recovery, cancellation, and notifications."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        monitor_engine: ProjectMonitorEngine,
        consolidation_engine: MemoryConsolidationEngine,
        graph_engine: KnowledgeGraphEngine,
        insight_engine: ProactiveInsightEngine,
        health_engine: ProjectHealthEngine,
        permission_manager: AutonomousPermissionManager,
        event_bus: EventBus | None = None,
        cpu_threshold_percent: float = 85.0,
    ) -> None:
        self.db_manager = db_manager
        self.monitor_engine = monitor_engine
        self.consolidation_engine = consolidation_engine
        self.graph_engine = graph_engine
        self.insight_engine = insight_engine
        self.health_engine = health_engine
        self.permission_manager = permission_manager
        self.event_bus = event_bus
        self.cpu_threshold_percent = cpu_threshold_percent
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="neuron-maint")
        self._lock = threading.Lock()
        self._cancelled_jobs: set[str] = set()

    def recover_stale_jobs(self) -> int:
        """Mark any leftover 'running' jobs from an unclean shutdown as failed."""
        with self.db_manager.transaction() as conn:
            cur = conn.execute(
                """
                UPDATE maintenance_jobs
                SET status = 'failed',
                    error_message = 'Recovered after backend restart',
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE status = 'running';
                """
            )
            return cur.rowcount

    def cancel_job(self, job_id: str) -> dict[str, Any]:
        with self._lock:
            self._cancelled_jobs.add(job_id)
        with self.db_manager.transaction() as conn:
            row = conn.execute("SELECT id FROM maintenance_jobs WHERE id = ?;", (job_id,)).fetchone()
            if not row:
                raise ResourceNotFoundError(f"Maintenance job '{job_id}' not found.")
            conn.execute(
                """
                UPDATE maintenance_jobs
                SET status = 'cancelled',
                    completed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ? AND status IN ('queued', 'running');
                """,
                (job_id,),
            )
        return self.get_job(job_id)

    def _is_cancelled(self, job_id: str) -> bool:
        with self._lock:
            return job_id in self._cancelled_jobs

    def run_maintenance_sync(
        self,
        project_id: str,
        trigger_source: str = "manual",
    ) -> dict[str, Any]:
        """Execute full Level 1 & Level 2 maintenance pipeline synchronously."""
        job_id = self._create_job(project_id, "full_knowledge_maintenance", trigger_source)
        self._execute_job(job_id, project_id)
        return self.get_job(job_id)

    def schedule_maintenance_async(
        self,
        project_id: str,
        trigger_source: str = "scheduled",
    ) -> dict[str, Any]:
        """Queue maintenance on the bounded single-worker executor."""
        job_id = self._create_job(project_id, "full_knowledge_maintenance", trigger_source)
        self._executor.submit(self._execute_job, job_id, project_id)
        return self.get_job(job_id)

    def _create_job(self, project_id: str, job_type: str, trigger_source: str) -> str:
        with self.db_manager.transaction() as conn:
            if not conn.execute("SELECT 1 FROM projects WHERE id = ?;", (project_id,)).fetchone():
                raise ResourceNotFoundError(f"Project '{project_id}' not found.")
            job_id = str(uuid.uuid4())
            conn.execute(
                """
                INSERT INTO maintenance_jobs (id, project_id, job_type, trigger_source, status)
                VALUES (?, ?, ?, ?, 'queued');
                """,
                (job_id, project_id, job_type, trigger_source),
            )
            return job_id

    def _record_action(self, job_id: str, project_id: str, action_type: str, summary: str, details: dict) -> None:
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO maintenance_actions (id, job_id, project_id, action_type, summary, details_json)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (str(uuid.uuid4()), job_id, project_id, action_type, summary, json.dumps(details)),
            )

    def _emit_notification(
        self,
        project_id: str,
        category: str,
        severity: str,
        title: str,
        message: str,
        source_path: str | None = None,
        recommendation: str = "",
    ) -> None:
        with self.db_manager.transaction() as conn:
            existing = conn.execute(
                """
                SELECT id FROM notification_records
                WHERE project_id = ? AND category = ? AND title = ? AND status = 'unread';
                """,
                (project_id, category, title),
            ).fetchone()
            if existing:
                return
            conn.execute(
                """
                INSERT INTO notification_records (
                    id, project_id, category, severity, title, message, source_path, recommendation, status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'unread');
                """,
                (str(uuid.uuid4()), project_id, category, severity, title, message, source_path, recommendation),
            )

    def _execute_job(self, job_id: str, project_id: str) -> None:
        if self._is_cancelled(job_id):
            return

        cpu_now = psutil.cpu_percent(interval=None)
        if cpu_now > self.cpu_threshold_percent:
            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    UPDATE maintenance_jobs
                    SET status = 'paused',
                        error_message = ?,
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = ?;
                    """,
                    (f"Deferred due to high CPU ({cpu_now:.1f}%)", job_id),
                )
            return

        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE maintenance_jobs
                SET status = 'running', attempts = attempts + 1,
                    started_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (job_id,),
            )

        try:
            # 1. Incremental change detection
            chg = self.monitor_engine.check_project_changes(project_id, bypass_debounce=True)
            self._record_action(job_id, project_id, "change_check", f"Detected {chg.get('changes_count', 0)} file changes", chg)
            if self._is_cancelled(job_id):
                return

            # 2. Level 2 Memory consolidation
            self.permission_manager.check_and_audit(
                "memory_consolidation", PermissionLevel.LEVEL_2_INTERNAL_MAINTENANCE, project_id=project_id
            )
            cons = self.consolidation_engine.consolidate_project(project_id)
            self._record_action(job_id, project_id, "memory_consolidation", "Refreshed project summary and staleness", cons)
            if self._is_cancelled(job_id):
                return

            # 3. Level 2 Knowledge graph sync
            self.permission_manager.check_and_audit(
                "graph_sync", PermissionLevel.LEVEL_2_INTERNAL_MAINTENANCE, project_id=project_id
            )
            gsync = self.graph_engine.sync_project_graph(project_id)
            self._record_action(job_id, project_id, "graph_sync", f"Synced {gsync['nodes_synced']} nodes", gsync)
            if self._is_cancelled(job_id):
                return

            # 4. Level 2 Insight generation
            self.permission_manager.check_and_audit(
                "insight_generation", PermissionLevel.LEVEL_2_INTERNAL_MAINTENANCE, project_id=project_id
            )
            insights = self.insight_engine.generate_insights(project_id)
            self._record_action(job_id, project_id, "insight_generation", f"{len(insights)} total insights", {"count": len(insights)})

            # 5. Level 1 Health snapshot
            health = self.health_engine.compute_health(project_id)
            self._record_action(job_id, project_id, "health_snapshot", health["summary"], health)

            # Emit proactive notification for medium/high/critical insights or low health
            for ins in insights:
                if ins["status"] == "open" and ins["severity"] in {"medium", "high", "critical"}:
                    self._emit_notification(
                        project_id,
                        category=ins["category"],
                        severity=ins["severity"],
                        title=f"Insight: {ins['category'].replace('_', ' ').title()}",
                        message=ins["description"],
                        source_path=ins["source_paths"][0] if ins["source_paths"] else None,
                        recommendation=ins["suggested_action"],
                    )

            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    UPDATE maintenance_jobs
                    SET status = 'completed',
                        completed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = ?;
                    """,
                    (job_id,),
                )

            if self.event_bus:
                self.event_bus.emit(
                    event_type="maintenance_completed",
                    project_id=project_id,
                    source_entity=project_id,
                    target_entity=job_id,
                    metadata={"health_score": health["health_score"], "insights": len(insights)},
                )
        except Exception as exc:
            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    UPDATE maintenance_jobs
                    SET status = 'failed', error_message = ?,
                        completed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = ?;
                    """,
                    (str(exc), job_id),
                )
            self._emit_notification(
                project_id,
                category="job_failure",
                severity="high",
                title="Maintenance Job Failed",
                message=str(exc),
                recommendation="Check project permissions and indexing diagnostics.",
            )

    def get_job(self, job_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute("SELECT * FROM maintenance_jobs WHERE id = ?;", (job_id,)).fetchone()
            if not row:
                raise ResourceNotFoundError(f"Maintenance job '{job_id}' not found.")
            actions = [
                dict(a)
                for a in conn.execute(
                    "SELECT * FROM maintenance_actions WHERE job_id = ? ORDER BY created_at ASC;",
                    (job_id,),
                ).fetchall()
            ]
        d = dict(row)
        d["actions"] = actions
        return d

    def list_jobs(self, project_id: str | None = None, limit: int = 30) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            if project_id:
                rows = conn.execute(
                    "SELECT * FROM maintenance_jobs WHERE project_id = ? ORDER BY created_at DESC LIMIT ?;",
                    (project_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM maintenance_jobs ORDER BY created_at DESC LIMIT ?;",
                    (limit,),
                ).fetchall()
        return [dict(r) for r in rows]

    def list_notifications(self, status: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            if status:
                rows = conn.execute(
                    "SELECT * FROM notification_records WHERE status = ? ORDER BY created_at DESC LIMIT ?;",
                    (status, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM notification_records WHERE status != 'dismissed' ORDER BY created_at DESC LIMIT ?;",
                    (limit,),
                ).fetchall()
        return [dict(r) for r in rows]

    def update_notification_status(
        self,
        notification_id: str,
        status: Literal["unread", "read", "dismissed", "snoozed"],
    ) -> dict[str, Any]:
        with self.db_manager.transaction() as conn:
            row = conn.execute(
                "SELECT id FROM notification_records WHERE id = ?;", (notification_id,)
            ).fetchone()
            if not row:
                raise ResourceNotFoundError(f"Notification '{notification_id}' not found.")
            conn.execute(
                """
                UPDATE notification_records
                SET status = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (status, notification_id),
            )
            updated = conn.execute(
                "SELECT * FROM notification_records WHERE id = ?;", (notification_id,)
            ).fetchone()
        return dict(updated)
