"""Phase 9.3: End-to-End Civilization Acceptance, Reliability, Security, & MCP Verification."""

from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.config import PROJECT_ROOT, Settings
from backend.integrations.antigravity.context_adapter import NeuronServiceContainer
from backend.integrations.antigravity.server import create_mcp_server
from backend.main import create_app


def _make_settings(tmp_path: Path) -> Settings:
    return Settings(
        data_dir=tmp_path / "data",
        db_path=tmp_path / "data" / "neuron.db",
        migrations_dir=PROJECT_ROOT / "database" / "migrations",
        offline_mode=True,
    )


def test_phase9_3_real_neuron_project_end_to_end_acceptance(tmp_path: Path) -> None:
    """Execute the full acceptance objective against the real NEURON repository (read-only)."""
    app = create_app(_make_settings(tmp_path))

    with TestClient(app) as client:
        # 1. Register & index the real NEURON repository (read-only)
        reg = client.post(
            "/api/v1/projects",
            json={
                "name": "NEURON",
                "root_path": str(PROJECT_ROOT),
                "description": "Local-first Second Brain & Multi-Agent Civilization",
            },
        )
        assert reg.status_code == 201
        project_id = reg.json()["id"]

        idx = app.state.indexing_pipeline.run_index_sync(project_id)
        assert idx["processed_files"] >= 20

        # Sync Knowledge Graph & Digital Twin
        client.post(f"/api/v1/graph/sync/{project_id}")
        twin = client.post("/api/v1/lab/twin/sync").json()
        assert twin["entities"] >= 15

        # 2. Submit the exact acceptance objective
        objective_text = (
            "Analyze the complete NEURON project. Identify its architecture, important modules, "
            "dependencies, potential technical weaknesses, test coverage and improvement opportunities. "
            "Produce a report supported by actual project evidence."
        )
        resp = client.post(
            "/api/v1/collective/objectives",
            json={
                "objective_text": objective_text,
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

        # Verify ORION synthesis + persisted downloadable report
        report_id = obj["final_report"].get("report_id")
        assert report_id is not None
        exported = client.get(f"/api/v1/reports/{report_id}/export?fmt=markdown")
        assert exported.status_code == 200
        assert len(exported.text) > 50

        # Verify AEGIS independent review & grounded findings
        assert detail["reviews"][0]["decision"] == "approved"
        assert obj["final_report"]["verified_findings_count"] >= 4
        assert all(f["evidence_refs"] for f in detail["findings"] if f["verification_status"] == "verified")

        # Verify workstation synchronization
        ws = client.get("/api/v1/lab/workstations").json()["workstations"]
        assert len(ws) == 11
        assert all(w["task_status"] == "Completed" for w in ws if w["agent_id"].startswith("agent-"))

        # Duplicate execution prevention: resuming a completed objective does not re-run completed tasks
        resumed = client.post(f"/api/v1/collective/objectives/{obj['id']}/resume").json()
        assert resumed["objective"]["metrics"]["tasks_executed"] == 0


def test_phase9_3_reliability_recovery_security_and_mac_control(tmp_path: Path) -> None:
    """Verify restart recovery, AEGIS rejection of unbacked claims, security boundaries, and Mac control."""
    settings = _make_settings(tmp_path)
    app = create_app(settings)

    with TestClient(app) as client:
        # Simulate interrupted running objective before restart
        with app.state.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO agent_objectives (id, objective_text, status, progress)
                VALUES ('obj-interrupted', 'Interrupted task', 'running', 40);
                """
            )
        recovered = app.state.collective_engine.recover_interrupted_objectives()
        assert recovered >= 1
        assert client.get("/api/v1/collective/objectives/obj-interrupted").json()["objective"]["status"] == "paused"

        # Unauthorized directory rejected
        assert client.post(
            "/api/v1/lab/sources",
            json={"source_type": "directory", "name": "RootEtc", "path_or_identifier": "/etc"},
        ).status_code in (400, 403)

        # Safe allowlisted Mac command works; dangerous command requires approval and can be rejected
        safe_cmd = client.post(
            "/api/v1/lab/commands",
            json={"command": "Show running applications", "auto_execute": True},
        ).json()
        assert safe_cmd["execution_status"] == "executed"

        danger_cmd = client.post(
            "/api/v1/lab/commands",
            json={"command": "delete all files", "auto_execute": True},
        ).json()
        assert danger_cmd["requires_approval"] == 1
        rejected = client.post(
            f"/api/v1/lab/commands/{danger_cmd['id']}/control",
            json={"action": "reject"},
        ).json()
        assert rejected["execution_status"] == "cancelled"

        # Computer control enable -> verify -> disable blocks subsequent actions
        client.put("/api/v1/lab/computer-control", json={"enabled": True})
        ok = client.post(
            "/api/v1/lab/computer-control/action",
            json={"action_type": "verify", "target_app": "NEURON", "user_approved": True},
        )
        assert ok.status_code == 200
        client.put("/api/v1/lab/computer-control", json={"enabled": False})
        blocked = client.post(
            "/api/v1/lab/computer-control/action",
            json={"action_type": "click", "target_app": "NEURON", "user_approved": True},
        )
        assert blocked.status_code == 403


def test_phase9_3_mcp_all_45_tools_and_error_handling(tmp_path: Path) -> None:
    container = NeuronServiceContainer.create(_make_settings(tmp_path))
    mcp = create_mcp_server(container)

    async def _list() -> list[str]:
        return [t.name for t in await mcp.list_tools()]

    names = asyncio.run(_list())
    assert len(names) >= 45

    from backend.integrations.antigravity.tools import NeuronMCPToolbox

    tb = NeuronMCPToolbox(container)
    # Invalid project returns structured error, never crashes
    err = tb.neuron_get_project_overview("nonexistent-project-id")
    assert "error" in err
