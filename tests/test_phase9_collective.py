"""Phase 9 tests: Collective Multi-Agent Intelligence, DAG Planning, Review, Approvals, & MCP."""

from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.config import Settings
from backend.integrations.antigravity.context_adapter import NeuronServiceContainer
from backend.integrations.antigravity.server import create_mcp_server
from backend.main import create_app


def _make_settings(tmp_path: Path) -> Settings:
    return Settings(
        data_dir=tmp_path / "data",
        db_path=tmp_path / "data" / "neuron.db",
        migrations_dir=Path(__file__).resolve().parent.parent / "database" / "migrations",
        offline_mode=True,
    )


def _create_sample_project(tmp_path: Path) -> Path:
    proj_dir = tmp_path / "sample_repo"
    proj_dir.mkdir()
    (proj_dir / "README.md").write_text("# Sample Repo\nAuthentication uses JWT tokens.\n", encoding="utf-8")
    (proj_dir / "auth.py").write_text(
        "def verify_token(token: str) -> bool:\n    return bool(token)\n",
        encoding="utf-8",
    )
    return proj_dir


def test_phase9_objective_dag_parallel_execution_messaging_and_review(tmp_path: Path) -> None:
    app = create_app(_make_settings(tmp_path))
    proj_dir = _create_sample_project(tmp_path)

    with TestClient(app) as client:
        reg = client.post(
            "/api/v1/projects",
            json={"name": "SampleRepo", "root_path": str(proj_dir), "description": "Auth test repo"},
        )
        assert reg.status_code == 201
        project_id = reg.json()["id"]

        idx = client.post(f"/api/v1/projects/{project_id}/index", json={"incremental": False})
        assert idx.status_code == 200

        # Create & run objective via API
        resp = client.post(
            "/api/v1/collective/objectives",
            json={
                "objective_text": "Investigate the authentication implementation in SampleRepo",
                "project_id": project_id,
                "execution_mode": "collaborative",
                "priority": "high",
                "permission_level": 2,
                "auto_start": True,
            },
        )
        assert resp.status_code == 201
        detail = resp.json()
        obj = detail["objective"]
        assert obj["status"] == "completed"
        assert obj["progress"] == 100
        assert len(detail["tasks"]) == 6
        assert all(t["status"] == "Completed" for t in detail["tasks"])
        assert len(detail["findings"]) >= 4
        assert len(detail["messages"]) >= 5
        assert len(detail["reviews"]) == 1
        assert detail["reviews"][0]["decision"] == "approved"
        assert obj["final_report"]["verified_findings_count"] >= 4

        # Check capability matching & individual agent memory isolation
        caps = client.get("/api/v1/collective/capabilities").json()["capabilities"]
        assert len(caps) >= 18
        atlas_mem = client.get(
            f"/api/v1/collective/agents/agent-atlas/memory?project_id={project_id}"
        ).json()["memories"]
        assert len(atlas_mem) >= 1


def test_phase9_unsupported_claim_conflict_and_approval_gate(tmp_path: Path) -> None:
    app = create_app(_make_settings(tmp_path))
    proj_dir = _create_sample_project(tmp_path)

    with TestClient(app) as client:
        project_id = client.post(
            "/api/v1/projects",
            json={"name": "GateRepo", "root_path": str(proj_dir), "description": "Gate test"},
        ).json()["id"]

        # 1. Sensitive objective in supervised mode triggers Level 3 Approval Gate
        resp = client.post(
            "/api/v1/collective/objectives",
            json={
                "objective_text": "Analyze auth and modify config to fix token check",
                "project_id": project_id,
                "execution_mode": "supervised",
                "permission_level": 3,
                "auto_start": True,
            },
        )
        assert resp.status_code == 201
        detail = resp.json()
        assert detail["objective"]["status"] == "awaiting_approval"
        pending = [a for a in detail["approvals"] if a["status"] == "pending"]
        assert len(pending) == 1

        # Approve and resume -> completes
        dec = client.post(
            f"/api/v1/collective/approvals/{pending[0]['id']}/decide",
            json={"approved": True, "decided_by": "tukaram", "resume": True},
        )
        assert dec.status_code == 200
        assert dec.json()["objective"]["status"] == "completed"

        # 2. Unsupported claim without evidence is challenged by AEGIS
        engine = app.state.collective_engine
        obj_id = detail["objective"]["id"]
        engine.workspace.publish_finding(
            objective_id=obj_id,
            agent_id="agent-nova",
            finding_type="code_observation",
            title="Unbacked Claim",
            content="Claim without any source references",
            project_id=project_id,
            evidence_refs=[],
        )
        review = engine.reasoning.review_objective(obj_id, detail["tasks"][-2]["id"], project_id)
        assert review["decision"] == "revision_requested"
        assert len(review["unsupported_claims"]) >= 1

        # Trigger clarification & re-investigation via API
        conflicts = engine.reasoning.list_conflicts(obj_id)
        assert len(conflicts) >= 1
        inv = client.post(f"/api/v1/collective/conflicts/{conflicts[-1]['id']}/investigate")
        assert inv.status_code == 200

        # 3. Cancel & restart recovery check
        obj2 = client.post(
            "/api/v1/collective/objectives",
            json={
                "objective_text": "Research project files",
                "project_id": project_id,
                "auto_start": False,
            },
        ).json()
        cancelled = client.post(f"/api/v1/collective/objectives/{obj2['objective']['id']}/cancel").json()
        assert cancelled["objective"]["status"] == "cancelled"


def test_phase9_mcp_45_tools_and_collective_handshake(tmp_path: Path) -> None:
    container = NeuronServiceContainer.create(_make_settings(tmp_path))
    mcp = create_mcp_server(container)

    async def _check() -> list[str]:
        tools = await mcp.list_tools()
        return [t.name for t in tools]

    names = asyncio.run(_check())
    assert len(names) == 45
    assert "neuron_create_objective" in names
    assert "neuron_get_collective_report" in names
    assert "neuron_get_conflicts" in names
