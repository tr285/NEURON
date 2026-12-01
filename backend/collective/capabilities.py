"""Agent capability registry and capability-aware task assignment."""

from __future__ import annotations

from typing import Any

from database.connection import DatabaseManager

DEFAULT_CAPABILITIES: tuple[dict[str, Any], ...] = (
    # ORION — Coordinator
    {"agent_id": "agent-orion", "capability": "planning", "description": "Decompose objectives into structured task DAGs", "max_permission_level": 2, "proficiency": 1.0},
    {"agent_id": "agent-orion", "capability": "delegation", "description": "Match subtasks to agents by capability and workload", "max_permission_level": 2, "proficiency": 1.0},
    {"agent_id": "agent-orion", "capability": "coordination", "description": "Coordinate multi-agent meetings and dependencies", "max_permission_level": 2, "proficiency": 1.0},
    {"agent_id": "agent-orion", "capability": "final_synthesis", "description": "Consolidate verified findings into final deliverables", "max_permission_level": 2, "proficiency": 1.0},
    # ATLAS — Researcher
    {"agent_id": "agent-atlas", "capability": "file_research", "description": "Search indexed project files via FTS5", "max_permission_level": 1, "proficiency": 1.0},
    {"agent_id": "agent-atlas", "capability": "documentation_search", "description": "Inspect markdown/README docs and check staleness", "max_permission_level": 1, "proficiency": 0.95},
    {"agent_id": "agent-atlas", "capability": "knowledge_retrieval", "description": "Retrieve grounded context and evidence", "max_permission_level": 1, "proficiency": 0.92},
    {"agent_id": "agent-atlas", "capability": "evidence_collection", "description": "Collect file and symbol provenance references", "max_permission_level": 1, "proficiency": 0.95},
    # NOVA — Developer
    {"agent_id": "agent-nova", "capability": "code_analysis", "description": "Analyze source modules, AST symbols, and errors", "max_permission_level": 1, "proficiency": 1.0},
    {"agent_id": "agent-nova", "capability": "dependency_inspection", "description": "Inspect imports, call graphs, and knowledge graph edges", "max_permission_level": 1, "proficiency": 0.96},
    {"agent_id": "agent-nova", "capability": "architecture_analysis", "description": "Evaluate modular architecture and technical debt", "max_permission_level": 1, "proficiency": 0.95},
    {"agent_id": "agent-nova", "capability": "technical_investigation", "description": "Investigate root causes and propose implementation plans", "max_permission_level": 3, "proficiency": 0.94},
    # ECHO — Analyst
    {"agent_id": "agent-echo", "capability": "data_comparison", "description": "Compare documentation vs implementation findings", "max_permission_level": 2, "proficiency": 0.98},
    {"agent_id": "agent-echo", "capability": "risk_analysis", "description": "Identify technical risks, contradictions, and gaps", "max_permission_level": 2, "proficiency": 0.96},
    {"agent_id": "agent-echo", "capability": "report_preparation", "description": "Prepare structured technical analysis reports", "max_permission_level": 2, "proficiency": 1.0},
    # SAGE — Memory Keeper
    {"agent_id": "agent-sage", "capability": "memory_retrieval", "description": "Retrieve relevant historical decisions and lessons", "max_permission_level": 1, "proficiency": 1.0},
    {"agent_id": "agent-sage", "capability": "memory_consolidation", "description": "Detect duplicate or stale project knowledge", "max_permission_level": 2, "proficiency": 0.95},
    {"agent_id": "agent-sage", "capability": "knowledge_graph_maintenance", "description": "Maintain shared knowledge graph relationships", "max_permission_level": 2, "proficiency": 0.94},
    # AEGIS — Reviewer
    {"agent_id": "agent-aegis", "capability": "evidence_verification", "description": "Verify evidence citations and reject unsupported claims", "max_permission_level": 2, "proficiency": 1.0},
    {"agent_id": "agent-aegis", "capability": "consistency_checks", "description": "Detect contradictions across agent findings", "max_permission_level": 2, "proficiency": 0.98},
    {"agent_id": "agent-aegis", "capability": "quality_review", "description": "Produce formal review decisions for deliverables", "max_permission_level": 2, "proficiency": 1.0},
)


class AgentCapabilityRegistry:
    """Manages agent capabilities and selects optimal agents for subtasks."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager
        self.seed_capabilities()

    def seed_capabilities(self) -> None:
        with self.db_manager.transaction() as conn:
            for item in DEFAULT_CAPABILITIES:
                cap_id = f"cap-{item['agent_id']}-{item['capability']}"
                conn.execute(
                    """
                    INSERT OR IGNORE INTO agent_capabilities (
                        id, agent_id, capability, description, max_permission_level, proficiency
                    )
                    VALUES (?, ?, ?, ?, ?, ?);
                    """,
                    (
                        cap_id,
                        item["agent_id"],
                        item["capability"],
                        item["description"],
                        item["max_permission_level"],
                        item["proficiency"],
                    ),
                )

    def list_capabilities(self, agent_id: str | None = None) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            if agent_id:
                rows = conn.execute(
                    "SELECT * FROM agent_capabilities WHERE agent_id = ? ORDER BY proficiency DESC;",
                    (agent_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM agent_capabilities ORDER BY agent_id, proficiency DESC;"
                ).fetchall()
        return [dict(r) for r in rows]

    def match_agent(
        self,
        required_capability: str,
        required_permission_level: int = 1,
        allowed_agents: list[str] | None = None,
        workload: dict[str, int] | None = None,
    ) -> str:
        """Select the highest-scoring eligible agent based on capability, permission, and workload."""
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                """
                SELECT agent_id, proficiency, max_permission_level
                FROM agent_capabilities
                WHERE capability = ?
                ORDER BY proficiency DESC;
                """,
                (required_capability,),
            ).fetchall()

        allowed_set = set(allowed_agents) if allowed_agents else None
        loads = workload or {}

        candidates: list[tuple[float, str]] = []
        for r in rows:
            aid = str(r["agent_id"])
            if allowed_set and aid not in allowed_set:
                continue
            # Prefer agents with higher proficiency and lower current workload
            score = float(r["proficiency"]) - 0.15 * float(loads.get(aid, 0))
            if int(r["max_permission_level"]) < required_permission_level and required_permission_level <= 3:
                score -= 0.05
            candidates.append((score, aid))

        if candidates:
            candidates.sort(key=lambda x: (-x[0], x[1]))
            return candidates[0][1]

        # Deterministic fallback to allowed coordinator or ATLAS
        if allowed_set:
            for preferred in ("agent-orion", "agent-atlas", "agent-nova", "agent-echo", "agent-sage", "agent-aegis"):
                if preferred in allowed_set:
                    return preferred
        return "agent-orion"
