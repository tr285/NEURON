"""OpenRouter provider integration tests (mocked HTTP + live Keychain verification)."""

from __future__ import annotations

import asyncio
import json
import subprocess
from pathlib import Path

import httpx
import pytest

from backend.coding.coding_engine import AutonomousCodingEngine
from backend.coding.debugging_engine import AutonomousDebuggingEngine
from backend.coding.execution_engine import ExecutionEngine
from backend.coding.git_engine import GitManagementEngine
from backend.coding.patch_engine import FilePatchEngine
from backend.coding.repo_intelligence import RepositoryIntelligenceEngine
from backend.coding.verification_engine import VerificationEngine
from backend.cognitive.online_registry import OnlineModelRegistry
from backend.cognitive.router import ModelRouter, ModelUnavailableError
from backend.core.config import PROJECT_ROOT
from backend.graph.service import KnowledgeGraphEngine
from backend.indexing.pipeline import IndexingPipeline
from backend.indexing.projects import ProjectManager
from backend.security.autonomous import AutonomousPermissionManager
from backend.security.keychain import MacOSKeychainStore
from database.connection import DatabaseManager
from database.migrator import MigrationRunner


@pytest.fixture()
def openrouter_db(tmp_path: Path) -> DatabaseManager:
    db = DatabaseManager(tmp_path / "openrouter_test.db")
    MigrationRunner(db, PROJECT_ROOT / "database" / "migrations").apply_pending()
    return db


