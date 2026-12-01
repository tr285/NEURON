"""Phase 8 tests: Living Neural World, 6 Agents, Messaging, CNN Lab, and 34 MCP Tools."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.config import Settings
from backend.integrations.antigravity.context_adapter import NeuronServiceContainer
from backend.integrations.antigravity.tools import NeuronMCPToolbox


def test_world_state_agents_pause_resume_and_task_execution(
    client: TestClient, tmp_path: Path
) -> None:
    repo = tmp_path / "world_repo"
    repo.mkdir()
    (repo / "auth.py").write_text(
        'def authenticate(token: str) -> bool:\n    """Check token."""\n    return bool(token)\n',
        encoding="utf-8",
    )
    pid = client.post("/api/v1/projects", json={"root_path": str(repo), "name": "WorldRepo"}).json()["id"]
    client.post(f"/api/v1/projects/{pid}/index", json={"sync": True})

    state = client.get("/api/v1/world/state").json()
    assert len(state["locations"]) == 15
    assert len(state["agents"]) == 11
    assert {a["name"] for a in state["agents"]} == {
        "ORION", "ATLAS", "NOVA", "ECHO", "SAGE", "AEGIS",
        "TUKARAM", "YASH", "VAISHU", "SHRUSHTI", "HARSHAL",
    }

    # Pause blocks task assignment; resume restores it
    client.post("/api/v1/world/simulation/pause")
    blocked = client.post(
        "/api/v1/world/tasks",
        json={"objective": "Investigate auth", "project_id": pid, "sync": True},
    )
    assert blocked.status_code == 409
    client.post("/api/v1/world/simulation/resume")

    # Assign real task -> agents execute, communicate, and complete with evidence
    task = client.post(
        "/api/v1/world/tasks",
        json={"objective": "Investigate authenticate in auth", "project_id": pid, "sync": True},
    )
    assert task.status_code == 201
    t = task.json()
    assert t["status"] == "completed"
    assert t["progress"] == 100
    assert len(t["messages"]) >= 6
    assert "auth.py" in t["evidence"]

    # Neural activity & health endpoints
    neural = client.get("/api/v1/world/neural/activity").json()
    assert len(neural["regions"]) >= 1
    assert "not biological" in neural["scientific_note"]

    health = client.get("/api/v1/world/health").json()
    assert health["total_tasks"] >= 1
    assert health["total_messages"] >= 6

    # Quality preset & reset
    upd = client.put("/api/v1/world/settings", json={"quality_preset": "high", "simulation_speed": 1.5})
    assert upd.status_code == 200
    assert upd.json()["quality_preset"] == "high"
    reset = client.post("/api/v1/world/simulation/reset").json()
    assert all(a["state"] == "Idle" for a in reset["agents"])


def test_cnn_pipeline_demo_and_user_matrix(client: TestClient) -> None:
    demo = client.post("/api/v1/world/cnn/inspect", json={}).json()
    assert demo["mode"] == "demonstration"
    assert demo["input_shape"] == [16, 16]
    assert len(demo["layers"]) == 5
    assert abs(sum(p["probability"] for p in demo["predictions"]) - 1.0) < 0.02

    custom_grid = [[1.0 if r == c else 0.0 for c in range(8)] for r in range(8)]
    user_res = client.post(
        "/api/v1/world/cnn/inspect",
        json={"matrix": custom_grid, "label": "diag_8x8"},
    ).json()
    assert user_res["mode"] == "user_matrix"
    assert user_res["input_shape"] == [8, 8]


def test_phase8_mcp_tools_and_34_tool_handshake(client: TestClient, tmp_path: Path) -> None:
    settings = Settings(environment="test", db_path=tmp_path / "w_mcp.db", data_dir=tmp_path)
    container = NeuronServiceContainer.create(settings)
    tb = NeuronMCPToolbox(container)

    assert len(tb.neuron_list_agents()["agents"]) == 11
    assert len(tb.neuron_get_world_state()["locations"]) == 15
    assert tb.neuron_get_agent_details("ORION")["name"] == "ORION"
    assigned = tb.neuron_assign_agent_task("Explore workspace")
    assert assigned["status"] == "completed"
    assert len(tb.neuron_get_agent_tasks()["tasks"]) >= 1
    assert len(tb.neuron_get_agent_conversations()["messages"]) >= 1
    assert len(tb.neuron_get_world_activity()["events"]) >= 1
    assert "regions" in tb.neuron_get_neural_activity()
    assert tb.neuron_get_world_health()["total_tasks"] >= 1

    hs = client.post("/api/v1/antigravity/test").json()
    assert hs["connected"] is True
    assert hs["tools_count"] >= 34
