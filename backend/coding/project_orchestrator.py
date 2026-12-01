"""Phase 13 Project Orchestrator for multi-milestone persistent engineering."""

from __future__ import annotations

import json
import uuid
from typing import Any

from backend.core.exceptions import ResourceNotFoundError
from database.connection import DatabaseManager


class ProjectOrchestrator:
    """Manages project milestones, dependencies, blocked detection, and recovery."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def create_milestone(
        self,
        *,
        project_id: str,
        title: str,
        description: str = "",
        depends_on: list[str] | None = None,
        assigned_agent: str = "agent-orion",
    ) -> dict[str, Any]:
        mid = str(uuid.uuid4())
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO project_milestones (
                    id, project_id, title, description, status, depends_on_json, assigned_agent
                )
                VALUES (?, ?, ?, ?, 'pending', ?, ?);
                """,
                (mid, project_id, title, description, json.dumps(depends_on or []), assigned_agent),
            )
        return self.get_milestone(mid)

    def get_milestone(self, milestone_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute(
                "SELECT * FROM project_milestones WHERE id = ?;", (milestone_id,)
            ).fetchone()
        if not row:
            raise ResourceNotFoundError(f"Milestone '{milestone_id}' not found.")
        d = dict(row)
        d["depends_on"] = json.loads(d.pop("depends_on_json", "[]"))
        return d

    def list_milestones(self, project_id: str) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM project_milestones WHERE project_id = ? ORDER BY created_at ASC;",
                (project_id,),
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["depends_on"] = json.loads(d.pop("depends_on_json", "[]"))
            out.append(d)
        return out

    def update_milestone(
        self,
        milestone_id: str,
        *,
        status: str,
        task_id: str | None = None,
        blocked_reason: str | None = None,
    ) -> dict[str, Any]:
        self.get_milestone(milestone_id)
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE project_milestones
                SET status = ?, task_id = COALESCE(?, task_id), blocked_reason = ?,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (status, task_id, blocked_reason, milestone_id),
            )
        return self.get_milestone(milestone_id)

    def detect_blocked_milestones(self, project_id: str) -> list[dict[str, Any]]:
        milestones = self.list_milestones(project_id)
        by_id = {m["id"]: m for m in milestones}
        blocked: list[dict[str, Any]] = []
        for m in milestones:
            if m["status"] in ("completed", "blocked"):
                if m["status"] == "blocked":
                    blocked.append(m)
                continue
            for dep_id in m["depends_on"]:
                dep = by_id.get(dep_id)
                if not dep:
                    updated = self.update_milestone(
                        m["id"], status="blocked", blocked_reason=f"Missing dependency {dep_id}"
                    )
                    blocked.append(updated)
                    break
                if dep["status"] in ("failed", "blocked"):
                    updated = self.update_milestone(
                        m["id"],
                        status="blocked",
                        blocked_reason=f"Blocked by dependency '{dep['title']}' ({dep['status']})",
                    )
                    blocked.append(updated)
                    break
        return blocked

    def resume_interrupted_milestones(self, project_id: str | None = None) -> int:
        with self.db_manager.transaction() as conn:
            if project_id:
                cur = conn.execute(
                    """
                    UPDATE project_milestones
                    SET status = 'pending', updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE project_id = ? AND status = 'in_progress';
                    """,
                    (project_id,),
                )
            else:
                cur = conn.execute(
                    """
                    UPDATE project_milestones
                    SET status = 'pending', updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE status = 'in_progress';
                    """
                )
            return int(cur.rowcount or 0)

    def get_progress(self, project_id: str) -> dict[str, Any]:
        self.detect_blocked_milestones(project_id)
        milestones = self.list_milestones(project_id)
        total = len(milestones)
        completed = sum(1 for m in milestones if m["status"] == "completed")
        blocked = sum(1 for m in milestones if m["status"] == "blocked")
        in_prog = sum(1 for m in milestones if m["status"] == "in_progress")
        pending = sum(1 for m in milestones if m["status"] == "pending")
        pct = round((completed / total) * 100.0, 1) if total else 0.0
        return {
            "project_id": project_id,
            "total": total,
            "completed": completed,
            "in_progress": in_prog,
            "blocked": blocked,
            "pending": pending,
            "completion_percent": pct,
            "milestones": milestones,
        }
