"""Tests for Phase 10.6 structured output parser, schema validation, and bounded repair."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import httpx
import pytest

from backend.coding.coding_engine import AutonomousCodingEngine
from backend.coding.debugging_engine import AutonomousDebuggingEngine
from backend.coding.execution_engine import ExecutionEngine
from backend.coding.git_engine import GitManagementEngine
from backend.coding.patch_engine import FilePatchEngine
from backend.coding.repo_intelligence import RepositoryIntelligenceEngine
from backend.coding.structured_output import (
    StructuredParseError,
    parse_structured_coding_response,
)
from backend.coding.verification_engine import VerificationEngine
from backend.cognitive.online_registry import OnlineModelRegistry
from backend.cognitive.router import ModelRouter
from backend.core.config import PROJECT_ROOT
from backend.graph.service import KnowledgeGraphEngine
from backend.indexing.pipeline import IndexingPipeline
from backend.indexing.projects import ProjectManager
from backend.security.autonomous import AutonomousPermissionManager
from backend.security.keychain import MacOSKeychainStore
from database.connection import DatabaseManager
from database.migrator import MigrationRunner


def test_structured_parser_fences_prose_and_rejection() -> None:
    fenced = (
        "Here is your implementation:\n"
        "```json\n"
        '{"task_summary": "Add calc", "files": ["calc.py"], '
        '"operations": [{"file_path": "calc.py", "operation_type": "create", '
        '"content": "def add(a, b): return a + b", "explanation": "create calc"}]}\n'
        "```\nDone!"
    )
    parsed = parse_structured_coding_response(fenced)
    assert parsed.task_summary == "Add calc"
    assert parsed.operations[0].operation_type == "create"

    # Reject incomplete patch (missing content for create)
    with pytest.raises(StructuredParseError):
        parse_structured_coding_response(
            '{"task_summary": "Bad", "files": ["a.py"], '
            '"operations": [{"file_path": "a.py", "operation_type": "create", "content": "", "explanation": "empty"}]}'
        )

    # Reject path traversal
    with pytest.raises(StructuredParseError):
        parse_structured_coding_response(
            '{"task_summary": "Evil", "files": ["../x.py"], '
            '"operations": [{"file_path": "../x.py", "operation_type": "create", "content": "x=1", "explanation": "bad"}]}'
        )


def test_bounded_repair_mechanism(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NEURON_DISABLE_KEYCHAIN", "1")

    async def _run() -> None:
        db = DatabaseManager(tmp_path / "repair.db")
        MigrationRunner(db, PROJECT_ROOT / "database" / "migrations").apply_pending()

        call_count = 0

        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                # Invalid non-JSON response on first attempt
                return httpx.Response(
                    200,
                    json={"choices": [{"message": {"content": "Sure, I will create foo.py!"}}]},
                )
            # Valid structured JSON on repair attempt 1
            return httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {
                                "content": json.dumps(
                                    {
                                        "task_summary": "Create foo.py",
                                        "files": ["foo.py"],
                                        "operations": [
                                            {
                                                "file_path": "foo.py",
                                                "operation_type": "create",
                                                "content": "def ok():\n    return True\n",
                                                "explanation": "Add ok()",
                                            }
                                        ],
                                    }
                                )
                            }
                        }
                    ]
                },
            )

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        reg = OnlineModelRegistry(
            db,
            keychain=MacOSKeychainStore(use_system_keychain=False),
            http_client=client,
        )
        reg.set_api_key("openrouter", "or_dummy")
        for p in reg.list_providers():
            if p["name"] != "openrouter":
                reg.set_provider_enabled(p["name"], False)

        ws = tmp_path / "repo"
        ws.mkdir()
        (ws / "pyproject.toml").write_text('[project]\nname="r"\n', encoding="utf-8")

        pm = ProjectManager(db)
        proj = pm.register_project(str(ws), name="RepairRepo")
        idx = IndexingPipeline(db)
        idx.run_index_sync(proj["id"])
        repo_intel = RepositoryIntelligenceEngine(db, pm, idx, KnowledgeGraphEngine(db))
        router = ModelRouter(reg)
        patch_engine = FilePatchEngine(db)
        perm = AutonomousPermissionManager(db)
        exec_engine = ExecutionEngine(db, perm)
        ver_engine = VerificationEngine(exec_engine)
        coding = AutonomousCodingEngine(
            db_manager=db,
            project_manager=pm,
            repo_intelligence=repo_intel,
            model_router=router,
            patch_engine=patch_engine,
            git_engine=GitManagementEngine(),
            execution_engine=exec_engine,
            verification_engine=ver_engine,
            debugging_engine=AutonomousDebuggingEngine(router, patch_engine, ver_engine),
            permission_manager=perm,
        )

        task = await coding.start_task(
            project_id=proj["id"],
            prompt="Create foo.py with ok()",
            mode="controlled",
            preferred_provider="openrouter",
        )
        assert task["status"] == "awaiting_approval"
        assert task["plan"]["repair_attempts"] == 1
        assert task["plan"]["stages"]["E_patch_validation"] == "passed"
        await client.aclose()

    asyncio.run(_run())
