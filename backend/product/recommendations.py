"""Module 6: Intelligent Recommendation Engine with ranking and audit logging."""

from __future__ import annotations

import json
import uuid
from typing import Any

from backend.core.exceptions import ResourceNotFoundError
from database.connection import DatabaseManager


def compute_priority_score(
    impact: float, effort: float, risk: float, confidence: float, dep_count: int
) -> float:
    denom = max(1.0, effort * 0.6 + risk * 0.4 + dep_count * 0.5)
    return round((impact * confidence * 10.0) / denom, 2)


class IntelligentRecommendationEngine:
    """Ranks, stores, and audits evidence-backed product improvement recommendations."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def create_recommendation(
        self,
        *,
        project_id: str,
        title: str,
        category: str,
        description: str = "",
        impact: float = 5.0,
        effort: float = 5.0,
        risk: float = 3.0,
        confidence: float = 0.7,
        dependencies: list[str] | None = None,
        evidence: list[str] | None = None,
        expected_outcome: str = "",
    ) -> dict[str, Any]:
        deps = dependencies or []
        score = compute_priority_score(impact, effort, risk, confidence, len(deps))
        rid = str(uuid.uuid4())
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO product_recommendations (
                    id, project_id, title, category, description, impact, effort, risk,
                    confidence, priority_score, dependencies_json, evidence_json, status, expected_outcome
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?);
                """,
                (
                    rid,
                    project_id,
                    title,
                    category,
                    description,
                    impact,
                    effort,
                    risk,
                    confidence,
                    score,
                    json.dumps(deps),
                    json.dumps(evidence or []),
                    expected_outcome,
                ),
            )
            conn.execute(
                """
                INSERT INTO product_audit_log (id, project_id, entity_type, entity_id, action, actor, details_json)
                VALUES (?, ?, 'recommendation', ?, 'created', 'system', ?);
                """,
                (str(uuid.uuid4()), project_id, rid, json.dumps({"title": title, "score": score})),
            )
        return self.get_recommendation(rid)

    def get_recommendation(self, rec_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute(
                "SELECT * FROM product_recommendations WHERE id = ?;", (rec_id,)
            ).fetchone()
        if not row:
            raise ResourceNotFoundError(f"Recommendation '{rec_id}' not found.")
        d = dict(row)
        d["dependencies"] = json.loads(d.pop("dependencies_json", "[]"))
        d["evidence"] = json.loads(d.pop("evidence_json", "[]"))
        return d

    def list_recommendations(self, project_id: str) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM product_recommendations WHERE project_id = ? ORDER BY priority_score DESC, created_at DESC;",
                (project_id,),
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["dependencies"] = json.loads(d.pop("dependencies_json", "[]"))
            d["evidence"] = json.loads(d.pop("evidence_json", "[]"))
            out.append(d)
        return out

    def act_on_recommendation(
        self,
        rec_id: str,
        *,
        action: str,
        title: str | None = None,
        description: str | None = None,
        impact: float | None = None,
        effort: float | None = None,
        actor: str = "user",
    ) -> dict[str, Any]:
        rec = self.get_recommendation(rec_id)
        status_map = {
            "accept": "accepted",
            "reject": "rejected",
            "defer": "deferred",
            "edit": rec["status"],
        }
        if action not in status_map:
            raise ValueError(f"Unsupported recommendation action '{action}'.")
        new_status = status_map[action]
        new_title = title if title is not None else rec["title"]
        new_desc = description if description is not None else rec["description"]
        new_impact = impact if impact is not None else rec["impact"]
        new_effort = effort if effort is not None else rec["effort"]
        new_score = compute_priority_score(
            new_impact, new_effort, rec["risk"], rec["confidence"], len(rec["dependencies"])
        )

        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE product_recommendations
                SET status = ?, title = ?, description = ?, impact = ?, effort = ?,
                    priority_score = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (new_status, new_title, new_desc, new_impact, new_effort, new_score, rec_id),
            )
            conn.execute(
                """
                INSERT INTO product_audit_log (id, project_id, entity_type, entity_id, action, actor, details_json)
                VALUES (?, ?, 'recommendation', ?, ?, ?, ?);
                """,
                (
                    str(uuid.uuid4()),
                    rec["project_id"],
                    rec_id,
                    action,
                    actor,
                    json.dumps({"previous_status": rec["status"], "new_status": new_status}),
                ),
            )
        return self.get_recommendation(rec_id)

    def list_audit_log(self, project_id: str, limit: int = 50) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM product_audit_log WHERE project_id = ? ORDER BY created_at DESC LIMIT ?;",
                (project_id, limit),
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["details"] = json.loads(d.pop("details_json", "{}"))
            out.append(d)
        return out
