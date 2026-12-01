"""Module 5: Product Metrics Engine with provenance and explicit unavailable reporting."""

from __future__ import annotations

import json
import uuid
from typing import Any

from database.connection import DatabaseManager

STANDARD_METRICS: tuple[str, ...] = ("activation", "retention", "conversion", "feature_usage")


class ProductMetricsEngine:
    """Tracks product metrics with source, time range, freshness, and missing-data transparency."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager

    def register_source(
        self, *, project_id: str, name: str, source_type: str, config: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        sid = str(uuid.uuid4())
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO product_metrics_sources (id, project_id, name, source_type, config_json, last_synced_at)
                VALUES (?, ?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'));
                """,
                (sid, project_id, name, source_type, json.dumps(config or {})),
            )
        return {"id": sid, "project_id": project_id, "name": name, "source_type": source_type}

    def record_snapshot(
        self,
        *,
        project_id: str,
        source_name: str,
        time_range: str,
        freshness: str,
        metrics: dict[str, Any],
    ) -> dict[str, Any]:
        unavailable = [m for m in STANDARD_METRICS if m not in metrics or metrics[m] is None]
        snap_id = str(uuid.uuid4())
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO product_metrics_snapshots (
                    id, project_id, source_name, time_range, freshness, metrics_json, unavailable_metrics_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    snap_id,
                    project_id,
                    source_name,
                    time_range,
                    freshness,
                    json.dumps(metrics),
                    json.dumps(unavailable),
                ),
            )
        return self.get_latest_metrics(project_id)

    def get_latest_metrics(self, project_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            sources = [
                dict(r)
                for r in conn.execute(
                    "SELECT id, name, source_type, last_synced_at FROM product_metrics_sources WHERE project_id = ?;",
                    (project_id,),
                ).fetchall()
            ]
            row = conn.execute(
                "SELECT * FROM product_metrics_snapshots WHERE project_id = ? ORDER BY created_at DESC LIMIT 1;",
                (project_id,),
            ).fetchone()

        if not row:
            return {
                "project_id": project_id,
                "configured_sources": sources,
                "source_name": None,
                "time_range": None,
                "freshness": "unavailable",
                "metrics": {},
                "unavailable_metrics": list(STANDARD_METRICS),
            }

        d = dict(row)
        d["configured_sources"] = sources
        d["metrics"] = json.loads(d.pop("metrics_json", "{}"))
        d["unavailable_metrics"] = json.loads(d.pop("unavailable_metrics_json", "[]"))
        return d
