"""Objective decomposition and task dependency graph (DAG) planner."""

from __future__ import annotations

import json
import uuid
from typing import Any

from backend.collective.capabilities import AgentCapabilityRegistry
from database.connection import DatabaseManager

SENSITIVE_KEYWORDS: tuple[str, ...] = (
    "modify",
    "rewrite",
    "refactor",
    "install",
    "delete",
    "remove",
    "execute",
    "run test",
    "write file",
)


class ObjectivePlanner:
    """Converts a natural-language objective into a capability-matched task DAG."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        capability_registry: AgentCapabilityRegistry,
    ) -> None:
        self.db_manager = db_manager
        self.capability_registry = capability_registry

    @staticmethod
    def _requires_sensitive_action(objective_text: str) -> bool:
        lower = objective_text.lower()
        return any(kw in lower for kw in SENSITIVE_KEYWORDS)

    def create_plan(
        self,
        objective_id: str,
        objective_text: str,
        project_id: str | None,
        execution_mode: str,
        allowed_agents: list[str] | None = None,
    ) -> dict[str, Any]:
        plan_id = f"plan-{uuid.uuid4().hex[:12]}"
        workload: dict[str, int] = {}

        def pick(cap: str, perm: int = 1) -> str:
            aid = self.capability_registry.match_agent(
                required_capability=cap,
                required_permission_level=perm,
                allowed_agents=allowed_agents,
                workload=workload,
            )
            workload[aid] = workload.get(aid, 0) + 1
            return aid

        t_research_id = f"task-{uuid.uuid4().hex[:10]}"
        t_code_id = f"task-{uuid.uuid4().hex[:10]}"
        t_memory_id = f"task-{uuid.uuid4().hex[:10]}"
        t_analyze_id = f"task-{uuid.uuid4().hex[:10]}"
        t_sensitive_id = f"task-{uuid.uuid4().hex[:10]}"
        t_review_id = f"task-{uuid.uuid4().hex[:10]}"
        t_synth_id = f"task-{uuid.uuid4().hex[:10]}"

        has_sensitive = self._requires_sensitive_action(objective_text)

        specs: list[dict[str, Any]] = [
            {
                "id": t_research_id,
                "title": "Research Indexed Files & Documentation",
                "description": f"Search indexed project files and documentation for: {objective_text}",
                "assigned_agent_id": pick("file_research", 1),
                "required_capability": "file_research",
                "priority": 1,
                "dependencies": [],
                "expected_result": "Grounded file list, documentation summaries, and source references",
                "required_permission_level": 1,
                "evidence_requirements": ["file_paths", "fts_matches"],
            },
            {
                "id": t_code_id,
                "title": "Analyze Source Architecture & Dependencies",
                "description": f"Inspect code symbols, module imports, and knowledge graph edges for: {objective_text}",
                "assigned_agent_id": pick("code_analysis", 1),
                "required_capability": "code_analysis",
                "priority": 1,
                "dependencies": [],
                "expected_result": "Module dependency map, symbol observations, and technical issues",
                "required_permission_level": 1,
                "evidence_requirements": ["code_symbols", "graph_edges"],
            },
            {
                "id": t_memory_id,
                "title": "Retrieve Persistent & Agent Memories",
                "description": f"Query historical decisions, known issues, and agent lessons for: {objective_text}",
                "assigned_agent_id": pick("memory_retrieval", 1),
                "required_capability": "memory_retrieval",
                "priority": 2,
                "dependencies": [],
                "expected_result": "Relevant verified memories, ADRs, and staleness checks",
                "required_permission_level": 1,
                "evidence_requirements": ["memory_ids", "decision_records"],
            },
            {
                "id": t_analyze_id,
                "title": "Compare Findings & Evaluate Risks",
                "description": "Cross-check research, code analysis, and historical memories to detect discrepancies and risks.",
                "assigned_agent_id": pick("risk_analysis", 2),
                "required_capability": "risk_analysis",
                "priority": 2,
                "dependencies": [t_research_id, t_code_id, t_memory_id],
                "expected_result": "Structured comparison, risk register, and contradiction candidates",
                "required_permission_level": 2,
                "evidence_requirements": ["finding_refs", "risk_items"],
            },
        ]

        review_deps = [t_analyze_id]
        if has_sensitive:
            specs.append(
                {
                    "id": t_sensitive_id,
                    "title": "Prepare & Gate Requested Modification/Execution",
                    "description": f"Evaluate and request Director approval for sensitive action implied by: {objective_text}",
                    "assigned_agent_id": pick("technical_investigation", 3),
                    "required_capability": "technical_investigation",
                    "priority": 2,
                    "dependencies": [t_analyze_id],
                    "expected_result": "Approval-gated action plan or execution outcome",
                    "required_permission_level": 3,
                    "evidence_requirements": ["approval_decision"],
                }
            )
            review_deps.append(t_sensitive_id)

        specs.extend(
            [
                {
                    "id": t_review_id,
                    "title": "Independent Evidence & Conflict Review",
                    "description": "Verify evidence citations, challenge unsupported claims, and resolve or flag conflicts.",
                    "assigned_agent_id": pick("evidence_verification", 2),
                    "required_capability": "evidence_verification",
                    "priority": 1,
                    "dependencies": review_deps,
                    "expected_result": "Formal review decision with verified vs disputed claims",
                    "required_permission_level": 2,
                    "evidence_requirements": ["review_record", "conflict_resolutions"],
                },
                {
                    "id": t_synth_id,
                    "title": "Consolidate Verified Final Deliverable",
                    "description": "Combine verified findings, recommendations, and unresolved questions into final report.",
                    "assigned_agent_id": pick("final_synthesis", 2),
                    "required_capability": "final_synthesis",
                    "priority": 1,
                    "dependencies": [t_review_id],
                    "expected_result": "Grounded collective report backed by verified evidence",
                    "required_permission_level": 2,
                    "evidence_requirements": ["verified_findings", "review_record"],
                },
            ]
        )

        plan_summary = (
            f"ORION decomposed objective into {len(specs)} dependency-linked tasks "
            f"across {execution_mode} mode"
            + (" (includes Level 3 approval gate)." if has_sensitive else ".")
        )

        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO agent_execution_plans (
                    id, objective_id, project_id, plan_summary, created_by_agent_id, status
                )
                VALUES (?, ?, ?, ?, 'agent-orion', 'active');
                """,
                (plan_id, objective_id, project_id, plan_summary),
            )
            for spec in specs:
                initial_status = "Waiting" if spec["dependencies"] else "Planned"
                conn.execute(
                    """
                    INSERT INTO agent_plan_tasks (
                        id, plan_id, objective_id, project_id, title, description,
                        assigned_agent_id, required_capability, priority, status,
                        dependencies_json, expected_result, required_permission_level,
                        evidence_requirements_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        spec["id"],
                        plan_id,
                        objective_id,
                        project_id,
                        spec["title"],
                        spec["description"],
                        spec["assigned_agent_id"],
                        spec["required_capability"],
                        spec["priority"],
                        initial_status,
                        json.dumps(spec["dependencies"]),
                        spec["expected_result"],
                        spec["required_permission_level"],
                        json.dumps(spec["evidence_requirements"]),
                    ),
                )

        return {
            "id": plan_id,
            "objective_id": objective_id,
            "plan_summary": plan_summary,
            "tasks": self.list_plan_tasks(objective_id),
        }

    def list_plan_tasks(self, objective_id: str) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM agent_plan_tasks WHERE objective_id = ? ORDER BY created_at ASC;",
                (objective_id,),
            ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            d["dependencies"] = json.loads(d.pop("dependencies_json", "[]"))
            d["evidence_requirements"] = json.loads(d.pop("evidence_requirements_json", "[]"))
            d["actual_result"] = json.loads(d.pop("actual_result_json", "{}"))
            out.append(d)
        return out