def test_openrouter_mocked_discovery_free_policy_and_streaming(
    openrouter_db: DatabaseManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("NEURON_DISABLE_KEYCHAIN", "1")

    async def _run() -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            assert request.headers.get("Authorization") == "Bearer sk-or-v1-mocked-secret"
            if request.url.path.endswith("/models") and request.method == "GET":
                return httpx.Response(
                    200,
                    json={
                        "data": [
                            {
                                "id": "openrouter/free",
                                "name": "Free Models Router",
                                "context_length": 32768,
                                "pricing": {"prompt": "0", "completion": "0"},
                            },
                            {
                                "id": "qwen/qwen-2.5-coder-32b-instruct:free",
                                "name": "Qwen 2.5 Coder 32B (free)",
                                "context_length": 32768,
                                "pricing": {"prompt": "0", "completion": "0"},
                            },
                            {
                                "id": "anthropic/claude-3.5-sonnet",
                                "name": "Claude 3.5 Sonnet (paid)",
                                "context_length": 200000,
                                "pricing": {"prompt": "0.003", "completion": "0.015"},
                            },
                        ]
                    },
                )
            if request.url.path.endswith("/chat/completions"):
                body = json.loads(request.content.decode("utf-8"))
                if body.get("stream"):
                    sse = (
                        'data: {"choices":[{"delta":{"content":"def add(a, b):"}}]}\n\n'
                        'data: {"choices":[{"delta":{"content":" return a + b"}}]}\n\n'
                        "data: [DONE]\n\n"
                    )
                    return httpx.Response(
                        200,
                        content=sse.encode("utf-8"),
                        headers={"content-type": "text/event-stream"},
                    )
                return httpx.Response(
                    200,
                    json={
                        "choices": [{"message": {"content": "ok"}}],
                        "usage": {"prompt_tokens": 12, "completion_tokens": 4},
                    },
                )
            return httpx.Response(404, text="not found")

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        reg = OnlineModelRegistry(
            openrouter_db,
            keychain=MacOSKeychainStore(use_system_keychain=False),
            http_client=client,
        )
        reg.set_api_key("openrouter", "sk-or-v1-mocked-secret")
        health = await reg.check_provider_health("openrouter")
        assert health["healthy"] is True
        assert health["discovered_models"] == 3

        avail_ids = {m.model_id for m in reg.list_available_models(include_paid=False)}
        assert "openrouter/free" in avail_ids
        assert "qwen/qwen-2.5-coder-32b-instruct:free" in avail_ids
        assert "anthropic/claude-3.5-sonnet" not in avail_ids

        router = ModelRouter(reg)
        # Paid model ID must be rejected when allow_paid=False
        with pytest.raises(ModelUnavailableError):
            await router.route_and_generate(
                messages=[{"role": "user", "content": "hello"}],
                preferred_provider="openrouter",
                preferred_model="anthropic/claude-3.5-sonnet",
                allow_paid=False,
            )

        # Complex coding task should prefer specialized :free coder over openrouter/free
        decision = router.select_candidates(
            prompt="Implement a multi-file Python calculator with tests",
            complexity="complex",
            preferred_provider="openrouter",
        )
        assert decision.candidates[0].model_id == "qwen/qwen-2.5-coder-32b-instruct:free"

        # Streaming test
        chunks: list[str] = []
        async for ch in router.route_and_stream(
            messages=[{"role": "user", "content": "write add"}],
            preferred_provider="openrouter",
            preferred_model="qwen/qwen-2.5-coder-32b-instruct:free",
        ):
            chunks.append(ch)
        assert "".join(chunks) == "def add(a, b): return a + b"
        await client.aclose()

    asyncio.run(_run())


def test_openrouter_live_verification_if_configured(tmp_path: Path) -> None:
    """Live end-to-end verification against OpenRouter using macOS Keychain key."""
    kc = MacOSKeychainStore(use_system_keychain=True)
    live_key = kc.get_secret("openrouter", "api_key")
    if not live_key:
        pytest.skip("No live OpenRouter API key configured in macOS Keychain.")

    async def _run() -> None:
        db = DatabaseManager(tmp_path / "live_or.db")
        MigrationRunner(db, PROJECT_ROOT / "database" / "migrations").apply_pending()

        reg = OnlineModelRegistry(db, keychain=kc)
        # Ensure other providers are disabled so this strictly tests OpenRouter live
        for p in reg.list_providers():
            if p["name"] != "openrouter":
                reg.set_provider_enabled(p["name"], False)

        health = await reg.check_provider_health("openrouter")
        assert health["healthy"] is True, f"OpenRouter health check failed: {health}"
        assert health["discovered_models"] > 0

        free_models = reg.list_available_models(include_paid=False)
        assert len(free_models) > 0

        # Prepare isolated temporary git workspace
        ws = tmp_path / "calc_repo"
        ws.mkdir()
        subprocess.run(["git", "init"], cwd=str(ws), check=True, capture_output=True)
        subprocess.run(["git", "config", "user.email", "neuron@local"], cwd=str(ws), check=True)
        subprocess.run(["git", "config", "user.name", "NEURON"], cwd=str(ws), check=True)
        (ws / "pyproject.toml").write_text('[project]\nname = "calc"\n', encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=str(ws), check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=str(ws), check=True, capture_output=True)

        pm = ProjectManager(db)
        proj = pm.register_project(str(ws), name="LiveCalcTest")
        idx = IndexingPipeline(db)
        idx.run_index_sync(proj["id"])
        graph = KnowledgeGraphEngine(db)
        repo_intel = RepositoryIntelligenceEngine(db, pm, idx, graph)
        router = ModelRouter(reg)
        patch_engine = FilePatchEngine(db)
        git_engine = GitManagementEngine()
        perm = AutonomousPermissionManager(db)
        exec_engine = ExecutionEngine(db, perm)
        ver_engine = VerificationEngine(exec_engine)
        dbg_engine = AutonomousDebuggingEngine(router, patch_engine, ver_engine)
        coding_engine = AutonomousCodingEngine(
            db_manager=db,
            project_manager=pm,
            repo_intelligence=repo_intel,
            model_router=router,
            patch_engine=patch_engine,
            git_engine=git_engine,
            execution_engine=exec_engine,
            verification_engine=ver_engine,
            debugging_engine=dbg_engine,
            permission_manager=perm,
        )

        prompt = (
            "Create a Python calculator module `calculator.py` with add, subtract, multiply, divide "
            "(raising ValueError on division by zero and TypeError on non-numeric inputs), "
            "unit tests in `tests/test_calculator.py`, and `README.md` documentation."
        )
        task = await coding_engine.start_task(
            project_id=proj["id"],
            prompt=prompt,
            mode="controlled",
            preferred_provider="openrouter",
            preferred_model="baidu/ernie-5.5-flash-preview:free",
            test_command="python3 -m pytest -q",
        )
        assert task["status"] == "awaiting_approval", f"Unexpected task status: {task}"
        assert task["selected_provider"] == "openrouter"
        assert task["selected_model"] is not None

        done = await coding_engine.approve_and_execute(task["id"], user_approved=True)
        assert done["status"] == "completed", f"Task did not complete cleanly: {done}"
        assert done["verification"]["verified"] is True
        assert (ws / "calculator.py").exists()
        assert (ws / "tests" / "test_calculator.py").exists()

        # Verify logs do NOT contain the raw API key
        logs = coding_engine.get_task_logs(task["id"])
        assert all(live_key not in l["message"] for l in logs)

        # Verify Git rollback restores clean state
        rb = coding_engine.rollback_task(task["id"])
        assert rb["status"] == "rolled_back"
        assert not (ws / "calculator.py").exists()

    asyncio.run(_run())
