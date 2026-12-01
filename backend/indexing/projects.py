"""Approved project directory registration and management for NEURON."""

from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Any, Literal

from backend.core.exceptions import NeuronError, ResourceNotFoundError
from backend.security.boundaries import validate_project_path
from database.connection import DatabaseManager


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "project"


class ProjectManager:
    """Manages explicitly authorized local project directories."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def register_project(
        self,
        root_path: str | Path,
        name: str | None = None,
        description: str = "",
    ) -> dict[str, Any]:
        """Validate and register an approved local project directory."""
        resolved = validate_project_path(root_path)
        project_name = (name or resolved.name).strip() or resolved.name
        base_slug = _slugify(project_name)
        project_id = str(uuid.uuid4())

        with self.db_manager.transaction() as conn:
            existing = conn.execute(
                "SELECT id FROM projects WHERE root_path = ?;",
                (str(resolved),),
            ).fetchone()
            if existing:
                raise NeuronError(
                    "Project directory is already registered.",
                    code="PROJECT_ALREADY_EXISTS",
                    status_code=409,
                    details={"project_id": existing["id"], "root_path": str(resolved)},
                )

            slug = base_slug
            suffix = 2
            while conn.execute("SELECT 1 FROM projects WHERE slug = ?;", (slug,)).fetchone():
                slug = f"{base_slug}-{suffix}"
                suffix += 1

            conn.execute(
                """
                INSERT INTO projects (id, name, slug, root_path, description, status)
                VALUES (?, ?, ?, ?, ?, 'active');
                """,
                (project_id, project_name, slug, str(resolved), description.strip()),
            )
            conn.execute(
                """
                INSERT INTO activity_events (id, project_id, event_type, actor, summary, payload_json)
                VALUES (?, ?, 'project_registered', 'user', ?, ?);
                """,
                (
                    str(uuid.uuid4()),
                    project_id,
                    f"Registered project '{project_name}'",
                    "{}",
                ),
            )

        return self.get_project(project_id)

    def list_projects(self) -> list[dict[str, Any]]:
        """List all registered projects with aggregated file, size, and error stats."""
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    p.*,
                    COALESCE(f_stats.file_count, 0) AS file_count,
                    COALESCE(f_stats.total_size_bytes, 0) AS total_size_bytes,
                    COALESCE(e_stats.error_count, 0) AS error_count,
                    j_latest.status AS latest_job_status
                FROM projects p
                LEFT JOIN (
                    SELECT project_id, COUNT(*) AS file_count, COALESCE(SUM(size_bytes), 0) AS total_size_bytes
                    FROM files
                    GROUP BY project_id
                ) f_stats ON f_stats.project_id = p.id
                LEFT JOIN (
                    SELECT project_id, COUNT(*) AS error_count
                    FROM indexing_errors
                    GROUP BY project_id
                ) e_stats ON e_stats.project_id = p.id
                LEFT JOIN (
                    SELECT j1.project_id, j1.status
                    FROM indexing_jobs j1
                    INNER JOIN (
                        SELECT project_id, MAX(created_at) AS max_created
                        FROM indexing_jobs
                        GROUP BY project_id
                    ) j2 ON j1.project_id = j2.project_id AND j1.created_at = j2.max_created
                ) j_latest ON j_latest.project_id = p.id
                ORDER BY p.created_at DESC;
                """
            ).fetchall()

        return [self._row_to_project_dict(row) for row in rows]

    def get_project(self, project_id: str) -> dict[str, Any]:
        """Return detailed metadata and stats for a single registered project."""
        with self.db_manager.connection() as conn:
            row = conn.execute(
                """
                SELECT
                    p.*,
                    COALESCE((SELECT COUNT(*) FROM files WHERE project_id = p.id), 0) AS file_count,
                    COALESCE((SELECT SUM(size_bytes) FROM files WHERE project_id = p.id), 0) AS total_size_bytes,
                    COALESCE((SELECT COUNT(*) FROM indexing_errors WHERE project_id = p.id), 0) AS error_count,
                    (SELECT status FROM indexing_jobs WHERE project_id = p.id ORDER BY created_at DESC LIMIT 1) AS latest_job_status
                FROM projects p
                WHERE p.id = ?;
                """,
                (project_id,),
            ).fetchone()

            if not row:
                raise ResourceNotFoundError(
                    f"Project '{project_id}' not found.",
                    details={"project_id": project_id},
                )

            lang_rows = conn.execute(
                """
                SELECT COALESCE(language, 'other') AS lang, COUNT(*) AS cnt
                FROM files
                WHERE project_id = ?
                GROUP BY COALESCE(language, 'other')
                ORDER BY cnt DESC;
                """,
                (project_id,),
            ).fetchall()

            symbol_count_row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM code_symbols WHERE project_id = ?;",
                (project_id,),
            ).fetchone()

        data = self._row_to_project_dict(row)
        data["languages"] = {r["lang"]: int(r["cnt"]) for r in lang_rows}
        data["symbol_count"] = int(symbol_count_row["cnt"]) if symbol_count_row else 0
        return data

    def set_project_status(
        self,
        project_id: str,
        status: Literal["active", "paused", "archived"],
    ) -> dict[str, Any]:
        """Update project indexing status (active, paused, archived)."""
        with self.db_manager.transaction() as conn:
            existing = conn.execute("SELECT id FROM projects WHERE id = ?;", (project_id,)).fetchone()
            if not existing:
                raise ResourceNotFoundError(
                    f"Project '{project_id}' not found.",
                    details={"project_id": project_id},
                )
            conn.execute(
                """
                UPDATE projects
                SET status = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (status, project_id),
            )
        return self.get_project(project_id)

    def remove_project(self, project_id: str) -> None:
        """Unregister a project and cascade-delete its index records (never touches disk files)."""
        with self.db_manager.transaction() as conn:
            existing = conn.execute("SELECT id, name FROM projects WHERE id = ?;", (project_id,)).fetchone()
            if not existing:
                raise ResourceNotFoundError(
                    f"Project '{project_id}' not found.",
                    details={"project_id": project_id},
                )
            # Clean FTS rows for this project first
            conn.execute("DELETE FROM files_fts WHERE project_id = ?;", (project_id,))
            conn.execute("DELETE FROM projects WHERE id = ?;", (project_id,))

    @staticmethod
    def _row_to_project_dict(row: Any) -> dict[str, Any]:
        return {
            "id": row["id"],
            "name": row["name"],
            "slug": row["slug"],
            "root_path": row["root_path"],
            "description": row["description"],
            "status": row["status"],
            "primary_language": row["primary_language"],
            "last_indexed_at": row["last_indexed_at"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "file_count": int(row["file_count"]),
            "total_size_bytes": int(row["total_size_bytes"]),
            "error_count": int(row["error_count"]),
            "latest_job_status": row["latest_job_status"],
        }
