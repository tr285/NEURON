"""Module 1: Product Understanding Engine."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from backend.coding.architecture_analyzer import ArchitectureReport
from backend.coding.repo_intelligence import RepositoryMap
from backend.graph.service import KnowledgeGraphEngine
from database.connection import DatabaseManager


class ProductUnderstandingEngine:
    """Builds a persistent, evidence-backed product knowledge model from repository signals."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        graph_engine: KnowledgeGraphEngine | None = None,
    ) -> None:
        self.db_manager = db_manager
        self.graph_engine = graph_engine

    def analyze_product(
        self,
        *,
        project_id: str,
        project_name: str,
        repo_map: RepositoryMap,
        architecture: ArchitectureReport,
    ) -> dict[str, Any]:
        root = Path(repo_map.root_path)
        purpose = f"{project_name} ({architecture.backend_framework} / {architecture.frontend_framework})"
        confirmed_facts: list[str] = []
        inferred_details: list[str] = []

        readme = root / "README.md"
        if readme.is_file():
            first_lines = [
                ln.strip("# ").strip()
                for ln in readme.read_text(encoding="utf-8", errors="replace").splitlines()
                if ln.strip()
            ]
            if first_lines:
                purpose = f"{project_name}: {first_lines[0][:160]}"
                confirmed_facts.append(f"README.md title/description: {first_lines[0][:120]}")

        confirmed_facts.append(f"Detected {repo_map.total_files} source/config files.")
        if repo_map.api_endpoints:
            confirmed_facts.append(f"Confirmed {len(repo_map.api_endpoints)} REST API endpoint(s).")
        if repo_map.database_tables:
            confirmed_facts.append(f"Confirmed {len(repo_map.database_tables)} database table/model definition(s).")

        # Link discovered features to repository files
        features: list[dict[str, Any]] = []
        by_file: dict[str, list[dict[str, str]]] = {}
        for ep in repo_map.api_endpoints:
            by_file.setdefault(ep["file"], []).append(ep)

        for fpath, eps in by_file.items():
            features.append(
                {
                    "name": f"API Module: {Path(fpath).stem}",
                    "type": "api_feature",
                    "files": [fpath],
                    "endpoints": [f"{e['method']} {e['path']}" for e in eps[:10]],
                    "evidence_status": "confirmed",
                }
            )

        # UI pages/components as features
        ui_files = [
            f["file"]
            for f in repo_map.exports
            if f["file"].endswith((".tsx", ".jsx", ".html"))
        ]
        for uf in sorted(set(ui_files))[:15]:
            features.append(
                {
                    "name": f"UI Component: {Path(uf).stem}",
                    "type": "ui_feature",
                    "files": [uf],
                    "endpoints": [],
                    "evidence_status": "confirmed",
                }
            )

        # Workflows & user roles (explicitly marked inferred unless auth/docs confirm)
        users = ["End User", "Developer / Operator"]
        if any("admin" in f["name"].lower() for f in repo_map.functions):
            users.append("Administrator")
            confirmed_facts.append("Admin-related handler detected in source symbols.")
        else:
            inferred_details.append("User personas ('End User', 'Developer') are inferred from app structure.")

        workflows: list[dict[str, Any]] = []
        if repo_map.api_endpoints:
            workflows.append(
                {
                    "name": "API Request-Response Workflow",
                    "steps": [f"{ep['method']} {ep['path']}" for ep in repo_map.api_endpoints[:5]],
                    "evidence_status": "confirmed",
                }
            )
        if ui_files and repo_map.api_endpoints:
            workflows.append(
                {
                    "name": "Frontend-to-Backend Interaction",
                    "steps": [f"UI ({ui_files[0]}) -> API ({repo_map.api_endpoints[0]['path']})"],
                    "evidence_status": "inferred",
                }
            )
            inferred_details.append("Frontend-to-backend workflow link is inferred from presence of both UI and API layers.")

        # Persist to SQLite product_models
        pm_id = f"pm-{project_id}"
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO product_models (
                    id, project_id, purpose, users_json, workflows_json,
                    features_json, confirmed_facts_json, inferred_details_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(project_id) DO UPDATE SET
                    purpose = excluded.purpose,
                    users_json = excluded.users_json,
                    workflows_json = excluded.workflows_json,
                    features_json = excluded.features_json,
                    confirmed_facts_json = excluded.confirmed_facts_json,
                    inferred_details_json = excluded.inferred_details_json,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now');
                """,
                (
                    pm_id,
                    project_id,
                    purpose,
                    json.dumps(users),
                    json.dumps(workflows),
                    json.dumps(features),
                    json.dumps(confirmed_facts),
                    json.dumps(inferred_details),
                ),
            )

        # Link features in KnowledgeGraphEngine
        if self.graph_engine is not None:
            for feat in features[:20]:
                fnode = self.graph_engine.upsert_node(
                    name=feat["name"],
                    entity_type="Module",
                    project_id=project_id,
                    canonical_key=f"{project_id}:ProductFeature:{feat['name']}",
                    source_ref=feat["files"][0],
                )
                file_node = self.graph_engine.upsert_node(
                    name=feat["files"][0],
                    entity_type="File",
                    project_id=project_id,
                    canonical_key=f"{project_id}:File:{feat['files'][0]}",
                    source_ref=feat["files"][0],
                )
                self.graph_engine.upsert_edge(
                    fnode["id"], file_node["id"], "IMPLEMENTS", source_evidence=feat["files"][0]
                )

        return self.get_product_model(project_id)

    def get_product_model(self, project_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute(
                "SELECT * FROM product_models WHERE project_id = ?;", (project_id,)
            ).fetchone()
        if not row:
            return {
                "project_id": project_id,
                "purpose": "Not yet analyzed",
                "users": [],
                "workflows": [],
                "features": [],
                "confirmed_facts": [],
                "inferred_details": [],
            }
        d = dict(row)
        d["users"] = json.loads(d.pop("users_json", "[]"))
        d["workflows"] = json.loads(d.pop("workflows_json", "[]"))
        d["features"] = json.loads(d.pop("features_json", "[]"))
        d["confirmed_facts"] = json.loads(d.pop("confirmed_facts_json", "[]"))
        d["inferred_details"] = json.loads(d.pop("inferred_details_json", "[]"))
        return d
