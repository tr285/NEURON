"""Phase 10 verification tests: Independent NEURON intelligence & Antigravity credit isolation."""

from __future__ import annotations

import asyncio
import json
import subprocess
from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.config import PROJECT_ROOT, Settings
from backend.integrations.antigravity.context_adapter import NeuronServiceContainer
from backend.integrations.antigravity.server import create_mcp_server
from backend.integrations.antigravity.tools import NeuronMCPToolbox
from backend.main import create_app


def _init_git_repo(ws: Path) -> None:
    ws.mkdir(parents=True, exist_ok=True)
    (ws / "app.py").write_text("def greet():\n    return 'hello'\n", encoding="utf-8")
    subprocess.run(["git", "init"], cwd=str(ws), check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@neuron.local"], cwd=str(ws), check=True)
    subprocess.run(["git", "config", "user.name", "NEURON Test"], cwd=str(ws), check=True)
    subprocess.run(["git", "add", "."], cwd=str(ws), check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=str(ws), check=True, capture_output=True)


def test_mcp_server_preserves_tools_and_adds_phase10_tools(tmp_path: Path) -> None:
    settings = Settings(
        data_dir=tmp_path,
        db_path=tmp_path / "mcp_p10.db",
        migrations_dir=PROJECT_ROOT / "database" / "migrations",
    )
    container = NeuronServiceContainer.create(settings)
    mcp = create_mcp_server(container)
    tool_names = {t.name for t in mcp._tool_manager.list_tools()}

    # Existing tools preserved
    for expected in (
        "neuron_list_projects",
        "neuron_get_project_overview",
        "neuron_prepare_task_context",
        "neuron_search_memory",
        "neuron_get_system_status",
        # New Phase 10 independent coding & usage tools
        "neuron_submit_agent_task",
        "neuron_get_agent_task_status",
        "neuron_review_task_changes",
        "neuron_get_provider_usage",
    ):
        assert expected in tool_names

    ws = tmp_path / "repo"
    _init_git_repo(ws)
    proj = container.project_manager.register_project(str(ws), name="McpPhase10")
    container.indexing_pipeline.run_index_sync(proj["id"])

    toolbox = NeuronMCPToolbox(container)
    usage = toolbox.neuron_get_provider_usage()
    assert usage["antigravity_ai_invoked"] is False
    assert usage["antigravity_credits_used"] == 0
    assert usage["antigravity_endpoints_configured"] == 0

    # Submitting task with no enabled providers degrades to unavailable without Antigravity fallback
    for p in container.online_registry.list_providers():
        container.online_registry.set_provider_enabled(p["name"], False)
    res = asyncio.run(toolbox.neuron_submit_agent_task(project_id=proj["id"], prompt="Add farewell helper"))
    assert res["antigravity_ai_invoked"] is False
    assert res["task"]["status"] == "unavailable"


def test_agent_and_ai_api_endpoints_and_credit_isolation(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("NEURON_DISABLE_KEYCHAIN", "1")
    settings = Settings(
        data_dir=tmp_path,
        db_path=tmp_path / "api_p10.db",
        migrations_dir=PROJECT_ROOT / "database" / "migrations",
    )
    ws = tmp_path / "api_repo"
    _init_git_repo(ws)

    app = create_app(settings)
    with TestClient(app) as client:
        # 1. AI provider status & usage endpoints
        st = client.get("/api/v1/ai/providers/status")
        assert st.status_code == 200
        st_data = st.json()
        assert st_data["free_only_enforced"] is True
        assert st_data["local_model_required"] is False
        assert st_data["antigravity_ai_enabled"] is False
        for p in st_data["providers"]:
            assert "antigravity" not in p["name"].lower()
            assert "antigravity" not in p["base_url"].lower()

        us = client.get("/api/v1/ai/usage")
        assert us.status_code == 200
        us_data = us.json()
        assert us_data["antigravity_ai_invoked"] is False
        assert us_data["antigravity_credits_used"] == 0

        # 2. Register project & index
        proj = app.state.project_manager.register_project(str(ws), name="AgentApiRepo")
        app.state.indexing_pipeline.run_index_sync(proj["id"])

        # 3. Mock cloud router (no Antigravity, no local model)
        class _FakeResp:
            provider_name = "openrouter"
            model_id = "qwen/qwen-2.5-coder-32b-instruct:free"
            cost_usd = 0.0
            latency_ms = 25.0
            raw_usage = {"prompt_tokens": 50, "completion_tokens": 75}
            text = json.dumps(
                {
                    "task_summary": "Add farewell()",
                    "files": ["app.py"],
                    "operations": [
                        {
                            "file_path": "app.py",
                            "operation_type": "modify",
                            "content": "def greet():\n    return 'hello'\n\ndef farewell():\n    return 'bye'\n",
                            "explanation": "Add farewell function",
                        }
                    ],
                }
            )

        async def _fake_route(**kwargs):
            return _FakeResp()

        monkeypatch.setattr(app.state.model_router, "route_and_generate", _fake_route)

        created = client.post(
            "/api/v1/agent/tasks",
            json={"project_id": proj["id"], "prompt": "Add farewell function", "mode": "controlled"},
        )
        assert created.status_code == 201
        task_id = created.json()["id"]
        assert created.json()["status"] == "awaiting_approval"

        fetched = client.get(f"/api/v1/agent/tasks/{task_id}")
        assert fetched.status_code == 200
        assert fetched.json()["id"] == task_id

        # Approve & execute -> generates diff & modifies file inside workspace
        approved = client.post(f"/api/v1/agent/tasks/{task_id}/approve", json={"user_approved": True})
        assert approved.status_code == 200
        assert approved.json()["status"] == "completed"
        assert "def farewell()" in (ws / "app.py").read_text(encoding="utf-8")

        diff_res = client.get(f"/api/v1/coding/tasks/{task_id}/diff")
        assert diff_res.status_code == 200
        assert len(diff_res.json()["applied_patches"]) >= 1

        # Verify usage endpoint reflects tokens & zero Antigravity credits
        us_after = client.get("/api/v1/ai/usage").json()
        assert us_after["tasks_executed"] >= 1
        assert us_after["total_tokens"] == 125
        assert us_after["estimated_cost_usd"] == 0.0
        assert us_after["antigravity_ai_invoked"] is False
        assert us_after["antigravity_credits_used"] == 0

        # Cancel flow on another task
        created2 = client.post(
            "/api/v1/agent/tasks",
            json={"project_id": proj["id"], "prompt": "Add another helper", "mode": "controlled"},
        )
        t2_id = created2.json()["id"]
        cancelled = client.post(f"/api/v1/agent/tasks/{t2_id}/cancel")
        assert cancelled.status_code == 200
        assert cancelled.json()["status"] == "cancelled"
