"""Shared Knowledge Workspace for evidence-backed multi-agent collaboration."""

from __future__ import annotations

import json
import uuid
from typing import Any

from database.connection import DatabaseManager


class SharedWorkspaceService:
    """Stores and retrieves provenance-tracked findings, decisions, risks, and questions."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def publish_finding(
        self,
        objective_id: str,
        agent_id: str,
        finding_type: str,
        title: str,
        content: str,
        project_id: str | None = None,
        task_id: str | None = None,
        verification_status: str = "unverified",
        evidence_refs: list[dict[str, Any]] | None = None,
        confidence: float = 0.7,
    ) -> dict[str, Any]:
        finding_id = f"find-{uuid.uuid4().hex[:12]}"
        refs = evidence_refs or []
        # Grounded rule: never mark a finding 'verified' if it has zero evidence references
        if verification_status == "verified" and not refs:
            verification_status = "unverified"

        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO agent_shared_findings (
                    id, objective_id, task_id, project_id, agent_id,
                    finding_type, verification_status, title, content,
                    evidence_refs_json, confidence, is_disputed
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0);
                """,
                (
                    finding_id,
                    objective_id,
                    task_id,
                    project_id,
                    agent_id,
                    finding_type,
                    verification_status,
                    title,
                    content,
                    json.dumps(refs),
                    max(0.0, min(1.0, float(confidence))),
                ),
            )
        return self.get_finding(finding_id)

    def get_finding(self, finding_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute(
                "SELECT * FROM agent_shared_findings WHERE id = ?;", (finding_id,)
            ).fetchone()
        if not row:
            return {}
        d = dict(row)
        d["evidence_refs"] = json.loads(d.pop("evidence_refs_json", "[]"))
        return d

    def list_findings(
        self,
        objective_id: str | None = None,
        project_id: str | None = None,
        verification_status: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if objective_id:
            clauses.append("objective_id = ?")
            params.append(objective_id)
        if project_id:
            clauses.append("project_id = ?")
            params.append(project_id)
        if verification_status:
            clauses.append("verification_status = ?")
            params.append(verification_status)

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                f"SELECT * FROM agent_shared_findings {where} ORDER BY created_at ASC LIMIT ?;",
                tuple(params),
            ).fetchall()

        out: list[dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            d["evidence_refs"] = json.loads(d.pop("evidence_refs_json", "[]"))
            out.append(d)
        return out

    def update_verification(
        self,
        finding_id: str,
        verification_status: str,
        is_disputed: bool = False,
    ) -> None:
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE agent_shared_findings
                SET verification_status = ?, is_disputed = ?
                WHERE id = ?;
                """,
                (verification_status, 1 if is_disputed else 0, finding_id),
            )
