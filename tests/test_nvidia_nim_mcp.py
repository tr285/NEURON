"""Automated tests for NVIDIA NIM Direct MCP integration and NEURON registry bridge."""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path

import httpx
import pytest

from backend.cognitive.online_registry import OnlineModelRegistry
from backend.cognitive.router import ModelRouter
from backend.core.config import PROJECT_ROOT
from database.connection import DatabaseManager
from database.migrator import MigrationRunner
from backend.integrations.antigravity.server import create_mcp_server
from backend.integrations.nvidia.client import (
    NvidiaAuthError,
    NvidiaNIMClient,
    NvidiaNetworkError,
    NvidiaRateLimitError,
    redact_secret,
)
from backend.integrations.nvidia.mcp_server import NvidiaMCPToolbox, create_nvidia_mcp_server
from backend.integrations.nvidia.registry import NvidiaModelRegistry
from backend.security.keychain import MacOSKeychainStore


class _MemoryKeychain(MacOSKeychainStore):
    def __init__(self) -> None:
        super().__init__(use_system_keychain=False)


def _mock_transport(
    *,
    models_payload: dict | None = None,
    chat_content: str = "Verified NVIDIA NIM response.",
    status_override: int | None = None,
    fail_first_n: int = 0,
    timeout_error: bool = False,
) -> httpx.MockTransport:
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        if timeout_error:
            raise httpx.ReadTimeout("Simulated read timeout", request=request)
        if status_override is not None:
            return httpx.Response(status_override, json={"error": f"HTTP {status_override}"})
        if calls["count"] <= fail_first_n:
            return httpx.Response(429, json={"error": "rate_limit_exceeded"})

        if request.url.path.endswith("/models"):
            payload = models_payload or {
                "data": [
                    {"id": "qwen/qwen2.5-coder-32b-instruct", "owned_by": "qwen", "context_length": 32768},
                    {"id": "meta/llama-3.3-70b-instruct", "owned_by": "meta", "context_length": 131072},
                ]
            }
            return httpx.Response(200, json=payload)

        if request.url.path.endswith("/chat/completions"):
            body = json.loads(request.content.decode("utf-8"))
            if body.get("stream"):
                sse = (
                    'data: {"choices":[{"delta":{"content":"Hello "}}]}\n\n'
                    'data: {"choices":[{"delta":{"content":"NIM!"}}]}\n\n'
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
                    "model": body["model"],
                    "choices": [{"message": {"content": f"{chat_content} [{body['model']}]"}}],
                    "usage": {"prompt_tokens": 12, "completion_tokens": 8, "total_tokens": 20},
                },
            )
        return httpx.Response(404, json={"error": "not found"})

    return httpx.MockTransport(handler)


def test_nvidia_discovery_chat_streaming_and_keychain(tmp_path: Path) -> None:
    kc = _MemoryKeychain()
    kc.set_secret("nvidia", "api_key", "nvapi-secret-test-key-123456")

    async def _run() -> None:
        async with httpx.AsyncClient(transport=_mock_transport()) as http:
            client = NvidiaNIMClient(keychain=kc, http_client=http)
            assert client.resolve_api_key() == "nvapi-secret-test-key-123456"

            models = await client.list_models()
            assert len(models) == 2
            assert models[0]["id"] == "qwen/qwen2.5-coder-32b-instruct"

            chat = await client.chat_completion(
                model="meta/llama-3.3-70b-instruct",
                messages=[{"role": "user", "content": "Ping"}],
            )
            assert "Verified NVIDIA NIM response." in chat["content"]

            chunks: list[str] = []
            async for delta in client.stream_chat_completion(
                model="meta/llama-3.3-70b-instruct",
                messages=[{"role": "user", "content": "Stream"}],
            ):
                chunks.append(delta)
            assert "".join(chunks) == "Hello NIM!"

    asyncio.run(_run())


def test_nvidia_error_classification_redaction_and_fallback(tmp_path: Path) -> None:
    kc = _MemoryKeychain()
    secret = "nvapi-super-secret-999999"
    kc.set_secret("nvidia", "api_key", secret)
    assert secret not in redact_secret(f"Authorization: Bearer {secret}", secret)

    async def _run() -> None:
        # 401 auth failure
        async with httpx.AsyncClient(transport=_mock_transport(status_override=401)) as http:
            client = NvidiaNIMClient(keychain=kc, http_client=http, max_retries=0)
            with pytest.raises(NvidiaAuthError) as exc_info:
                await client.list_models()
            assert secret not in str(exc_info.value)

        # 429 rate limit
        async with httpx.AsyncClient(transport=_mock_transport(status_override=429)) as http:
            client = NvidiaNIMClient(keychain=kc, http_client=http, max_retries=0)
            with pytest.raises(NvidiaRateLimitError):
                await client.list_models()

        # Network timeout
        async with httpx.AsyncClient(transport=_mock_transport(timeout_error=True)) as http:
            client = NvidiaNIMClient(keychain=kc, http_client=http, max_retries=0)
            with pytest.raises(NvidiaNetworkError):
                await client.list_models()

        # Retry succeeds after transient 429 + model fallback
        async with httpx.AsyncClient(transport=_mock_transport(fail_first_n=1)) as http:
            client = NvidiaNIMClient(keychain=kc, http_client=http, max_retries=2)
            reg = NvidiaModelRegistry(client=client)
            await reg.refresh()
            reg.mark_unavailable("qwen/qwen2.5-coder-32b-instruct")
            fallback = await reg.select_model(
                task_type="coding",
                preferred_model="qwen/qwen2.5-coder-32b-instruct",
            )
            assert fallback.model_id == "meta/llama-3.3-70b-instruct"

    asyncio.run(_run())


