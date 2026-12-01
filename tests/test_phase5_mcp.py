"""Phase 5 tests: Real MCP stdio client/server, all 17 tools, security, and config installer."""

from __future__ import annotations

import json
import time
from pathlib import Path

import anyio
from fastapi.testclient import TestClient
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from backend.core.config import PROJECT_ROOT, Settings
from backend.integrations.antigravity.config import AntigravityConfigInstaller
from backend.integrations.antigravity.context_adapter import NeuronServiceContainer
from backend.integrations.antigravity.tools import NeuronMCPToolbox

EXPECTED_TOOLS = {
    "neuron_list_projects",
    "neuron_get_project_overview",
    "neuron_get_project_architecture",
    "neuron_search_files",
    "neuron_get_file_summary",
    "neuron_get_related_files",
    "neuron_get_code_symbols",
    "neuron_search_memory",
    "neuron_get_recent_decisions",
    "neuron_get_known_issues",
    "neuron_get_verified_solutions",
    "neuron_get_knowledge_graph",
    "neuron_prepare_task_context",
    "neuron_get_context_package",
    "neuron_generate_report",
    "neuron_get_indexing_status",
    "neuron_get_system_status",
}


def test_mcp_stdio_handshake_discovery_and_live_tool_call(tmp_path: Path) -> None:
    db_path = tmp_path / "mcp_stdio.db"
    repo = tmp_path / "sample_repo"
    repo.mkdir()
    (repo / "auth.py").write_text(
        'def authenticate_user(token: str) -> bool:\n    """Validate token."""\n    return bool(token)\n',
        encoding="utf-8",
    )

    # Seed isolated DB
    settings = Settings(environment="test", db_path=db_path, data_dir=tmp_path)
    container = NeuronServiceContainer.create(settings)
    proj = container.project_manager.register_project(repo, name="MCPDemo")
    container.indexing_pipeline.run_index_sync(proj["id"])

    venv_python = PROJECT_ROOT / ".venv" / "bin" / "python"
    params = StdioServerParameters(
        command=str(venv_python),
        args=["-m", "backend.integrations.antigravity.server"],
        cwd=str(PROJECT_ROOT),
        env={"NEURON_DB_PATH": str(db_path), "NEURON_ENVIRONMENT": "test"},
    )

    async def _run_client() -> dict:
        t0 = time.perf_counter()
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                init_res = await session.initialize()
                init_ms = (time.perf_counter() - t0) * 1000
                tools_res = await session.list_tools()
                tool_names = {t.name for t in tools_res.tools}

                list_res = await session.call_tool("neuron_list_projects", {})
                ctx_res = await session.call_tool(
                    "neuron_prepare_task_context",
                    {
                        "task_description": "Fix authenticate_user bug in MCPDemo",
                        "project_id": proj["id"],
                        "context_budget": 2000,
                    },
                )
                return {
                    "server_name": init_res.server_info.name if init_res.server_info else "",
                    "init_ms": init_ms,
                    "tool_names": tool_names,
                    "list_res": list_res,
                    "ctx_res": ctx_res,
                }

    out = anyio.run(_run_client)
    assert out["server_name"] == "NEURON"
    assert EXPECTED_TOOLS.issubset(out["tool_names"])
    assert not out["list_res"].is_error
    assert not out["ctx_res"].is_error

    ctx_payload = json.loads(out["ctx_res"].content[0].text)
    assert ctx_payload["project_id"] == proj["id"]
    assert ctx_payload["estimated_token_count"] <= 2000
    assert any(f["relative_path"] == "auth.py" for f in ctx_payload["relevant_files"])


