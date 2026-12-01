"""Interactive Agent Workstation state backed by real NEURON tasks, findings, and messages."""

from __future__ import annotations

import json
from typing import Any

from database.connection import DatabaseManager


class WorkstationService:
    """Provides real-time workstation screen state for all 6 digital human agents."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def get_all_workstations(self) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            agents = conn.execute(
                "SELECT id, name, role, state, status_message, current_location_id, current_task_id, project_id FROM world_agents ORDER BY name ASC;"
            ).fetchall()
            out: list[dict[str, Any]] = []
            for ag in agents:
                aid = str(ag["id"])
                latest_task = conn.execute(
                    """
                    SELECT * FROM agent_plan_tasks
                    WHERE assigned_agent_id = ?
                    ORDER BY COALESCE(started_at, created_at) DESC LIMIT 1;
                    """,
                    (aid,),
                ).fetchone()
                recent_findings = conn.execute(
                    """
                    SELECT id, title, content, verification_status, evidence_refs_json, created_at
                    FROM agent_shared_findings
                    WHERE agent_id = ?
                    ORDER BY created_at DESC LIMIT 4;
                    """,
                    (aid,),
                ).fetchall()
                recent_msgs = conn.execute(
                    """
                    SELECT id, sender_id, receiver_id, message_content, message_type, created_at
                    FROM world_messages
                    WHERE sender_id = ? OR receiver_id = ?
                    ORDER BY created_at DESC LIMIT 5;
                    """,
                    (aid, aid),
                ).fetchall()

                task_dict = dict(latest_task) if latest_task else None
                actual_result = json.loads(task_dict["actual_result_json"]) if task_dict else {}

                role_panel: dict[str, Any] = {}
                if ag["name"] == "VAISHU":
                    recent_files = [
                        dict(r)
                        for r in conn.execute(
                            "SELECT relative_path, language, size_bytes FROM files ORDER BY indexed_at DESC LIMIT 4;"
                        ).fetchall()
                    ]
                    sym_count = conn.execute("SELECT COUNT(*) FROM code_symbols;").fetchone()[0]
                    role_panel = {"kind": "developer", "recent_files": recent_files, "symbol_count": sym_count}
                elif ag["name"] == "SHRUSHTI":
                    recent_reports = [
                        dict(r)
                        for r in conn.execute(
                            "SELECT id, title, report_type, created_at FROM reports ORDER BY created_at DESC LIMIT 3;"
                        ).fetchall()
                    ]
                    proj_count = conn.execute("SELECT COUNT(*) FROM projects;").fetchone()[0]
                    role_panel = {"kind": "analyst", "project_count": proj_count, "recent_reports": recent_reports}
                elif ag["name"] == "HARSHAL":
                    cands = [
                        dict(r)
                        for r in conn.execute(
                            "SELECT candidate_label, target_role, stage, interview_at FROM org_recruitment_candidates ORDER BY created_at DESC LIMIT 4;"
                        ).fetchall()
                    ]
                    role_panel = {"kind": "recruiter", "simulated_candidates": cands}
                elif ag["name"] == "YASH":
                    emp_count = conn.execute("SELECT COUNT(*) FROM org_employees;").fetchone()[0]
                    pending_app = conn.execute(
                        "SELECT COUNT(*) FROM agent_approval_requests WHERE status = 'pending';"
                    ).fetchone()[0]
                    role_panel = {"kind": "operations", "employee_count": emp_count, "pending_approvals": pending_app}
                elif ag["name"] == "TUKARAM":
                    proj_count = conn.execute("SELECT COUNT(*) FROM projects;").fetchone()[0]
                    exec_reps = [
                        dict(r)
                        for r in conn.execute(
                            "SELECT id, report_type, report_text, created_at FROM org_executive_reports ORDER BY created_at DESC LIMIT 2;"
                        ).fetchall()
                    ]
                    role_panel = {"kind": "executive", "project_count": proj_count, "executive_reports": exec_reps}

                out.append(
                    {
                        "agent_id": aid,
                        "agent_name": ag["name"],
                        "role": ag["role"],
                        "state": ag["state"],
                        "status_message": ag["status_message"],
                        "location_id": ag["current_location_id"],
                        "current_task": task_dict["title"] if task_dict else "Standing by",
                        "active_operation": task_dict["description"] if task_dict else ag["status_message"],
                        "tool_invoked": task_dict["required_capability"] if task_dict else "",
                        "task_status": task_dict["status"] if task_dict else "Idle",
                        "output": actual_result,
                        "role_panel": role_panel,
                        "error_message": task_dict["error_details"] if task_dict else None,
                        "findings": [
                            {
                                "id": f["id"],
                                "title": f["title"],
                                "content": f["content"],
                                "verification_status": f["verification_status"],
                                "evidence_refs": json.loads(f["evidence_refs_json"] or "[]"),
                            }
                            for f in recent_findings
                        ],
                        "messages": [dict(m) for m in recent_msgs],
                    }
                )
        return out
