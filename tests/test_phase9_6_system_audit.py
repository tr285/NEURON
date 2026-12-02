"""Phase 9.6: Complete System-Wide QA Audit (All 45 MCP Tools, File Intelligence, Cognitive, CNN, & Security)."""

from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.config import PROJECT_ROOT, Settings
from backend.integrations.antigravity.context_adapter import NeuronServiceContainer
from backend.integrations.antigravity.server import create_mcp_server
from backend.integrations.antigravity.tools import NeuronMCPToolbox
from backend.main import create_app


def _make_settings(tmp_path: Path) -> Settings:
    return Settings(
        data_dir=tmp_path / "data",
        db_path=tmp_path / "data" / "neuron.db",
        migrations_dir=PROJECT_ROOT / "database" / "migrations",
        offline_mode=True,
    )


def _create_rich_project(tmp_path: Path) -> Path:
    proj = tmp_path / "qa_repo"
    proj.mkdir()
    (proj / ".gitignore").write_text("ignored.py\n", encoding="utf-8")
    (proj / "ignored.py").write_text("SECRET_IGNORED = 1\n", encoding="utf-8")
    (proj / "README.md").write_text("# QA Repo\nArchitecture overview and auth notes.\n", encoding="utf-8")
    (proj / "app.py").write_text(
        'API_KEY = "sk-testsecretvalue1234567890abcdef"\n'
        "def authenticate(user: str) -> bool:\n    return bool(user)\n",
        encoding="utf-8",
    )
    (proj / "web.ts").write_text("export function renderLab(id: string): string { return id; }\n", encoding="utf-8")
    (proj / "config.json").write_text('{"port": 8765}\n', encoding="utf-8")
    (proj / "settings.yaml").write_text("mode: local\n", encoding="utf-8")
    (proj / "pyproject.toml").write_text('[project]\nname = "qa"\n', encoding="utf-8")
    (proj / "blob.bin").write_bytes(b"\x00\x01\x02\xff\xfe\xfd")
    return proj


