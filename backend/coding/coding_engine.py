"""Autonomous Coding Engine coordinating ORION, ATLAS, NOVA, ECHO, SAGE, AEGIS."""

from __future__ import annotations

import json
import threading
import uuid
from pathlib import Path
from typing import Any

from backend.autonomous.impact import ChangeImpactEngine
from backend.coding.architecture_analyzer import ArchitectureAnalyzer
from backend.coding.code_quality import CodeQualityEngine
from backend.coding.debugging_engine import (
    AutonomousDebuggingEngine,
    extract_json_object,
    parse_json_patches,
)
from backend.coding.feature_planner import FeaturePlanningEngine
from backend.coding.impact_analyzer import Phase11ImpactAnalyzer
from backend.coding.migration_intelligence import DatabaseMigrationIntelligence
from backend.coding.project_intelligence import PersistentProjectIntelligence
from backend.coding.structured_output import (
    CODER_JSON_SCHEMA,
    StructuredParseError,
    parse_structured_coding_response,
    to_patch_operations,
)
from backend.coding.execution_engine import ExecutionEngine
from backend.coding.git_engine import GitManagementEngine
from backend.coding.patch_engine import FilePatchEngine, FilePatchOperation
from backend.coding.repo_intelligence import RepositoryIntelligenceEngine
from backend.coding.verification_engine import VerificationEngine
from backend.cognitive.router import ModelRouter, ModelUnavailableError
from backend.core.events import EventBus
from backend.core.exceptions import ResourceNotFoundError, SecurityBoundaryError
from backend.indexing.projects import ProjectManager
from backend.security.autonomous import AutonomousPermissionManager, PermissionLevel
from database.connection import DatabaseManager


