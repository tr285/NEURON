"""Milestone 2 & 3: 120-Employee Registry, 12 Departments, 11-Floor HQ & Org Hierarchy."""

from __future__ import annotations

import json
import uuid
from typing import Any

from backend.company.catalog import COMPANY_DEPARTMENTS, COMPANY_FLOORS, build_120_employees
from backend.core.exceptions import ResourceNotFoundError
from database.connection import DatabaseManager


class CompanyRegistryService:
    """Manages the 120-employee company registry, floors, departments, and per-user isolation."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager
        self._seeded_scopes: set[str] = set()
        self.ensure_seeded("default")

    def ensure_seeded(self, user_scope: str = "default") -> None:
        if user_scope in self._seeded_scopes:
            return
        with self.db_manager.transaction() as conn:
            for fl in COMPANY_FLOORS:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO company_floors (floor_number, name, department_id, description, accent_color, layout_json)
                    VALUES (?, ?, ?, ?, ?, ?);
                    """,
                    (
                        fl["floor_number"],
                        fl["name"],
                        fl["department_id"],
                        fl["description"],
                        fl["accent_color"],
                        json.dumps({"rooms": fl["rooms"]}),
                    ),
                )
            for dept in COMPANY_DEPARTMENTS:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO company_departments (id, name, floor_number, head_employee_id, description, accent_color)
                    VALUES (?, ?, ?, NULL, ?, ?);
                    """,
                    (dept["id"], dept["name"], dept["floor_number"], dept["description"], dept["accent_color"]),
                )

            existing_cnt = conn.execute(
                "SELECT COUNT(*) AS c FROM company_employees WHERE user_scope = ?;",
                (user_scope,),
            ).fetchone()["c"]
            if int(existing_cnt) == 0:
                emps = build_120_employees()
                prefix = "" if user_scope == "default" else f"{user_scope}:"
                for e in emps:
                    eid = f"{prefix}{e['id']}"
                    mgr = f"{prefix}{e['manager_id']}" if e["manager_id"] else None
                    conn.execute(
                        """
                        INSERT INTO company_employees (
                            id, user_scope, employee_code, name, role, department_id, department_name,
                            manager_id, floor_number, workstation_id, personality, skills_json,
                            tools_allowlist_json, system_prompt, memory_namespace, character_asset,
                            appearance_json, voice_profile_json, status
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'idle');
                        """,
                        (
                            eid,
                            user_scope,
                            e["employee_code"],
                            e["name"],
                            e["role"],
                            e["department_id"],
                            e["department_name"],
                            mgr,
                            e["floor_number"],
                            e["workstation_id"],
                            e["personality"],
                            json.dumps(e["skills"]),
                            json.dumps(e["tools_allowlist"]),
                            e["system_prompt"],
                            f"{user_scope}/{e['memory_namespace']}",
                            e["character_asset"],
                            json.dumps(e["appearance"]),
                            json.dumps(e["voice_profile"]),
                        ),
                    )
                if user_scope == "default":
                    for dept in COMPANY_DEPARTMENTS:
                        head = next((x["id"] for x in emps if x["department_id"] == dept["id"]), None)
                        conn.execute(
                            "UPDATE company_departments SET head_employee_id = ? WHERE id = ?;",
                            (head, dept["id"]),
                        )

            # Ensure default communication channels exist for this user_scope
            chan_cnt = conn.execute(
                "SELECT COUNT(*) AS c FROM company_channels WHERE user_scope = ?;",
                (user_scope,),
            ).fetchone()["c"]
            if int(chan_cnt) == 0:
                conn.execute(
                    "INSERT INTO company_channels (id, user_scope, channel_type, name, token_budget, message_budget) VALUES (?, ?, 'executive', 'Executive Command Room', 12000, 100);",
                    (f"{user_scope}:chan-executive", user_scope),
                )
                conn.execute(
                    "INSERT INTO company_channels (id, user_scope, channel_type, name, token_budget, message_budget) VALUES (?, ?, 'collaboration', 'Company All-Hands', 16000, 120);",
                    (f"{user_scope}:chan-all-hands", user_scope),
                )
                for dept in COMPANY_DEPARTMENTS:
                    conn.execute(
                        "INSERT INTO company_channels (id, user_scope, channel_type, name, department_id, token_budget, message_budget) VALUES (?, ?, 'department', ?, ?, 8000, 80);",
                        (f"{user_scope}:chan-{dept['id']}", user_scope, f"{dept['name']} Channel", dept["id"]),
                    )

        self._seeded_scopes.add(user_scope)

    @staticmethod
    def _hydrate_employee(row: Any) -> dict[str, Any]:
        d = dict(row)
        d["skills"] = json.loads(d.pop("skills_json", "[]"))
        d["tools_allowlist"] = json.loads(d.pop("tools_allowlist_json", "[]"))
        d["appearance"] = json.loads(d.pop("appearance_json", "{}"))
        d["voice_profile"] = json.loads(d.pop("voice_profile_json", "{}"))
        return d

    def list_floors(self, user_scope: str = "default") -> list[dict[str, Any]]:
        self.ensure_seeded(user_scope)
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM company_floors ORDER BY floor_number DESC;"
            ).fetchall()
            counts = {
                int(r["floor_number"]): int(r["c"])
                for r in conn.execute(
                    "SELECT floor_number, COUNT(*) AS c FROM company_employees WHERE user_scope = ? GROUP BY floor_number;",
                    (user_scope,),
                ).fetchall()
            }
        out = []
        for r in rows:
            d = dict(r)
            d["layout"] = json.loads(d.pop("layout_json", "{}"))
            d["employee_count"] = counts.get(int(d["floor_number"]), 0)
            out.append(d)
        return out

    def get_floor(self, floor_number: int, user_scope: str = "default") -> dict[str, Any]:
        self.ensure_seeded(user_scope)
        with self.db_manager.connection() as conn:
            row = conn.execute(
                "SELECT * FROM company_floors WHERE floor_number = ?;",
                (floor_number,),
            ).fetchone()
            if not row:
                raise ResourceNotFoundError(f"Floor {floor_number} not found.")
            emps = [
                self._hydrate_employee(r)
                for r in conn.execute(
                    "SELECT * FROM company_employees WHERE user_scope = ? AND floor_number = ? ORDER BY employee_code ASC;",
                    (user_scope, floor_number),
                ).fetchall()
            ]
        d = dict(row)
        d["layout"] = json.loads(d.pop("layout_json", "{}"))
        d["employees"] = emps
        return d

    def list_departments(self, user_scope: str = "default") -> list[dict[str, Any]]:
        self.ensure_seeded(user_scope)
        with self.db_manager.connection() as conn:
            depts = conn.execute("SELECT * FROM company_departments ORDER BY floor_number DESC, name ASC;").fetchall()
            stats = {
                r["department_id"]: dict(r)
                for r in conn.execute(
                    """
                    SELECT department_id,
                           COUNT(*) AS total,
                           SUM(CASE WHEN status IN ('working','thinking','communicating') THEN 1 ELSE 0 END) AS active,
                           SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) AS failed,
                           SUM(tasks_completed) AS completed_tasks,
                           AVG(performance_score) AS avg_score
                    FROM company_employees
                    WHERE user_scope = ?
                    GROUP BY department_id;
                    """,
                    (user_scope,),
                ).fetchall()
            }
        out = []
        for d in depts:
            item = dict(d)
            st = stats.get(item["id"], {})
            item["employee_count"] = int(st.get("total", 0) or 0)
            item["active_count"] = int(st.get("active", 0) or 0)
            item["failed_count"] = int(st.get("failed", 0) or 0)
            item["completed_tasks"] = int(st.get("completed_tasks", 0) or 0)
            item["avg_performance_score"] = round(float(st.get("avg_score", 1.0) or 1.0), 3)
            out.append(item)
        return out

    def list_employees(
        self,
        user_scope: str = "default",
        *,
        department_id: str | None = None,
        floor_number: int | None = None,
        status: str | None = None,
        q: str | None = None,
        limit: int = 120,
    ) -> list[dict[str, Any]]:
        self.ensure_seeded(user_scope)
        clauses = ["user_scope = ?"]
        params: list[Any] = [user_scope]
        if department_id:
            clauses.append("department_id = ?")
            params.append(department_id)
        if floor_number is not None:
            clauses.append("floor_number = ?")
            params.append(floor_number)
        if status:
            clauses.append("status = ?")
            params.append(status)
        if q:
            like = f"%{q.strip()}%"
            clauses.append("(name LIKE ? OR role LIKE ? OR employee_code LIKE ? OR department_name LIKE ?)")
            params.extend([like, like, like, like])
        params.append(min(max(1, limit), 200))
        sql = f"SELECT * FROM company_employees WHERE {' AND '.join(clauses)} ORDER BY employee_code ASC LIMIT ?;"
        with self.db_manager.connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
        return [self._hydrate_employee(r) for r in rows]

    def get_employee(self, emp_id: str, user_scope: str = "default") -> dict[str, Any]:
        self.ensure_seeded(user_scope)
        with self.db_manager.connection() as conn:
            row = conn.execute(
                "SELECT * FROM company_employees WHERE user_scope = ? AND (id = ? OR employee_code = ?);",
                (user_scope, emp_id, emp_id),
            ).fetchone()
            if not row:
                raise ResourceNotFoundError(f"Employee '{emp_id}' not found.")
            reports = conn.execute(
                "SELECT id, employee_code, name, role, status FROM company_employees WHERE user_scope = ? AND manager_id = ? ORDER BY employee_code ASC;",
                (user_scope, row["id"]),
            ).fetchall()
        emp = self._hydrate_employee(row)
        emp["direct_reports"] = [dict(r) for r in reports]
        return emp

    def get_org_chart(self, user_scope: str = "default") -> dict[str, Any]:
        emps = self.list_employees(user_scope=user_scope, limit=120)
        ceo = next((e for e in emps if e["manager_id"] is None), emps[0] if emps else None)
        return {
            "total_employees": len(emps),
            "departments_count": len(COMPANY_DEPARTMENTS),
            "floors_count": len(COMPANY_FLOORS),
            "ceo": ceo,
            "departments": self.list_departments(user_scope=user_scope),
        }

    def set_employee_pause(self, emp_id: str, paused: bool, user_scope: str = "default") -> dict[str, Any]:
        emp = self.get_employee(emp_id, user_scope=user_scope)
        new_status = "paused" if paused else "idle"
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE company_employees
                SET is_paused = ?, status = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ? AND user_scope = ?;
                """,
                (1 if paused else 0, new_status, emp["id"], user_scope),
            )
            conn.execute(
                "INSERT INTO company_audit_log (id, user_scope, actor_id, action, target_id, details_json) VALUES (?, ?, 'super_admin', ?, ?, ?);",
                (str(uuid.uuid4()), user_scope, "employee_paused" if paused else "employee_resumed", emp["id"], json.dumps({"name": emp["name"]})),
            )
        return self.get_employee(emp["id"], user_scope=user_scope)

    def get_dashboard_metrics(self, user_scope: str = "default") -> dict[str, Any]:
        self.ensure_seeded(user_scope)
        with self.db_manager.connection() as conn:
            emp_rows = conn.execute(
                """
                SELECT COUNT(*) AS total,
                       SUM(CASE WHEN is_paused = 0 THEN 1 ELSE 0 END) AS online,
                       SUM(CASE WHEN status = 'idle' AND is_paused = 0 THEN 1 ELSE 0 END) AS idle,
                       SUM(CASE WHEN status IN ('working','thinking','communicating') THEN 1 ELSE 0 END) AS active,
                       SUM(CASE WHEN status IN ('waiting_approval','blocked','paused') OR is_paused = 1 THEN 1 ELSE 0 END) AS blocked,
                       SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) AS failed
                FROM company_employees WHERE user_scope = ?;
                """,
                (user_scope,),
            ).fetchone()
            task_rows = conn.execute(
                """
                SELECT COUNT(*) AS total,
                       SUM(CASE WHEN status IN ('queued','running') THEN 1 ELSE 0 END) AS queued_or_running,
                       SUM(CASE WHEN status = 'waiting_approval' THEN 1 ELSE 0 END) AS pending_approvals,
                       SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed,
                       SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) AS failed
                FROM company_tasks WHERE user_scope = ?;
                """,
                (user_scope,),
            ).fetchone()
            proj_count = conn.execute(
                "SELECT COUNT(*) AS c FROM company_projects WHERE user_scope = ?;",
                (user_scope,),
            ).fetchone()["c"]
            msg_count = conn.execute(
                "SELECT COUNT(*) AS c FROM company_messages WHERE user_scope = ?;",
                (user_scope,),
            ).fetchone()["c"]
            learn_count = conn.execute(
                "SELECT COUNT(*) AS c FROM company_learning_records WHERE user_scope = ?;",
                (user_scope,),
            ).fetchone()["c"]
        return {
            "user_scope": user_scope,
            "employees": {
                "total": int(emp_rows["total"] or 0),
                "online": int(emp_rows["online"] or 0),
                "idle": int(emp_rows["idle"] or 0),
                "active": int(emp_rows["active"] or 0),
                "blocked": int(emp_rows["blocked"] or 0),
                "failed": int(emp_rows["failed"] or 0),
            },
            "projects_total": int(proj_count or 0),
            "tasks": {
                "total": int(task_rows["total"] or 0),
                "active_queue": int(task_rows["queued_or_running"] or 0),
                "pending_approvals": int(task_rows["pending_approvals"] or 0),
                "completed": int(task_rows["completed"] or 0),
                "failed": int(task_rows["failed"] or 0),
            },
            "messages_total": int(msg_count or 0),
            "learning_records_total": int(learn_count or 0),
        }