def test_nvidia_mcp_tool_discovery_and_invocation(tmp_path: Path) -> None:
    kc = _MemoryKeychain()
    kc.set_secret("nvidia", "api_key", "nvapi-mcp-test-key-123456")

    async def _run() -> None:
        async with httpx.AsyncClient(transport=_mock_transport()) as http:
            client = NvidiaNIMClient(keychain=kc, http_client=http)
            toolbox = NvidiaMCPToolbox(client=client)
            server = create_nvidia_mcp_server(toolbox)
            tools = await server.list_tools()
            names = {t.name for t in tools}
            expected = {
                "nvidia_list_models",
                "nvidia_chat",
                "nvidia_code_review",
                "nvidia_generate_code",
                "nvidia_debug_code",
                "nvidia_explain_repository",
                "nvidia_health_check",
                "nvidia_compare_models",
            }
            assert expected.issubset(names)

            listed = await toolbox.nvidia_list_models()
            assert listed["total_discovered"] == 2

            health = await toolbox.nvidia_health_check()
            assert health["status"] == "healthy"

            chat = await toolbox.nvidia_chat(prompt="Hello")
            assert "Verified NVIDIA NIM response." in chat["content"]

            rev = await toolbox.nvidia_code_review(code="def add(a, b): return a + b")
            assert "Verified NVIDIA NIM response." in rev["review"]

            gen = await toolbox.nvidia_generate_code(specification="Write a fibonacci helper")
            assert gen["requires_user_approval_to_write"] is True

            dbg = await toolbox.nvidia_debug_code(code="1/0", error_message="ZeroDivisionError")
            assert "Verified NVIDIA NIM response." in dbg["diagnosis"]

            exp = await toolbox.nvidia_explain_repository(summary_context="FastAPI + SQLite")
            assert "Verified NVIDIA NIM response." in exp["explanation"]

            cmp_res = await toolbox.nvidia_compare_models(prompt="Compare")
            assert cmp_res["compared_count"] == 2

        # Verify Antigravity main NEURON server also exposes the 8 NVIDIA tools
        from backend.integrations.antigravity.context_adapter import NeuronServiceContainer

        container = NeuronServiceContainer.create()
        main_server = create_mcp_server(container)
        main_names = {t.name for t in await main_server.list_tools()}
        assert "nvidia_list_models" in main_names
        assert "nvidia_health_check" in main_names

    asyncio.run(_run())


def test_nvidia_neuron_online_registry_and_router_free_policy(tmp_path: Path) -> None:
    db = DatabaseManager(tmp_path / "nvidia_reg.db")
    MigrationRunner(db, PROJECT_ROOT / "database" / "migrations").apply_pending()
    kc = _MemoryKeychain()
    kc.set_secret("nvidia", "api_key", "nvapi-reg-test-key-123456")
    online_reg = OnlineModelRegistry(db, keychain=kc)
    assert any(p["name"] == "nvidia" and p["allow_paid"] is False for p in online_reg.list_providers())

    async def _run() -> None:
        async with httpx.AsyncClient(transport=_mock_transport()) as http:
            client = NvidiaNIMClient(keychain=kc, http_client=http)
            n_reg = NvidiaModelRegistry(client=client, online_registry=online_reg)
            discovered = await n_reg.refresh()
            assert len(discovered) == 2

            router = ModelRouter(online_reg, offline_mode=False)
            decision = router.select_candidates(
                prompt="Write a python sorting function",
                preferred_provider="nvidia",
                allow_paid=False,
            )
            assert len(decision.candidates) >= 1
            assert decision.candidates[0].provider_name == "nvidia"
            assert decision.candidates[0].is_free_tier is True

    asyncio.run(_run())


def test_nvidia_live_discovery_if_configured() -> None:
    kc = MacOSKeychainStore()
    if not (kc.get_secret("nvidia", "api_key") or os.getenv("NVIDIA_API_KEY")):
        pytest.skip("NVIDIA API key not configured in Keychain or NVIDIA_API_KEY")

    async def _run() -> None:
        client = NvidiaNIMClient(keychain=kc)
        health = await client.health_check()
        assert health["status"] == "healthy", health
        assert health["models_discovered"] >= 1
        tb = NvidiaMCPToolbox(client=client)
        listed = await tb.nvidia_list_models()
        assert listed["total_discovered"] >= 1
        chat = await tb.nvidia_chat(prompt="Reply with exactly: NEURON_NIM_OK", max_tokens=32)
        assert chat["content"].strip() != ""

    asyncio.run(_run())
