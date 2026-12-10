"""Milestone 5: Controlled Inter-Agent Company Communication & CEO All-Hands Meetings."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import threading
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
        self._meetings_lock = threading.Lock()
        self._active_meetings: dict[str, list[dict[str, Any]]] = {}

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
                emitting_user_id="local" if user_scope == "default" else user_scope,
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
        stamp = datetime.now(timezone.utc).strftime("%H:%M:%S")
        posted.append(
            self.post_message(
                channel_id=chan_id,
                sender_id=ceo_id,
                purpose="ceo_meeting_call",
                content=f"[All-Hands: {title} · {stamp}] Agenda: {agenda}. Department leads, report grounded status.",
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
            except NeuronError as exc:
                if getattr(exc, "code", "") == "BUDGET_EXHAUSTED":
                    break
                continue  # LOOP_GUARD duplicate on a repeated all-hands must not truncate the rest of the reports

        return {"channel_id": chan_id, "title": title, "messages_count": len(posted), "transcript": posted}

    def _prune_expired_meetings_locked(self, user_scope: str) -> list[dict[str, Any]]:
        now = datetime.now(timezone.utc)
        current = self._active_meetings.get(user_scope, [])
        still_active: list[dict[str, Any]] = []
        expired_participants: list[str] = []
        for m in current:
            exp = datetime.fromisoformat(m["expires_at"])
            if exp > now:
                still_active.append(m)
            else:
                expired_participants.extend(m.get("participant_ids", []))
        self._active_meetings[user_scope] = still_active
        if expired_participants:
            placeholders = ",".join("?" for _ in expired_participants)
            with self.db_manager.transaction() as conn:
                conn.execute(
                    f"UPDATE company_employees SET status = 'idle' WHERE user_scope = ? AND status = 'communicating' AND id IN ({placeholders});",
                    (user_scope, *expired_participants),
                )
        return list(still_active)

    def list_active_meetings(self, user_scope: str = "default") -> list[dict[str, Any]]:
        with self._meetings_lock:
            return self._prune_expired_meetings_locked(user_scope)

    def convene_meeting(
        self,
        *,
        title: str,
        agenda: str,
        department_id: str | None = None,
        floor_number: int | None = None,
        duration_seconds: int = 120,
        user_scope: str = "default",
    ) -> dict[str, Any]:
        """Convene a real department or executive meeting, persist grounded messages, and gather employees in 3D."""
        self.registry.ensure_seeded(user_scope)
        clean_title = title.strip()
        clean_agenda = agenda.strip()
        depts = self.registry.list_departments(user_scope=user_scope)

        target_dept: dict[str, Any] | None = None
        if department_id:
            target_dept = next((d for d in depts if d["id"] == department_id), None)
        elif floor_number is not None and 1 <= floor_number <= 9:
            target_dept = next((d for d in depts if int(d["floor_number"]) == int(floor_number)), None)

        now = datetime.now(timezone.utc)
        bounded_dur = max(15, min(600, int(duration_seconds)))
        expires_at = (now + timedelta(seconds=bounded_dur)).isoformat()
        meeting_id = f"cmeet-{uuid.uuid4().hex[:10]}"

        if target_dept is None or target_dept["id"] == "dept-executive" or floor_number == 10:
            res = self.hold_ceo_all_hands(title=clean_title, agenda=clean_agenda, user_scope=user_scope)
            participant_ids: list[str] = []
            for d in depts:
                emps = self.registry.list_employees(user_scope=user_scope, department_id=d["id"], limit=1)
                if emps:
                    participant_ids.append(emps[0]["id"])
            resolved_floor = 10
            resolved_dept_id = "dept-executive"
            resolved_dept_name = "Executive & Strategy"
            room_type = "exec_boardroom"
            channel_id = res["channel_id"]
            transcript = res["transcript"]
        else:
            resolved_floor = int(target_dept["floor_number"])
            resolved_dept_id = str(target_dept["id"])
            resolved_dept_name = str(target_dept["name"])
            room_type = "floor_conference"
            emps = self.registry.list_employees(user_scope=user_scope, department_id=resolved_dept_id, limit=12)
            if not emps:
                raise ResourceNotFoundError(f"No employees found for department '{resolved_dept_id}'.")
            participant_ids = [e["id"] for e in emps[:8]]
            lead = emps[0]

            chans = self.list_channels(user_scope=user_scope)
            dept_chan = next((c for c in chans if c.get("department_id") == resolved_dept_id), None)
            if dept_chan is None:
                dept_chan = self.create_channel(
                    channel_type="department",
                    name=f"{resolved_dept_name} Sync",
                    user_scope=user_scope,
                    department_id=resolved_dept_id,
                )
            channel_id = str(dept_chan["id"])
            transcript = [
                self.post_message(
                    channel_id=channel_id,
                    sender_id=lead["id"],
                    purpose="department_meeting_call",
                    content=f"[{resolved_dept_name} Meeting: {clean_title}] Agenda: {clean_agenda} (#{meeting_id[-4:]})",
                    user_scope=user_scope,
                )
            ]
            for member in emps[1:4]:
                try:
                    transcript.append(
                        self.post_message(
                            channel_id=channel_id,
                            sender_id=member["id"],
                            receiver_id=lead["id"],
                            purpose="meeting_status_update",
                            content=(
                                f"{member['name']} ({member['role']}): {member['tasks_completed']} tasks completed, "
                                f"status={member['status']}, ready on '{clean_title}'."
                            ),
                            user_scope=user_scope,
                        )
                    )
                except NeuronError:
                    break

        if participant_ids:
            placeholders = ",".join("?" for _ in participant_ids)
            with self.db_manager.transaction() as conn:
                conn.execute(
                    f"UPDATE company_employees SET status = 'communicating' WHERE user_scope = ? AND status = 'idle' AND is_paused = 0 AND id IN ({placeholders});",
                    (user_scope, *participant_ids),
                )

        record = {
            "id": meeting_id,
            "title": clean_title,
            "agenda": clean_agenda,
            "floor_number": resolved_floor,
            "department_id": resolved_dept_id,
            "department_name": resolved_dept_name,
            "room_type": room_type,
            "channel_id": channel_id,
            "participant_ids": participant_ids,
            "messages_count": len(transcript),
            "transcript": transcript,
            "started_at": now.isoformat(),
            "expires_at": expires_at,
        }
        with self._meetings_lock:
            self._prune_expired_meetings_locked(user_scope)
            self._active_meetings.setdefault(user_scope, []).append(record)

        if self.event_bus:
            self.event_bus.emit(
                event_type="company_meeting_started",
                source_entity=participant_ids[0] if participant_ids else "company",
                target_entity=meeting_id,
                metadata={
                    "meeting_id": meeting_id,
                    "title": clean_title,
                    "floor_number": resolved_floor,
                    "department_id": resolved_dept_id,
                    "room_type": room_type,
                    "participant_ids": participant_ids,
                },
                emitting_user_id="local" if user_scope == "default" else user_scope,
            )
        return record

    def end_meeting(self, meeting_id: str, user_scope: str = "default") -> dict[str, Any]:
        with self._meetings_lock:
            active = self._prune_expired_meetings_locked(user_scope)
            target = next((m for m in active if m["id"] == meeting_id), None)
            if target is None:
                raise ResourceNotFoundError(f"Active meeting '{meeting_id}' not found.")
            self._active_meetings[user_scope] = [m for m in active if m["id"] != meeting_id]

        pids = target.get("participant_ids", [])
        if pids:
            placeholders = ",".join("?" for _ in pids)
            with self.db_manager.transaction() as conn:
                conn.execute(
                    f"UPDATE company_employees SET status = 'idle' WHERE user_scope = ? AND status = 'communicating' AND id IN ({placeholders});",
                    (user_scope, *pids),
                )
        if self.event_bus:
            self.event_bus.emit(
                event_type="company_meeting_ended",
                source_entity=pids[0] if pids else "company",
                target_entity=meeting_id,
                metadata={
                    "meeting_id": meeting_id,
                    "floor_number": target["floor_number"],
                    "participant_ids": pids,
                },
                emitting_user_id="local" if user_scope == "default" else user_scope,
            )
        return {"ended": True, "meeting_id": meeting_id, "released_participants": len(pids)}
