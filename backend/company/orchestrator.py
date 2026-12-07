"""Milestone 4 & 10: Central Company Task Orchestration Engine (CEO -> 12 Departments -> 120 Employees)."""

from __future__ import annotations

import json
import threading
import time
import uuid
from typing import Any

from backend.cognitive.engine import CognitiveIntelligenceEngine
from backend.cognitive.router import ModelRouter
from backend.company.autonomous_worker import AutonomousEmployeeWorker
from backend.company.comms import CompanyCommsService
from backend.company.learning import SelfLearningService
from backend.company.registry import CompanyRegistryService
from backend.core.events import EventBus
from backend.core.exceptions import NeuronError, ResourceNotFoundError
from backend.indexing.pipeline import IndexingPipeline
from backend.memory.service import MemoryEngine
from backend.security.autonomous import AutonomousPermissionManager, PermissionLevel
from database.connection import DatabaseManager

SENSITIVE_TERMS = ("deploy", "publish", "delete", "purchase", "production", "external email", "modify prod")

DEPARTMENT_WORKFLOW: tuple[tuple[str, str, int], ...] = (
    ("dept-product-design", "Define Product Requirements & UX Architecture", 1),
    ("dept-engineering", "Design & Implement Core System Components", 2),
    ("dept-data", "Build Data Schema & Analytics Pipeline", 2),
    ("dept-ai-research", "Evaluate Local/Online AI Model Routing", 3),
    ("dept-security", "Audit Permissions, Isolation & Security Posture", 3),
    ("dept-qa", "Execute Automated Regression & Validation Suite", 4),
    ("dept-operations", "Prepare Local Build & Deployment Readiness", 5),
    ("dept-finance", "Estimate Resource & Cost Footprint", 5),
    ("dept-marketing", "Draft Release Notes & Launch Documentation", 6),
)


