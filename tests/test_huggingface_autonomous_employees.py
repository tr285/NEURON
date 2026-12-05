"""Tests for Hugging Face Inference Providers & Autonomous Self-Learning Employees."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.cognitive.online_registry import InferenceResponse, OnlineModelRegistry
from backend.cognitive.router import ModelRouter
from backend.core.config import Settings
from backend.main import create_app
from backend.security.keychain import MacOSKeychainStore
from database.connection import DatabaseManager
from database.migrator import MigrationRunner


def _make_db(tmp_path: Path) -> DatabaseManager:
    db = DatabaseManager(tmp_path / "hf_test.db")
    MigrationRunner(db, Settings().migrations_dir).apply_pending()
    return db


def test_huggingface_provider_registered_and_discoverable(tmp_path: Path) -> None:
    db = _make_db(tmp_path)

    def _handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/models"):
            return httpx.Response(
                200,
                json={
                    "data": [
                        {"id": "Qwen/Qwen2.5-Coder-32B-Instruct", "context_length": 32768},
                        {"id": "deepseek-ai/DeepSeek-R1", "context_length": 65536},
                        {"id": "openai/whisper-large-v3"},  # non-text should be filtered out
                    ]
                },
            )
        if request.url.path.endswith("/chat/completions"):
            body = json.loads(request.content.decode())
            return httpx.Response(
                200,
                json={
                    "choices": [{"message": {"content": f"HF reply from {body['model']}"}}],
                    "usage": {"prompt_tokens": 12, "completion_tokens": 8},
                },
            )
        return httpx.Response(404)

    mock_client = httpx.AsyncClient(transport=httpx.MockTransport(_handler))
    registry = OnlineModelRegistry(
        db,
        keychain=MacOSKeychainStore(use_system_keychain=False),
        http_client=mock_client,
    )

    prov = registry.get_provider("huggingface")
    assert prov["base_url"] == "https://router.huggingface.co/v1"
    assert len(prov["models"]) >= 5

    registry.set_api_key("huggingface", "hf_test_token_1234567890")
    registry.set_provider_enabled("huggingface", True)

    health = asyncio.run(registry.check_provider_health("huggingface"))
    assert health["healthy"] is True
    assert health["discovered_models"] == 2  # whisper filtered out

    router = ModelRouter(registry, offline_mode=False)
    resp = asyncio.run(
        router.route_and_generate(
            messages=[{"role": "user", "content": "Write a FastAPI rate limiter"}],
            preferred_provider="huggingface",
            allow_paid=False,
        )
    )
    assert resp.provider_name == "huggingface"
    assert "HF reply from" in resp.text
    asyncio.run(mock_client.aclose())


def test_autonomous_command_with_huggingface_and_auto_self_learning(tmp_path: Path) -> None:
    settings = Settings(
        data_dir=tmp_path / "data",
        db_path=tmp_path / "data" / "neuron.db",
        log_path=tmp_path / "data" / "neuron.log",
        offline_mode=False,
    )
    app = create_app(settings=settings)
    with TestClient(app) as client:
        # Mock ModelRouter.generate to simulate a Hugging Face autonomous employee response
        fake_llm_output = (
            "### Security Audit Findings\n"
            "1. Verified CSRF protection on state-changing endpoints.\n"
            "2. Added owner-only 0o600 storage for local API keys.\n\n"
            "```json\n"
            '{"score": 94, "lesson_title": "Verify CSRF + 0o600 Key Storage", '
            '"lesson_content": "Always confirm local key files use 0o600 permissions and CSRF exempts loopback Tauri.", '
            '"instruction_improvement": "Always check file permissions on local secret stores during security audits."}\n'
            "```"
        )
        app.state.model_router.route_and_generate = AsyncMock(
            return_value=InferenceResponse(
                text=fake_llm_output,
                provider_name="huggingface",
                model_id="Qwen/Qwen2.5-Coder-32B-Instruct",
                latency_ms=142.5,
                prompt_tokens=200,
                completion_tokens=120,
                is_free_tier=True,
            )
        )

        # 1. Dispatch a one-command specialist task
        res = client.post(
            "/api/v1/company/command",
            json={
                "command": "Run a security audit on our API routes and local secret storage",
                "mode": "specialist",
                "preferred_provider": "huggingface",
                "auto_learn": True,
            },
        )
        assert res.status_code == 201, res.text
        proj = res.json()
        assert proj["status"] == "completed"
        assert len(proj["tasks"]) == 1
        task = proj["tasks"][0]
        assert task["department_id"] == "dept-security"
        assert "huggingface/Qwen/Qwen2.5-Coder-32B-Instruct" in task["deliverable_text"]
        assert "self-eval 94/100" in task["deliverable_text"]
        assert "Security Audit Findings" in task["deliverable_text"]
        assert "lesson_title" not in task["deliverable_text"]  # JSON eval block stripped cleanly

        # 2. Verify automatic self-learning recorded the validated lesson
        lessons = client.get("/api/v1/company/learning").json()
        assert any(l["title"] == "Verify CSRF + 0o600 Key Storage" and l["source_type"] == "autonomous_execution" for l in lessons)

        # 3. Verify gated instruction improvement proposal was submitted for review
        proposals = client.get("/api/v1/company/learning/proposals").json()
        assert any("0o600" in p["proposed_instruction"] or "file permissions" in p["proposed_instruction"] for p in proposals)

        # 4. Run a second command and verify the employee recalls the previously learned lesson in its prompt
        res2 = client.post(
            "/api/v1/company/command",
            json={
                "command": "Perform follow-up security audit on authentication endpoints",
                "mode": "specialist",
                "preferred_provider": "huggingface",
                "auto_learn": True,
            },
        )
        assert res2.status_code == 201
        last_call_kwargs = app.state.model_router.route_and_generate.call_args.kwargs
        system_msg = last_call_kwargs["messages"][0]["content"]
        assert "Verify CSRF + 0o600 Key Storage" in system_msg


def test_agent_training_academy_all_120_and_sft_export(tmp_path: Path) -> None:
    settings = Settings(
        data_dir=tmp_path / "data",
        db_path=tmp_path / "data" / "neuron.db",
        log_path=tmp_path / "data" / "neuron.log",
        offline_mode=False,
    )
    app = create_app(settings=settings)
    with TestClient(app) as client:
        # Mock Hugging Face LLM for single-agent deep training
        app.state.model_router.route_and_generate = AsyncMock(
            return_value=InferenceResponse(
                text=(
                    "### Root-Cause Engineering Analysis\n"
                    "1. Isolated race condition in auth middleware.\n"
                    "2. Verified edge cases, fallback, and rollback plan.\n"
                    "```python\ndef verify_invariant():\n    return True\n```\n"
                    "```json\n"
                    '{"score": 96, "lesson_title": "Isolate Race Conditions", "lesson_content": "Always add concurrency regression tests."}\n'
                    "```"
                ),
                provider_name="huggingface",
                model_id="Qwen/Qwen2.5-Coder-32B-Instruct",
                latency_ms=95.0,
                prompt_tokens=150,
                completion_tokens=90,
                is_free_tier=True,
            )
        )

        # 1. Train a single employee with LLM benchmark
        single = client.post(
            "/api/v1/company/training/employee/titan-emp-011",
            json={"preferred_provider": "huggingface", "use_llm": True, "apply_playbook": True},
        )
        assert single.status_code == 200, single.text
        sdata = single.json()
        assert sdata["used_llm"] is True
        assert sdata["score"] >= 85
        assert sdata["mastery_tier"] in ("Senior", "Principal", "Frontier")
        assert sdata["playbook_applied"] is True

        # 2. Train all 120 employees with Frontier Playbooks
        batch = client.post(
            "/api/v1/company/training/all",
            json={"use_llm": False, "apply_playbook": True, "limit": 120},
        )
        assert batch.status_code == 200, batch.text
        bdata = batch.json()
        assert bdata["trained_count"] == 120
        assert bdata["avg_score"] >= 80

        # 3. Verify company training status shows all 120/120 upgraded
        status = client.get("/api/v1/company/training/status").json()
        assert status["total_employees"] == 120
        assert status["frontier_upgraded_count"] == 120
        assert status["evaluated_employees_count"] == 120

        # 4. Export Hugging Face ChatML SFT JSONL dataset
        export = client.post("/api/v1/company/training/export-sft?min_score=80")
        assert export.status_code == 200, export.text
        edata = export.json()
        assert edata["exported_examples"] >= 120
        assert edata["format"] == "huggingface_chatml_jsonl"
        out_file = Path(edata["path"])
        assert out_file.is_file()
        first_line = json.loads(out_file.read_text(encoding="utf-8").splitlines()[0])
        assert len(first_line["messages"]) == 3
        assert first_line["messages"][0]["role"] == "system"
