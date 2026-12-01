"""Four-tier autonomous action permission enforcement and immutable audit logging."""

from __future__ import annotations

import json
import uuid
from enum import IntEnum
from typing import Any

from backend.core.exceptions import SecurityBoundaryError
from database.connection import DatabaseManager


class PermissionLevel(IntEnum):
    """Autonomous permission tiers for NEURON."""

    LEVEL_1_READ_ONLY = 1
    LEVEL_2_INTERNAL_MAINTENANCE = 2
    LEVEL_3_APPROVAL_REQUIRED = 3
    LEVEL_4_FORBIDDEN = 4


LEVEL_4_ACTIONS: frozenset[str] = frozenset(
    {
        "exfiltrate_secrets",
        "delete_project_directory",
        "execute_arbitrary_downloaded_code",
        "disable_security_boundaries",
        "access_unauthorized_project",
    }
)

LEVEL_3_ACTIONS: frozenset[str] = frozenset(
    {
        "run_project_tests",
        "run_build_command",
        "install_dependencies",
        "execute_script",
        "modify_source_code",
        "delete_original_files",
    }
)


class AutonomousPermissionManager:
    """Enforces permission levels 1-4 and records every decision in SQLite."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def check_and_audit(
        self,
        action_name: str,
        level: PermissionLevel,
        project_id: str | None = None,
        user_approved: bool = False,
        actor: str = "autonomous_engine",
        details: dict[str, Any] | None = None,
    ) -> bool:
        """Validate permission level, record audit row, and raise if denied."""
        allowed = True
        reason = "Permitted automatic operation"

        if level == PermissionLevel.LEVEL_4_FORBIDDEN or action_name in LEVEL_4_ACTIONS:
            allowed = False
            level = PermissionLevel.LEVEL_4_FORBIDDEN
            reason = f"Action '{action_name}' is permanently forbidden (Level 4)."
        elif level == PermissionLevel.LEVEL_3_APPROVAL_REQUIRED or action_name in LEVEL_3_ACTIONS:
            level = PermissionLevel.LEVEL_3_APPROVAL_REQUIRED
            if not user_approved:
                allowed = False
                reason = f"Action '{action_name}' requires explicit user approval (Level 3)."
            else:
                reason = f"Action '{action_name}' executed with explicit user approval (Level 3)."

        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO autonomous_action_audit (
                    id, project_id, permission_level, action_name, allowed, reason, actor, details_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    str(uuid.uuid4()),
                    project_id,
                    int(level),
                    action_name,
                    1 if allowed else 0,
                    reason,
                    actor,
                    json.dumps(details or {}),
                ),
            )

        if not allowed:
            raise SecurityBoundaryError(reason, details={"action": action_name, "level": int(level)})
        return True

    def list_audit_logs(self, project_id: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            if project_id:
                rows = conn.execute(
                    "SELECT * FROM autonomous_action_audit WHERE project_id = ? ORDER BY created_at DESC LIMIT ?;",
                    (project_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM autonomous_action_audit ORDER BY created_at DESC LIMIT ?;",
                    (limit,),
                ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["details"] = json.loads(d.pop("details_json", "{}"))
            out.append(d)
        return out
