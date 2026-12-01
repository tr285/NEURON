"""Read-only Project Health Engine for NEURON."""

from __future__ import annotations

import json
import subprocess
import uuid
from pathlib import Path
from typing import Any

from backend.core.exceptions import ResourceNotFoundError
from database.connection import DatabaseManager


def _run_git_readonly(root: Path, args: list[str]) -> str | None:
    if not (root / ".git").exists():
        return None
    try:
        res = subprocess.run(
            ["git", *args],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        if res.returncode == 0:
            return res.stdout.strip()
    except Exception:
        return None
    return None


class ProjectHealthEngine:
    """Computes grounded project health snapshots from local Git and SQLite evidence."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def compute_health(self, project_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            proj = conn.execute("SELECT * FROM projects WHERE id = ?;", (project_id,)).fetchone()
            if not proj:
                raise ResourceNotFoundError(f"Project '{project_id}' not found.")

            unresolved = conn.execute(
                "SELECT COUNT(*) AS cnt FROM issue_records WHERE project_id = ? AND verification_status = 'unverified';",
                (project_id,),
            ).fetchone()["cnt"]
            stale_mems = conn.execute(
                "SELECT COUNT(*) AS cnt FROM memories WHERE project_id = ? AND lifecycle_status = 'outdated';",
                (project_id,),
            ).fetchone()["cnt"]
            open_insights = conn.execute(
                "SELECT COUNT(*) AS cnt FROM project_insights WHERE project_id = ? AND status = 'open';",
                (project_id,),
            ).fetchone()["cnt"]
            error_count = conn.execute(
                "SELECT COUNT(*) AS cnt FROM indexing_errors WHERE project_id = ?;",
                (project_id,),
            ).fetchone()["cnt"]
            dep_count = conn.execute(
                "SELECT COUNT(DISTINCT module_name) AS cnt FROM file_imports WHERE project_id = ?;",
                (project_id,),
            ).fetchone()["cnt"]
            file_count = conn.execute(
                "SELECT COUNT(*) AS cnt FROM files WHERE project_id = ?;", (project_id,)
            ).fetchone()["cnt"]

        root = Path(proj["root_path"])
        git_branch = _run_git_readonly(root, ["rev-parse", "--abbrev-ref", "HEAD"])
        git_status_out = _run_git_readonly(root, ["status", "--porcelain"])
        git_dirty = len([l for l in (git_status_out or "").splitlines() if l.strip()]) if git_status_out is not None else 0

        score = 100
        score -= min(30, error_count * 8)
        score -= min(25, unresolved * 6)
        score -= min(15, stale_mems * 5)
        score -= min(15, open_insights * 3)
        if file_count == 0:
            score -= 10
        score = max(0, score)

        summary = (
            f"Health {score}/100 | Files: {file_count} | Deps: {dep_count} | "
            f"Errors: {error_count} | Unresolved issues: {unresolved} | Stale memories: {stale_mems}"
        )
        details = {
            "file_count": file_count,
            "last_indexed_at": proj["last_indexed_at"],
            "git_detected": git_branch is not None,
        }

        snap_id = str(uuid.uuid4())
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO project_health_snapshots (
                    id, project_id, health_score, git_branch, git_dirty_count,
                    unresolved_issues, stale_memories, open_insights, error_count,
                    dependency_count, summary, details_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    snap_id,
                    project_id,
                    score,
                    git_branch,
                    git_dirty,
                    unresolved,
                    stale_mems,
                    open_insights,
                    error_count,
                    dep_count,
                    summary,
                    json.dumps(details),
                ),
            )

        return {
            "id": snap_id,
            "project_id": project_id,
            "health_score": score,
            "git_branch": git_branch,
            "git_dirty_count": git_dirty,
            "unresolved_issues": unresolved,
            "stale_memories": stale_mems,
            "open_insights": open_insights,
            "error_count": error_count,
            "dependency_count": dep_count,
            "summary": summary,
            "details": details,
        }
