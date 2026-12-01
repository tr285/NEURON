"""Module 8: Product Evolution Engine linking Recommendations -> Phase 13 Tasks -> Memory."""

from __future__ import annotations

import json
import uuid
from typing import Any

from backend.coding.project_orchestrator import ProjectOrchestrator
from backend.core.exceptions import SecurityBoundaryError
from backend.memory.service import MemoryEngine
from backend.product.recommendations import IntelligentRecommendationEngine
from database.connection import DatabaseManager


class ProductEvolutionEngine:
    """Converts approved recommendations into Phase 13 milestones and feeds verified outcomes into memory."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        recommendations: IntelligentRecommendationEngine,
        orchestrator: ProjectOrchestrator,
        memory_engine: MemoryEngine,
    ) -> None:
        self.db_manager = db_manager
        self.recommendations = recommendations
        self.orchestrator = orchestrator
        self.memory_engine = memory_engine

    def promote_to_engineering_task(self, rec_id: str) -> dict[str, Any]:
        rec = self.recommendations.get_recommendation(rec_id)
        if rec["status"] != "accepted":
            raise SecurityBoundaryError(
                "Recommendation must be explicitly accepted before creating a Phase 13 engineering milestone."
            )

        milestone = self.orchestrator.create_milestone(
            project_id=rec["project_id"],
            title=rec["title"],
            description=rec["description"] or f"Category: {rec['category']} | Expected: {rec['expected_outcome']}",
            assigned_agent="agent-orion",
        )
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE product_recommendations
                SET linked_milestone_id = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (milestone["id"], rec_id),
            )
            conn.execute(
                """
                INSERT INTO product_audit_log (id, project_id, entity_type, entity_id, action, actor, details_json)
                VALUES (?, ?, 'recommendation', ?, 'promoted_to_milestone', 'system', ?);
                """,
                (str(uuid.uuid4()), rec["project_id"], rec_id, json.dumps({"milestone_id": milestone["id"]})),
            )
        return {"recommendation": self.recommendations.get_recommendation(rec_id), "milestone": milestone}

    def record_verified_outcome(self, rec_id: str, measured_outcome: str) -> dict[str, Any]:
        rec = self.recommendations.get_recommendation(rec_id)
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE product_recommendations
                SET measured_outcome = ?, status = 'completed', updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (measured_outcome, rec_id),
            )
        mem = self.memory_engine.create_memory(
            title=f"Product Evolution Outcome: {rec['title'][:60]}",
            content=(
                f"Expected: {rec['expected_outcome']}\n"
                f"Measured: {measured_outcome}\n"
                f"Evidence: {', '.join(rec['evidence'])}"
            ),
            project_id=rec["project_id"],
            category="project",
            memory_type="insight",
            source=f"product_recommendation:{rec_id}",
            importance=0.85,
            tags=["product_evolution", rec["category"]],
        )
        return {"recommendation": self.recommendations.get_recommendation(rec_id), "memory_id": mem["id"]}

    def get_roadmap(self, project_id: str) -> dict[str, Any]:
        recs = self.recommendations.list_recommendations(project_id)
        milestones = self.orchestrator.list_milestones(project_id)
        return {
            "project_id": project_id,
            "recommendations": recs,
            "milestones": milestones,
        }
