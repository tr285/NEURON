"""Phase 9: Autonomous Multi-Agent Collective Intelligence & Orchestration Engine."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import threading
import time
import uuid
from typing import Any

from backend.cognitive.engine import CognitiveIntelligenceEngine
from backend.collective.capabilities import AgentCapabilityRegistry
from backend.collective.memory import AgentMemoryService
from backend.collective.planner import ObjectivePlanner
from backend.collective.reasoning import ConflictAndReviewEngine
from backend.collective.workspace import SharedWorkspaceService
from backend.core.events import EventBus
from backend.core.exceptions import ResourceNotFoundError, SecurityBoundaryError
from backend.graph.service import KnowledgeGraphEngine
from backend.indexing.pipeline import IndexingPipeline
from backend.indexing.projects import ProjectManager
from backend.memory.service import MemoryEngine
from backend.reports.generator import TechnicalReportGenerator
from backend.search.retrieval import HybridRetrievalEngine
from backend.security.autonomous import AutonomousPermissionManager, PermissionLevel
from database.connection import DatabaseManager

AGENT_DISTRICTS: dict[str, str] = {
    "agent-orion": "agent_control_center",
    "agent-atlas": "research_district",
    "agent-nova": "development_district",
    "agent-echo": "analysis_district",
    "agent-sage": "memory_library",
    "agent-aegis": "report_center",
}


class CollectiveIntelligenceEngine:
    """Event-driven DAG orchestrator for NEURON's 6 collaborative digital human agents."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        project_manager: ProjectManager,
        indexing_pipeline: IndexingPipeline,
        memory_engine: MemoryEngine,
        graph_engine: KnowledgeGraphEngine,
        retrieval_engine: HybridRetrievalEngine,
        cognitive_engine: CognitiveIntelligenceEngine,
        report_generator: TechnicalReportGenerator,
        permission_manager: AutonomousPermissionManager,
        event_bus: EventBus | None = None,
    ) -> None:
        self.db_manager = db_manager
        self.project_manager = project_manager
        self.indexing_pipeline = indexing_pipeline
        self.memory_engine = memory_engine
        self.graph_engine = graph_engine
        self.retrieval_engine = retrieval_engine
        self.cognitive_engine = cognitive_engine
        self.report_generator = report_generator
        self.permission_manager = permission_manager
        self.event_bus = event_bus

        self.capabilities = AgentCapabilityRegistry(db_manager)
        self.workspace = SharedWorkspaceService(db_manager)
        self.agent_memory = AgentMemoryService(db_manager, memory_engine)
        self.reasoning = ConflictAndReviewEngine(db_manager, self.workspace)
        self.planner = ObjectivePlanner(db_manager, self.capabilities)

        self._lock = threading.Lock()
        self._paused_objectives: set[str] = set()
        self._cancelled_objectives: set[str] = set()
        self.recover_interrupted_objectives()

    def recover_interrupted_objectives(self) -> int:
        """Safely recover objectives/tasks left in Running state across restarts."""
        with self.db_manager.transaction() as conn:
            cur = conn.execute(
                """
                UPDATE agent_objectives
                SET status = 'paused', updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE status IN ('running', 'planning');
                """
            )
            conn.execute(
                """
                UPDATE agent_plan_tasks
                SET status = 'Planned'
                WHERE status = 'Running';
                """
            )
            return int(cur.rowcount or 0)

    def _emit(
        self,
        event_type: str,
        summary: str,
        objective_id: str | None = None,
        project_id: str | None = None,
        agent_id: str | None = None,
        region: str = "neural_core",
        payload: dict[str, Any] | None = None,
    ) -> None:
        data = dict(payload or {})
        if objective_id:
            data["objective_id"] = objective_id
        data["summary"] = summary
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO world_events (id, event_type, agent_id, task_id, project_id, region, summary, payload_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    f"wev-{uuid.uuid4().hex[:12]}",
                    event_type,
                    agent_id,
                    objective_id,
                    project_id,
                    region,
                    summary,
                    json.dumps(data),
                ),
            )
        if self.event_bus:
            self.event_bus.emit(
                event_type=event_type,
                project_id=project_id,
                source_entity=agent_id or "collective_engine",
                target_entity=region,
                metadata=data,
            )

    def _move_agent(
        self,
        agent_id: str,
        location_id: str,
        state: str,
        status_message: str,
        objective_id: str | None = None,
        project_id: str | None = None,
    ) -> None:
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE world_agents
                SET current_location_id = ?, state = ?, status_message = ?,
                    current_task_id = ?, project_id = ?,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (location_id, state, status_message, objective_id, project_id, agent_id),
            )
            conn.execute(
                """
                INSERT INTO workstation_sessions (
                    agent_id, current_objective_id, active_operation, status, updated_at
                )
                VALUES (?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                ON CONFLICT(agent_id) DO UPDATE SET
                    current_objective_id = excluded.current_objective_id,
                    active_operation = excluded.active_operation,
                    status = excluded.status,
                    updated_at = excluded.updated_at;
                """,
                (agent_id, objective_id, status_message, state),
            )
        self._emit(
            "agent_state_changed",
            f"{agent_id} -> {state} @ {location_id}: {status_message}",
            objective_id=objective_id,
            project_id=project_id,
            agent_id=agent_id,
            region=location_id,
            payload={"state": state, "location_id": location_id},
        )

    def _ensure_conversation(self, objective_id: str, project_id: str | None, title: str) -> str:
        conv_id = f"conv-{objective_id}"
        with self.db_manager.transaction() as conn:
            existing = conn.execute(
                "SELECT id FROM world_conversations WHERE id = ?;", (conv_id,)
            ).fetchone()
            if not existing:
                conn.execute(
                    """
                    INSERT INTO world_conversations (id, task_id, project_id, title, conversation_type)
                    VALUES (?, NULL, ?, ?, 'meeting');
                    """,
                    (conv_id, project_id, title[:140]),
                )
        return conv_id

    def _post_message(
        self,
        conversation_id: str,
        objective_id: str,
        sender_id: str,
        receiver_id: str | None,
        content: str,
        message_type: str = "coordination",
        evidence_refs: list[dict[str, Any]] | None = None,
        project_id: str | None = None,
    ) -> str:
        msg_id = f"msg-{uuid.uuid4().hex[:12]}"
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO world_messages (
                    id, conversation_id, task_id, sender_id, receiver_id,
                    message_content, message_type, delivery_status, processing_status, evidence_refs_json
                )
                VALUES (?, ?, NULL, ?, ?, ?, ?, 'delivered', 'processed', ?);
                """,
                (
                    msg_id,
                    conversation_id,
                    sender_id,
                    receiver_id,
                    content,
                    message_type,
                    json.dumps(evidence_refs or []),
                ),
            )
        self._emit(
            "agent_message_sent",
            f"{sender_id} -> {receiver_id or 'all'}: {content[:90]}",
            objective_id=objective_id,
            project_id=project_id,
            agent_id=sender_id,
            region="collaboration_center",
            payload={"message_id": msg_id, "receiver_id": receiver_id, "message_type": message_type},
        )
        return msg_id

    def _resolve_project_id(self, project_id: str | None, objective_text: str) -> str | None:
        if project_id:
            self.project_manager.get_project(project_id)
            return project_id
        projects = self.project_manager.list_projects()
        if not projects:
            return None
        lower = objective_text.lower()
        for p in projects:
            if p["name"].lower() in lower or p["slug"].lower() in lower:
                return p["id"]
        return projects[0]["id"]

    def create_objective(
        self,
        objective_text: str,
        project_id: str | None = None,
        execution_mode: str = "supervised",
        priority: str = "normal",
        permission_level: int = 2,
        selected_agents: list[str] | None = None,
        auto_start: bool = False,
    ) -> dict[str, Any]:
        resolved_project_id = self._resolve_project_id(project_id, objective_text)
        objective_id = f"obj-{uuid.uuid4().hex[:12]}"
        agents_list = selected_agents or [
            "agent-orion",
            "agent-atlas",
            "agent-nova",
            "agent-echo",
            "agent-sage",
            "agent-aegis",
        ]

        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO agent_objectives (
                    id, project_id, objective_text, execution_mode, priority,
                    permission_level, selected_agents_json, status, progress
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 'planning', 5);
                """,
                (
                    objective_id,
                    resolved_project_id,
                    objective_text,
                    execution_mode,
                    priority,
                    int(permission_level),
                    json.dumps(agents_list),
                ),
            )

        self._move_agent(
            "agent-orion",
            "agent_control_center",
            "Thinking",
            "Decomposing objective into execution DAG",
            objective_id=objective_id,
            project_id=resolved_project_id,
        )
        plan = self.planner.create_plan(
            objective_id=objective_id,
            objective_text=objective_text,
            project_id=resolved_project_id,
            execution_mode=execution_mode,
            allowed_agents=agents_list,
        )
        conv_id = self._ensure_conversation(objective_id, resolved_project_id, f"Director Objective: {objective_text}")
        self._post_message(
            conv_id,
            objective_id,
            "agent-orion",
            None,
            f"Objective received: '{objective_text}'. Created {len(plan['tasks'])}-task dependency plan ({execution_mode}).",
            message_type="plan",
            project_id=resolved_project_id,
        )
        self._emit(
            "objective_planned",
            f"ORION created {len(plan['tasks'])}-task plan for objective {objective_id}",
            objective_id=objective_id,
            project_id=resolved_project_id,
            agent_id="agent-orion",
            region="agent_control_center",
        )

        if auto_start:
            return self.start_objective(objective_id)
        return self.get_objective_detail(objective_id)

    def _update_objective(
        self,
        objective_id: str,
        status: str | None = None,
        progress: int | None = None,
        final_report: dict[str, Any] | None = None,
        metrics: dict[str, Any] | None = None,
        started: bool = False,
        completed: bool = False,
    ) -> None:
        sets: list[str] = ["updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')"]
        params: list[Any] = []
        if status is not None:
            sets.append("status = ?")
            params.append(status)
        if progress is not None:
            sets.append("progress = ?")
            params.append(max(0, min(100, int(progress))))
        if final_report is not None:
            sets.append("final_report_json = ?")
            params.append(json.dumps(final_report))
        if metrics is not None:
            sets.append("metrics_json = ?")
            params.append(json.dumps(metrics))
        if started:
            sets.append("started_at = COALESCE(started_at, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))")
        if completed:
            sets.append("completed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')")
        params.append(objective_id)
        with self.db_manager.transaction() as conn:
            conn.execute(
                f"UPDATE agent_objectives SET {', '.join(sets)} WHERE id = ?;",
                tuple(params),
            )

    def _set_task_status(
        self,
        task_id: str,
        status: str,
        actual_result: dict[str, Any] | None = None,
        error_details: str | None = None,
        started: bool = False,
        completed: bool = False,
    ) -> None:
        sets: list[str] = ["status = ?"]
        params: list[Any] = [status]
        if actual_result is not None:
            sets.append("actual_result_json = ?")
            params.append(json.dumps(actual_result))
        if error_details is not None:
            sets.append("error_details = ?")
            params.append(error_details)
        if started:
            sets.append("started_at = COALESCE(started_at, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))")
        if completed:
            sets.append("completed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')")
        params.append(task_id)
        with self.db_manager.transaction() as conn:
            conn.execute(
                f"UPDATE agent_plan_tasks SET {', '.join(sets)} WHERE id = ?;",
                tuple(params),
            )

    def _execute_single_task(
        self,
        objective: dict[str, Any],
        task: dict[str, Any],
        conv_id: str,
    ) -> dict[str, Any]:
        objective_id = objective["id"]
        project_id = objective["project_id"]
        agent_id = task["assigned_agent_id"]
        cap = task["required_capability"]
        req_perm = int(task["required_permission_level"])
        district = AGENT_DISTRICTS.get(agent_id, "neural_core")

        # Permission & Approval Gate
        if req_perm >= 3:
            if objective["execution_mode"] == "autonomous_readonly" or int(objective["permission_level"]) < 3:
                self._set_task_status(
                    task["id"],
                    "Blocked",
                    actual_result={"blocked_reason": "Autonomous Read-Only mode forbids Level 3+ write/execution actions."},
                    error_details="Blocked by read-only permission policy",
                )
                self.workspace.publish_finding(
                    objective_id=objective_id,
                    agent_id=agent_id,
                    finding_type="question",
                    title="Blocked Level 3 Operation",
                    content="Requested modification/execution skipped under read-only permission boundary.",
                    project_id=project_id,
                    task_id=task["id"],
                    verification_status="open_question",
                    evidence_refs=[{"type": "policy", "level": 3}],
                    confidence=0.9,
                )
                return {"status": "Blocked", "cache_hit": False}

            # Check if an approved approval request already exists for this task
            with self.db_manager.connection() as conn:
                existing_app = conn.execute(
                    "SELECT * FROM agent_approval_requests WHERE task_id = ? ORDER BY created_at DESC LIMIT 1;",
                    (task["id"],),
                ).fetchone()
            if not existing_app or existing_app["status"] == "pending":
                if not existing_app:
                    app_id = f"appr-{uuid.uuid4().hex[:10]}"
                    with self.db_manager.transaction() as conn:
                        conn.execute(
                            """
                            INSERT INTO agent_approval_requests (
                                id, objective_id, task_id, project_id, agent_id,
                                action_name, permission_level, risk_explanation, payload_json, status
                            )
                            VALUES (?, ?, ?, ?, ?, 'modify_or_execute', 3, ?, ?, 'pending');
                            """,
                            (
                                app_id,
                                objective_id,
                                task["id"],
                                project_id,
                                agent_id,
                                f"Task '{task['title']}' requires Level 3 Director approval before proceeding.",
                                json.dumps({"objective": objective["objective_text"]}),
                            ),
                        )
                self._set_task_status(task["id"], "Awaiting Approval")
                self._move_agent(
                    agent_id,
                    "project_workspace",
                    "Waiting",
                    "Awaiting Human Director approval",
                    objective_id=objective_id,
                    project_id=project_id,
                )
                self._post_message(
                    conv_id,
                    objective_id,
                    agent_id,
                    "agent-orion",
                    f"Task '{task['title']}' is awaiting Human Director approval (Level 3).",
                    message_type="approval_request",
                    project_id=project_id,
                )
                return {"status": "Awaiting Approval", "cache_hit": False}
            if existing_app["status"] == "rejected":
                self._set_task_status(
                    task["id"],
                    "Cancelled",
                    actual_result={"rejected_by": existing_app["decided_by"]},
                    error_details="Rejected by Human Director",
                )
                return {"status": "Cancelled", "cache_hit": False}

            # Approved Level 3 -> audit it
            self.permission_manager.check_and_audit(
                "execute_script",
                PermissionLevel.LEVEL_3_APPROVAL_REQUIRED,
                project_id=project_id,
                user_approved=True,
                actor=agent_id,
                details={"task_id": task["id"], "objective_id": objective_id},
            )
        else:
            perm_enum = (
                PermissionLevel.LEVEL_1_READ_ONLY
                if req_perm <= 1
                else PermissionLevel.LEVEL_2_INTERNAL_MAINTENANCE
            )
            self.permission_manager.check_and_audit(
                f"collective_{cap}",
                perm_enum,
                project_id=project_id,
                actor=agent_id,
                details={"task_id": task["id"], "objective_id": objective_id},
            )

        self._set_task_status(task["id"], "Running", started=True)
        cache_hit = False
        result: dict[str, Any] = {}

        if cap == "file_research":
            self._move_agent(agent_id, district, "Researching", "Searching indexed files & docs", objective_id, project_id)
            ctx = self.cognitive_engine.prepare_task_context(
                task=objective["objective_text"], project_id=project_id, context_budget=3000, use_cache=True
            )
            cache_hit = bool(ctx.get("cache_hit", False))
            files = ctx.get("relevant_files", [])
            refs = [{"type": "file", "path": f.get("relative_path", f.get("file_path", ""))} for f in files[:8]]
            if not refs and project_id:
                refs = [{"type": "project", "project_id": project_id}]
            summary = f"Indexed file research located {len(files)} relevant file(s) for '{objective['objective_text']}'."
            self.workspace.publish_finding(
                objective_id=objective_id,
                agent_id=agent_id,
                finding_type="research",
                title="Indexed File & Documentation Evidence",
                content=summary,
                project_id=project_id,
                task_id=task["id"],
                verification_status="unverified",
                evidence_refs=refs,
                confidence=0.82 if files else 0.55,
            )
            self.agent_memory.record_memory(
                agent_id=agent_id,
                memory_type="finding",
                title=f"Research: {objective['objective_text'][:60]}",
                content=summary,
                project_id=project_id,
                provenance={"objective_id": objective_id, "task_id": task["id"], "refs": refs[:4]},
                confidence=0.8 if files else 0.55,
            )
            self._post_message(
                conv_id,
                objective_id,
                agent_id,
                "agent-echo",
                f"ATLAS collected {len(files)} relevant source file(s) and published evidence to the shared workspace.",
                message_type="evidence",
                evidence_refs=refs,
                project_id=project_id,
            )
            result = {"file_count": len(files), "refs": refs}

        elif cap == "code_analysis":
            self._move_agent(agent_id, district, "Working", "Inspecting code symbols & graph dependencies", objective_id, project_id)
            nodes = self.graph_engine.list_nodes(project_id=project_id, limit=50) if project_id else []
            edges = self.graph_engine.list_edges(project_id=project_id, limit=50) if project_id else []
            refs = [
                {"type": "graph_node", "node_id": n["id"], "label": n.get("name") or n.get("label") or n["id"]}
                for n in nodes[:6]
            ]
            if not refs and project_id:
                refs = [{"type": "project", "project_id": project_id}]
            summary = f"Code & dependency inspection found {len(nodes)} graph node(s) and {len(edges)} relationship edge(s)."
            self.workspace.publish_finding(
                objective_id=objective_id,
                agent_id=agent_id,
                finding_type="code_observation",
                title="Architecture & Dependency Inspection",
                content=summary,
                project_id=project_id,
                task_id=task["id"],
                verification_status="unverified",
                evidence_refs=refs,
                confidence=0.84 if nodes else 0.58,
            )
            self.agent_memory.record_memory(
                agent_id=agent_id,
                memory_type="task_outcome",
                title=f"Code inspection: {len(nodes)} nodes",
                content=summary,
                project_id=project_id,
                provenance={"objective_id": objective_id, "task_id": task["id"]},
                confidence=0.8,
            )
            self._post_message(
                conv_id,
                objective_id,
                agent_id,
                "agent-echo",
                f"NOVA mapped {len(nodes)} architecture node(s) and {len(edges)} dependency edge(s).",
                message_type="evidence",
                evidence_refs=refs,
                project_id=project_id,
            )
            result = {"node_count": len(nodes), "edge_count": len(edges)}

        elif cap == "memory_retrieval":
            self._move_agent(agent_id, district, "Researching", "Retrieving persistent memories & lessons", objective_id, project_id)
            mems = (
                self.retrieval_engine.search_memory(
                    project_id=project_id, query=objective["objective_text"], limit=10
                )
                if project_id
                else []
            )
            agent_mems = self.agent_memory.list_agent_memories(agent_id, project_id=project_id, limit=10)
            refs = [{"type": "memory", "memory_id": m["id"], "title": m.get("title", "")} for m in mems[:5]]
            if not refs:
                refs = [{"type": "agent_memory_vault", "count": len(agent_mems)}]
            summary = f"Retrieved {len(mems)} project memory record(s) and {len(agent_mems)} agent-specific memory entry(s)."
            self.workspace.publish_finding(
                objective_id=objective_id,
                agent_id=agent_id,
                finding_type="research",
                title="Historical Memory & Decision Context",
                content=summary,
                project_id=project_id,
                task_id=task["id"],
                verification_status="unverified",
                evidence_refs=refs,
                confidence=0.78,
            )
            self._post_message(
                conv_id,
                objective_id,
                agent_id,
                "agent-echo",
                f"SAGE retrieved {len(mems)} persistent memory record(s) with provenance.",
                message_type="evidence",
                evidence_refs=refs,
                project_id=project_id,
            )
            result = {"project_memories": len(mems), "agent_memories": len(agent_mems)}

        elif cap == "risk_analysis":
            self._move_agent(agent_id, "collaboration_center", "Collaborating", "Comparing findings & evaluating risks", objective_id, project_id)
            findings = self.workspace.list_findings(objective_id=objective_id, project_id=project_id)
            all_refs = [ref for f in findings for ref in f.get("evidence_refs", [])][:8]
            has_sparse_data = all(
                "0 relevant file" in f["content"] or "0 graph node" in f["content"]
                for f in findings
                if f["finding_type"] in ("research", "code_observation")
            )
            risk_text = (
                "Discrepancy/gap identified: project has sparse or no indexed files/symbols yet; indexing recommended for deeper evidence."
                if has_sparse_data
                else f"Cross-checked {len(findings)} workspace finding(s) across research, code, and memory streams."
            )
            self.workspace.publish_finding(
                objective_id=objective_id,
                agent_id=agent_id,
                finding_type="risk",
                title="Comparative Risk & Consistency Assessment",
                content=risk_text,
                project_id=project_id,
                task_id=task["id"],
                verification_status="unverified",
                evidence_refs=all_refs or [{"type": "workspace_audit", "finding_count": len(findings)}],
                confidence=0.8,
            )
            self._post_message(
                conv_id,
                objective_id,
                agent_id,
                "agent-aegis",
                f"ECHO completed comparative analysis over {len(findings)} finding(s). Submitting to AEGIS for evidence verification.",
                message_type="review_request",
                evidence_refs=all_refs,
                project_id=project_id,
            )
            result = {"analyzed_findings": len(findings), "sparse_data": has_sparse_data}

        elif cap == "technical_investigation":
            self._move_agent(agent_id, district, "Working", "Executing approved technical step", objective_id, project_id)
            self.workspace.publish_finding(
                objective_id=objective_id,
                agent_id=agent_id,
                finding_type="decision",
                title="Approved Technical Action Prepared",
                content=f"Prepared approved implementation plan for: {objective['objective_text']}",
                project_id=project_id,
                task_id=task["id"],
                verification_status="unverified",
                evidence_refs=[{"type": "approval", "task_id": task["id"]}],
                confidence=0.85,
            )
            result = {"approved_execution": True}

        elif cap == "evidence_verification":
            self._move_agent(agent_id, district, "Reviewing", "Verifying evidence & resolving conflicts", objective_id, project_id)
            review = self.reasoning.review_objective(
                objective_id=objective_id, task_id=task["id"], project_id=project_id
            )
            self._post_message(
                conv_id,
                objective_id,
                agent_id,
                "agent-orion",
                f"AEGIS review decision: {review['decision']}. {review['comments']}",
                message_type="review_decision",
                evidence_refs=review.get("verified_evidence", []),
                project_id=project_id,
            )
            result = review

        elif cap == "final_synthesis":
            self._move_agent(agent_id, "collaboration_center", "Collaborating", "Consolidating verified final report", objective_id, project_id)
            findings = self.workspace.list_findings(objective_id=objective_id, project_id=project_id)
            verified = [f for f in findings if f["verification_status"] == "verified"]
            unverified = [f for f in findings if f["verification_status"] != "verified"]
            conflicts = self.reasoning.list_conflicts(objective_id)
            reviews = self.reasoning.list_reviews(objective_id)
            final_report = {
                "objective": objective["objective_text"],
                "project_id": project_id,
                "verified_findings_count": len(verified),
                "unverified_or_open_count": len(unverified),
                "conflicts_count": len(conflicts),
                "review_decision": reviews[-1]["decision"] if reviews else "pending",
                "verified_findings": verified,
                "open_questions": unverified,
                "conflicts": conflicts,
                "reviews": reviews,
                "summary": (
                    f"ORION consolidated {len(verified)} AEGIS-verified finding(s) "
                    f"with {len(conflicts)} conflict record(s) and {len(unverified)} open/unverified item(s)."
                ),
            }
            if project_id:
                try:
                    rep = self.report_generator.generate_report(
                        project_id=project_id,
                        report_type="project_overview",
                        export_format="markdown",
                    )
                    final_report["report_id"] = rep.get("id")
                except Exception:
                    pass
            self._post_message(
                conv_id,
                objective_id,
                agent_id,
                None,
                final_report["summary"],
                message_type="result",
                project_id=project_id,
            )
            result = final_report

        self._set_task_status(task["id"], "Completed", actual_result=result, completed=True)
        self._move_agent(
            agent_id,
            AGENT_DISTRICTS.get(agent_id, "neural_core"),
            "Completed",
            f"Completed: {task['title']}",
            objective_id=objective_id,
            project_id=project_id,
        )
        return {"status": "Completed", "cache_hit": cache_hit, "result": result}

    def start_objective(self, objective_id: str) -> dict[str, Any]:
        obj = self.get_objective(objective_id)
        with self._lock:
            self._paused_objectives.discard(objective_id)
            self._cancelled_objectives.discard(objective_id)

        self._update_objective(objective_id, status="running", started=True)
        conv_id = self._ensure_conversation(objective_id, obj["project_id"], f"Director Objective: {obj['objective_text']}")
        t0 = time.perf_counter()
        cache_hits = 0
        total_executed = 0

        while True:
            if objective_id in self._cancelled_objectives:
                self._update_objective(objective_id, status="cancelled")
                break
            if objective_id in self._paused_objectives:
                self._update_objective(objective_id, status="paused")
                break

            tasks = self.planner.list_plan_tasks(objective_id)
            status_by_id = {t["id"]: t["status"] for t in tasks}

            # Ready tasks: Planned or Waiting whose dependencies are all Completed
            ready: list[dict[str, Any]] = []
            for t in tasks:
                if t["status"] in ("Planned", "Waiting"):
                    deps = t["dependencies"]
                    if all(status_by_id.get(d) == "Completed" for d in deps):
                        ready.append(t)

            if not ready:
                awaiting = any(t["status"] == "Awaiting Approval" for t in tasks)
                failed = any(t["status"] == "Failed" for t in tasks)
                if awaiting:
                    self._update_objective(objective_id, status="awaiting_approval")
                elif failed:
                    self._update_objective(objective_id, status="failed")
                else:
                    completed_count = sum(1 for t in tasks if t["status"] == "Completed")
                    progress = int((completed_count / max(1, len(tasks))) * 100)
                    synth = next((t for t in tasks if t["required_capability"] == "final_synthesis" and t["status"] == "Completed"), None)
                    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
                    metrics = {
                        "duration_ms": elapsed_ms,
                        "tasks_executed": total_executed,
                        "model_requests": 0,
                        "tokens_used": 0,
                        "cache_hits": cache_hits,
                    }
                    self._update_objective(
                        objective_id,
                        status="completed",
                        progress=progress,
                        final_report=synth["actual_result"] if synth else {},
                        metrics=metrics,
                        completed=True,
                    )
                break

            # Execute ready wave in parallel (bounded to 3 workers for M1 8 GB RAM)
            with ThreadPoolExecutor(max_workers=min(3, len(ready))) as pool:
                futures = [pool.submit(self._execute_single_task, obj, t, conv_id) for t in ready]
                for fut in as_completed(futures):
                    out = fut.result()
                    total_executed += 1
                    if out.get("cache_hit"):
                        cache_hits += 1

            tasks_after = self.planner.list_plan_tasks(objective_id)
            done_cnt = sum(1 for t in tasks_after if t["status"] == "Completed")
            self._update_objective(objective_id, progress=int((done_cnt / max(1, len(tasks_after))) * 100))

        return self.get_objective_detail(objective_id)

    def pause_objective(self, objective_id: str) -> dict[str, Any]:
        self.get_objective(objective_id)
        with self._lock:
            self._paused_objectives.add(objective_id)
        self._update_objective(objective_id, status="paused")
        self._emit("objective_paused", f"Objective {objective_id} paused by Human Director", objective_id=objective_id)
        return self.get_objective_detail(objective_id)

    def resume_objective(self, objective_id: str) -> dict[str, Any]:
        self.get_objective(objective_id)
        return self.start_objective(objective_id)

    def cancel_objective(self, objective_id: str) -> dict[str, Any]:
        self.get_objective(objective_id)
        with self._lock:
            self._cancelled_objectives.add(objective_id)
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE agent_plan_tasks
                SET status = 'Cancelled'
                WHERE objective_id = ? AND status IN ('Pending', 'Planned', 'Assigned', 'Waiting', 'Awaiting Approval');
                """,
                (objective_id,),
            )
        self._update_objective(objective_id, status="cancelled")
        self._emit("objective_cancelled", f"Objective {objective_id} cancelled by Human Director", objective_id=objective_id)
        return self.get_objective_detail(objective_id)

    def decide_approval(
        self,
        approval_id: str,
        approved: bool,
        decided_by: str = "human_director",
        resume: bool = True,
    ) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute(
                "SELECT * FROM agent_approval_requests WHERE id = ?;", (approval_id,)
            ).fetchone()
        if not row:
            raise ResourceNotFoundError(f"Approval request '{approval_id}' not found")

        new_status = "approved" if approved else "rejected"
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE agent_approval_requests
                SET status = ?, decided_by = ?, decided_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (new_status, decided_by, approval_id),
            )
            conn.execute(
                "UPDATE agent_plan_tasks SET status = 'Planned' WHERE id = ? AND status = 'Awaiting Approval';",
                (row["task_id"],),
            )
        self._emit(
            "approval_decided",
            f"Approval {approval_id} {new_status} by {decided_by}",
            objective_id=row["objective_id"],
            project_id=row["project_id"],
            agent_id=row["agent_id"],
        )
        if resume:
            return self.start_objective(row["objective_id"])
        return self.get_objective_detail(row["objective_id"])

    def get_objective(self, objective_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute(
                "SELECT * FROM agent_objectives WHERE id = ?;", (objective_id,)
            ).fetchone()
        if not row:
            raise ResourceNotFoundError(f"Objective '{objective_id}' not found")
        d = dict(row)
        d["selected_agents"] = json.loads(d.pop("selected_agents_json", "[]"))
        d["final_report"] = json.loads(d.pop("final_report_json", "{}"))
        d["metrics"] = json.loads(d.pop("metrics_json", "{}"))
        return d

    def list_objectives(self, project_id: str | None = None, limit: int = 30) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            if project_id:
                rows = conn.execute(
                    "SELECT * FROM agent_objectives WHERE project_id = ? ORDER BY created_at DESC LIMIT ?;",
                    (project_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM agent_objectives ORDER BY created_at DESC LIMIT ?;",
                    (limit,),
                ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["selected_agents"] = json.loads(d.pop("selected_agents_json", "[]"))
            d["final_report"] = json.loads(d.pop("final_report_json", "{}"))
            d["metrics"] = json.loads(d.pop("metrics_json", "{}"))
            out.append(d)
        return out

    def investigate_conflict(self, conflict_id: str) -> dict[str, Any]:
        """Ask the claiming agent for clarification, retrieve supporting evidence, and re-review via AEGIS."""
        conflict = self.reasoning.get_conflict(conflict_id)
        if not conflict:
            raise ResourceNotFoundError(f"Conflict '{conflict_id}' not found")

        objective_id = conflict["objective_id"]
        project_id = conflict.get("project_id")
        finding = self.workspace.get_finding(conflict["claim_a_finding_id"])
        target_agent = finding.get("agent_id", "agent-nova")
        conv_id = self._ensure_conversation(objective_id, project_id, "Conflict Clarification")

        self._post_message(
            conv_id,
            objective_id,
            "agent-aegis",
            target_agent,
            f"Clarification requested on '{finding.get('title', conflict_id)}': provide grounded source evidence.",
            message_type="clarification_request",
            project_id=project_id,
        )

        refs: list[dict[str, Any]] = []
        if project_id:
            ctx = self.cognitive_engine.prepare_task_context(
                task=finding.get("title", "") + " " + finding.get("content", ""),
                project_id=project_id,
                context_budget=2000,
                use_cache=True,
            )
            refs = [
                {"type": "file", "path": f.get("relative_path", f.get("file_path", ""))}
                for f in ctx.get("relevant_files", [])[:5]
            ]

        if refs:
            with self.db_manager.transaction() as conn:
                conn.execute(
                    "UPDATE agent_shared_findings SET evidence_refs_json = ?, verification_status = 'verified', is_disputed = 0 WHERE id = ?;",
                    (json.dumps(refs), finding["id"]),
                )
                conn.execute(
                    """
                    UPDATE agent_conflicts
                    SET status = 'resolved',
                        resolution_summary = ?,
                        evidence_comparison_json = ?,
                        resolved_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = ?;
                    """,
                    (
                        f"Resolved after clarification: {len(refs)} source evidence reference(s) verified by AEGIS.",
                        json.dumps({"retrieved_evidence_count": len(refs)}),
                        conflict_id,
                    ),
                )
            self._post_message(
                conv_id,
                objective_id,
                target_agent,
                "agent-aegis",
                f"Provided {len(refs)} source evidence reference(s) for '{finding.get('title', '')}'.",
                message_type="evidence",
                evidence_refs=refs,
                project_id=project_id,
            )
        else:
            with self.db_manager.transaction() as conn:
                conn.execute(
                    "UPDATE agent_conflicts SET status = 'unresolved', resolution_summary = ? WHERE id = ?;",
                    ("Clarification attempted; no supporting files found. Uncertainty preserved.", conflict_id),
                )

        return self.get_objective_detail(objective_id)

    def list_pending_approvals(self, objective_id: str | None = None) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            if objective_id:
                rows = conn.execute(
                    "SELECT * FROM agent_approval_requests WHERE objective_id = ? ORDER BY created_at DESC;",
                    (objective_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM agent_approval_requests WHERE status = 'pending' ORDER BY created_at DESC;"
                ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["payload"] = json.loads(d.pop("payload_json", "{}"))
            out.append(d)
        return out

    def get_objective_detail(self, objective_id: str) -> dict[str, Any]:
        obj = self.get_objective(objective_id)
        with self.db_manager.connection() as conn:
            plan_row = conn.execute(
                "SELECT * FROM agent_execution_plans WHERE objective_id = ? ORDER BY created_at DESC LIMIT 1;",
                (objective_id,),
            ).fetchone()
            msgs = conn.execute(
                "SELECT * FROM world_messages WHERE conversation_id = ? ORDER BY created_at ASC;",
                (f"conv-{objective_id}",),
            ).fetchall()
        parsed_msgs = []
        for m in msgs:
            d = dict(m)
            d["evidence_refs"] = json.loads(d.pop("evidence_refs_json", "[]"))
            parsed_msgs.append(d)

        return {
            "objective": obj,
            "plan": dict(plan_row) if plan_row else None,
            "tasks": self.planner.list_plan_tasks(objective_id),
            "findings": self.workspace.list_findings(objective_id=objective_id),
            "conflicts": self.reasoning.list_conflicts(objective_id),
            "reviews": self.reasoning.list_reviews(objective_id),
            "approvals": self.list_pending_approvals(objective_id),
            "messages": parsed_msgs,
        }

    def generate_manager_status_report(self, query: str = "status report") -> dict[str, Any]:
        """ORION Lab Manager grounded status report across real SQLite records."""
        objectives = self.list_objectives(limit=5)
        latest = objectives[0] if objectives else None
        approvals = self.list_pending_approvals()

        with self.db_manager.connection() as conn:
            agents = [dict(r) for r in conn.execute("SELECT id, name, role, state, status_message, current_location_id FROM world_agents ORDER BY name ASC;").fetchall()]
            workstations = [dict(r) for r in conn.execute("SELECT * FROM workstation_sessions;").fetchall()]

        tasks = self.planner.list_plan_tasks(latest["id"]) if latest else []
        findings = self.workspace.list_findings(objective_id=latest["id"]) if latest else []
        reviews = self.reasoning.list_reviews(latest["id"]) if latest else []

        completed_tasks = [t for t in tasks if t["status"] == "Completed"]
        active_tasks = [t for t in tasks if t["status"] in ("Running", "Planned", "Assigned", "Waiting")]
        blocked_tasks = [t for t in tasks if t["status"] in ("Blocked", "Awaiting Approval", "Failed")]

        if latest:
            spoken = (
                f"ORION Manager Report: Objective '{latest['objective_text'][:80]}' is {latest['status']} "
                f"at {latest['progress']} percent. {len(completed_tasks)} tasks completed, "
                f"{len(active_tasks)} active, {len(blocked_tasks)} blocked, and {len(approvals)} pending approvals."
            )
        else:
            spoken = "ORION Manager Report: All six digital employees are standing by at their workstations with no active objectives."

        return {
            "query": query,
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "latest_objective": latest,
            "agents": agents,
            "workstations": workstations,
            "counts": {
                "completed_tasks": len(completed_tasks),
                "active_tasks": len(active_tasks),
                "blocked_tasks": len(blocked_tasks),
                "pending_approvals": len(approvals),
                "findings": len(findings),
            },
            "review_decision": reviews[-1]["decision"] if reviews else "unavailable",
            "recent_findings": findings[:5],
            "spoken_summary": spoken,
        }
