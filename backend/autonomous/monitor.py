"""Debounced, read-only Project Monitoring Engine for NEURON."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Literal

from backend.autonomous.health import _run_git_readonly
from backend.autonomous.impact import ChangeImpactEngine
from backend.core.events import EventBus
from backend.core.exceptions import ResourceNotFoundError
from backend.indexing.pipeline import IndexingPipeline
from backend.indexing.scanner import FileScanner
from backend.security.autonomous import AutonomousPermissionManager, PermissionLevel
from database.connection import DatabaseManager


class ProjectMonitorEngine:
    """Monitors authorized project directories incrementally with debouncing and deduplication."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        indexing_pipeline: IndexingPipeline,
        impact_engine: ChangeImpactEngine,
        permission_manager: AutonomousPermissionManager,
        event_bus: EventBus | None = None,
    ) -> None:
        self.db_manager = db_manager
        self.indexing_pipeline = indexing_pipeline
        self.impact_engine = impact_engine
        self.permission_manager = permission_manager
        self.event_bus = event_bus
        self._last_scan_ts: dict[str, float] = {}

    def get_or_create_config(self, project_id: str) -> dict[str, Any]:
        with self.db_manager.transaction() as conn:
            proj = conn.execute("SELECT id FROM projects WHERE id = ?;", (project_id,)).fetchone()
            if not proj:
                raise ResourceNotFoundError(f"Project '{project_id}' not found.")
            row = conn.execute(
                "SELECT * FROM monitoring_configs WHERE project_id = ?;", (project_id,)
            ).fetchone()
            if not row:
                conn.execute(
                    "INSERT INTO monitoring_configs (project_id) VALUES (?);",
                    (project_id,),
                )
                row = conn.execute(
                    "SELECT * FROM monitoring_configs WHERE project_id = ?;", (project_id,)
                ).fetchone()
        return dict(row)

    def set_monitoring_status(
        self,
        project_id: str,
        status: Literal["active", "paused"],
        interval_seconds: int | None = None,
    ) -> dict[str, Any]:
        self.get_or_create_config(project_id)
        with self.db_manager.transaction() as conn:
            if interval_seconds is not None:
                conn.execute(
                    """
                    UPDATE monitoring_configs
                    SET status = ?, enabled = ?, interval_seconds = ?,
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE project_id = ?;
                    """,
                    (status, 1 if status == "active" else 0, max(5, interval_seconds), project_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE monitoring_configs
                    SET status = ?, enabled = ?,
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE project_id = ?;
                    """,
                    (status, 1 if status == "active" else 0, project_id),
                )
        return self.get_or_create_config(project_id)

    def check_project_changes(
        self,
        project_id: str,
        bypass_debounce: bool = False,
    ) -> dict[str, Any]:
        """Detect file & Git changes incrementally, run impact analysis, and update index."""
        cfg = self.get_or_create_config(project_id)
        if cfg["status"] == "paused":
            return {"project_id": project_id, "skipped": "monitoring_paused", "changes": []}

        now = time.monotonic()
        last_ts = self._last_scan_ts.get(project_id, 0.0)
        if not bypass_debounce and (now - last_ts) < float(cfg["debounce_seconds"]):
            return {"project_id": project_id, "skipped": "debounced", "changes": []}
        self._last_scan_ts[project_id] = now

        self.permission_manager.check_and_audit(
            "incremental_change_check",
            PermissionLevel.LEVEL_1_READ_ONLY,
            project_id=project_id,
        )

        with self.db_manager.connection() as conn:
            proj = conn.execute("SELECT * FROM projects WHERE id = ?;", (project_id,)).fetchone()
            existing_rows = conn.execute(
                "SELECT relative_path, content_hash, last_modified_at FROM files WHERE project_id = ?;",
                (project_id,),
            ).fetchall()

        root = Path(proj["root_path"])
        existing_map = {r["relative_path"]: r["content_hash"] for r in existing_rows}

        # Scan filesystem read-only
        scan = FileScanner().scan(root)
        discovered_map = {f.relative_path: f.content_hash for f in scan.discovered_files}

        detected: list[tuple[str, str]] = []
        for rel, h in discovered_map.items():
            if rel not in existing_map:
                detected.append(("created", rel))
            elif existing_map[rel] != h:
                detected.append(("modified", rel))
        for rel in existing_map:
            if rel not in discovered_map:
                detected.append(("deleted", rel))

        # Git branch / commit change detection
        branch = _run_git_readonly(root, ["rev-parse", "--abbrev-ref", "HEAD"])
        commit = _run_git_readonly(root, ["rev-parse", "--short", "HEAD"])
        git_changed = (
            (branch is not None and cfg["last_git_branch"] and branch != cfg["last_git_branch"])
            or (commit is not None and cfg["last_git_commit"] and commit != cfg["last_git_commit"])
        )

        impacts: list[dict[str, Any]] = []
        for change_type, rel_path in detected:
            imp = self.impact_engine.analyze_change(project_id, change_type, rel_path)
            impacts.append(imp)

        if detected:
            self.indexing_pipeline.run_index_sync(project_id)

        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE monitoring_configs
                SET last_checked_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                    last_git_branch = COALESCE(?, last_git_branch),
                    last_git_commit = COALESCE(?, last_git_commit),
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE project_id = ?;
                """,
                (branch, commit, project_id),
            )

        if (detected or git_changed) and self.event_bus:
            self.event_bus.emit(
                event_type="project_changes_detected",
                project_id=project_id,
                source_entity=project_id,
                metadata={
                    "changes_count": len(detected),
                    "git_changed": bool(git_changed),
                    "branch": branch,
                },
            )

        return {
            "project_id": project_id,
            "changes_count": len(detected),
            "git_changed": bool(git_changed),
            "git_branch": branch,
            "git_commit": commit,
            "changes": impacts,
        }

    def list_recent_changes(self, project_id: str, limit: int = 50) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM project_change_events WHERE project_id = ? ORDER BY created_at DESC LIMIT ?;",
                (project_id, limit),
            ).fetchall()
        import json

        out = []
        for r in rows:
            d = dict(r)
            d["details"] = json.loads(d.pop("impact_details_json", "{}"))
            out.append(d)
        return out
