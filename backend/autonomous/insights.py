"""Evidence-based Proactive Insight Engine for NEURON."""

from __future__ import annotations

import json
import uuid
from typing import Any

from database.connection import DatabaseManager


class ProactiveInsightEngine:
    """Detects grounded, evidence-backed project risks and knowledge gaps."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def _upsert_insight(
        self,
        conn: Any,
        project_id: str,
        category: str,
        severity: str,
        description: str,
        supporting_evidence: str,
        source_paths: list[str],
        confidence: float,
        suggested_action: str,
    ) -> bool:
        """Insert insight only if an identical open insight does not already exist."""
        existing = conn.execute(
            """
            SELECT id FROM project_insights
            WHERE project_id = ? AND category = ? AND description = ? AND status = 'open';
            """,
            (project_id, category, description),
        ).fetchone()
        if existing:
            return False

        conn.execute(
            """
            INSERT INTO project_insights (
                id, project_id, category, severity, description, supporting_evidence,
                source_paths_json, confidence, suggested_action, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'open');
            """,
            (
                str(uuid.uuid4()),
                project_id,
                category,
                severity,
                description,
                supporting_evidence,
                json.dumps(source_paths),
                confidence,
                suggested_action,
            ),
        )
        return True

    def generate_insights(self, project_id: str) -> list[dict[str, Any]]:
        """Analyze indexed SQLite records and generate deduplicated evidence-based insights."""
        created_count = 0
        with self.db_manager.transaction() as conn:
            proj = conn.execute("SELECT * FROM projects WHERE id = ?;", (project_id,)).fetchone()
            if not proj:
                return []

            # 1. Stale project summary check
            summary_row = conn.execute(
                """
                SELECT updated_at FROM memories
                WHERE project_id = ? AND category = 'project' AND lifecycle_status = 'active'
                ORDER BY updated_at DESC LIMIT 1;
                """,
                (project_id,),
            ).fetchone()
            if proj["last_indexed_at"] and (
                not summary_row or summary_row["updated_at"] < proj["last_indexed_at"]
            ):
                if self._upsert_insight(
                    conn,
                    project_id,
                    "stale_project_summary",
                    "low",
                    "Project architecture summary is older than the latest file index.",
                    f"last_indexed_at={proj['last_indexed_at']}",
                    [proj["root_path"]],
                    0.95,
                    "Run knowledge maintenance or memory consolidation to refresh summary.",
                ):
                    created_count += 1

            # 2. Outdated memories
            outdated = conn.execute(
                "SELECT id, title FROM memories WHERE project_id = ? AND lifecycle_status = 'outdated' LIMIT 10;",
                (project_id,),
            ).fetchall()
            if outdated:
                if self._upsert_insight(
                    conn,
                    project_id,
                    "outdated_memory",
                    "medium",
                    f"{len(outdated)} memory record(s) are marked outdated due to modified or deleted source files.",
                    ", ".join(r["title"] for r in outdated[:5]),
                    [],
                    0.95,
                    "Review outdated memories in Memory Explorer.",
                ):
                    created_count += 1

            # 3. Missing documentation
            doc_count = conn.execute(
                "SELECT COUNT(*) AS cnt FROM files WHERE project_id = ? AND classification = 'docs';",
                (project_id,),
            ).fetchone()["cnt"]
            file_count = conn.execute(
                "SELECT COUNT(*) AS cnt FROM files WHERE project_id = ?;", (project_id,)
            ).fetchone()["cnt"]
            if file_count > 0 and doc_count == 0:
                if self._upsert_insight(
                    conn,
                    project_id,
                    "missing_documentation",
                    "informational",
                    "No Markdown or text documentation files were discovered in this project.",
                    f"0 docs across {file_count} indexed files",
                    [],
                    0.9,
                    "Add a README.md or docs/ overview for clearer project onboarding.",
                ):
                    created_count += 1

            # 4. Unresolved issues
            unresolved = conn.execute(
                "SELECT title FROM issue_records WHERE project_id = ? AND verification_status = 'unverified' LIMIT 10;",
                (project_id,),
            ).fetchall()
            if unresolved:
                if self._upsert_insight(
                    conn,
                    project_id,
                    "unresolved_issues",
                    "medium",
                    f"{len(unresolved)} unverified or unresolved issue(s) recorded.",
                    ", ".join(r["title"] for r in unresolved[:5]),
                    [],
                    0.95,
                    "Verify fixes with source evidence in Issue Records.",
                ):
                    created_count += 1

            # 5. Indexing / parser errors
            errs = conn.execute(
                "SELECT file_path, error_type FROM indexing_errors WHERE project_id = ? LIMIT 15;",
                (project_id,),
            ).fetchall()
            if errs:
                paths = list(dict.fromkeys(r["file_path"] for r in errs))
                if self._upsert_insight(
                    conn,
                    project_id,
                    "indexing_or_parse_errors",
                    "high" if len(errs) >= 3 else "medium",
                    f"{len(errs)} indexing or syntax parse error(s) detected.",
                    ", ".join(f"{r['file_path']} ({r['error_type']})" for r in errs[:5]),
                    paths[:10],
                    0.98,
                    "Inspect diagnostics in Projects view and fix syntax/encoding issues.",
                ):
                    created_count += 1

            # 6. Duplicate memory conflicts
            dups = conn.execute(
                "SELECT COUNT(*) AS cnt FROM memory_conflicts WHERE project_id = ? AND conflict_type = 'duplicate' AND resolution_status = 'open';",
                (project_id,),
            ).fetchone()["cnt"]
            if dups > 0:
                if self._upsert_insight(
                    conn,
                    project_id,
                    "duplicate_memories",
                    "low",
                    f"{dups} open duplicate memory conflict(s) detected.",
                    f"{dups} hash-identical memory pairs",
                    [],
                    0.95,
                    "Archive or merge duplicate entries in Memory Explorer.",
                ):
                    created_count += 1

        return self.list_insights(project_id)

    def list_insights(self, project_id: str, status: str | None = None) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            if status:
                rows = conn.execute(
                    "SELECT * FROM project_insights WHERE project_id = ? AND status = ? ORDER BY created_at DESC;",
                    (project_id, status),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM project_insights WHERE project_id = ? ORDER BY created_at DESC;",
                    (project_id,),
                ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["source_paths"] = json.loads(d.pop("source_paths_json", "[]"))
            out.append(d)
        return out
