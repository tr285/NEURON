"""Mac Command Center: Allowlisted, permission-checked natural-language & sequential command pipeline."""

from __future__ import annotations

import json
import re
import subprocess
import uuid
from typing import Any

from backend.core.events import EventBus
from backend.core.exceptions import ResourceNotFoundError
from backend.indexing.pipeline import IndexingPipeline
from backend.indexing.projects import ProjectManager
from backend.lab.digital_twin import MacDigitalTwinService
from backend.security.autonomous import AutonomousPermissionManager, PermissionLevel
from backend.world.simulation import WorldSimulationEngine
from database.connection import DatabaseManager

DANGEROUS_KEYWORDS: tuple[str, ...] = (
    "delete",
    "remove",
    "move",
    "overwrite",
    "install",
    "shell",
    "script",
    "rm ",
    "sudo",
)


class MacCommandCenter:
    """Executes user natural-language and sequential commands through an allowlisted tool registry."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        project_manager: ProjectManager,
        indexing_pipeline: IndexingPipeline,
        digital_twin: MacDigitalTwinService,
        world_engine: WorldSimulationEngine,
        permission_manager: AutonomousPermissionManager,
        event_bus: EventBus | None = None,
    ) -> None:
        self.db_manager = db_manager
        self.project_manager = project_manager
        self.indexing_pipeline = indexing_pipeline
        self.digital_twin = digital_twin
        self.world_engine = world_engine
        self.permission_manager = permission_manager
        self.event_bus = event_bus

    @staticmethod
    def _parse_single_intent(text: str) -> dict[str, Any]:
        lower = text.strip().lower()
        if any(k in lower for k in DANGEROUS_KEYWORDS):
            return {"intent": "dangerous_operation", "tool": "approval_gated_action", "target": text, "level": 3, "requires_approval": True}
        if "pause" in lower and "agent" in lower:
            return {"intent": "pause_agents", "tool": "pause_world_simulation", "target": "world", "level": 2, "requires_approval": False}
        if ("resume" in lower or "continue" in lower) and ("agent" in lower or "objective" in lower):
            return {"intent": "resume_agents", "tool": "resume_world_simulation", "target": "world", "level": 2, "requires_approval": False}
        if "running app" in lower or "applications" in lower:
            return {"intent": "list_apps", "tool": "list_permitted_applications", "target": "/Applications", "level": 1, "requires_approval": False}
        if "process" in lower:
            return {"intent": "list_processes", "tool": "list_permitted_processes", "target": "system", "level": 1, "requires_approval": False}
        if "living world" in lower or "neural network" in lower or "research district" in lower:
            return {"intent": "navigate_ui", "tool": "navigate_neuron_section", "target": "world", "level": 1, "requires_approval": False}
        if "report" in lower:
            return {"intent": "show_reports", "tool": "navigate_neuron_section", "target": "reports", "level": 1, "requires_approval": False}
        if "find" in lower or "search" in lower or "python" in lower or "readme" in lower or "config" in lower or "inspect" in lower:
            return {"intent": "search_files", "tool": "search_authorized_files", "target": text, "level": 1, "requires_approval": False}
        if "open" in lower and ("project" in lower or "neuron" in lower):
            return {"intent": "open_project", "tool": "list_projects", "target": text, "level": 1, "requires_approval": False}
        return {"intent": "inspect_workspace", "tool": "get_digital_twin_overview", "target": "workspace", "level": 1, "requires_approval": False}

    def _split_sequence(self, raw_command: str) -> list[dict[str, Any]]:
        parts = [p.strip() for p in re.split(r",|\bthen\b|\band then\b|\band\b", raw_command, flags=re.IGNORECASE) if p.strip()]
        if len(parts) <= 1:
            parsed = self._parse_single_intent(raw_command)
            return [{"index": 0, "text": raw_command, **parsed, "status": "pending", "result": None}]
        steps = []
        for idx, p in enumerate(parts):
            parsed = self._parse_single_intent(p)
            steps.append({"index": idx, "text": p, **parsed, "status": "pending", "result": None})
        return steps

    def _execute_allowlisted_tool(self, tool: str, target: str) -> dict[str, Any]:
        if tool == "pause_world_simulation":
            return {"world": self.world_engine.pause_simulation()}
        if tool == "resume_world_simulation":
            return {"world": self.world_engine.resume_simulation()}
        if tool == "list_permitted_applications":
            return {"applications": self.digital_twin.list_permitted_applications(limit=20)}
        if tool == "list_permitted_processes":
            return {"processes": self.digital_twin.list_permitted_processes(limit=15)}
        if tool == "navigate_neuron_section":
            return {"navigate_to": target}
        if tool == "list_projects":
            return {"projects": self.project_manager.list_projects()}
        if tool == "search_authorized_files":
            projects = self.project_manager.list_projects()
            hits: list[dict[str, Any]] = []
            q = " ".join(w for w in target.split() if len(w) > 2 and w.lower() not in ("find", "the", "files", "this", "project", "search", "for"))[:60] or "README"
            for p in projects[:3]:
                hits.extend(self.indexing_pipeline.search_files(p["id"], q, limit=6))
            return {"query": q, "hits": hits}
        return {"graph": self.digital_twin.get_graph(max_level=1, limit=30)}

    def submit_command(self, raw_command: str, auto_execute: bool = True) -> dict[str, Any]:
        cmd_id = f"mcmd-{uuid.uuid4().hex[:10]}"
        steps = self._split_sequence(raw_command)
        first = steps[0]
        requires_approval = any(s["requires_approval"] for s in steps)
        max_level = max(int(s["level"]) for s in steps)

        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO mac_command_history (
                    id, raw_command, parsed_intent, tool_name, target,
                    permission_level, requires_approval, approval_status, execution_status,
                    steps_json, current_step_index
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, 0);
                """,
                (
                    cmd_id,
                    raw_command,
                    first["intent"],
                    first["tool"],
                    first["target"],
                    max_level,
                    1 if requires_approval else 0,
                    "pending" if requires_approval else "not_required",
                    json.dumps(steps),
                ),
            )

        if auto_execute and not requires_approval:
            return self.execute_next_step(cmd_id, run_all=True)
        return self.get_command(cmd_id)

    def execute_next_step(self, cmd_id: str, run_all: bool = False) -> dict[str, Any]:
        cmd = self.get_command(cmd_id)
        steps = cmd["steps"]
        idx = int(cmd["current_step_index"])

        while idx < len(steps):
            step = steps[idx]
            if step["status"] in ("executed", "skipped"):
                idx += 1
                continue
            if step["requires_approval"] and cmd["approval_status"] != "approved":
                with self.db_manager.transaction() as conn:
                    conn.execute(
                        "UPDATE mac_command_history SET execution_status = 'blocked', current_step_index = ? WHERE id = ?;",
                        (idx, cmd_id),
                    )
                return self.get_command(cmd_id)

            perm = PermissionLevel.LEVEL_1_READ_ONLY if step["level"] <= 1 else PermissionLevel.LEVEL_2_INTERNAL_MAINTENANCE
            if step["level"] >= 3:
                perm = PermissionLevel.LEVEL_3_APPROVAL_REQUIRED

            self.permission_manager.check_and_audit(
                f"mac_cmd_{step['tool']}",
                perm,
                user_approved=(cmd["approval_status"] == "approved"),
                actor="mac_command_center",
                details={"command_id": cmd_id, "step": step["text"]},
            )
            res = self._execute_allowlisted_tool(step["tool"], step["target"])
            step["status"] = "executed"
            step["result"] = res
            idx += 1
            if not run_all:
                break

        all_done = all(s["status"] in ("executed", "skipped") for s in steps)
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE mac_command_history
                SET steps_json = ?, current_step_index = ?,
                    execution_status = ?, result_json = ?,
                    executed_at = CASE WHEN ? THEN strftime('%Y-%m-%dT%H:%M:%fZ', 'now') ELSE executed_at END
                WHERE id = ?;
                """,
                (
                    json.dumps(steps),
                    idx,
                    "executed" if all_done else "pending",
                    json.dumps({"steps_completed": sum(1 for s in steps if s["status"] == "executed"), "last_result": steps[max(0, idx - 1)]["result"]}),
                    1 if all_done else 0,
                    cmd_id,
                ),
            )
        if self.event_bus:
            self.event_bus.emit(
                event_type="mac_command_executed",
                source_entity="mac_command_center",
                metadata={"command_id": cmd_id, "all_done": all_done},
            )
        return self.get_command(cmd_id)

    def control_command(self, cmd_id: str, action: str) -> dict[str, Any]:
        cmd = self.get_command(cmd_id)
        steps = cmd["steps"]
        idx = int(cmd["current_step_index"])
        if action == "approve":
            with self.db_manager.transaction() as conn:
                conn.execute("UPDATE mac_command_history SET approval_status = 'approved' WHERE id = ?;", (cmd_id,))
            return self.execute_next_step(cmd_id, run_all=True)
        if action == "reject" or action == "cancel":
            with self.db_manager.transaction() as conn:
                conn.execute(
                    "UPDATE mac_command_history SET approval_status = 'rejected', execution_status = 'cancelled' WHERE id = ?;",
                    (cmd_id,),
                )
            return self.get_command(cmd_id)
        if action == "skip" and idx < len(steps):
            # Skipping skips the current step without bypassing safety checks on remaining steps
            steps[idx]["status"] = "skipped"
            with self.db_manager.transaction() as conn:
                conn.execute(
                    "UPDATE mac_command_history SET steps_json = ?, current_step_index = ? WHERE id = ?;",
                    (json.dumps(steps), idx + 1, cmd_id),
                )
            return self.get_command(cmd_id)
        if action == "next" or action == "resume":
            return self.execute_next_step(cmd_id, run_all=False)
        if action == "retry" and idx > 0:
            steps[idx - 1]["status"] = "pending"
            with self.db_manager.transaction() as conn:
                conn.execute(
                    "UPDATE mac_command_history SET steps_json = ?, current_step_index = ? WHERE id = ?;",
                    (json.dumps(steps), idx - 1, cmd_id),
                )
            return self.execute_next_step(cmd_id, run_all=False)
        return cmd

    def get_command(self, cmd_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute("SELECT * FROM mac_command_history WHERE id = ?;", (cmd_id,)).fetchone()
        if not row:
            raise ResourceNotFoundError(f"Command '{cmd_id}' not found")
        d = dict(row)
        d["steps"] = json.loads(d.pop("steps_json", "[]"))
        d["result"] = json.loads(d.pop("result_json", "{}"))
        return d

    def list_commands(self, limit: int = 25) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM mac_command_history ORDER BY created_at DESC LIMIT ?;", (limit,)
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["steps"] = json.loads(d.pop("steps_json", "[]"))
            d["result"] = json.loads(d.pop("result_json", "{}"))
            out.append(d)
        return out
