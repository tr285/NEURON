"""Milestone 6: Controlled Continuous Self-Learning & Knowledge Governance."""

from __future__ import annotations

import json
import uuid
from typing import Any

from backend.core.exceptions import NeuronError, ResourceNotFoundError
from database.connection import DatabaseManager


class SelfLearningService:
    """
    8-Stage Controlled Learning Pipeline:
    OBSERVE -> RECORD -> ANALYZE -> EVALUATE -> VALIDATE -> STORE -> RETRIEVE -> APPLY.
    Rejects untrusted external/unverified claims and gates instruction changes behind approval.
    """

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def observe_and_record(
        self,
        *,
        scope: str,
        scope_id: str,
        source_type: str,
        title: str,
        lesson_content: str,
        trusted: bool = True,
        provenance: dict[str, Any] | None = None,
        user_scope: str = "default",
    ) -> dict[str, Any]:
        if scope not in ("individual", "department", "project", "company"):
            raise NeuronError("Invalid learning scope.", code="VALIDATION_ERROR", status_code=422)
        clean_title = title.strip()
        clean_content = lesson_content.strip()
        if not clean_title or not clean_content:
            raise NeuronError("Learning title and content are required.", code="VALIDATION_ERROR", status_code=422)

        # Untrusted messages are recorded as rejected and NEVER automatically applied
        stage = "validated" if trusted else "rejected"
        lid = f"lrn-{uuid.uuid4().hex[:12]}"
        with self.db_manager.transaction() as conn:
            prev = conn.execute(
                """
                SELECT MAX(version) AS max_v FROM company_learning_records
                WHERE user_scope = ? AND scope = ? AND scope_id = ? AND title = ?;
                """,
                (user_scope, scope, scope_id, clean_title),
            ).fetchone()
            version = int((prev["max_v"] or 0)) + 1
            conn.execute(
                """
                INSERT INTO company_learning_records (
                    id, user_scope, scope, scope_id, source_type, trusted, stage,
                    title, lesson_content, provenance_json, version
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    lid,
                    user_scope,
                    scope,
                    scope_id,
                    source_type,
                    1 if trusted else 0,
                    stage,
                    clean_title,
                    clean_content,
                    json.dumps(provenance or {}),
                    version,
                ),
            )
            row = conn.execute("SELECT * FROM company_learning_records WHERE id = ?;", (lid,)).fetchone()
        return self._hydrate(row)

    def retrieve_lessons(
        self,
        *,
        user_scope: str = "default",
        scope: str | None = None,
        scope_id: str | None = None,
        include_rejected: bool = False,
        limit: int = 60,
    ) -> list[dict[str, Any]]:
        clauses = ["user_scope = ?"]
        params: list[Any] = [user_scope]
        if scope:
            clauses.append("scope = ?")
            params.append(scope)
        if scope_id:
            clauses.append("scope_id = ?")
            params.append(scope_id)
        if not include_rejected:
            clauses.append("stage != 'rejected'")
        params.append(min(limit, 200))
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                f"SELECT * FROM company_learning_records WHERE {' AND '.join(clauses)} ORDER BY created_at DESC LIMIT ?;",
                tuple(params),
            ).fetchall()
        return [self._hydrate(r) for r in rows]

    def correct_lesson(self, lesson_id: str, new_content: str, user_scope: str = "default") -> dict[str, Any]:
        with self.db_manager.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM company_learning_records WHERE id = ? AND user_scope = ?;",
                (lesson_id, user_scope),
            ).fetchone()
            if not row:
                raise ResourceNotFoundError(f"Learning record '{lesson_id}' not found.")
            conn.execute(
                "UPDATE company_learning_records SET lesson_content = ?, version = version + 1, stage = 'validated' WHERE id = ?;",
                (new_content.strip(), lesson_id),
            )
            updated = conn.execute("SELECT * FROM company_learning_records WHERE id = ?;", (lesson_id,)).fetchone()
        return self._hydrate(updated)

    def delete_lesson(self, lesson_id: str, user_scope: str = "default") -> dict[str, Any]:
        with self.db_manager.transaction() as conn:
            cur = conn.execute(
                "DELETE FROM company_learning_records WHERE id = ? AND user_scope = ?;",
                (lesson_id, user_scope),
            )
            if cur.rowcount == 0:
                raise ResourceNotFoundError(f"Learning record '{lesson_id}' not found.")
        return {"deleted": True, "id": lesson_id}

    def propose_instruction_change(
        self,
        *,
        employee_id: str,
        proposed_instruction: str,
        rationale: str,
        user_scope: str = "default",
    ) -> dict[str, Any]:
        pid = f"prop-{uuid.uuid4().hex[:10]}"
        with self.db_manager.transaction() as conn:
            emp = conn.execute(
                "SELECT id FROM company_employees WHERE id = ? AND user_scope = ?;",
                (employee_id, user_scope),
            ).fetchone()
            if not emp:
                raise ResourceNotFoundError(f"Employee '{employee_id}' not found.")
            conn.execute(
                """
                INSERT INTO company_instruction_proposals (id, user_scope, employee_id, proposed_instruction, rationale, status)
                VALUES (?, ?, ?, ?, ?, 'pending');
                """,
                (pid, user_scope, employee_id, proposed_instruction.strip(), rationale.strip()),
            )
            row = conn.execute("SELECT * FROM company_instruction_proposals WHERE id = ?;", (pid,)).fetchone()
        return dict(row)

    def review_instruction_proposal(
        self,
        *,
        proposal_id: str,
        approved: bool,
        reviewed_by: str = "super_admin",
        user_scope: str = "default",
    ) -> dict[str, Any]:
        with self.db_manager.transaction() as conn:
            prop = conn.execute(
                "SELECT * FROM company_instruction_proposals WHERE id = ? AND user_scope = ?;",
                (proposal_id, user_scope),
            ).fetchone()
            if not prop:
                raise ResourceNotFoundError(f"Proposal '{proposal_id}' not found.")
            new_status = "approved" if approved else "rejected"
            conn.execute(
                "UPDATE company_instruction_proposals SET status = ?, reviewed_by = ? WHERE id = ?;",
                (new_status, reviewed_by, proposal_id),
            )
            if approved:
                conn.execute(
                    "UPDATE company_employees SET system_prompt = system_prompt || ' ' || ? WHERE id = ? AND user_scope = ?;",
                    (prop["proposed_instruction"], prop["employee_id"], user_scope),
                )
            updated = conn.execute("SELECT * FROM company_instruction_proposals WHERE id = ?;", (proposal_id,)).fetchone()
        return dict(updated)

    def list_proposals(self, user_scope: str = "default") -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM company_instruction_proposals WHERE user_scope = ? ORDER BY created_at DESC LIMIT 60;",
                (user_scope,),
            ).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def _hydrate(row: Any) -> dict[str, Any]:
        d = dict(row)
        d["trusted"] = bool(d.get("trusted", 1))
        d["provenance"] = json.loads(d.pop("provenance_json", "{}"))
        return d