class CompanyOrchestrator:
    """CEO-driven DAG task orchestrator with concurrency limits, approval gates, retries, and real validation."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        registry: CompanyRegistryService,
        comms: CompanyCommsService,
        cognitive_engine: CognitiveIntelligenceEngine,
        indexing_pipeline: IndexingPipeline,
        memory_engine: MemoryEngine,
        permission_manager: AutonomousPermissionManager,
        event_bus: EventBus | None = None,
        max_concurrent_workers: int = 2,
        model_router: ModelRouter | None = None,
        learning_service: SelfLearningService | None = None,
    ) -> None:
        self.db_manager = db_manager
        self.registry = registry
        self.comms = comms
        self.cognitive_engine = cognitive_engine
        self.indexing_pipeline = indexing_pipeline
        self.memory_engine = memory_engine
        self.permission_manager = permission_manager
        self.event_bus = event_bus
        self._worker_sem = threading.Semaphore(max_concurrent_workers)
        self.model_router = model_router
        self.learning_service = learning_service
        self.autonomous_worker = AutonomousEmployeeWorker(
            model_router=model_router,
            cognitive_engine=cognitive_engine,
            indexing_pipeline=indexing_pipeline,
            memory_engine=memory_engine,
            learning_service=learning_service,
            comms=comms,
        )

    @staticmethod
    def _is_sensitive(objective: str) -> bool:
        low = objective.lower()
        return any(term in low for term in SENSITIVE_TERMS)

    def _audit(self, user_scope: str, actor_id: str, action: str, target_id: str | None, details: dict[str, Any]) -> None:
        with self.db_manager.transaction() as conn:
            conn.execute(
                "INSERT INTO company_audit_log (id, user_scope, actor_id, action, target_id, details_json) VALUES (?, ?, ?, ?, ?, ?);",
                (str(uuid.uuid4()), user_scope, actor_id, action, target_id, json.dumps(details)),
            )

    def _emit_company_event(
        self,
        event_type: str,
        user_scope: str,
        *,
        source_entity: str | None = None,
        target_entity: str | None = None,
        project_id: str | None = None,
        operation_status: str = "completed",
        duration_ms: float | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        if self.event_bus is not None:
            emitter = "local" if user_scope == "default" else user_scope
            self.event_bus.emit(
                event_type=event_type,
                project_id=project_id,
                source_entity=source_entity,
                target_entity=target_entity,
                operation_status=operation_status,
                duration_ms=duration_ms,
                metadata=metadata or {},
                emitting_user_id=emitter,
            )

    @staticmethod
    def _select_specialist_step(objective: str) -> tuple[str, str, int]:
        low = objective.lower()
        if any(k in low for k in ("security", "audit", "auth", "csrf", "xss", "vuln", "permission", "secret")):
            return ("dept-security", "Autonomous Security Audit & Hardening", 1)
        if any(k in low for k in ("hugging", "model", "llm", "prompt", "ai ", "ml ", "train", "fine-tune", "inference")):
            return ("dept-ai-research", "Autonomous AI Model Architecture & Execution", 1)
        if any(k in low for k in ("ui", "ux", "design", "frontend", "page", "component", "layout", "css")):
            return ("dept-product-design", "Autonomous Product & UX Design Implementation", 1)
        if any(k in low for k in ("sql", "database", "schema", "migration", "analytics", "data")):
            return ("dept-data", "Autonomous Data & Schema Engineering", 1)
        if any(k in low for k in ("test", "pytest", "qa", "regression", "verify", "coverage")):
            return ("dept-qa", "Autonomous QA Verification & Test Engineering", 1)
        if any(k in low for k in ("deploy", "docker", "ci/cd", "release", "build", "infra")):
            return ("dept-operations", "Autonomous Build & Operations Readiness", 1)
        if any(k in low for k in ("price", "cost", "budget", "finance", "revenue")):
            return ("dept-finance", "Autonomous Financial & Cost Analysis", 1)
        if any(k in low for k in ("marketing", "launch", "docs", "readme", "blog", "announce")):
            return ("dept-marketing", "Autonomous Documentation & Launch Strategy", 1)
        return ("dept-engineering", "Autonomous Software Engineering & Implementation", 1)

    def create_and_run_objective(
        self,
        *,
        objective: str,
        user_scope: str = "default",
        project_id: str | None = None,
        title: str | None = None,
        execute_now: bool = True,
        preferred_provider: str | None = None,
        preferred_model: str | None = None,
        mode: str = "company",
        auto_learn: bool = True,
    ) -> dict[str, Any]:
        clean_obj = objective.strip()
        if not clean_obj:
            raise NeuronError("Company objective cannot be empty.", code="VALIDATION_ERROR", status_code=422)

        self.registry.ensure_seeded(user_scope)
        self.permission_manager.check_and_audit(
            "titan_company_objective",
            PermissionLevel.LEVEL_1_READ_ONLY,
            project_id=project_id,
            details={"user_scope": user_scope, "objective": clean_obj[:180], "mode": mode},
        )

        prefix = "" if user_scope == "default" else f"{user_scope}:"
        ceo_id = f"{prefix}titan-emp-001"
        cproj_id = f"cproj-{uuid.uuid4().hex[:10]}"
        proj_title = (title or clean_obj[:72]).strip()
        requires_approval = 1 if self._is_sensitive(clean_obj) else 0

        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO company_projects (id, user_scope, title, objective, status, created_by)
                VALUES (?, ?, ?, ?, 'active', ?);
                """,
                (cproj_id, user_scope, proj_title, clean_obj, ceo_id),
            )

        workflow_steps: tuple[tuple[str, str, int], ...] = (
            (self._select_specialist_step(clean_obj),)
            if mode == "specialist"
            else DEPARTMENT_WORKFLOW
        )

        # CEO decomposes objective into department tasks assigned to real department leads
        created_tasks: list[dict[str, Any]] = []
        prev_tier_ids: list[str] = []
        current_priority = 1
        current_tier_ids: list[str] = []

        for dept_id, step_title, priority in workflow_steps:
            if priority != current_priority:
                prev_tier_ids = list(current_tier_ids)
                current_tier_ids = []
                current_priority = priority

            dept_emps = self.registry.list_employees(user_scope=user_scope, department_id=dept_id, limit=10)
            assignee = dept_emps[0] if dept_emps else self.registry.get_employee(ceo_id, user_scope=user_scope)
            tid = f"ctask-{uuid.uuid4().hex[:10]}"
            deps = list(prev_tier_ids)
            needs_gate = 1 if (requires_approval and dept_id in ("dept-operations", "dept-marketing")) else 0

            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    INSERT INTO company_tasks (
                        id, user_scope, project_id, assigned_employee_id, department_id,
                        title, description, priority, status, dependencies_json, requires_approval
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'queued', ?, ?);
                    """,
                    (
                        tid,
                        user_scope,
                        cproj_id,
                        assignee["id"],
                        dept_id,
                        step_title,
                        f"{step_title} for objective: {clean_obj}",
                        priority,
                        json.dumps(deps),
                        needs_gate,
                    ),
                )
            current_tier_ids.append(tid)
            created_tasks.append({"id": tid, "dept_id": dept_id, "assignee": assignee})

        self._audit(
            user_scope,
            ceo_id,
            "objective_decomposed",
            cproj_id,
            {"task_count": len(created_tasks), "mode": mode, "preferred_provider": preferred_provider or "auto"},
        )

        if execute_now:
            self.execute_project_tasks(
                cproj_id,
                user_scope=user_scope,
                repo_project_id=project_id,
                preferred_provider=preferred_provider,
                preferred_model=preferred_model,
                auto_learn=auto_learn,
            )

        return self.get_project_detail(cproj_id, user_scope=user_scope)

    def execute_project_tasks(
        self,
        cproj_id: str,
        *,
        user_scope: str = "default",
        repo_project_id: str | None = None,
        preferred_provider: str | None = None,
        preferred_model: str | None = None,
        auto_learn: bool = True,
    ) -> None:
        with self._worker_sem:
            with self.db_manager.connection() as conn:
                proj = conn.execute(
                    "SELECT * FROM company_projects WHERE id = ? AND user_scope = ?;",
                    (cproj_id, user_scope),
                ).fetchone()
                if not proj:
                    raise ResourceNotFoundError(f"Company project '{cproj_id}' not found.")
                tasks = [
                    dict(r)
                    for r in conn.execute(
                        "SELECT * FROM company_tasks WHERE project_id = ? AND user_scope = ? ORDER BY priority ASC, created_at ASC;",
                        (cproj_id, user_scope),
                    ).fetchall()
                ]

            objective_text = str(proj["objective"] or proj["title"] or "")
            completed_ids: set[str] = {t["id"] for t in tasks if t["status"] == "completed"}
            upstream_deliverables: list[dict[str, Any]] = [
                {
                    "employee_name": t["assigned_employee_id"],
                    "department_id": t["department_id"],
                    "title": t["title"],
                    "deliverable": str(t.get("deliverable_text") or ""),
                }
                for t in tasks
                if t["status"] == "completed" and t.get("deliverable_text")
            ]
            blocked_by_approval = False
            providers_used: set[str] = set()
            lessons_recorded = 0

            for t in tasks:
                if t["status"] in ("completed", "cancelled", "failed"):
                    continue
                deps = json.loads(t["dependencies_json"] or "[]")
                if any(d not in completed_ids for d in deps):
                    continue
                if t["requires_approval"] and not t["approved_by"]:
                    with self.db_manager.transaction() as conn:
                        conn.execute(
                            "UPDATE company_tasks SET status = 'waiting_approval' WHERE id = ?;",
                            (t["id"],),
                        )
                        conn.execute(
                            "UPDATE company_employees SET status = 'waiting_approval', current_task_id = ? WHERE id = ?;",
                            (t["id"], t["assigned_employee_id"]),
                        )
                    self._emit_company_event(
                        "company_task_waiting_approval",
                        user_scope,
                        source_entity=t["assigned_employee_id"],
                        target_entity=t["id"],
                        project_id=cproj_id,
                        operation_status="waiting_approval",
                        metadata={
                            "employee_id": t["assigned_employee_id"],
                            "task_id": t["id"],
                            "department_id": t["department_id"],
                            "status": "waiting_approval",
                        },
                    )
                    blocked_by_approval = True
                    continue

                run_info = self._run_single_task(
                    t,
                    objective=objective_text,
                    upstream_deliverables=upstream_deliverables,
                    user_scope=user_scope,
                    repo_project_id=repo_project_id,
                    preferred_provider=preferred_provider,
                    preferred_model=preferred_model,
                    auto_learn=auto_learn,
                )
                if run_info["ok"]:
                    completed_ids.add(t["id"])
                    providers_used.add(str(run_info.get("provider_used") or "local-grounded"))
                    if run_info.get("lesson_recorded_id"):
                        lessons_recorded += 1
                    upstream_deliverables.append(
                        {
                            "employee_name": run_info.get("employee_name", t["assigned_employee_id"]),
                            "department_id": t["department_id"],
                            "title": t["title"],
                            "deliverable": str(run_info.get("deliverable") or ""),
                        }
                    )

            prefix = "" if user_scope == "default" else f"{user_scope}:"
            ceo_id = f"{prefix}titan-emp-001"
            final_status = "waiting_approval" if blocked_by_approval else "completed"
            provider_note = f" via {', '.join(sorted(providers_used))}" if providers_used else ""
            learn_note = f" | {lessons_recorded} lesson(s) self-learned" if lessons_recorded else ""
            summary = (
                f"CEO consolidated {len(completed_ids)}/{len(tasks)} verified deliverables{provider_note}{learn_note}"
                + (" (awaiting Super Admin approval on sensitive tasks)." if blocked_by_approval else ".")
            )
            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    UPDATE company_projects
                    SET status = ?, summary = ?, completed_at = CASE WHEN ? = 'completed' THEN strftime('%Y-%m-%dT%H:%M:%fZ', 'now') ELSE NULL END
                    WHERE id = ?;
                    """,
                    (final_status, summary, final_status, cproj_id),
                )
            self._emit_company_event(
                "company_project_updated",
                user_scope,
                source_entity=ceo_id,
                target_entity=cproj_id,
                project_id=cproj_id,
                operation_status=final_status,
                metadata={"project_id": cproj_id, "status": final_status, "summary": summary},
            )
            try:
                self.comms.post_message(
                    channel_id=f"{user_scope}:chan-executive",
                    sender_id=ceo_id,
                    purpose="executive_summary",
                    content=summary,
                    user_scope=user_scope,
                )
            except NeuronError:
                pass

    def _run_single_task(
        self,
        task: dict[str, Any],
        *,
        objective: str,
        upstream_deliverables: list[dict[str, Any]],
        user_scope: str,
        repo_project_id: str | None,
        preferred_provider: str | None = None,
        preferred_model: str | None = None,
        auto_learn: bool = True,
    ) -> dict[str, Any]:
        emp_id = task["assigned_employee_id"]
        emp = self.registry.get_employee(emp_id, user_scope=user_scope)
        if emp["is_paused"]:
            with self.db_manager.transaction() as conn:
                conn.execute("UPDATE company_tasks SET status = 'failed', error_message = 'Employee is paused' WHERE id = ?;", (task["id"],))
            return {"ok": False}

        with self.db_manager.transaction() as conn:
            conn.execute("UPDATE company_tasks SET status = 'running' WHERE id = ?;", (task["id"],))
            conn.execute("UPDATE company_employees SET status = 'working', current_task_id = ? WHERE id = ?;", (task["id"], emp_id))

        self._emit_company_event(
            "company_task_started",
            user_scope,
            source_entity=emp_id,
            target_entity=task["id"],
            project_id=task["project_id"],
            operation_status="running",
            metadata={
                "employee_id": emp_id,
                "employee_name": emp["name"],
                "floor_number": emp["floor_number"],
                "department_id": task["department_id"],
                "task_id": task["id"],
                "title": task["title"],
                "status": "working",
            },
        )
        t0 = time.perf_counter()

        try:
            dept_id = task["department_id"]
            result = self.autonomous_worker.execute_task(
                employee=emp,
                task=task,
                objective=objective,
                upstream_deliverables=upstream_deliverables,
                user_scope=user_scope,
                repo_project_id=repo_project_id,
                preferred_provider=preferred_provider,
                preferred_model=preferred_model,
                auto_learn=auto_learn,
            )
            deliverable = result.deliverable
            latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

            if not deliverable.strip():
                raise RuntimeError("Empty deliverable failed validation.")

            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    UPDATE company_tasks
                    SET status = 'completed', deliverable_text = ?, validation_passed = 1,
                        completed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = ?;
                    """,
                    (deliverable, task["id"]),
                )
                conn.execute(
                    """
                    UPDATE company_employees
                    SET status = 'idle', current_task_id = NULL, tasks_completed = tasks_completed + 1,
                        verifications_passed = COALESCE(verifications_passed, 0) + 1,
                        avg_execution_ms = CASE
                            WHEN COALESCE(tasks_completed, 0) <= 0 THEN ?
                            ELSE ((COALESCE(avg_execution_ms, 0.0) * tasks_completed) + ?) / (tasks_completed + 1)
                        END,
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = ?;
                    """,
                    (latency_ms, latency_ms, emp_id),
                )
                conn.execute(
                    """
                    INSERT INTO company_execution_traces (
                        execution_id, user_scope, project_id, task_id, employee_id, department_id,
                        provider, model_id, iterations, tool_calls_json, verification_status,
                        verification_notes, latency_ms
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?, 'verified', ?, ?);
                    """,
                    (
                        f"exec-{uuid.uuid4().hex[:12]}",
                        user_scope,
                        task["project_id"],
                        task["id"],
                        emp_id,
                        dept_id,
                        result.provider_used,
                        result.model_used,
                        json.dumps(result.inspected_files),
                        f"self_eval={result.self_eval_score}",
                        latency_ms,
                    ),
                )
            self._emit_company_event(
                "company_task_completed",
                user_scope,
                source_entity=emp_id,
                target_entity=task["id"],
                project_id=task["project_id"],
                operation_status="completed",
                duration_ms=latency_ms,
                metadata={
                    "employee_id": emp_id,
                    "employee_name": emp["name"],
                    "floor_number": emp["floor_number"],
                    "department_id": dept_id,
                    "task_id": task["id"],
                    "title": task["title"],
                    "status": "idle",
                    "provider": result.provider_used,
                    "model": result.model_used,
                    "summary": deliverable[:180],
                },
            )
            self._audit(
                user_scope,
                emp_id,
                "task_completed",
                task["id"],
                {
                    "department_id": dept_id,
                    "provider": result.provider_used,
                    "model": result.model_used,
                    "self_eval_score": result.self_eval_score,
                    "inspected_files": len(result.inspected_files),
                    "lessons_recalled": result.lessons_recalled,
                    "lesson_recorded_id": result.lesson_recorded_id,
                    "proposal_created_id": result.proposal_created_id,
                },
            )
            return {
                "ok": True,
                "employee_name": emp["name"],
                "deliverable": deliverable,
                "provider_used": result.provider_used,
                "model_used": result.model_used,
                "self_eval_score": result.self_eval_score,
                "lesson_recorded_id": result.lesson_recorded_id,
            }
        except Exception as exc:
            with self.db_manager.transaction() as conn:
                conn.execute(
                    "UPDATE company_tasks SET status = 'failed', error_message = ?, validation_passed = 0 WHERE id = ?;",
                    (str(exc), task["id"]),
                )
                conn.execute(
                    "UPDATE company_employees SET status = 'failed', tasks_failed = tasks_failed + 1 WHERE id = ?;",
                    (emp_id,),
                )
            self._audit(user_scope, emp_id, "task_failed", task["id"], {"error": str(exc)})
            self._emit_company_event(
                "company_task_failed",
                user_scope,
                source_entity=emp_id,
                target_entity=task["id"],
                project_id=task["project_id"],
                operation_status="failed",
                metadata={"employee_id": emp_id, "task_id": task["id"], "status": "failed", "error": str(exc)[:180]},
            )
            return {"ok": False}

    def assign_employee_task(
        self,
        *,
        employee_id: str,
        task_description: str,
        user_scope: str = "default",
        project_id: str | None = None,
        title: str | None = None,
        execute_async: bool = False,
        preferred_provider: str | None = None,
        preferred_model: str | None = None,
        auto_learn: bool = True,
    ) -> dict[str, Any]:
        """Assign and execute a real task directly on a specific registered employee."""
        clean_desc = task_description.strip()
        if not clean_desc:
            raise NeuronError("Task description cannot be empty.", code="VALIDATION_ERROR", status_code=422)

        self.registry.ensure_seeded(user_scope)
        emp = self.registry.get_employee(employee_id, user_scope=user_scope)
        if emp["is_paused"]:
            raise NeuronError(f"Employee '{emp['name']}' is paused. Resume before assigning tasks.", code="CONFLICT", status_code=409)

        cproj_id = f"cproj-{uuid.uuid4().hex[:10]}"
        tid = f"ctask-{uuid.uuid4().hex[:10]}"
        task_title = (title or f"{emp['role']}: {clean_desc[:64]}").strip()
        needs_gate = 1 if self._is_sensitive(clean_desc) else 0

        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO company_projects (id, user_scope, title, objective, status, created_by)
                VALUES (?, ?, ?, ?, 'active', ?);
                """,
                (cproj_id, user_scope, task_title, clean_desc, emp["id"]),
            )
            conn.execute(
                """
                INSERT INTO company_tasks (
                    id, user_scope, project_id, assigned_employee_id, department_id,
                    title, description, priority, status, dependencies_json, requires_approval
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, '[]', ?);
                """,
                (
                    tid,
                    user_scope,
                    cproj_id,
                    emp["id"],
                    emp["department_id"],
                    task_title,
                    clean_desc,
                    "waiting_approval" if needs_gate else ("running" if execute_async else "queued"),
                    needs_gate,
                ),
            )
            if needs_gate:
                conn.execute(
                    "UPDATE company_employees SET status = 'waiting_approval', current_task_id = ? WHERE id = ?;",
                    (tid, emp["id"]),
                )
            elif execute_async:
                conn.execute(
                    "UPDATE company_employees SET status = 'working', current_task_id = ? WHERE id = ?;",
                    (tid, emp["id"]),
                )

        self._audit(
            user_scope,
            emp["id"],
            "direct_task_assigned",
            tid,
            {"project_id": cproj_id, "department_id": emp["department_id"], "execute_async": execute_async},
        )

        if needs_gate:
            self._emit_company_event(
                "company_task_waiting_approval",
                user_scope,
                source_entity=emp["id"],
                target_entity=tid,
                project_id=cproj_id,
                operation_status="waiting_approval",
                metadata={"employee_id": emp["id"], "task_id": tid, "status": "waiting_approval"},
            )
            return self.get_project_detail(cproj_id, user_scope=user_scope)

        if execute_async:
            self._emit_company_event(
                "company_task_started",
                user_scope,
                source_entity=emp["id"],
                target_entity=tid,
                project_id=cproj_id,
                operation_status="running",
                metadata={
                    "employee_id": emp["id"],
                    "employee_name": emp["name"],
                    "floor_number": emp["floor_number"],
                    "department_id": emp["department_id"],
                    "task_id": tid,
                    "title": task_title,
                    "status": "working",
                },
            )

            def _bg_run() -> None:
                # Brief minimum working visibility window so live 3D HQ displays active working posture cleanly
                time.sleep(2.2)
                try:
                    self.execute_project_tasks(
                        cproj_id,
                        user_scope=user_scope,
                        repo_project_id=project_id,
                        preferred_provider=preferred_provider,
                        preferred_model=preferred_model,
                        auto_learn=auto_learn,
                    )
                except Exception:
                    pass

            threading.Thread(target=_bg_run, daemon=True).start()
            return self.get_project_detail(cproj_id, user_scope=user_scope)

        self.execute_project_tasks(
            cproj_id,
            user_scope=user_scope,
            repo_project_id=project_id,
            preferred_provider=preferred_provider,
            preferred_model=preferred_model,
            auto_learn=auto_learn,
        )
        return self.get_project_detail(cproj_id, user_scope=user_scope)

    def approve_task(self, task_id: str, approved_by: str = "super_admin", user_scope: str = "default") -> dict[str, Any]:
        with self.db_manager.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM company_tasks WHERE id = ? AND user_scope = ?;",
                (task_id, user_scope),
            ).fetchone()
            if not row:
                raise ResourceNotFoundError(f"Company task '{task_id}' not found.")
            conn.execute(
                "UPDATE company_tasks SET approved_by = ?, status = 'queued' WHERE id = ?;",
                (approved_by, task_id),
            )
        self._audit(user_scope, approved_by, "task_approved", task_id, {})
        self.execute_project_tasks(row["project_id"], user_scope=user_scope)
        return self.get_project_detail(row["project_id"], user_scope=user_scope)

    def cancel_task(self, task_id: str, user_scope: str = "default") -> dict[str, Any]:
        with self.db_manager.transaction() as conn:
            row = conn.execute(
                "SELECT * FROM company_tasks WHERE id = ? AND user_scope = ?;",
                (task_id, user_scope),
            ).fetchone()
            if not row:
                raise ResourceNotFoundError(f"Company task '{task_id}' not found.")
            conn.execute(
                "UPDATE company_tasks SET status = 'cancelled' WHERE id = ? AND status IN ('queued','running','waiting_approval');",
                (task_id,),
            )
            conn.execute(
                "UPDATE company_employees SET status = 'idle', current_task_id = NULL WHERE current_task_id = ?;",
                (task_id,),
            )
            updated = conn.execute("SELECT * FROM company_tasks WHERE id = ?;", (task_id,)).fetchone()
        return dict(updated)

    def list_projects(self, user_scope: str = "default", limit: int = 25) -> list[dict[str, Any]]:
        self.registry.ensure_seeded(user_scope)
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM company_projects WHERE user_scope = ? ORDER BY created_at DESC LIMIT ?;",
                (user_scope, min(limit, 100)),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_project_detail(self, cproj_id: str, user_scope: str = "default") -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            proj = conn.execute(
                "SELECT * FROM company_projects WHERE id = ? AND user_scope = ?;",
                (cproj_id, user_scope),
            ).fetchone()
            if not proj:
                raise ResourceNotFoundError(f"Company project '{cproj_id}' not found.")
            tasks = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT t.*, e.name AS assignee_name, e.role AS assignee_role
                    FROM company_tasks t
                    LEFT JOIN company_employees e ON e.id = t.assigned_employee_id
                    WHERE t.project_id = ? AND t.user_scope = ?
                    ORDER BY t.priority ASC, t.created_at ASC;
                    """,
                    (cproj_id, user_scope),
                ).fetchall()
            ]
        out = dict(proj)
        out["tasks"] = tasks
        return out

    def list_audit_logs(self, user_scope: str = "default", limit: int = 60) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM company_audit_log WHERE user_scope = ? ORDER BY created_at DESC LIMIT ?;",
                (user_scope, min(limit, 200)),
            ).fetchall()
        return [dict(r) for r in rows]
