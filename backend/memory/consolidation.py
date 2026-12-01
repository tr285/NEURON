"""Memory consolidation, duplicate detection, and staleness reconciliation."""

from __future__ import annotations

import json
import uuid
from collections import defaultdict
from typing import Any

from backend.core.exceptions import ResourceNotFoundError
from backend.memory.service import MemoryEngine
from database.connection import DatabaseManager


class MemoryConsolidationEngine:
    """Maintains memory quality without discarding historical decisions."""

    def __init__(self, db_manager: DatabaseManager, memory_engine: MemoryEngine) -> None:
        self.db_manager = db_manager
        self.memory_engine = memory_engine

    def consolidate_project(self, project_id: str) -> dict[str, Any]:
        """Run duplicate detection, file-staleness checks, and project summary synthesis."""
        with self.db_manager.connection() as conn:
            proj = conn.execute("SELECT * FROM projects WHERE id = ?;", (project_id,)).fetchone()
            if not proj:
                raise ResourceNotFoundError(f"Project '{project_id}' not found.")

            active_memories = conn.execute(
                """
                SELECT * FROM memories
                WHERE project_id = ? AND lifecycle_status = 'active'
                ORDER BY created_at ASC;
                """,
                (project_id,),
            ).fetchall()

            file_sources = conn.execute(
                """
                SELECT ms.memory_id, ms.source_id, ms.source_path, ms.file_content_hash,
                       f.content_hash AS current_hash, f.relative_path AS current_path
                FROM memory_sources ms
                JOIN memories m ON m.id = ms.memory_id
                LEFT JOIN files f ON f.id = ms.source_id
                WHERE m.project_id = ? AND m.lifecycle_status = 'active' AND ms.source_type = 'file';
                """,
                (project_id,),
            ).fetchall()

            file_count = conn.execute(
                "SELECT COUNT(*) AS cnt FROM files WHERE project_id = ?;", (project_id,)
            ).fetchone()["cnt"]
            symbol_count = conn.execute(
                "SELECT COUNT(*) AS cnt FROM code_symbols WHERE project_id = ?;", (project_id,)
            ).fetchone()["cnt"]
            lang_rows = conn.execute(
                """
                SELECT COALESCE(language, 'other') AS lang, COUNT(*) AS cnt
                FROM files WHERE project_id = ?
                GROUP BY COALESCE(language, 'other') ORDER BY cnt DESC LIMIT 5;
                """,
                (project_id,),
            ).fetchall()
            top_imports = conn.execute(
                """
                SELECT module_name, COUNT(*) AS cnt
                FROM file_imports WHERE project_id = ?
                GROUP BY module_name ORDER BY cnt DESC LIMIT 8;
                """,
                (project_id,),
            ).fetchall()
            decisions_count = conn.execute(
                "SELECT COUNT(*) AS cnt FROM decisions WHERE project_id = ?;", (project_id,)
            ).fetchone()["cnt"]
            issues_count = conn.execute(
                "SELECT COUNT(*) AS cnt FROM issue_records WHERE project_id = ?;", (project_id,)
            ).fetchone()["cnt"]

        duplicates_found = 0
        outdated_marked = 0

        # 1. Duplicate detection by content_hash
        by_hash: dict[str, list[Any]] = defaultdict(list)
        for m in active_memories:
            if m["content_hash"]:
                by_hash[m["content_hash"]].append(m)

        with self.db_manager.transaction() as conn:
            for _, group in by_hash.items():
                if len(group) < 2:
                    continue
                canonical = group[0]
                for dup in group[1:]:
                    existing_conflict = conn.execute(
                        """
                        SELECT 1 FROM memory_conflicts
                        WHERE memory_a_id = ? AND memory_b_id = ? AND conflict_type = 'duplicate';
                        """,
                        (canonical["id"], dup["id"]),
                    ).fetchone()
                    if not existing_conflict:
                        conn.execute(
                            """
                            INSERT INTO memory_conflicts (
                                id, project_id, memory_a_id, memory_b_id, conflict_type, description
                            )
                            VALUES (?, ?, ?, ?, 'duplicate', ?);
                            """,
                            (
                                str(uuid.uuid4()),
                                project_id,
                                canonical["id"],
                                dup["id"],
                                f"Duplicate memory content detected for '{dup['title']}'",
                            ),
                        )
                        conn.execute(
                            """
                            INSERT INTO activity_events (id, project_id, event_type, actor, summary, payload_json)
                            VALUES (?, ?, 'conflict_detected', 'system', ?, ?);
                            """,
                            (
                                str(uuid.uuid4()),
                                project_id,
                                f"Duplicate memory detected: {dup['title'][:60]}",
                                json.dumps({"memory_a_id": canonical["id"], "memory_b_id": dup["id"]}),
                            ),
                        )
                        duplicates_found += 1

            # 2. Outdated / deleted file reconciliation
            for src in file_sources:
                file_missing = src["current_hash"] is None
                hash_changed = (
                    src["file_content_hash"]
                    and src["current_hash"] is not None
                    and src["file_content_hash"] != src["current_hash"]
                )
                if file_missing or hash_changed:
                    reason = "referenced_file_deleted" if file_missing else "referenced_file_modified"
                    conn.execute(
                        """
                        UPDATE memories
                        SET lifecycle_status = 'outdated',
                            updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                        WHERE id = ? AND lifecycle_status = 'active';
                        """,
                        (src["memory_id"],),
                    )
                    conn.execute(
                        """
                        INSERT INTO memory_conflicts (
                            id, project_id, memory_a_id, memory_b_id, conflict_type, description
                        )
                        VALUES (?, ?, ?, ?, 'outdated', ?);
                        """,
                        (
                            str(uuid.uuid4()),
                            project_id,
                            src["memory_id"],
                            src["memory_id"],
                            f"Memory outdated ({reason}): {src['source_path'] or src['source_id']}",
                        ),
                    )
                    outdated_marked += 1

        # 3. Synthesize / update deterministic Project Memory
        langs_str = ", ".join(f"{r['lang']} ({r['cnt']})" for r in lang_rows) or "none indexed"
        imports_str = ", ".join(r["module_name"] for r in top_imports) or "none"
        summary_content = (
            f"Project: {proj['name']} ({proj['root_path']})\n"
            f"Primary Language: {proj['primary_language'] or 'unknown'}\n"
            f"Indexed Files: {file_count} | Symbols: {symbol_count}\n"
            f"Languages: {langs_str}\n"
            f"Top Dependencies/Imports: {imports_str}\n"
            f"Decisions: {decisions_count} | Known Issues: {issues_count}"
        )

        # Supersede previous active project summary if content changed
        prev_summaries = self.memory_engine.list_memories(
            project_id=project_id,
            category="project",
            lifecycle_status="active",
            limit=5,
        )
        new_summary = self.memory_engine.create_memory(
            title=f"Project Architecture Summary: {proj['name']}",
            content=summary_content,
            project_id=project_id,
            category="project",
            memory_type="context",
            source="consolidation_engine",
            importance=0.9,
            is_pinned=True,
            sources=[
                {
                    "source_type": "project",
                    "source_id": project_id,
                    "source_path": proj["root_path"],
                    "evidence_excerpt": f"{file_count} files, {symbol_count} symbols",
                }
            ],
        )

        with self.db_manager.transaction() as conn:
            for prev in prev_summaries:
                if prev["id"] != new_summary["id"]:
                    conn.execute(
                        """
                        UPDATE memories
                        SET lifecycle_status = 'superseded',
                            superseded_by = ?,
                            updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                        WHERE id = ?;
                        """,
                        (new_summary["id"], prev["id"]),
                    )
            conn.execute(
                """
                INSERT INTO activity_events (id, project_id, event_type, actor, summary, payload_json)
                VALUES (?, ?, 'memory_consolidated', 'system', ?, ?);
                """,
                (
                    str(uuid.uuid4()),
                    project_id,
                    f"Consolidated project memory ({duplicates_found} duplicates, {outdated_marked} outdated)",
                    json.dumps(
                        {
                            "duplicates_found": duplicates_found,
                            "outdated_marked": outdated_marked,
                            "summary_memory_id": new_summary["id"],
                        }
                    ),
                ),
            )

        return {
            "project_id": project_id,
            "duplicates_found": duplicates_found,
            "outdated_marked": outdated_marked,
            "summary_memory_id": new_summary["id"],
        }