def test_phase9_6_all_45_mcp_tools_executed_against_real_data(tmp_path: Path) -> None:
    """Execute all 45 MCP tools against real indexed project, memory, graph, and collective state."""
    settings = _make_settings(tmp_path)
    container = NeuronServiceContainer.create(settings)
    mcp = create_mcp_server(container)

    async def _discover() -> list[str]:
        return [t.name for t in await mcp.list_tools()]

    tool_names = asyncio.run(_discover())
    assert len(tool_names) >= 45

    proj_dir = _create_rich_project(tmp_path)
    proj = container.project_manager.register_project(
        name="QARepo", root_path=str(proj_dir), description="QA audit repo"
    )
    pid = proj["id"]
    container.indexing_pipeline.run_index_sync(pid)
    container.graph_engine.sync_project_graph(pid)

    mem = container.memory_engine.create_memory(
        project_id=pid,
        category="decision",
        title="Use Local SQLite",
        content="Store all state in local SQLite WAL mode.",
        source="adr",
        sources=[{"source_type": "decision", "source_path": "README.md"}],
    )
    # Regression test DEFECT-9.6-01: promote verified agent memory to shared MemoryEngine
    amem = container.collective_engine.agent_memory.record_memory(
        agent_id="agent-atlas",
        memory_type="finding",
        title="Promoted QA Finding",
        content="Verified SQLite WAL mode finding.",
        project_id=pid,
        confidence=0.9,
    )
    promoted = container.collective_engine.agent_memory.promote_verified_to_project_memory(
        amem["id"], pid, verified_by="agent-aegis"
    )
    assert promoted is not None and promoted["id"] is not None
    obj = container.collective_engine.create_objective(
        objective_text="Investigate QA Repo architecture",
        project_id=pid,
        execution_mode="collaborative",
        auto_start=True,
    )
    oid = obj["objective"]["id"]

    proj_files = container.indexing_pipeline.list_project_files(pid)
    app_file_id = next(f["id"] for f in proj_files if f["relative_path"] == "app.py")

    tb = NeuronMCPToolbox(container)

    # Execute every single one of the 45 MCP tools
    calls = {
        "neuron_list_projects": tb.neuron_list_projects(),
        "neuron_get_project_overview": tb.neuron_get_project_overview(pid),
        "neuron_get_project_architecture": tb.neuron_get_project_architecture(pid),
        "neuron_search_files": tb.neuron_search_files("authenticate", project_id=pid),
        "neuron_get_file_summary": tb.neuron_get_file_summary(app_file_id),
        "neuron_get_related_files": tb.neuron_get_related_files(pid, "authenticate"),
        "neuron_get_code_symbols": tb.neuron_get_code_symbols(query="authenticate", project_id=pid),
        "neuron_search_memory": tb.neuron_search_memory(query="SQLite", project_id=pid),
        "neuron_get_recent_decisions": tb.neuron_get_recent_decisions(pid),
        "neuron_get_known_issues": tb.neuron_get_known_issues(pid),
        "neuron_get_verified_solutions": tb.neuron_get_verified_solutions(pid),
        "neuron_get_knowledge_graph": tb.neuron_get_knowledge_graph(pid),
        "neuron_prepare_task_context": (ctx := tb.neuron_prepare_task_context("Check auth", project_id=pid)),
        "neuron_get_context_package": tb.neuron_get_context_package(ctx["package_id"]),
        "neuron_generate_report": tb.neuron_generate_report(pid),
        "neuron_get_indexing_status": tb.neuron_get_indexing_status(pid),
        "neuron_get_system_status": tb.neuron_get_system_status(),
        "neuron_get_project_insights": tb.neuron_get_project_insights(pid),
        "neuron_get_project_health": tb.neuron_get_project_health(pid),
        "neuron_get_recent_changes": tb.neuron_get_recent_changes(pid),
        "neuron_get_change_impact": tb.neuron_get_change_impact(pid, "app.py"),
        "neuron_get_stale_knowledge": tb.neuron_get_stale_knowledge(pid),
        "neuron_get_recommended_actions": tb.neuron_get_recommended_actions(pid),
        "neuron_run_knowledge_maintenance": tb.neuron_run_knowledge_maintenance(pid),
        "neuron_get_monitoring_status": tb.neuron_get_monitoring_status(pid),
        "neuron_get_world_state": tb.neuron_get_world_state(),
        "neuron_list_agents": tb.neuron_list_agents(),
        "neuron_get_agent_details": tb.neuron_get_agent_details("ORION"),
        "neuron_get_agent_tasks": tb.neuron_get_agent_tasks(),
        "neuron_assign_agent_task": tb.neuron_assign_agent_task("Review QA Repo", project_id=pid),
        "neuron_get_agent_conversations": tb.neuron_get_agent_conversations(),
        "neuron_get_world_activity": tb.neuron_get_world_activity(),
        "neuron_get_neural_activity": tb.neuron_get_neural_activity(),
        "neuron_get_world_health": tb.neuron_get_world_health(),
        "neuron_create_objective": (obj2 := tb.neuron_create_objective("Check QA files", project_id=pid, auto_start=False)),
        "neuron_get_objective_status": tb.neuron_get_objective_status(oid),
        "neuron_get_execution_plan": tb.neuron_get_execution_plan(oid),
        "neuron_get_agent_capabilities": tb.neuron_get_agent_capabilities(),
        "neuron_get_shared_workspace": tb.neuron_get_shared_workspace(objective_id=oid, project_id=pid),
        "neuron_get_agent_memory": tb.neuron_get_agent_memory("agent-atlas", project_id=pid),
        "neuron_get_collaboration_history": tb.neuron_get_collaboration_history(oid),
        "neuron_get_conflicts": tb.neuron_get_conflicts(oid),
        "neuron_get_review_results": tb.neuron_get_review_results(oid),
        "neuron_get_pending_approvals": tb.neuron_get_pending_approvals(oid),
        "neuron_get_collective_report": tb.neuron_get_collective_report(oid),
    }

    assert set(calls.keys()).issubset(set(tool_names))
    for name, result in calls.items():
        assert isinstance(result, dict), f"{name} did not return dict"
        assert "error" not in result, f"{name} returned error: {result}"

    # Verify .gitignore excluded ignored.py and secret raw value never leaks
    files = container.indexing_pipeline.list_project_files(pid)
    rel_paths = {f["relative_path"] for f in files}
    assert "ignored.py" not in rel_paths
    assert "app.py" in rel_paths
    assert "sk-testsecretvalue1234567890abcdef" not in str(calls["neuron_prepare_task_context"])
    assert mem["id"] is not None
    assert obj2["objective"]["id"] is not None


def test_phase9_6_cnn_numerical_and_orion_manager_grounded(tmp_path: Path) -> None:
    """Verify deterministic CNN numerical outputs and ORION manager status report grounding."""
    app = create_app(_make_settings(tmp_path))

    with TestClient(app) as client:
        cnn = client.post("/api/v1/world/cnn/inspect", json={}).json()
        assert cnn["mode"] == "demonstration"
        assert cnn["flattened_length"] == 147
        probs = [p["probability"] for p in cnn["predictions"]]
        assert len(probs) == 3
        assert abs(sum(probs) - 1.0) < 1e-3

        mgr = client.post(
            "/api/v1/collective/manager/status-report",
            json={"query": "ORION, give me the status report.", "speak": False},
        )
        assert mgr.status_code == 200
        data = mgr.json()
        assert len(data["agents"]) == 11
        assert "ORION Manager Report" in data["spoken_summary"]
