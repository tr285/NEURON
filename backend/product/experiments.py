"""Module 7: Experimentation & A/B Testing Engine."""

from __future__ import annotations

import json
import math
import uuid
from typing import Any

from backend.core.exceptions import ResourceNotFoundError, SecurityBoundaryError
from database.connection import DatabaseManager


def evaluate_ab_significance(
    *,
    baseline_conversions: int,
    baseline_total: int,
    variant_conversions: int,
    variant_total: int,
    min_sample_size: int = 100,
) -> dict[str, Any]:
    """Two-proportion z-test with strict minimum sample-size guard."""
    if baseline_total <= 0 or variant_total <= 0:
        return {"statistically_significant": False, "p_value": None, "lift_percent": None, "reason": "Empty sample."}

    p1 = baseline_conversions / baseline_total
    p2 = variant_conversions / variant_total
    lift = round(((p2 - p1) / p1) * 100.0, 2) if p1 > 0 else None

    if baseline_total < min_sample_size or variant_total < min_sample_size:
        return {
            "statistically_significant": False,
            "p_value": None,
            "lift_percent": lift,
            "reason": f"Insufficient sample size (minimum {min_sample_size} per group).",
        }

    pooled = (baseline_conversions + variant_conversions) / (baseline_total + variant_total)
    se = math.sqrt(max(1e-12, pooled * (1.0 - pooled) * (1.0 / baseline_total + 1.0 / variant_total)))
    z = abs(p2 - p1) / se
    p_value = round(math.erfc(z / math.sqrt(2.0)), 6)
    return {
        "statistically_significant": p_value < 0.05,
        "p_value": p_value,
        "lift_percent": lift,
        "reason": "Evaluated via two-proportion z-test.",
    }


class ExperimentationEngine:
    """Manages approval-gated A/B experiments and statistical evaluation."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def create_experiment(
        self,
        *,
        project_id: str,
        name: str,
        hypothesis: str,
        success_metric: str,
        min_sample_size: int = 100,
    ) -> dict[str, Any]:
        eid = str(uuid.uuid4())
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO product_experiments (
                    id, project_id, name, hypothesis, success_metric, min_sample_size, status, approved
                )
                VALUES (?, ?, ?, ?, ?, ?, 'draft', 0);
                """,
                (eid, project_id, name, hypothesis, success_metric, min_sample_size),
            )
        return self.get_experiment(eid)

    def approve_experiment(self, experiment_id: str, user_approved: bool = False) -> dict[str, Any]:
        if not user_approved:
            raise SecurityBoundaryError("Experiment activation requires explicit user approval.")
        exp = self.get_experiment(experiment_id)
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE product_experiments
                SET approved = 1, status = 'running', updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (experiment_id,),
            )
            conn.execute(
                """
                INSERT INTO product_audit_log (id, project_id, entity_type, entity_id, action, actor, details_json)
                VALUES (?, ?, 'experiment', ?, 'approved', 'user', '{}');
                """,
                (str(uuid.uuid4()), exp["project_id"], experiment_id),
            )
        return self.get_experiment(experiment_id)

    def record_results(
        self,
        experiment_id: str,
        *,
        baseline_conversions: int,
        baseline_total: int,
        variant_conversions: int,
        variant_total: int,
    ) -> dict[str, Any]:
        exp = self.get_experiment(experiment_id)
        stats = evaluate_ab_significance(
            baseline_conversions=baseline_conversions,
            baseline_total=baseline_total,
            variant_conversions=variant_conversions,
            variant_total=variant_total,
            min_sample_size=int(exp["min_sample_size"]),
        )
        base_obj = {"conversions": baseline_conversions, "total": baseline_total}
        var_obj = {"conversions": variant_conversions, "total": variant_total}
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE product_experiments
                SET baseline_json = ?, variant_json = ?, statistically_significant = ?,
                    p_value = ?, lift_percent = ?, status = 'evaluated',
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (
                    json.dumps(base_obj),
                    json.dumps(var_obj),
                    1 if stats["statistically_significant"] else 0,
                    stats["p_value"],
                    stats["lift_percent"],
                    experiment_id,
                ),
            )
        out = self.get_experiment(experiment_id)
        out["evaluation_reason"] = stats["reason"]
        return out

    def get_experiment(self, experiment_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute(
                "SELECT * FROM product_experiments WHERE id = ?;", (experiment_id,)
            ).fetchone()
        if not row:
            raise ResourceNotFoundError(f"Experiment '{experiment_id}' not found.")
        d = dict(row)
        d["approved"] = bool(d["approved"])
        d["statistically_significant"] = bool(d["statistically_significant"])
        d["baseline"] = json.loads(d.pop("baseline_json", "{}"))
        d["variant"] = json.loads(d.pop("variant_json", "{}"))
        return d

    def list_experiments(self, project_id: str) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM product_experiments WHERE project_id = ? ORDER BY created_at DESC;",
                (project_id,),
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["approved"] = bool(d["approved"])
            d["statistically_significant"] = bool(d["statistically_significant"])
            d["baseline"] = json.loads(d.pop("baseline_json", "{}"))
            d["variant"] = json.loads(d.pop("variant_json", "{}"))
            out.append(d)
        return out
