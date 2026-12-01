"""Phase 11 Persistent Project Intelligence backed by SQLite Memory & Knowledge Graph."""

from __future__ import annotations

from typing import Any

from backend.coding.architecture_analyzer import ArchitectureReport
from backend.coding.repo_intelligence import RepositoryMap
from backend.memory.service import MemoryEngine
from database.connection import DatabaseManager


class PersistentProjectIntelligence:
    """Stores and retrieves architecture, decisions, API contracts, issues, and task outcomes."""

    def __init__(self, db_manager: DatabaseManager, memory_engine: MemoryEngine) -> None:
        self.db_manager = db_manager
        self.memory_engine = memory_engine

    def record_architecture(
        self, project_id: str, repo_map: RepositoryMap, arch: ArchitectureReport
    ) -> dict[str, Any]:
        return self.memory_engine.create_memory(
            title=f"Project Architecture ({project_id[:8]})",
            content=arch.markdown[:6000],
            project_id=project_id,
            category="project",
            memory_type="fact",
            source="phase11_analyzer",
            importance=0.9,
            tags=["architecture", *repo_map.frameworks[:6]],
        )

    def record_coding_outcome(
        self,
        *,
        project_id: str,
        task_id: str,
        prompt: str,
        status: str,
        modified_files: list[str],
        error_message: str | None = None,
    ) -> dict[str, Any]:
        if status in ("completed", "completed_unverified"):
            return self.memory_engine.create_memory(
                title=f"Successful modification: {prompt[:60]}",
                content=(
                    f"Task {task_id} succeeded ({status}).\n"
                    f"Modified files: {', '.join(modified_files) or 'none'}."
                ),
                project_id=project_id,
                category="project",
                memory_type="note",
                source=f"coding_task:{task_id}",
                importance=0.8,
                tags=["coding_success"],
            )
        return self.memory_engine.create_memory(
            title=f"Failed coding attempt: {prompt[:60]}",
            content=(
                f"Task {task_id} failed ({status}).\n"
                f"Error: {error_message or 'Unknown error'}"
            ),
            project_id=project_id,
            category="error_solution",
            memory_type="insight",
            source=f"coding_task:{task_id}",
            importance=0.75,
            tags=["coding_failure"],
        )

    def get_project_intelligence(self, project_id: str, limit: int = 30) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            memories = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT id, title, category, memory_type, content, importance, created_at
                    FROM memories
                    WHERE project_id = ? AND lifecycle_status = 'active'
                    ORDER BY importance DESC, created_at DESC
                    LIMIT ?;
                    """,
                    (project_id, limit),
                ).fetchall()
            ]
            decisions = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT id, title, status, decision, reason, created_at
                    FROM decisions
                    WHERE project_id = ?
                    ORDER BY created_at DESC
                    LIMIT 20;
                    """,
                    (project_id,),
                ).fetchall()
            ]
            issues = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT id, title, category, description, solution, verification_status, created_at
                    FROM issue_records
                    WHERE project_id = ?
                    ORDER BY created_at DESC
                    LIMIT 20;
                    """,
                    (project_id,),
                ).fetchall()
            ]
        return {
            "project_id": project_id,
            "memories": memories,
            "decisions": decisions,
            "issues": issues,
        }
