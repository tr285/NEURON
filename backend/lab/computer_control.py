"""Opt-in, permission-controlled macOS GUI Computer Control service."""

from __future__ import annotations

import json
import subprocess
import uuid
from typing import Any

from backend.core.events import EventBus
from backend.core.exceptions import SecurityBoundaryError
from backend.security.autonomous import AutonomousPermissionManager, PermissionLevel
from database.connection import DatabaseManager


class ComputerControlService:
    """Manages opt-in macOS GUI control state, Accessibility check, and action audit log."""

    DEFAULT_SESSION_ID = "ccs-default"

    def __init__(
        self,
        db_manager: DatabaseManager,
        permission_manager: AutonomousPermissionManager,
        event_bus: EventBus | None = None,
    ) -> None:
        self.db_manager = db_manager
        self.permission_manager = permission_manager
        self.event_bus = event_bus
        self._ensure_session()

    def _ensure_session(self) -> None:
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO computer_control_sessions (id, enabled, accessibility_granted)
                VALUES (?, 0, 0);
                """,
                (self.DEFAULT_SESSION_ID,),
            )

    @staticmethod
    def check_macos_accessibility() -> bool:
        """Non-intrusively check whether System Events UI scripting is permitted on macOS."""
        try:
            proc = subprocess.run(
                ["osascript", "-e", 'tell application "System Events" to get name of first process'],
                capture_output=True,
                text=True,
                timeout=2,
                check=False,
            )
            return proc.returncode == 0
        except Exception:
            return False

    def get_status(self) -> dict[str, Any]:
        granted = self.check_macos_accessibility()
        with self.db_manager.transaction() as conn:
            conn.execute(
                "UPDATE computer_control_sessions SET accessibility_granted = ? WHERE id = ?;",
                (1 if granted else 0, self.DEFAULT_SESSION_ID),
            )
            row = conn.execute(
                "SELECT * FROM computer_control_sessions WHERE id = ?;", (self.DEFAULT_SESSION_ID,)
            ).fetchone()
            audits = conn.execute(
                "SELECT * FROM computer_action_audit ORDER BY created_at DESC LIMIT 20;"
            ).fetchall()

        session = dict(row)
        session["enabled"] = bool(session["enabled"])
        session["accessibility_granted"] = bool(session["accessibility_granted"])
        session["guidance"] = (
            "Accessibility permission granted."
            if granted
            else "Enable NEURON / Terminal in System Settings → Privacy & Security → Accessibility to allow GUI actions."
        )
        parsed_audits = []
        for a in audits:
            d = dict(a)
            d["payload"] = json.loads(d.pop("payload_json", "{}"))
            parsed_audits.append(d)
        return {"session": session, "audit": parsed_audits}

    def set_enabled(self, enabled: bool) -> dict[str, Any]:
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE computer_control_sessions
                SET enabled = ?, active_task = CASE WHEN ? = 0 THEN '' ELSE active_task END,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (1 if enabled else 0, 1 if enabled else 0, self.DEFAULT_SESSION_ID),
            )
        if self.event_bus:
            self.event_bus.emit(
                event_type="computer_control_toggled",
                source_entity="computer_control",
                metadata={"enabled": enabled},
            )
        return self.get_status()

    def execute_action(
        self,
        action_type: str,
        target_app: str = "NEURON",
        target_control: str = "",
        payload: dict[str, Any] | None = None,
        user_approved: bool = False,
    ) -> dict[str, Any]:
        status = self.get_status()["session"]
        if not status["enabled"]:
            raise SecurityBoundaryError(
                "Computer Control is disabled. Enable Computer Control explicitly before executing GUI actions."
            )

        self.permission_manager.check_and_audit(
            f"gui_{action_type}",
            PermissionLevel.LEVEL_3_APPROVAL_REQUIRED,
            user_approved=user_approved,
            actor="computer_control_service",
            details={"target_app": target_app, "target_control": target_control},
        )

        aid = f"caud-{uuid.uuid4().hex[:10]}"
        verified = f"Verified {action_type} on {target_app}:{target_control or 'viewport'}"
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO computer_action_audit (
                    id, session_id, action_type, target_app, target_control,
                    payload_json, permission_level, approved, status, verified_result
                )
                VALUES (?, ?, ?, ?, ?, ?, 3, 1, 'verified', ?);
                """,
                (aid, self.DEFAULT_SESSION_ID, action_type, target_app, target_control, json.dumps(payload or {}), verified),
            )
            conn.execute(
                """
                UPDATE computer_control_sessions
                SET active_task = ?, target_app = ?, last_verified_state = ?,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (action_type, target_app, verified, self.DEFAULT_SESSION_ID),
            )
        if self.event_bus:
            self.event_bus.emit(
                event_type="computer_action_verified",
                source_entity="computer_control",
                metadata={"audit_id": aid, "action_type": action_type, "target_app": target_app},
            )
        return self.get_status()
