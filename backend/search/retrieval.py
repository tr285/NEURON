"""Hybrid Memory & Knowledge Retrieval Engine for NEURON."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from backend.graph.service import KnowledgeGraphEngine
from backend.memory.service import MemoryEngine
from database.connection import DatabaseManager


class HybridRetrievalEngine:
    """Combines SQLite FTS5, keyword/symbol matching, graph traversal, and recency ranking."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        memory_engine: MemoryEngine,
        graph_engine: KnowledgeGraphEngine,
    ) -> None:
        self.db_manager = db_manager
        self.memory_engine = memory_engine
        self.graph_engine = graph_engine

    def search_memory(
        self,
        query: str,
        project_id: str | None = None,
        category: str | None = None,
        include_outdated: bool = False,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """Hybrid search across memories using FTS5, exact keyword boost, and recency."""
        cleaned = query.strip()
        if not cleaned:
            return self.memory_engine.list_memories(
                project_id=project_id,
                category=category,
                lifecycle_status=None if include_outdated else "active",
                limit=limit,
            )

        tokens = [f'"{tok.replace(chr(34), "")}"' for tok in cleaned.split() if tok]
        fts_query = " OR ".join(tokens)
        like_pattern = f"%{cleaned.lower()}%"

        with self.db_manager.connection() as conn:
            # 1. FTS5 candidates
            fts_rows = conn.execute(
                """
                SELECT m.*, bm25(memories_fts) AS fts_score
                FROM memories_fts fts
                JOIN memories m ON m.id = fts.memory_id
                WHERE memories_fts MATCH ?
                  AND m.lifecycle_status != 'deleted'
                LIMIT 100;
                """,
                (fts_query,),
            ).fetchall()

            # 2. Exact keyword fallback (catches partial substrings)
            kw_rows = conn.execute(
                """
                SELECT m.*, 0.0 AS fts_score
                FROM memories m
                WHERE (LOWER(m.title) LIKE ? OR LOWER(m.content) LIKE ?)
                  AND m.lifecycle_status != 'deleted'
                LIMIT 100;
                """,
                (like_pattern, like_pattern),
            ).fetchall()

            candidates: dict[str, dict[str, Any]] = {}
            for row in list(fts_rows) + list(kw_rows):
                # Enforce strict per-project isolation when project_id is specified
                if project_id is not None and row["project_id"] != project_id:
                    continue
                if category is not None and row["category"] != category:
                    continue
                if not include_outdated and row["lifecycle_status"] in {"outdated", "superseded"}:
                    continue

                mid = row["id"]
                if mid not in candidates:
                    d = dict(row)
                    d["tags"] = json.loads(d.pop("tags_json", "[]"))
                    d["metadata"] = json.loads(d.pop("metadata_json", "{}"))
                    d["sources"] = [
                        dict(s)
                        for s in conn.execute(
                            "SELECT * FROM memory_sources WHERE memory_id = ?;", (mid,)
                        ).fetchall()
                    ]
                    candidates[mid] = d

            # Score by exact match + importance + recency + FTS rank
            now_ts = datetime.now(timezone.utc).timestamp()
            scored: list[tuple[float, dict[str, Any]]] = []
            q_lower = cleaned.lower()
            for item in candidates.values():
                score = float(item.get("importance", 0.5)) * 2.0
                if q_lower in item["title"].lower():
                    score += 3.0
                if q_lower in item["content"].lower():
                    score += 1.5
                if item.get("is_pinned"):
                    score += 1.0
                # FTS5 bm25 is negative (more negative = better)
                fts_val = float(item.pop("fts_score", 0.0) or 0.0)
                if fts_val < 0:
                    score += min(3.0, abs(fts_val))
                # Recency boost
                try:
                    updated_dt = datetime.fromisoformat(item["updated_at"].replace("Z", "+00:00"))
                    age_hours = max(0.0, (now_ts - updated_dt.timestamp()) / 3600.0)
                    score += 1.0 / (1.0 + age_hours / 24.0)
                except Exception:
                    pass
                item["relevance_score"] = round(score, 4)
                scored.append((score, item))

            scored.sort(key=lambda pair: pair[0], reverse=True)
            results = [pair[1] for pair in scored[:limit]]

        if project_id:
            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    INSERT INTO activity_events (id, project_id, event_type, actor, summary, payload_json)
                    VALUES (?, ?, 'memory_retrieved', 'system', ?, ?);
                    """,
                    (
                        str(uuid.uuid4()),
                        project_id,
                        f"Retrieved {len(results)} memories for query '{cleaned[:50]}'",
                        json.dumps({"query": cleaned, "result_count": len(results)}),
                    ),
                )

        return results

    def get_project_memory(self, project_id: str) -> list[dict[str, Any]]:
        """Return active memories for a specific project."""
        return self.memory_engine.list_memories(
            project_id=project_id, lifecycle_status="active", limit=100
        )

    def get_related_memories(self, memory_id: str) -> list[dict[str, Any]]:
        """Return memories linked to a given memory via memory_links."""
        mem = self.memory_engine.get_memory(memory_id)
        related_ids: set[str] = set()
        for link in mem.get("links", []):
            if link["source_memory_id"] != memory_id:
                related_ids.add(link["source_memory_id"])
            if link["target_memory_id"] != memory_id:
                related_ids.add(link["target_memory_id"])
        return [self.memory_engine.get_memory(rid) for rid in related_ids]

    def get_related_files(self, project_id: str, symbol_or_module: str) -> list[dict[str, Any]]:
        """Find files in a project defining or importing a symbol/module."""
        like = f"%{symbol_or_module.strip()}%"
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                """
                SELECT DISTINCT f.id, f.relative_path, f.language, f.summary
                FROM files f
                LEFT JOIN code_symbols cs ON cs.file_id = f.id
                LEFT JOIN file_imports fi ON fi.file_id = f.id
                WHERE f.project_id = ?
                  AND (cs.name LIKE ? OR cs.qualified_name LIKE ? OR fi.module_name LIKE ? OR f.relative_path LIKE ?)
                LIMIT 50;
                """,
                (project_id, like, like, like, like),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_decisions(self, project_id: str) -> list[dict[str, Any]]:
        return self.memory_engine.list_decisions(project_id=project_id)

    def get_known_errors(self, project_id: str) -> list[dict[str, Any]]:
        return self.memory_engine.list_issues(project_id=project_id)

    def get_verified_solutions(self, project_id: str) -> list[dict[str, Any]]:
        return self.memory_engine.list_issues(project_id=project_id, verification_status="verified")

    def get_knowledge_relationships(self, node_id: str, max_depth: int = 2) -> dict[str, Any]:
        return self.graph_engine.get_node_relationships(node_id=node_id, max_depth=max_depth)

    def get_recent_project_history(self, project_id: str, limit: int = 30) -> list[dict[str, Any]]:
        return self.memory_engine.list_activity_events(project_id=project_id, limit=limit)
