"""Persistent Cognitive Memory Engine for NEURON."""

from __future__ import annotations

import hashlib
import json
import uuid
from typing import Any, Literal

from backend.core.exceptions import NeuronError, ResourceNotFoundError, SecurityBoundaryError
from backend.security.secrets import SecretDetector
from database.connection import DatabaseManager

MemoryCategory = Literal[
    "project",
    "file",
    "decision",
    "error_solution",
    "history",
    "user_approved",
]

LifecycleStatus = Literal[
    "active",
    "outdated",
    "superseded",
    "archived",
    "deleted",
]


def _hash_content(title: str, content: str) -> str:
    normalized = f"{title.strip().lower()}\n{content.strip()}"
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


class MemoryEngine:
    """Manages persistent, provenance-backed memories, decisions, and error/solution records."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager
        self._secret_detector = SecretDetector()

    def _screen_secrets(self, *texts: str) -> None:
        for text in texts:
            if not text:
                continue
            scan = self._secret_detector.scan_text(text)
            if scan.has_secret:
                raise SecurityBoundaryError(
                    "Refusing to store secret values in memory.",
                    details={"categories": scan.categories},
                )

    def create_memory(
        self,
        title: str,
        content: str,
        project_id: str | None = None,
        category: MemoryCategory = "user_approved",
        memory_type: str = "note",
        source: str = "user",
        importance: float = 0.5,
        tags: list[str] | None = None,
        is_pinned: bool = False,
        sources: list[dict[str, Any]] | None = None,
        metadata: dict[str, Any] | None = None,
        user_scope: str = "default",
        memory_namespace: str = "global",
    ) -> dict[str, Any]:
        """Create a persistent memory record with provenance, user/namespace scoping, and FTS5 indexing."""
        self._screen_secrets(title, content)
        clean_scope = (user_scope or "default").strip() or "default"
        clean_ns = (memory_namespace or "global").strip() or "global"
        memory_id = str(uuid.uuid4())
        content_hash = _hash_content(title, content)
        tags_json = json.dumps(tags or [])
        metadata_json = json.dumps(metadata or {})

        with self.db_manager.transaction() as conn:
            if project_id:
                proj = conn.execute("SELECT id FROM projects WHERE id = ?;", (project_id,)).fetchone()
                if not proj:
                    raise ResourceNotFoundError(f"Project '{project_id}' not found.")

            conn.execute(
                """
                INSERT INTO memories (
                    id, project_id, title, content, memory_type, source, importance,
                    tags_json, is_pinned, category, lifecycle_status, content_hash,
                    version, metadata_json, user_scope, memory_namespace
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, 1, ?, ?, ?);
                """,
                (
                    memory_id,
                    project_id,
                    title.strip(),
                    content.strip(),
                    memory_type,
                    source,
                    importance,
                    tags_json,
                    1 if is_pinned else 0,
                    category,
                    content_hash,
                    metadata_json,
                    clean_scope,
                    clean_ns,
                ),
            )
            conn.execute(
                """
                INSERT INTO memories_fts (memory_id, title, content)
                VALUES (?, ?, ?);
                """,
                (memory_id, title.strip(), content.strip()),
            )
            conn.execute(
                """
                INSERT INTO memory_versions (id, memory_id, version, title, content, lifecycle_status, change_reason)
                VALUES (?, ?, 1, ?, ?, 'active', 'initial_creation');
                """,
                (str(uuid.uuid4()), memory_id, title.strip(), content.strip()),
            )

            for src in sources or []:
                conn.execute(
                    """
                    INSERT INTO memory_sources (
                        id, memory_id, source_type, source_id, source_path,
                        line_number, file_content_hash, evidence_excerpt
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        str(uuid.uuid4()),
                        memory_id,
                        src.get("source_type", "user"),
                        src.get("source_id"),
                        src.get("source_path"),
                        src.get("line_number"),
                        src.get("file_content_hash"),
                        str(src.get("evidence_excerpt", ""))[:500],
                    ),
                )

            conn.execute(
                """
                INSERT INTO activity_events (id, project_id, event_type, actor, summary, payload_json)
                VALUES (?, ?, 'memory_created', ?, ?, ?);
                """,
                (
                    str(uuid.uuid4()),
                    project_id,
                    source,
                    f"Created {category} memory: {title.strip()[:80]}",
                    json.dumps({"memory_id": memory_id, "category": category}),
                ),
            )

        return self.get_memory(memory_id, user_scope=clean_scope)

    def get_memory(
        self,
        memory_id: str,
        project_id: str | None = None,
        user_scope: str | None = None,
        memory_namespace: str | None = None,
    ) -> dict[str, Any]:
        """Retrieve a single memory with strict project, user_scope, and employee namespace checks."""
        with self.db_manager.connection() as conn:
            row = conn.execute("SELECT * FROM memories WHERE id = ?;", (memory_id,)).fetchone()
            if not row:
                raise ResourceNotFoundError(f"Memory '{memory_id}' not found.")
            if project_id is not None and row["project_id"] != project_id:
                raise SecurityBoundaryError(
                    "Cross-project memory access denied.",
                    details={"memory_id": memory_id, "requested_project_id": project_id},
                )
            row_scope = str(row["user_scope"]) if "user_scope" in row.keys() else "default"
            row_ns = str(row["memory_namespace"]) if "memory_namespace" in row.keys() else "global"
            if user_scope is not None and row_scope != user_scope:
                raise SecurityBoundaryError(
                    "Cross-user memory access denied.",
                    details={"memory_id": memory_id, "requested_user_scope": user_scope},
                )
            if memory_namespace is not None and row_ns not in (memory_namespace, "global"):
                raise SecurityBoundaryError(
                    "Cross-namespace employee memory access denied.",
                    details={"memory_id": memory_id, "requested_namespace": memory_namespace},
                )
            sources = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM memory_sources WHERE memory_id = ? ORDER BY created_at ASC;",
                    (memory_id,),
                ).fetchall()
            ]
            links = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM memory_links WHERE source_memory_id = ? OR target_memory_id = ?;",
                    (memory_id, memory_id),
                ).fetchall()
            ]
        data = dict(row)
        data["tags"] = json.loads(data.pop("tags_json", "[]"))
        data["metadata"] = json.loads(data.pop("metadata_json", "{}"))
        data["sources"] = sources
        data["links"] = links
        return data

    def list_memories(
        self,
        project_id: str | None = None,
        category: str | None = None,
        lifecycle_status: str | None = None,
        include_deleted: bool = False,
        limit: int = 50,
        offset: int = 0,
        user_scope: str = "default",
        memory_namespace: str | None = None,
        include_global_namespace: bool = True,
    ) -> list[dict[str, Any]]:
        """List memories with strict per-user and optional per-employee namespace isolation."""
        clauses: list[str] = ["m.user_scope = ?"]
        params: list[Any] = [(user_scope or "default").strip() or "default"]
        if memory_namespace is not None:
            clean_ns = memory_namespace.strip()
            if include_global_namespace:
                clauses.append("m.memory_namespace IN (?, 'global')")
                params.append(clean_ns)
            else:
                clauses.append("m.memory_namespace = ?")
                params.append(clean_ns)
        if project_id:
            clauses.append("m.project_id = ?")
            params.append(project_id)
        if category:
            clauses.append("m.category = ?")
            params.append(category)
        if lifecycle_status:
            clauses.append("m.lifecycle_status = ?")
            params.append(lifecycle_status)
        elif not include_deleted:
            clauses.append("m.lifecycle_status != 'deleted'")

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.extend([limit, offset])

        with self.db_manager.connection() as conn:
            rows = conn.execute(
                f"""
                SELECT m.*,
                       (SELECT COUNT(*) FROM memory_sources ms WHERE ms.memory_id = m.id) AS source_count
                FROM memories m
                {where_sql}
                ORDER BY m.is_pinned DESC, m.updated_at DESC
                LIMIT ? OFFSET ?;
                """,
                tuple(params),
            ).fetchall()

        items: list[dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            d["tags"] = json.loads(d.pop("tags_json", "[]"))
            d["metadata"] = json.loads(d.pop("metadata_json", "{}"))
            items.append(d)
        return items

    def update_memory(
        self,
        memory_id: str,
        title: str | None = None,
        content: str | None = None,
        lifecycle_status: LifecycleStatus | None = None,
        importance: float | None = None,
        is_pinned: bool | None = None,
        tags: list[str] | None = None,
        change_reason: str = "user_update",
        user_scope: str | None = None,
        memory_namespace: str | None = None,
    ) -> dict[str, Any]:
        """Update a memory record, preserving version history and user/namespace boundaries."""
        current = self.get_memory(memory_id, user_scope=user_scope, memory_namespace=memory_namespace)
        new_title = title.strip() if title is not None else current["title"]
        new_content = content.strip() if content is not None else current["content"]
        self._screen_secrets(new_title, new_content)

        new_status = lifecycle_status or current["lifecycle_status"]
        new_version = int(current["version"]) + 1
        new_hash = _hash_content(new_title, new_content)
        new_importance = importance if importance is not None else current["importance"]
        new_pinned = 1 if (is_pinned if is_pinned is not None else current["is_pinned"]) else 0
        new_tags_json = json.dumps(tags if tags is not None else current["tags"])

        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE memories
                SET title = ?, content = ?, lifecycle_status = ?, importance = ?,
                    is_pinned = ?, tags_json = ?, content_hash = ?, version = ?,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (
                    new_title,
                    new_content,
                    new_status,
                    new_importance,
                    new_pinned,
                    new_tags_json,
                    new_hash,
                    new_version,
                    memory_id,
                ),
            )
            conn.execute("DELETE FROM memories_fts WHERE memory_id = ?;", (memory_id,))
            if new_status != "deleted":
                conn.execute(
                    "INSERT INTO memories_fts (memory_id, title, content) VALUES (?, ?, ?);",
                    (memory_id, new_title, new_content),
                )
            conn.execute(
                """
                INSERT INTO memory_versions (id, memory_id, version, title, content, lifecycle_status, change_reason)
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (str(uuid.uuid4()), memory_id, new_version, new_title, new_content, new_status, change_reason),
            )
            event_type = "memory_archived" if new_status == "archived" else "memory_updated"
            conn.execute(
                """
                INSERT INTO activity_events (id, project_id, event_type, actor, summary, payload_json)
                VALUES (?, ?, ?, 'user', ?, ?);
                """,
                (
                    str(uuid.uuid4()),
                    current["project_id"],
                    event_type,
                    f"Updated memory '{new_title[:60]}' ({new_status})",
                    json.dumps({"memory_id": memory_id, "version": new_version, "status": new_status}),
                ),
            )

        return self.get_memory(memory_id)

    def delete_memory(
        self,
        memory_id: str,
        hard_delete: bool = False,
        user_scope: str | None = None,
        memory_namespace: str | None = None,
    ) -> None:
        """Delete or soft-delete a memory record within authorized user/namespace boundaries."""
        current = self.get_memory(memory_id, user_scope=user_scope, memory_namespace=memory_namespace)
        with self.db_manager.transaction() as conn:
            conn.execute("DELETE FROM memories_fts WHERE memory_id = ?;", (memory_id,))
            if hard_delete:
                conn.execute("DELETE FROM memories WHERE id = ?;", (memory_id,))
            else:
                conn.execute(
                    """
                    UPDATE memories
                    SET lifecycle_status = 'deleted',
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = ?;
                    """,
                    (memory_id,),
                )
            conn.execute(
                """
                INSERT INTO activity_events (id, project_id, event_type, actor, summary, payload_json)
                VALUES (?, ?, 'memory_deleted', 'user', ?, ?);
                """,
                (
                    str(uuid.uuid4()),
                    current["project_id"],
                    f"Deleted memory '{current['title'][:60]}'",
                    json.dumps({"memory_id": memory_id, "hard_delete": hard_delete}),
                ),
            )

    def get_memory_history(self, memory_id: str) -> list[dict[str, Any]]:
        """Return version history for a memory."""
        self.get_memory(memory_id)
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM memory_versions WHERE memory_id = ? ORDER BY version DESC;",
                (memory_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    # --- Decision Memory ---

    def create_decision(
        self,
        title: str,
        context: str,
        decision: str,
        project_id: str | None = None,
        reason: str = "",
        consequences: str = "",
        alternatives: list[str] | None = None,
        affected_components: list[str] | None = None,
        source_refs: list[str] | None = None,
        status: Literal["proposed", "accepted", "deprecated", "superseded"] = "accepted",
        superseded_decision_id: str | None = None,
    ) -> dict[str, Any]:
        """Record an Architecture Decision Record (ADR) and link a decision memory."""
        self._screen_secrets(title, context, decision, reason, consequences)
        decision_id = str(uuid.uuid4())

        with self.db_manager.transaction() as conn:
            if project_id:
                if not conn.execute("SELECT 1 FROM projects WHERE id = ?;", (project_id,)).fetchone():
                    raise ResourceNotFoundError(f"Project '{project_id}' not found.")
            if superseded_decision_id:
                old = conn.execute(
                    "SELECT id FROM decisions WHERE id = ?;", (superseded_decision_id,)
                ).fetchone()
                if not old:
                    raise ResourceNotFoundError(
                        f"Superseded decision '{superseded_decision_id}' not found."
                    )
                conn.execute(
                    """
                    UPDATE decisions
                    SET status = 'superseded', updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = ?;
                    """,
                    (superseded_decision_id,),
                )

            conn.execute(
                """
                INSERT INTO decisions (
                    id, project_id, title, context, decision, consequences, status,
                    reason, alternatives_json, affected_components_json, source_refs_json,
                    superseded_decision_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    decision_id,
                    project_id,
                    title.strip(),
                    context.strip(),
                    decision.strip(),
                    consequences.strip(),
                    status,
                    reason.strip(),
                    json.dumps(alternatives or []),
                    json.dumps(affected_components or []),
                    json.dumps(source_refs or []),
                    superseded_decision_id,
                ),
            )

        # Also index as searchable decision memory
        self.create_memory(
            title=f"Decision: {title.strip()}",
            content=f"Decision: {decision.strip()}\nReason: {reason.strip() or context.strip()}",
            project_id=project_id,
            category="decision",
            memory_type="fact",
            source="decision_record",
            importance=0.85,
            sources=[{"source_type": "decision", "source_id": decision_id, "evidence_excerpt": title.strip()}],
        )
        return self.get_decision(decision_id)

    def get_decision(self, decision_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute("SELECT * FROM decisions WHERE id = ?;", (decision_id,)).fetchone()
            if not row:
                raise ResourceNotFoundError(f"Decision '{decision_id}' not found.")
            d = dict(row)
            d["alternatives"] = json.loads(d.pop("alternatives_json", "[]"))
            d["affected_components"] = json.loads(d.pop("affected_components_json", "[]"))
            d["source_refs"] = json.loads(d.pop("source_refs_json", "[]"))
            return d

    def list_decisions(self, project_id: str | None = None) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            if project_id:
                rows = conn.execute(
                    "SELECT * FROM decisions WHERE project_id = ? ORDER BY decided_at DESC;",
                    (project_id,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM decisions ORDER BY decided_at DESC;").fetchall()
        results = []
        for r in rows:
            d = dict(r)
            d["alternatives"] = json.loads(d.pop("alternatives_json", "[]"))
            d["affected_components"] = json.loads(d.pop("affected_components_json", "[]"))
            d["source_refs"] = json.loads(d.pop("source_refs_json", "[]"))
            results.append(d)
        return results

    # --- Error & Solution Memory ---

    def create_issue(
        self,
        project_id: str,
        title: str,
        description: str,
        category: str = "bug",
        related_files: list[str] | None = None,
        solution: str = "",
        verified: bool = False,
        source_evidence: str = "",
    ) -> dict[str, Any]:
        """Record a known error/issue and optional solution (never marked verified without evidence)."""
        self._screen_secrets(title, description, solution, source_evidence)
        if verified and (not solution.strip() or not source_evidence.strip()):
            raise NeuronError(
                "A solution cannot be marked verified without both solution text and source evidence.",
                code="UNVERIFIED_SOLUTION_ERROR",
                status_code=422,
            )

        issue_id = str(uuid.uuid4())
        verification_status = "verified" if verified else "unverified"
        with self.db_manager.transaction() as conn:
            if not conn.execute("SELECT 1 FROM projects WHERE id = ?;", (project_id,)).fetchone():
                raise ResourceNotFoundError(f"Project '{project_id}' not found.")
            conn.execute(
                """
                INSERT INTO issue_records (
                    id, project_id, title, category, description, related_files_json,
                    solution, verification_status, resolved_at, source_evidence
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, CASE WHEN ? = 'verified' THEN strftime('%Y-%m-%dT%H:%M:%fZ', 'now') ELSE NULL END, ?);
                """,
                (
                    issue_id,
                    project_id,
                    title.strip(),
                    category,
                    description.strip(),
                    json.dumps(related_files or []),
                    solution.strip(),
                    verification_status,
                    verification_status,
                    source_evidence.strip(),
                ),
            )

        self.create_memory(
            title=f"Issue ({verification_status}): {title.strip()}",
            content=f"{description.strip()}\nSolution: {solution.strip() or 'Pending'}",
            project_id=project_id,
            category="error_solution",
            memory_type="insight",
            source="issue_record",
            importance=0.8,
            sources=[{"source_type": "issue", "source_id": issue_id, "evidence_excerpt": source_evidence[:300]}],
        )
        return self.get_issue(issue_id)

    def get_issue(self, issue_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute("SELECT * FROM issue_records WHERE id = ?;", (issue_id,)).fetchone()
            if not row:
                raise ResourceNotFoundError(f"Issue '{issue_id}' not found.")
            d = dict(row)
            d["related_files"] = json.loads(d.pop("related_files_json", "[]"))
            return d

    def list_issues(
        self,
        project_id: str,
        verification_status: Literal["unverified", "verified"] | None = None,
    ) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            if verification_status:
                rows = conn.execute(
                    "SELECT * FROM issue_records WHERE project_id = ? AND verification_status = ? ORDER BY created_at DESC;",
                    (project_id, verification_status),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM issue_records WHERE project_id = ? ORDER BY created_at DESC;",
                    (project_id,),
                ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["related_files"] = json.loads(d.pop("related_files_json", "[]"))
            out.append(d)
        return out

    def list_activity_events(self, project_id: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        """List real system & memory activity events."""
        with self.db_manager.connection() as conn:
            if project_id:
                rows = conn.execute(
                    "SELECT * FROM activity_events WHERE project_id = ? ORDER BY created_at DESC LIMIT ?;",
                    (project_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM activity_events ORDER BY created_at DESC LIMIT ?;",
                    (limit,),
                ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["payload"] = json.loads(d.pop("payload_json", "{}"))
            out.append(d)
        return out
