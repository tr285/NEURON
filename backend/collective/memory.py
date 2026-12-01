"""Persistent per-agent memory with strict project isolation and verified promotion."""

from __future__ import annotations

import hashlib
import json
import uuid
from typing import Any

from backend.memory.service import MemoryEngine
from database.connection import DatabaseManager


class AgentMemoryService:
    """Manages individual agent memories separately from shared project memory."""

    def __init__(self, db_manager: DatabaseManager, memory_engine: MemoryEngine) -> None:
        self.db_manager = db_manager
        self.memory_engine = memory_engine

    @staticmethod
    def _hash_content(title: str, content: str) -> str:
        norm = f"{title.strip().lower()}::{content.strip().lower()}"
        return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:24]

    def record_memory(
        self,
        agent_id: str,
        memory_type: str,
        title: str,
        content: str,
        project_id: str | None = None,
        provenance: dict[str, Any] | None = None,
        importance: float = 0.6,
        confidence: float = 0.7,
        memory_scope: str = "individual",
    ) -> dict[str, Any]:
        content_hash = self._hash_content(title, content)
        mem_id = f"amem-{uuid.uuid4().hex[:12]}"
        with self.db_manager.transaction() as conn:
            existing = conn.execute(
                """
                SELECT * FROM agent_memory_entries
                WHERE agent_id = ? AND project_id IS ? AND content_hash = ?;
                """,
                (agent_id, project_id, content_hash),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE agent_memory_entries
                    SET confidence = MAX(confidence, ?),
                        importance = MAX(importance, ?),
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = ?;
                    """,
                    (confidence, importance, existing["id"]),
                )
                row = conn.execute(
                    "SELECT * FROM agent_memory_entries WHERE id = ?;", (existing["id"],)
                ).fetchone()
            else:
                conn.execute(
                    """
                    INSERT INTO agent_memory_entries (
                        id, agent_id, project_id, memory_scope, memory_type,
                        title, content, content_hash, provenance_json, importance, confidence
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        mem_id,
                        agent_id,
                        project_id,
                        memory_scope,
                        memory_type,
                        title,
                        content,
                        content_hash,
                        json.dumps(provenance or {}),
                        max(0.0, min(1.0, float(importance))),
                        max(0.0, min(1.0, float(confidence))),
                    ),
                )
                row = conn.execute(
                    "SELECT * FROM agent_memory_entries WHERE id = ?;", (mem_id,)
                ).fetchone()
        d = dict(row)
        d["provenance"] = json.loads(d.pop("provenance_json", "{}"))
        return d

    def list_agent_memories(
        self,
        agent_id: str,
        project_id: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            if project_id:
                rows = conn.execute(
                    """
                    SELECT * FROM agent_memory_entries
                    WHERE agent_id = ? AND project_id = ?
                    ORDER BY importance DESC, updated_at DESC LIMIT ?;
                    """,
                    (agent_id, project_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT * FROM agent_memory_entries
                    WHERE agent_id = ?
                    ORDER BY importance DESC, updated_at DESC LIMIT ?;
                    """,
                    (agent_id, limit),
                ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            d["provenance"] = json.loads(d.pop("provenance_json", "{}"))
            out.append(d)
        return out

    def promote_verified_to_project_memory(
        self,
        agent_memory_id: str,
        project_id: str,
        verified_by: str = "agent-aegis",
    ) -> dict[str, Any] | None:
        """Promote an individual agent finding to shared MemoryEngine only when verified."""
        with self.db_manager.connection() as conn:
            row = conn.execute(
                "SELECT * FROM agent_memory_entries WHERE id = ? AND project_id = ?;",
                (agent_memory_id, project_id),
            ).fetchone()
        if not row:
            return None
        if float(row["confidence"]) < 0.65:
            return None

        prov = json.loads(row["provenance_json"] or "{}")
        created = self.memory_engine.create_memory(
            project_id=project_id,
            category="project",
            title=row["title"],
            content=row["content"],
            importance=float(row["importance"]),
            source=f"{row['agent_id']} (verified by {verified_by})",
            sources=[{"source_type": "project", "source_id": project_id, "source_path": row["agent_id"]}],
            metadata={
                "agent_memory_id": agent_memory_id,
                "confidence": float(row["confidence"]),
                "verification_status": "verified",
                "provenance": prov,
            },
        )
        with self.db_manager.transaction() as conn:
            conn.execute(
                "UPDATE agent_memory_entries SET promoted_memory_id = ?, memory_scope = 'shared_candidate' WHERE id = ?;",
                (created["id"], agent_memory_id),
            )
        return created
