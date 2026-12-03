"""Milestone 5: Controlled Inter-Agent Company Communication & CEO All-Hands Meetings."""

from __future__ import annotations

import json
import uuid
from typing import Any

from backend.company.registry import CompanyRegistryService
from backend.core.events import EventBus
from backend.core.exceptions import NeuronError, ResourceNotFoundError
from database.connection import DatabaseManager


class CompanyCommsService:
    """Manages department, project, executive, and 1:1 channels with loop & budget guards."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        registry: CompanyRegistryService,
        event_bus: EventBus | None = None,
    ) -> None:
        self.db_manager = db_manager
        self.registry = registry
        self.event_bus = event_bus

    def list_channels(self, user_scope: str = "default") -> list[dict[str, Any]]:
        self.registry.ensure_seeded(user_scope)
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                """
                SELECT c.*,
                       (SELECT COUNT(*) FROM company_messages m WHERE m.channel_id = c.id) AS message_count,
                       (SELECT COALESCE(SUM(m.token_estimate), 0) FROM company_messages m WHERE m.channel_id = c.id) AS tokens_used
                FROM company_channels c
                WHERE c.user_scope = ?
                ORDER BY c.channel_type ASC, c.name ASC;
                """,
                (user_scope,),
            ).fetchall()
        return [dict(r) for r in rows]

    def create_channel(
        self,
        *,
        channel_type: str,
        name: str,
        user_scope: str = "default",
        department_id: str | None = None,
        project_id: str | None = None,
        token_budget: int = 8000,
        message_budget: int = 80,
    ) -> dict[str, Any]:
        self.registry.ensure_seeded(user_scope)
        cid = f"{user_scope}:chan-{uuid.uuid4().hex[:10]}"
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO company_channels (id, user_scope, channel_type, name, department_id, project_id, token_budget, message_budget)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (cid, user_scope, channel_type, name.strip(), department_id, project_id, token_budget, message_budget),
            )
            row = conn.execute("SELECT * FROM company_channels WHERE id = ?;", (cid,)).fetchone()
        return dict(row)

    def post_message(
        self,
        *,
        channel_id: str,
        sender_id: str,
        purpose: str,
        content: str,
        user_scope: str = "default",
        receiver_id: str | None = None,
        task_id: str | None = None,
    ) -> dict[str, Any]:
        clean_purpose = purpose.strip()
        clean_content = content.strip()
        if not clean_purpose or not clean_content:
            raise NeuronError("Every company message must have a purpose and content.", code="VALIDATION_ERROR", status_code=422)

        tokens = max(1, len(clean_content) // 4)
        with self.db_manager.transaction() as conn:
            chan = conn.execute(
                "SELECT * FROM company_channels WHERE id = ? AND user_scope = ?;",
                (channel_id, user_scope),
            ).fetchone()
            if not chan:
                raise ResourceNotFoundError(f"Channel '{channel_id}' not found.")

            usage = conn.execute(
                "SELECT COUNT(*) AS cnt, COALESCE(SUM(token_estimate), 0) AS toks FROM company_messages WHERE channel_id = ?;",
                (channel_id,),
            ).fetchone()
            if int(usage["cnt"]) >= int(chan["message_budget"]):
                raise NeuronError("Channel message budget reached; discussion closed.", code="BUDGET_EXHAUSTED", status_code=429)
            if int(usage["toks"]) + tokens > int(chan["token_budget"]):
                raise NeuronError("Channel token budget reached; discussion closed.", code="BUDGET_EXHAUSTED", status_code=429)

            # Anti-loop / anti-duplicate guard
            last_msg = conn.execute(
                "SELECT content FROM company_messages WHERE channel_id = ? AND sender_id = ? ORDER BY created_at DESC LIMIT 1;",
                (channel_id, sender_id),
            ).fetchone()
            if last_msg and last_msg["content"].strip().lower() == clean_content.lower():
                raise NeuronError("Duplicate consecutive message blocked to prevent conversation loops.", code="LOOP_GUARD", status_code=409)

            msg_id = f"cmsg-{uuid.uuid4().hex[:12]}"
            conn.execute(
                """
                INSERT INTO company_messages (id, user_scope, channel_id, sender_id, receiver_id, purpose, content, token_estimate, task_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (msg_id, user_scope, channel_id, sender_id, receiver_id, clean_purpose, clean_content, tokens, task_id),
            )
            row = conn.execute("SELECT * FROM company_messages WHERE id = ?;", (msg_id,)).fetchone()

        if self.event_bus:
            self.event_bus.emit(
                event_type="company_message_posted",
                source_entity=sender_id,
                target_entity=receiver_id,
                metadata={"channel_id": channel_id, "purpose": clean_purpose, "summary": clean_content[:120]},
            )
        return dict(row)

    def list_messages(
        self,
        *,
        user_scope: str = "default",
        channel_id: str | None = None,
        limit: int = 80,
    ) -> list[dict[str, Any]]:
        self.registry.ensure_seeded(user_scope)
        with self.db_manager.connection() as conn:
            if channel_id:
                rows = conn.execute(
                    """
                    SELECT m.*, e.name AS sender_name, e.role AS sender_role, e.department_name
                    FROM company_messages m
                    LEFT JOIN company_employees e ON e.id = m.sender_id
                    WHERE m.user_scope = ? AND m.channel_id = ?
                    ORDER BY m.created_at DESC LIMIT ?;
                    """,
                    (user_scope, channel_id, min(limit, 200)),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT m.*, e.name AS sender_name, e.role AS sender_role, e.department_name
                    FROM company_messages m
                    LEFT JOIN company_employees e ON e.id = m.sender_id
                    WHERE m.user_scope = ?
                    ORDER BY m.created_at DESC LIMIT ?;
                    """,
                    (user_scope, min(limit, 200)),
                ).fetchall()
        return [dict(r) for r in rows]

    def hold_ceo_all_hands(self, title: str, agenda: str, user_scope: str = "default") -> dict[str, Any]:
        """CEO initiates a company-wide meeting and collects real status reports from department heads."""
        self.registry.ensure_seeded(user_scope)
        prefix = "" if user_scope == "default" else f"{user_scope}:"
        ceo_id = f"{prefix}titan-emp-001"
        chan_id = f"{user_scope}:chan-all-hands"

        depts = self.registry.list_departments(user_scope=user_scope)
        posted: list[dict[str, Any]] = []
        posted.append(
            self.post_message(
                channel_id=chan_id,
                sender_id=ceo_id,
                purpose="ceo_meeting_call",
                content=f"[All-Hands: {title}] Agenda: {agenda}. Department leads, report grounded status.",
                user_scope=user_scope,
            )
        )
        for dept in depts:
            if dept["id"] == "dept-executive":
                continue
            emps = self.registry.list_employees(user_scope=user_scope, department_id=dept["id"], limit=10)
            if not emps:
                continue
            head = emps[0]
            msg = (
                f"{dept['name']} ({head['role']}) report: {dept['employee_count']} staff, "
                f"{dept['active_count']} active, {dept['completed_tasks']} completed tasks, "
                f"avg score {dept['avg_performance_score']}."
            )
            try:
                posted.append(
                    self.post_message(
                        channel_id=chan_id,
                        sender_id=head["id"],
                        receiver_id=ceo_id,
                        purpose="department_status_report",
                        content=msg,
                        user_scope=user_scope,
                    )
                )
            except NeuronError:
                break

        return {"channel_id": chan_id, "title": title, "messages_count": len(posted), "transcript": posted}
