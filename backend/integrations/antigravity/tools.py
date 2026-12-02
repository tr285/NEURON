"""All 17 NEURON MCP tool implementations backed by existing Phase 1-4 services."""

from __future__ import annotations

import json
import time
import uuid
from typing import Any

from backend.integrations.antigravity.context_adapter import NeuronServiceContainer
from backend.integrations.antigravity.errors import MCPBridgeError
from backend.integrations.antigravity.permissions import MCPPermissionGuard


class NeuronMCPToolbox:
    """Executes NEURON MCP tools with strict authorization, sanitization, and telemetry."""

    def __init__(self, services: NeuronServiceContainer) -> None:
        self.services = services
        self.guard = MCPPermissionGuard(services.project_manager)

    def _record_tool_call(
        self,
        tool_name: str,
        duration_ms: float,
        project_id: str | None = None,
        status: str = "ok",
    ) -> None:
        try:
            with self.services.db_manager.transaction() as conn:
                conn.execute(
                    """
                    INSERT INTO activity_events (id, project_id, event_type, actor, summary, payload_json)
                    VALUES (?, ?, 'mcp_tool_called', 'antigravity_mcp', ?, ?);
                    """,
                    (
                        str(uuid.uuid4()),
                        project_id,
                        f"MCP tool {tool_name} ({status}, {duration_ms:.1f} ms)",
                        json.dumps({"tool": tool_name, "duration_ms": round(duration_ms, 2), "status": status}),
                    ),
                )
        except Exception:
            pass

    def _run(self, tool_name: str, project_id: str | None, fn) -> dict[str, Any]:
        t0 = time.perf_counter()
        try:
            res = fn()
            sanitized = self.guard.sanitize_payload(res)
            self._record_tool_call(tool_name, (time.perf_counter() - t0) * 1000, project_id=project_id, status="ok")
            return sanitized
        except MCPBridgeError as exc:
            self._record_tool_call(tool_name, (time.perf_counter() - t0) * 1000, project_id=project_id, status=exc.code)
            return exc.to_dict()
        except Exception as exc:
            self._record_tool_call(tool_name, (time.perf_counter() - t0) * 1000, project_id=project_id, status="error")
            return MCPBridgeError("TOOL_EXECUTION_ERROR", str(exc)).to_dict()

    # --- Project Intelligence ---

    def neuron_list_projects(self) -> dict[str, Any]:
        return self._run(
            "neuron_list_projects",
            None,
            lambda: {"projects": self.services.project_manager.list_projects()},
        )

    def neuron_get_project_overview(self, project_id: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            proj = self.guard.ensure_project_authorized(project_id)
            summaries = self.services.memory_engine.list_memories(
                project_id=project_id, category="project", lifecycle_status="active", limit=1
            )
            return {
                "project": proj,
                "architecture_summary": summaries[0]["content"] if summaries else proj.get("description", ""),
                "technology_stack": list(proj.get("languages", {}).keys()),
                "indexing_freshness": proj.get("last_indexed_at") or "never_indexed",
                "known_limitations": [
                    "Reflects indexed files inside approved directory boundary only."
                ],
            }

        return self._run("neuron_get_project_overview", project_id, _exec)

    def neuron_get_project_architecture(self, project_id: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            proj = self.guard.ensure_project_authorized(project_id)
            with self.services.db_manager.connection() as conn:
                deps = [
                    dict(r)
                    for r in conn.execute(
                        "SELECT module_name, COUNT(*) AS refs FROM file_imports WHERE project_id = ? GROUP BY module_name ORDER BY refs DESC LIMIT 30;",
                        (project_id,),
                    ).fetchall()
                ]
            decisions = self.services.retrieval_engine.get_decisions(project_id)[:10]
            return {
                "project_id": project_id,
                "name": proj["name"],
                "languages": proj.get("languages", {}),
                "symbol_count": proj.get("symbol_count", 0),
                "top_dependencies": deps,
                "recent_decisions": decisions,
            }

        return self._run("neuron_get_project_architecture", project_id, _exec)

    # --- File Intelligence ---

    def neuron_search_files(
        self,
        query: str,
        project_id: str | None = None,
        limit: int = 20,
    ) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            q = self.guard.validate_query_text(query, "query")
            if project_id:
                self.guard.ensure_project_authorized(project_id)
            hits = self.services.indexing_pipeline.search_files(
                q, project_id=project_id, limit=min(max(1, limit), 50)
            )
            return {"query": q, "count": len(hits), "files": hits}

        return self._run("neuron_search_files", project_id, _exec)

    def neuron_get_file_summary(self, file_id: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            fid = self.guard.validate_query_text(file_id, "file_id")
            details = self.services.indexing_pipeline.get_file_details(fid)
            self.guard.ensure_project_authorized(details["project_id"])
            return details

        return self._run("neuron_get_file_summary", None, _exec)

    def neuron_get_related_files(self, project_id: str, symbol_or_module: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            self.guard.ensure_project_authorized(project_id)
            term = self.guard.validate_query_text(symbol_or_module, "symbol_or_module")
            files = self.services.retrieval_engine.get_related_files(project_id, term)
            return {"project_id": project_id, "term": term, "related_files": files}

        return self._run("neuron_get_related_files", project_id, _exec)

    def neuron_get_code_symbols(
        self,
        query: str,
        project_id: str | None = None,
        limit: int = 30,
    ) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            q = self.guard.validate_query_text(query, "query")
            if project_id:
                self.guard.ensure_project_authorized(project_id)
            like = f"%{q.lower()}%"
            with self.services.db_manager.connection() as conn:
                if project_id:
                    rows = conn.execute(
                        """
                        SELECT cs.name, cs.qualified_name, cs.symbol_type, cs.signature,
                               cs.start_line, cs.end_line, f.relative_path, cs.project_id
                        FROM code_symbols cs
                        JOIN files f ON f.id = cs.file_id
                        WHERE cs.project_id = ?
                          AND (LOWER(cs.name) LIKE ? OR LOWER(cs.qualified_name) LIKE ?)
                        LIMIT ?;
                        """,
                        (project_id, like, like, min(max(1, limit), 100)),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        """
                        SELECT cs.name, cs.qualified_name, cs.symbol_type, cs.signature,
                               cs.start_line, cs.end_line, f.relative_path, cs.project_id
                        FROM code_symbols cs
                        JOIN files f ON f.id = cs.file_id
                        WHERE LOWER(cs.name) LIKE ? OR LOWER(cs.qualified_name) LIKE ?
                        LIMIT ?;
                        """,
                        (like, like, min(max(1, limit), 100)),
                    ).fetchall()
            return {"query": q, "symbols": [dict(r) for r in rows]}

        return self._run("neuron_get_code_symbols", project_id, _exec)

    # --- Memory Intelligence ---

    def neuron_search_memory(
        self,
        query: str,
        project_id: str | None = None,
        category: str | None = None,
        limit: int = 20,
    ) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            q = self.guard.validate_query_text(query, "query")
            if project_id:
                self.guard.ensure_project_authorized(project_id)
            hits = self.services.retrieval_engine.search_memory(
                query=q, project_id=project_id, category=category, limit=min(max(1, limit), 50)
            )
            return {"query": q, "count": len(hits), "memories": hits}

        return self._run("neuron_search_memory", project_id, _exec)

    def neuron_get_recent_decisions(self, project_id: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            self.guard.ensure_project_authorized(project_id)
            return {"project_id": project_id, "decisions": self.services.retrieval_engine.get_decisions(project_id)}

        return self._run("neuron_get_recent_decisions", project_id, _exec)

    def neuron_get_known_issues(self, project_id: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            self.guard.ensure_project_authorized(project_id)
            return {"project_id": project_id, "issues": self.services.retrieval_engine.get_known_errors(project_id)}

        return self._run("neuron_get_known_issues", project_id, _exec)

    def neuron_get_verified_solutions(self, project_id: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            self.guard.ensure_project_authorized(project_id)
            return {
                "project_id": project_id,
                "verified_solutions": self.services.retrieval_engine.get_verified_solutions(project_id),
            }

        return self._run("neuron_get_verified_solutions", project_id, _exec)

    def neuron_get_knowledge_graph(
        self,
        project_id: str | None = None,
        entity_type: str | None = None,
        limit: int = 80,
    ) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            if project_id:
                self.guard.ensure_project_authorized(project_id)
            nodes = self.services.graph_engine.list_nodes(
                project_id=project_id, entity_type=entity_type, limit=min(max(1, limit), 200)
            )
            node_ids = {n["id"] for n in nodes}
            edges = [
                e
                for e in self.services.graph_engine.list_edges(project_id=project_id, limit=300)
                if e["source_entity_id"] in node_ids and e["target_entity_id"] in node_ids
            ]
            return {"nodes": nodes, "edges": edges}

        return self._run("neuron_get_knowledge_graph", project_id, _exec)

    # --- Cognitive Intelligence ---

    def neuron_prepare_task_context(
        self,
        task_description: str,
        project_id: str | None = None,
        context_budget: int = 4000,
        include_decisions: bool = True,
        include_issues: bool = True,
        include_dependencies: bool = True,
    ) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            task = self.guard.validate_query_text(task_description, "task_description")
            if project_id:
                self.guard.ensure_project_authorized(project_id)
            pkg = self.services.cognitive_engine.prepare_task_context(
                task=task,
                project_id=project_id,
                context_budget=min(max(256, context_budget), 32000),
            )
            return {
                "package_id": pkg["package_id"],
                "project_id": pkg["project_id"],
                "task_description": pkg["task"],
                "classified_intent": pkg["intent"],
                "project_summary": pkg["project_summary"],
                "relevant_files": pkg["relevant_files"],
                "relevant_symbols": pkg["relevant_symbols"],
                "memories": pkg["relevant_memories"],
                "decisions": pkg["decisions"] if include_decisions else [],
                "known_issues": pkg["known_issues"] if include_issues else [],
                "verified_solutions": pkg["verified_solutions"] if include_issues else [],
                "dependencies": pkg["dependencies"] if include_dependencies else [],
                "source_references": pkg["source_references"],
                "estimated_token_count": pkg["estimated_token_count"],
                "context_budget": pkg["context_budget"],
                "freshness_status": pkg["freshness_status"],
                "warnings": pkg.get("missing_information", []),
            }

        return self._run("neuron_prepare_task_context", project_id, _exec)

    def neuron_get_context_package(self, package_id: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            pid = self.guard.validate_query_text(package_id, "package_id")
            return self.services.cognitive_engine.get_context_package(pid)

        return self._run("neuron_get_context_package", None, _exec)

    def neuron_generate_report(
        self,
        project_id: str,
        report_type: str = "project_overview",
    ) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            self.guard.ensure_project_authorized(project_id)
            return self.services.report_generator.generate_report(
                project_id=project_id,
                report_type=report_type,
                export_format="markdown",
            )

        return self._run("neuron_generate_report", project_id, _exec)

    def neuron_get_indexing_status(self, project_id: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            proj = self.guard.ensure_project_authorized(project_id)
            jobs = self.services.indexing_pipeline.list_project_jobs(project_id)
            errors = self.services.indexing_pipeline.list_project_errors(project_id)
            return {
                "project_id": project_id,
                "status": proj["status"],
                "file_count": proj["file_count"],
                "last_indexed_at": proj["last_indexed_at"],
                "latest_job": jobs[0] if jobs else None,
                "error_count": len(errors),
            }

        return self._run("neuron_get_indexing_status", project_id, _exec)

    def neuron_get_system_status(self) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            db = self.services.db_manager
            mig = self.services.migration_runner.get_status()
            snap = self.services.resource_monitor.snapshot(db.get_database_size_bytes())
            return {
                "service": self.services.settings.app_name,
                "version": self.services.settings.app_version,
                "offline_mode": self.services.settings.offline_mode,
                "database": {
                    "journal_mode": db.get_journal_mode(),
                    "integrity_ok": db.check_integrity(),
                    "schema_version": mig.current_version,
                    "size_bytes": db.get_database_size_bytes(),
                },
                "resources": {
                    "cpu_percent": snap.cpu_percent,
                    "memory_percent": snap.memory_percent,
                    "process_memory_mb": snap.process_memory_mb,
                },
            }

        return self._run("neuron_get_system_status", None, _exec)

    # --- Phase 7: Autonomous Project Intelligence ---

    def neuron_get_project_insights(self, project_id: str, status: str | None = None) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            self.guard.ensure_project_authorized(project_id)
            items = self.services.insight_engine.list_insights(project_id, status=status)
            return {"project_id": project_id, "count": len(items), "insights": items}

        return self._run("neuron_get_project_insights", project_id, _exec)

    def neuron_get_project_health(self, project_id: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            self.guard.ensure_project_authorized(project_id)
            return self.services.health_engine.compute_health(project_id)

        return self._run("neuron_get_project_health", project_id, _exec)

    def neuron_get_recent_changes(self, project_id: str, limit: int = 30) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            self.guard.ensure_project_authorized(project_id)
            changes = self.services.monitor_engine.list_recent_changes(project_id, limit=min(max(1, limit), 100))
            return {"project_id": project_id, "count": len(changes), "changes": changes}

        return self._run("neuron_get_recent_changes", project_id, _exec)

    def neuron_get_change_impact(self, project_id: str, file_path: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            self.guard.ensure_project_authorized(project_id)
            fp = self.guard.validate_query_text(file_path, "file_path")
            return self.services.impact_engine.analyze_change(project_id, "inspected", fp)

        return self._run("neuron_get_change_impact", project_id, _exec)

    def neuron_get_stale_knowledge(self, project_id: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            self.guard.ensure_project_authorized(project_id)
            outdated = self.services.memory_engine.list_memories(
                project_id=project_id, lifecycle_status="outdated", limit=50
            )
            return {"project_id": project_id, "count": len(outdated), "stale_memories": outdated}

        return self._run("neuron_get_stale_knowledge", project_id, _exec)

    def neuron_get_recommended_actions(self, project_id: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            self.guard.ensure_project_authorized(project_id)
            insights = self.services.insight_engine.list_insights(project_id, status="open")
            actions = [
                {
                    "insight_id": i["id"],
                    "severity": i["severity"],
                    "category": i["category"],
                    "suggested_action": i["suggested_action"],
                }
                for i in insights
                if i.get("suggested_action")
            ]
            return {"project_id": project_id, "recommendations": actions}

        return self._run("neuron_get_recommended_actions", project_id, _exec)

    def neuron_run_knowledge_maintenance(self, project_id: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            self.guard.ensure_project_authorized(project_id)
            return self.services.scheduler.run_maintenance_sync(project_id, trigger_source="antigravity_mcp")

        return self._run("neuron_run_knowledge_maintenance", project_id, _exec)

    def neuron_get_monitoring_status(self, project_id: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            self.guard.ensure_project_authorized(project_id)
            return self.services.monitor_engine.get_or_create_config(project_id)

        return self._run("neuron_get_monitoring_status", project_id, _exec)

    # --- Phase 8: Living Neural World ---

    def neuron_get_world_state(self) -> dict[str, Any]:
        return self._run("neuron_get_world_state", None, lambda: self.services.world_engine.get_world_state())

    def neuron_list_agents(self) -> dict[str, Any]:
        return self._run("neuron_list_agents", None, lambda: {"agents": self.services.world_engine.list_agents()})

    def neuron_get_agent_details(self, agent_id: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            aid = self.guard.validate_query_text(agent_id, "agent_id")
            return self.services.world_engine.get_agent(aid)

        return self._run("neuron_get_agent_details", None, _exec)

    def neuron_get_agent_tasks(self, limit: int = 20) -> dict[str, Any]:
        return self._run(
            "neuron_get_agent_tasks",
            None,
            lambda: {"tasks": self.services.world_engine.list_tasks(limit=min(max(1, limit), 50))},
        )

    def neuron_assign_agent_task(self, objective: str, project_id: str | None = None) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            obj = self.guard.validate_query_text(objective, "objective")
            if project_id:
                self.guard.ensure_project_authorized(project_id)
            return self.services.world_engine.assign_task(objective=obj, project_id=project_id, sync=True)

        return self._run("neuron_assign_agent_task", project_id, _exec)

    def neuron_get_agent_conversations(self, task_id: str | None = None, limit: int = 30) -> dict[str, Any]:
        return self._run(
            "neuron_get_agent_conversations",
            None,
            lambda: {"messages": self.services.world_engine.list_messages(task_id=task_id, limit=min(max(1, limit), 100))},
        )

    def neuron_get_world_activity(self, limit: int = 30) -> dict[str, Any]:
        return self._run(
            "neuron_get_world_activity",
            None,
            lambda: {"events": self.services.world_engine.list_events(limit=min(max(1, limit), 100))},
        )

    def neuron_get_neural_activity(self) -> dict[str, Any]:
        return self._run("neuron_get_neural_activity", None, lambda: self.services.world_engine.get_neural_activity())

    def neuron_get_world_health(self) -> dict[str, Any]:
        return self._run("neuron_get_world_health", None, lambda: self.services.world_engine.get_world_health())

    # --- Phase 9: Collective Intelligence MCP Tools ---

    def neuron_create_objective(
        self,
        objective_text: str,
        project_id: str | None = None,
        execution_mode: str = "supervised",
        auto_start: bool = True,
    ) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            text = self.guard.validate_query_text(objective_text, "objective_text")
            if project_id:
                self.guard.ensure_project_authorized(project_id)
            return self.services.collective_engine.create_objective(
                objective_text=text,
                project_id=project_id,
                execution_mode=execution_mode,
                auto_start=auto_start,
            )

        return self._run("neuron_create_objective", project_id, _exec)

    def neuron_get_objective_status(self, objective_id: str) -> dict[str, Any]:
        return self._run(
            "neuron_get_objective_status",
            None,
            lambda: {"objective": self.services.collective_engine.get_objective(objective_id)},
        )

    def neuron_get_execution_plan(self, objective_id: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            detail = self.services.collective_engine.get_objective_detail(objective_id)
            return {"plan": detail["plan"], "tasks": detail["tasks"]}

        return self._run("neuron_get_execution_plan", None, _exec)

    def neuron_get_agent_capabilities(self, agent_id: str | None = None) -> dict[str, Any]:
        return self._run(
            "neuron_get_agent_capabilities",
            None,
            lambda: {"capabilities": self.services.collective_engine.capabilities.list_capabilities(agent_id=agent_id)},
        )

    def neuron_get_shared_workspace(self, objective_id: str | None = None, project_id: str | None = None) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            if project_id:
                self.guard.ensure_project_authorized(project_id)
            return {
                "findings": self.services.collective_engine.workspace.list_findings(
                    objective_id=objective_id, project_id=project_id
                )
            }

        return self._run("neuron_get_shared_workspace", project_id, _exec)

    def neuron_get_agent_memory(self, agent_id: str, project_id: str | None = None) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            if project_id:
                self.guard.ensure_project_authorized(project_id)
            return {
                "memories": self.services.collective_engine.agent_memory.list_agent_memories(
                    agent_id=agent_id, project_id=project_id
                )
            }

        return self._run("neuron_get_agent_memory", project_id, _exec)

    def neuron_get_collaboration_history(self, objective_id: str) -> dict[str, Any]:
        return self._run(
            "neuron_get_collaboration_history",
            None,
            lambda: {"messages": self.services.collective_engine.get_objective_detail(objective_id)["messages"]},
        )

    def neuron_get_conflicts(self, objective_id: str) -> dict[str, Any]:
        return self._run(
            "neuron_get_conflicts",
            None,
            lambda: {"conflicts": self.services.collective_engine.reasoning.list_conflicts(objective_id)},
        )

    def neuron_get_review_results(self, objective_id: str) -> dict[str, Any]:
        return self._run(
            "neuron_get_review_results",
            None,
            lambda: {"reviews": self.services.collective_engine.reasoning.list_reviews(objective_id)},
        )

    def neuron_get_pending_approvals(self, objective_id: str | None = None) -> dict[str, Any]:
        return self._run(
            "neuron_get_pending_approvals",
            None,
            lambda: {"approvals": self.services.collective_engine.list_pending_approvals(objective_id=objective_id)},
        )

    def neuron_get_collective_report(self, objective_id: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            detail = self.services.collective_engine.get_objective_detail(objective_id)
            return {
                "objective": detail["objective"],
                "final_report": detail["objective"].get("final_report", {}),
                "reviews": detail["reviews"],
            }

        return self._run("neuron_get_collective_report", None, _exec)

    # --- Phase 10 Independent Coding & Provider Usage ---

    async def neuron_submit_agent_task(
        self,
        project_id: str,
        prompt: str,
        mode: str = "controlled",
        preferred_provider: str | None = None,
        preferred_model: str | None = None,
        test_command: str | None = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        try:
            self.guard.ensure_project_authorized(project_id)
            clean_prompt = self.guard.validate_query_text(prompt, "prompt")[:12000]
            task = await self.services.coding_engine.start_task(
                project_id=project_id,
                prompt=clean_prompt,
                mode=mode if mode in ("controlled", "autonomous") else "controlled",
                preferred_provider=preferred_provider,
                preferred_model=preferred_model,
                test_command=test_command,
                auto_approve=False,
            )
            sanitized = self.guard.sanitize_payload(
                {"task": task, "antigravity_ai_invoked": False, "antigravity_credits_used": 0}
            )
            self._record_tool_call("neuron_submit_agent_task", (time.perf_counter() - t0) * 1000, project_id=project_id, status="ok")
            return sanitized
        except MCPBridgeError as exc:
            self._record_tool_call("neuron_submit_agent_task", (time.perf_counter() - t0) * 1000, project_id=project_id, status=exc.code)
            return exc.to_dict()
        except Exception as exc:
            self._record_tool_call("neuron_submit_agent_task", (time.perf_counter() - t0) * 1000, project_id=project_id, status="error")
            return MCPBridgeError("TOOL_EXECUTION_ERROR", str(exc)).to_dict()

    def neuron_get_agent_task_status(self, task_id: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            task = self.services.coding_engine.get_task(task_id)
            logs = self.services.coding_engine.get_task_logs(task_id)
            return {"task": task, "logs": logs[-25:], "antigravity_ai_invoked": False}

        return self._run("neuron_get_agent_task_status", None, _exec)

    def neuron_review_task_changes(self, task_id: str) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            task = self.services.coding_engine.get_task(task_id)
            patches = self.services.patch_engine.list_task_patches(task_id)
            previews = (task.get("plan") or {}).get("previews", [])
            return {
                "task_id": task_id,
                "status": task.get("status"),
                "git_branch": task.get("git_branch"),
                "git_checkpoint_sha": task.get("git_checkpoint_sha"),
                "applied_patches": patches,
                "planned_previews": previews,
                "verification": task.get("verification", {}),
            }

        return self._run("neuron_review_task_changes", None, _exec)

    def neuron_get_provider_usage(self) -> dict[str, Any]:
        def _exec() -> dict[str, Any]:
            providers = self.services.online_registry.list_providers()
            tasks = self.services.coding_engine.list_tasks(limit=100)
            prompt_tokens = 0
            completion_tokens = 0
            total_cost = 0.0
            by_provider: dict[str, int] = {}
            for t in tasks:
                prov = t.get("selected_provider")
                if prov:
                    by_provider[prov] = by_provider.get(prov, 0) + 1
                plan = t.get("plan") or {}
                usage = plan.get("usage") or {}
                prompt_tokens += int(usage.get("prompt_tokens") or usage.get("promptTokenCount") or 0)
                completion_tokens += int(usage.get("completion_tokens") or usage.get("candidatesTokenCount") or 0)
                total_cost += float(plan.get("cost_usd") or 0.0)
            return {
                "providers": providers,
                "tasks_executed": len(tasks),
                "tasks_by_provider": by_provider,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
                "estimated_cost_usd": round(total_cost, 6),
                "antigravity_ai_invoked": False,
                "antigravity_credits_used": 0,
                "antigravity_endpoints_configured": 0,
            }

        return self._run("neuron_get_provider_usage", None, _exec)