class AutonomousCodingEngine:
    """Orchestrates end-to-end cloud-powered autonomous software engineering tasks."""

    def __init__(
        self,
        *,
        db_manager: DatabaseManager,
        project_manager: ProjectManager,
        repo_intelligence: RepositoryIntelligenceEngine,
        model_router: ModelRouter,
        patch_engine: FilePatchEngine,
        git_engine: GitManagementEngine,
        execution_engine: ExecutionEngine,
        verification_engine: VerificationEngine,
        debugging_engine: AutonomousDebuggingEngine,
        permission_manager: AutonomousPermissionManager,
        event_bus: EventBus | None = None,
        project_intelligence: PersistentProjectIntelligence | None = None,
    ) -> None:
        self.db_manager = db_manager
        self.project_manager = project_manager
        self.repo_intelligence = repo_intelligence
        self.model_router = model_router
        self.patch_engine = patch_engine
        self.git_engine = git_engine
        self.execution_engine = execution_engine
        self.verification_engine = verification_engine
        self.debugging_engine = debugging_engine
        self.permission_manager = permission_manager
        self.event_bus = event_bus
        self.project_intelligence = project_intelligence
        self.architecture_analyzer = ArchitectureAnalyzer()
        self.feature_planner = FeaturePlanningEngine()
        self.migration_intel = DatabaseMigrationIntelligence()
        self.code_quality = CodeQualityEngine()
        self.impact_analyzer = Phase11ImpactAnalyzer(ChangeImpactEngine(db_manager))
        self._cancelled_tasks: set[str] = set()
        self._lock_guard = threading.Lock()
        self._active_file_locks: set[str] = set()

    def _log(self, task_id: str, agent_id: str, message: str, level: str = "INFO") -> None:
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO coding_task_logs (id, task_id, agent_id, level, message)
                VALUES (?, ?, ?, ?, ?);
                """,
                (str(uuid.uuid4()), task_id, agent_id, level, message),
            )
        if self.event_bus:
            self.event_bus.emit(
                "coding_task_log",
                source_entity=agent_id,
                target_entity=task_id,
                operation_status=level.lower(),
                metadata={"task_id": task_id, "agent_id": agent_id, "message": message[:160]},
            )

    def _set_agent_state(self, task_id: str, agent_id: str, state: str) -> None:
        task = self.get_task(task_id)
        states = dict(task.get("agent_states") or {})
        states[agent_id] = state
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE coding_tasks
                SET agent_states_json = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (json.dumps(states), task_id),
            )

    def _update_task(self, task_id: str, **fields: Any) -> None:
        allowed_cols = {
            "status",
            "selected_provider",
            "selected_model",
            "git_branch",
            "git_checkpoint_sha",
            "plan_json",
            "verification_json",
            "result_summary",
            "error_message",
        }
        updates: list[str] = []
        values: list[Any] = []
        for k, v in fields.items():
            if k not in allowed_cols:
                continue
            updates.append(f"{k} = ?")
            values.append(v)
        if not updates:
            return
        updates.append("updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')")
        values.append(task_id)
        with self.db_manager.transaction() as conn:
            conn.execute(
                f"UPDATE coding_tasks SET {', '.join(updates)} WHERE id = ?;",
                tuple(values),
            )

    def get_task(self, task_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute("SELECT * FROM coding_tasks WHERE id = ?;", (task_id,)).fetchone()
        if not row:
            raise ResourceNotFoundError(f"Coding task '{task_id}' not found.")
        d = dict(row)
        d["plan"] = json.loads(d.pop("plan_json", "{}"))
        d["verification"] = json.loads(d.pop("verification_json", "{}"))
        d["agent_states"] = json.loads(d.pop("agent_states_json", "{}"))
        return d

    def list_tasks(self, project_id: str | None = None, limit: int = 30) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            if project_id:
                rows = conn.execute(
                    "SELECT * FROM coding_tasks WHERE project_id = ? ORDER BY created_at DESC LIMIT ?;",
                    (project_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM coding_tasks ORDER BY created_at DESC LIMIT ?;",
                    (limit,),
                ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["plan"] = json.loads(d.pop("plan_json", "{}"))
            d["verification"] = json.loads(d.pop("verification_json", "{}"))
            d["agent_states"] = json.loads(d.pop("agent_states_json", "{}"))
            out.append(d)
        return out

    def get_task_logs(self, task_id: str) -> list[dict[str, Any]]:
        self.get_task(task_id)
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM coding_task_logs WHERE task_id = ? ORDER BY rowid ASC;",
                (task_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    async def start_task(
        self,
        *,
        project_id: str,
        prompt: str,
        mode: str = "controlled",
        preferred_provider: str | None = None,
        preferred_model: str | None = None,
        test_command: str | None = None,
        auto_approve: bool = False,
    ) -> dict[str, Any]:
        """Create and plan a coding task; apply & verify immediately if auto_approve=True."""
        project = self.project_manager.get_project(project_id)
        workspace_root = Path(project["root_path"]).resolve()
        task_id = str(uuid.uuid4())
        complexity = self.model_router.classify_complexity(prompt)

        initial_agents = {
            "agent-orion": "active",
            "agent-atlas": "idle",
            "agent-nova": "idle",
            "agent-echo": "idle",
            "agent-sage": "idle",
            "agent-aegis": "idle",
        }

        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO coding_tasks (
                    id, project_id, prompt, status, mode, complexity, agent_states_json
                )
                VALUES (?, ?, ?, 'planning', ?, ?, ?);
                """,
                (task_id, project_id, prompt, mode, complexity, json.dumps(initial_agents)),
            )

        self._log(task_id, "agent-orion", "ORION initialized autonomous coding task.")

        # 1. ATLAS: Repository intelligence, architecture & feature plan
        self._set_agent_state(task_id, "agent-atlas", "active")
        repo_map = self.repo_intelligence.analyze_repository(project_id)
        arch_report = self.architecture_analyzer.analyze(repo_map)
        ctx = self.repo_intelligence.build_dynamic_context(
            project_id=project_id,
            query=prompt,
            token_budget=6000,
        )
        feature_plan = self.feature_planner.create_plan(
            prompt=prompt,
            repo_map=repo_map,
            architecture=arch_report,
            relevant_files=[f["relative_path"] for f in ctx["files"]],
        )
        self._log(
            task_id,
            "agent-atlas",
            f"ATLAS mapped {repo_map.total_files} files ({arch_report.backend_framework} / {arch_report.frontend_framework}) "
            f"and assembled {len(ctx['files'])} context files ({ctx['used_tokens']} tokens).",
        )
        self._set_agent_state(task_id, "agent-atlas", "done")

        # 2. AEGIS: Security screening check
        self._set_agent_state(task_id, "agent-aegis", "active")
        self.permission_manager.check_and_audit(
            action_name="read_repository_context",
            level=PermissionLevel.LEVEL_1_READ_ONLY,
            project_id=project_id,
            actor="agent-aegis",
            details={"excluded_count": len(ctx["excluded"])},
        )
        self._log(task_id, "agent-aegis", "AEGIS verified secret exclusion and workspace boundaries.")
        self._set_agent_state(task_id, "agent-aegis", "done")

        # 3. NOVA: Plan and generate structured patches using single shared ModelRouter
        self._set_agent_state(task_id, "agent-nova", "active")
        context_block = "\n\n".join(
            f"### {f['relative_path']}\n```\n{f['content']}\n```" for f in ctx["files"]
        )
        messages = [
            {
                "role": "system",
                "content": (
                    "You are NOVA, NEURON's software engineering agent. "
                    "Respond ONLY with a single valid JSON object matching this exact schema (no markdown prose): "
                    '{"task_summary": "concise summary", "files": ["path/to/file.py"], '
                    '"operations": [{"file_path": "path/to/file.py", "operation_type": "create|modify|rename", '
                    '"content": "full file content", "new_path": null, "explanation": "why this change"}]}.'
                ),
            },
            {
                "role": "user",
                "content": (
                    f"User request: {prompt}\n\n"
                    f"Frameworks: {repo_map.frameworks}\n"
                    f"Context files:\n{context_block}"
                ),
            },
        ]

        response_format = {"type": "json_schema", "json_schema": CODER_JSON_SCHEMA}

        try:
            response = await self.model_router.route_and_generate(
                messages=messages,
                complexity=complexity,
                preferred_provider=preferred_provider,
                preferred_model=preferred_model,
                max_tokens=8192,
                response_format=response_format,
            )
        except ModelUnavailableError as exc:
            self._update_task(task_id, status="unavailable", error_message=str(exc))
            self._log(task_id, "agent-orion", str(exc), level="WARNING")
            self._set_agent_state(task_id, "agent-nova", "idle")
            return self.get_task(task_id)

        self._update_task(
            task_id,
            selected_provider=response.provider_name,
            selected_model=response.model_id,
        )

        # Stage D & Intelligent Repair Mechanism (max 2 bounded repair attempts)
        structured = None
        repair_attempts = 0
        current_raw = response.text
        last_error = ""
        for attempt in range(3):
            try:
                structured = parse_structured_coding_response(current_raw)
                break
            except StructuredParseError as exc:
                last_error = str(exc)
                if attempt >= 2:
                    break
                repair_attempts += 1
                self._log(
                    task_id,
                    "agent-nova",
                    f"Structured output repair attempt {repair_attempts}/2: {last_error[:160]}",
                    level="WARNING",
                )
                repair_messages = [
                    {
                        "role": "system",
                        "content": (
                            "You are a strict JSON repair assistant. Return ONLY a valid JSON object matching: "
                            '{"task_summary": "...", "files": ["..."], "operations": [{"file_path": "...", '
                            '"operation_type": "create|modify|rename", "content": "...", "new_path": null, "explanation": "..."}]}.'
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Your previous response failed validation with error: {last_error}\n\n"
                            f"Original response (truncated):\n{current_raw[:4000]}\n\n"
                            f"Original task: {prompt}\n"
                            "Return ONLY the corrected structured JSON."
                        ),
                    },
                ]
                try:
                    fallback_model = (
                        "openrouter/free"
                        if (response.provider_name == "openrouter" and attempt == 1)
                        else response.model_id
                    )
                    repaired_resp = await self.model_router.route_and_generate(
                        messages=repair_messages,
                        complexity="simple",
                        preferred_provider=response.provider_name,
                        preferred_model=fallback_model,
                        max_tokens=8192,
                        response_format=response_format,
                    )
                    response = repaired_resp
                    current_raw = repaired_resp.text
                    self._update_task(
                        task_id,
                        selected_provider=response.provider_name,
                        selected_model=response.model_id,
                    )
                except Exception as repair_exc:
                    last_error = f"{last_error}; repair failed: {repair_exc}"
                    break

        if structured is None:
            self._update_task(
                task_id,
                status="failed",
                error_message=f"Model output was not valid structured patch JSON after {repair_attempts} repair(s): {last_error}",
            )
            self._log(task_id, "agent-nova", f"Invalid model patch JSON: {last_error}", level="ERROR")
            return self.get_task(task_id)

        ops = to_patch_operations(structured)
        stages = {
            "A_instruction": "passed",
            "B_repo_analysis": "passed",
            "C_implementation_plan": "passed",
            "D_code_generation": "passed",
            "E_patch_validation": "pending",
            "F_file_modification": "pending",
            "G_code_execution": "pending",
            "H_automated_testing": "pending",
            "I_final_verification": "pending",
        }
        plan_obj = {
            "summary": structured.task_summary,
            "files": structured.files,
            "steps": [f"[{op.operation_type}] {op.file_path}: {op.explanation}" for op in structured.operations],
            "planned_patches": [
                {
                    "file_path": op.file_path,
                    "action": op.action,
                    "new_content": op.new_content,
                    "unified_diff": op.unified_diff,
                    "new_path": op.new_path,
                }
                for op in ops
            ],
            "test_command": test_command,
            "repair_attempts": repair_attempts,
            "usage": response.raw_usage,
            "latency_ms": response.latency_ms,
            "stages": stages,
        }

        # Stage E: Structured patch validation + Impact & Migration checks
        previews = []
        for op in ops:
            previews.append(self.patch_engine.preview_operation(workspace_root, op))
        impact_report = self.impact_analyzer.analyze_files(
            project_id=project_id,
            target_files=[op.file_path for op in ops],
            repo_map=repo_map,
        )
        proposed_sql = [
            (op.file_path, op.new_content or "")
            for op in ops
            if op.file_path.lower().endswith(".sql") and op.new_content
        ]
        migration_report = (
            self.migration_intel.analyze_sql_changes(repo_map=repo_map, proposed_sql=proposed_sql).to_dict()
            if proposed_sql
            else None
        )
        plan_obj["feature_plan"] = feature_plan.to_dict()
        plan_obj["impact_analysis"] = impact_report
        plan_obj["migration_analysis"] = migration_report
        plan_obj["previews"] = [
            {"file_path": p["file_path"], "action": p["action"], "unified_diff": p["unified_diff"]}
            for p in previews
        ]
        plan_obj["stages"]["E_patch_validation"] = "passed"
        self._update_task(task_id, status="awaiting_approval", plan_json=json.dumps(plan_obj))
        self._set_agent_state(task_id, "agent-nova", "done")
        self._log(
            task_id,
            "agent-nova",
            f"NOVA generated {len(ops)} validated patch(es) via {response.provider_name}/{response.model_id}.",
        )

        if auto_approve or mode == "autonomous":
            return await self.approve_and_execute(task_id, user_approved=True)
        return self.get_task(task_id)

    async def approve_and_execute(self, task_id: str, user_approved: bool = True) -> dict[str, Any]:
        """Apply planned patches, create Git checkpoint, verify, and run bounded debug loop."""
        if task_id in self._cancelled_tasks:
            self._update_task(task_id, status="cancelled")
            return self.get_task(task_id)

        task = self.get_task(task_id)
        if not task.get("project_id"):
            raise SecurityBoundaryError("Task has no approved project workspace.")

        project = self.project_manager.get_project(task["project_id"])
        workspace_root = Path(project["root_path"]).resolve()

        self.permission_manager.check_and_audit(
            action_name="modify_source_code",
            level=PermissionLevel.LEVEL_3_APPROVAL_REQUIRED,
            project_id=task["project_id"],
            user_approved=user_approved,
            actor="agent-aegis",
            details={"task_id": task_id},
        )

        self._update_task(task_id, status="executing")

        # Git checkpoint
        branch_info = self.git_engine.create_neuron_branch(workspace_root, task_id)
        ckpt = self.git_engine.create_checkpoint(workspace_root, task_id, allow_commit=False)
        self._update_task(
            task_id,
            git_branch=branch_info.get("branch"),
            git_checkpoint_sha=ckpt.get("sha"),
        )

        plan = task.get("plan") or {}
        ops = [
            FilePatchOperation(
                file_path=p["file_path"],
                action=p.get("action", "modify"),
                new_content=p.get("new_content"),
                unified_diff=p.get("unified_diff"),
                new_path=p.get("new_path"),
            )
            for p in plan.get("planned_patches", [])
        ]

        # Acquire per-file lock guard to prevent conflicting simultaneous edits
        target_keys = [f"{task['project_id']}:{op.file_path}" for op in ops]
        with self._lock_guard:
            conflict = [k for k in target_keys if k in self._active_file_locks]
            if conflict:
                raise SecurityBoundaryError(
                    f"Conflicting simultaneous modification on file(s): {', '.join(conflict)}"
                )
            self._active_file_locks.update(target_keys)

        try:
            applied = self.patch_engine.apply_patches(
                task_id=task_id,
                workspace_root=workspace_root,
                operations=ops,
            )
        finally:
            with self._lock_guard:
                for k in target_keys:
                    self._active_file_locks.discard(k)

        modified_files = [p["file_path"] for p in applied]
        self._log(task_id, "agent-nova", f"Applied {len(applied)} patch(es) to workspace.")

        # SAGE: Verification
        self._set_agent_state(task_id, "agent-sage", "active")
        report = self.verification_engine.verify_workspace(
            workspace_root=workspace_root,
            modified_files=modified_files,
            task_id=task_id,
            project_id=task["project_id"],
            test_command=plan.get("test_command"),
            user_approved=user_approved,
        )

        debug_attempts: list[dict[str, Any]] = []
        if not report.verified and report.failed:
            # ECHO: Bounded debugging loop
            self._set_agent_state(task_id, "agent-echo", "active")
            self._log(task_id, "agent-echo", "ECHO starting bounded autonomous debugging.")
            debug_res = await self.debugging_engine.debug_and_fix(
                task_id=task_id,
                project_id=task["project_id"],
                workspace_root=workspace_root,
                initial_report=report,
                modified_files=modified_files,
                test_command=plan.get("test_command"),
                user_approved=user_approved,
                preferred_provider=task.get("selected_provider"),
                preferred_model=task.get("selected_model"),
            )
            debug_attempts = [
                {
                    "attempt": a.attempt,
                    "error_signature": a.error_signature,
                    "patches_applied": a.patches_applied,
                    "resolved": a.resolved,
                    "notes": a.notes,
                }
                for a in debug_res.attempts
            ]
            self._set_agent_state(task_id, "agent-echo", "done")
            if debug_res.final_verification is not None:
                report = debug_res.final_verification

        # SAGE + AEGIS: Code Quality & Security Review
        quality_report = self.code_quality.review_files(
            workspace_root=workspace_root,
            modified_files=modified_files,
            tests_passed=len(report.failed) == 0 and any(c.category == "unit_test" and c.status == "passed" for c in report.passed),
        )
        if not quality_report.approved:
            self._log(
                task_id,
                "agent-aegis",
                f"AEGIS flagged {len(quality_report.confirmed_vulnerabilities)} confirmed vulnerability(ies).",
                level="WARNING",
            )

        self._set_agent_state(task_id, "agent-sage", "done")
        self._set_agent_state(task_id, "agent-orion", "done")

        if not quality_report.approved:
            final_status = "failed"
        else:
            final_status = "completed" if report.verified else ("failed" if report.failed else "completed_unverified")

        ver_dict = report.to_dict()
        ver_dict["code_review"] = quality_report.to_dict()
        ver_dict["debug_history"] = debug_attempts

        self._update_task(
            task_id,
            status=final_status,
            verification_json=json.dumps(ver_dict),
            result_summary=plan.get("summary", "Task finished."),
        )
        if self.project_intelligence is not None:
            try:
                self.project_intelligence.record_coding_outcome(
                    project_id=task["project_id"],
                    task_id=task_id,
                    prompt=task["prompt"],
                    status=final_status,
                    modified_files=modified_files,
                    error_message=task.get("error_message"),
                )
            except Exception:
                pass
        self._log(
            task_id,
            "agent-sage",
            f"Verification finished with status '{final_status}' (passed={len(report.passed)}, failed={len(report.failed)}, review_approved={quality_report.approved}).",
        )
        return self.get_task(task_id)

    def cancel_task(self, task_id: str) -> dict[str, Any]:
        self._cancelled_tasks.add(task_id)
        self._update_task(task_id, status="cancelled")
        self._log(task_id, "agent-orion", "Task cancelled by user.")
        return self.get_task(task_id)

    def rollback_task(self, task_id: str) -> dict[str, Any]:
        task = self.get_task(task_id)
        if not task.get("project_id"):
            raise ResourceNotFoundError("Task has no associated project.")
        project = self.project_manager.get_project(task["project_id"])
        workspace_root = Path(project["root_path"]).resolve()
        reverted = self.patch_engine.rollback_task_patches(task_id, workspace_root)
        self._update_task(task_id, status="rolled_back")
        self._log(task_id, "agent-aegis", f"Rolled back {len(reverted)} file(s).")
        return {"task_id": task_id, "status": "rolled_back", "reverted_files": reverted}
