"""Evidence-based Change Impact Engine for NEURON."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from database.connection import DatabaseManager


class ChangeImpactEngine:
    """Analyzes file changes and classifies direct, indirect, possible, and verified impacts."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    @staticmethod
    def classify_file_role(rel_path: str) -> str:
        low = rel_path.lower()
        name = Path(low).name
        if "migration" in low or low.endswith(".sql") or "schema" in name:
            return "schema"
        if name in {"pyproject.toml", "package.json", "requirements.txt", "cargo.toml", "go.mod"}:
            return "dependency_manifest"
        if low.endswith((".json", ".yaml", ".yml", ".toml", ".ini")):
            return "configuration"
        if low.endswith((".md", ".txt", ".rst")):
            return "documentation"
        return "source"

    def analyze_change(
        self,
        project_id: str,
        change_type: str,
        file_path: str,
    ) -> dict[str, Any]:
        """Determine evidence-backed impact of a changed/added/deleted file."""
        role = self.classify_file_role(file_path)
        stem = Path(file_path).stem

        direct_dependents: list[str] = []
        indirect_relationships: list[str] = []
        affected_decisions: list[str] = []
        stale_memories: list[str] = []

        with self.db_manager.connection() as conn:
            # 1. Direct importers of this module stem
            imp_rows = conn.execute(
                """
                SELECT DISTINCT f.relative_path
                FROM file_imports fi
                JOIN files f ON f.id = fi.file_id
                WHERE fi.project_id = ? AND (fi.module_name LIKE ? OR fi.module_name = ?)
                LIMIT 20;
                """,
                (project_id, f"%{stem}%", stem),
            ).fetchall()
            direct_dependents = [
                r["relative_path"] for r in imp_rows if r["relative_path"] != file_path
            ]

            # 2. Decisions referencing this file or role
            dec_rows = conn.execute(
                """
                SELECT title FROM decisions
                WHERE project_id = ? AND (LOWER(context) LIKE ? OR LOWER(decision) LIKE ? OR LOWER(source_refs_json) LIKE ?)
                LIMIT 10;
                """,
                (project_id, f"%{stem.lower()}%", f"%{stem.lower()}%", f"%{file_path.lower()}%"),
            ).fetchall()
            affected_decisions = [r["title"] for r in dec_rows]

            # 3. Memories with provenance pointing to this file
            mem_rows = conn.execute(
                """
                SELECT m.id, m.title
                FROM memory_sources ms
                JOIN memories m ON m.id = ms.memory_id
                WHERE m.project_id = ? AND ms.source_path = ? AND m.lifecycle_status = 'active'
                LIMIT 10;
                """,
                (project_id, file_path),
            ).fetchall()
            stale_memories = [r["title"] for r in mem_rows]

            # 4. Graph neighbors (indirect relationships)
            node = conn.execute(
                "SELECT id FROM knowledge_entities WHERE project_id = ? AND name = ? LIMIT 1;",
                (project_id, file_path),
            ).fetchone()
            if node:
                edge_rows = conn.execute(
                    """
                    SELECT ke.name, kr.relationship_type
                    FROM knowledge_relationships kr
                    JOIN knowledge_entities ke ON ke.id = kr.target_entity_id
                    WHERE kr.source_entity_id = ?
                    LIMIT 15;
                    """,
                    (node["id"],),
                ).fetchall()
                indirect_relationships = [f"{r['relationship_type']}:{r['name']}" for r in edge_rows]

        if direct_dependents or stale_memories:
            impact_level = "verified_impact"
        elif role in {"schema", "dependency_manifest"} or affected_decisions:
            impact_level = "direct_dependency"
        elif indirect_relationships:
            impact_level = "indirect_relationship"
        else:
            impact_level = "possible_impact"

        summary = (
            f"{change_type} ({role}): {file_path} — "
            f"{len(direct_dependents)} direct dependents, {len(stale_memories)} linked memories, "
            f"{len(affected_decisions)} related decisions"
        )
        details = {
            "role": role,
            "direct_dependents": direct_dependents,
            "indirect_relationships": indirect_relationships,
            "affected_decisions": affected_decisions,
            "stale_memories": stale_memories,
        }

        event_id = str(uuid.uuid4())
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO project_change_events (
                    id, project_id, change_type, file_path, impact_level, impact_summary, impact_details_json, processed
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 1);
                """,
                (event_id, project_id, change_type, file_path, impact_level, summary, json.dumps(details)),
            )

        return {
            "id": event_id,
            "project_id": project_id,
            "change_type": change_type,
            "file_path": file_path,
            "impact_level": impact_level,
            "impact_summary": summary,
            "details": details,
        }