def test_all_17_mcp_tools_and_security_boundaries(tmp_path: Path) -> None:
    db_path = tmp_path / "tools.db"
    repo = tmp_path / "demo_app"
    repo.mkdir()
    (repo / "api.py").write_text(
        "import os\ndef login_route():\n    return True\n",
        encoding="utf-8",
    )

    settings = Settings(environment="test", db_path=db_path, data_dir=tmp_path)
    container = NeuronServiceContainer.create(settings)
    proj = container.project_manager.register_project(repo, name="DemoApp")
    pid = proj["id"]
    container.indexing_pipeline.run_index_sync(pid)
    container.graph_engine.sync_project_graph(pid)
    container.memory_engine.create_memory(
        title="Login Policy",
        content="Require valid session token.",
        project_id=pid,
    )
    container.memory_engine.create_decision(
        title="Use FastAPI",
        context="Need async API",
        decision="Use FastAPI",
        project_id=pid,
    )
    container.memory_engine.create_issue(
        project_id=pid,
        title="Timeout on login",
        description="Slow lookup",
        solution="Add index",
        verified=True,
        source_evidence="api.py:L2",
    )

    tb = NeuronMCPToolbox(container)

    assert len(tb.neuron_list_projects()["projects"]) == 1
    assert tb.neuron_get_project_overview(pid)["project"]["id"] == pid
    assert tb.neuron_get_project_architecture(pid)["project_id"] == pid

    files_hit = tb.neuron_search_files("login_route", project_id=pid)
    assert files_hit["count"] == 1
    file_id = files_hit["files"][0]["id"]

    assert tb.neuron_get_file_summary(file_id)["relative_path"] == "api.py"
    assert len(tb.neuron_get_related_files(pid, "login_route")["related_files"]) == 1
    assert len(tb.neuron_get_code_symbols("login_route", project_id=pid)["symbols"]) == 1
    assert tb.neuron_search_memory("session", project_id=pid)["count"] >= 1
    assert len(tb.neuron_get_recent_decisions(pid)["decisions"]) == 1
    assert len(tb.neuron_get_known_issues(pid)["issues"]) == 1
    assert len(tb.neuron_get_verified_solutions(pid)["verified_solutions"]) == 1
    assert len(tb.neuron_get_knowledge_graph(project_id=pid)["nodes"]) >= 2

    ctx = tb.neuron_prepare_task_context("Fix login_route timeout", project_id=pid, context_budget=3000)
    assert ctx["package_id"]
    assert tb.neuron_get_context_package(ctx["package_id"])["package_id"] == ctx["package_id"]

    rep = tb.neuron_generate_report(pid, "project_overview")
    assert rep["project_id"] == pid
    assert tb.neuron_get_indexing_status(pid)["file_count"] == 1
    assert tb.neuron_get_system_status()["database"]["integrity_ok"] is True

    # Security boundaries: unauthorized project & path traversal & secret redaction
    unauth = tb.neuron_get_project_overview("non-existent-id")
    assert unauth["error"]["code"] == "UNAUTHORIZED_PROJECT"

    trav = tb.neuron_get_project_overview("../etc/passwd")
    assert trav["error"]["code"] == "INVALID_PROJECT_ID"

    redacted = tb.guard.sanitize_payload({"val": "AKIA1234567890ABCDEF"})
    assert "AKIA1234567890ABCDEF" not in redacted["val"]
    assert "REDACTED" in redacted["val"]


def test_antigravity_config_installer_preserves_existing_and_backs_up(tmp_path: Path) -> None:
    ws = tmp_path / "workspace"
    cfg_dir = ws / ".agents"
    cfg_dir.mkdir(parents=True)
    cfg_path = cfg_dir / "mcp_config.json"
    cfg_path.write_text(
        json.dumps({"mcpServers": {"other_tool": {"command": "echo"}}}, indent=2),
        encoding="utf-8",
    )

    installer = AntigravityConfigInstaller(repo_root=PROJECT_ROOT)
    res = installer.install(scope="workspace", workspace_root=ws)
    assert res["installed"] is True
    assert res["backup_path"] is not None
    assert Path(res["backup_path"]).exists()

    updated = json.loads(cfg_path.read_text(encoding="utf-8"))
    assert "other_tool" in updated["mcpServers"]
    assert "neuron" in updated["mcpServers"]

    uninst = installer.uninstall(scope="workspace", workspace_root=ws)
    assert uninst["removed"] is True
    after = json.loads(cfg_path.read_text(encoding="utf-8"))
    assert "other_tool" in after["mcpServers"]
    assert "neuron" not in after["mcpServers"]


def test_antigravity_api_status_and_handshake(client: TestClient) -> None:
    st = client.get("/api/v1/antigravity/status")
    assert st.status_code == 200
    assert "workspace_config" in st.json()

    hs = client.post("/api/v1/antigravity/test")
    assert hs.status_code == 200
    data = hs.json()
    assert data["connected"] is True
    assert data["tools_count"] >= 17
    assert data["sample_status_ok"] is True
