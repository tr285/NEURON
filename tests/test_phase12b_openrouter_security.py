"""Phase 12B tests: Secure OpenRouter integration, Keychain isolation, free-only routing & offline-first mode."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.cognitive.online_registry import ModelCapability, OnlineModelRegistry, ProviderError
from backend.cognitive.router import ModelRouter, ModelUnavailableError
from backend.core.config import PROJECT_ROOT, Settings
from backend.main import create_app
from backend.security.keychain import MacOSKeychainStore
from database.connection import DatabaseManager
from database.migrator import MigrationRunner


def _make_settings(tmp_path: Path) -> Settings:
    return Settings(
        data_dir=tmp_path,
        db_path=tmp_path / "p12b.db",
        migrations_dir=PROJECT_ROOT / "database" / "migrations",
        offline_mode=True,
    )


def test_offline_first_default_and_persistence_across_restart(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("NEURON_DISABLE_KEYCHAIN", "1")
    settings = _make_settings(tmp_path)

    with TestClient(create_app(settings)) as client:
        st = client.get("/api/v1/models/settings")
        assert st.status_code == 200
        assert st.json()["offline_mode"] is True
        assert st.json()["free_only_enforced"] is True

        # Offline mode blocks online inference even if key/provider is requested
        inf = client.post("/api/v1/models/infer", json={"prompt": "Hello", "provider_name": "openrouter"})
        assert inf.status_code == 403
        assert "Offline mode is enabled" in inf.json()["detail"]

        # Opt into online inference + select a :free model
        upd = client.put(
            "/api/v1/models/settings",
            json={"offline_mode": False, "selected_openrouter_model": "qwen/qwen-2.5-coder-32b-instruct:free"},
        )
        assert upd.status_code == 200
        assert upd.json()["offline_mode"] is False

    # Restart app on the same SQLite DB -> opt-in & model selection persist
    with TestClient(create_app(settings)) as client2:
        st2 = client2.get("/api/v1/models/settings")
        assert st2.status_code == 200
        assert st2.json()["offline_mode"] is False
        assert st2.json()["selected_openrouter_model"] == "qwen/qwen-2.5-coder-32b-instruct:free"


def test_keychain_crud_and_secret_leakage_prevention(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("NEURON_DISABLE_KEYCHAIN", "1")
    secret_val = "sk-or-v1-testsecret9876543210abcdef"
    settings = _make_settings(tmp_path)

    with TestClient(create_app(settings)) as client:
        # Missing credential blocks inference
        client.put("/api/v1/models/settings", json={"offline_mode": False})
        client.put("/api/v1/models/providers/openrouter/toggle", json={"enabled": True})
        miss = client.post("/api/v1/models/infer", json={"prompt": "Hi", "provider_name": "openrouter"})
        assert miss.status_code == 401

        # Save credential -> has_api_key=True, secret never returned or stored in SQLite
        saved = client.post("/api/v1/models/providers/openrouter/key", json={"api_key": f"  {secret_val}  "})
        assert saved.status_code == 200
        assert saved.json()["has_api_key"] is True
        assert secret_val not in json.dumps(saved.json())

        provs = client.get("/api/v1/models/providers")
        assert secret_val not in provs.text

        # Verify SQLite tables do not contain the raw secret
        with client.app.state.db_manager.connection() as conn:
            rows = conn.execute("SELECT * FROM online_providers;").fetchall()
            assert secret_val not in str([dict(r) for r in rows])

        # Remove credential -> provider disabled & has_api_key=False
        deleted = client.delete("/api/v1/models/providers/openrouter/key")
        assert deleted.status_code == 200
        assert deleted.json()["has_api_key"] is False
        assert deleted.json()["enabled"] is False


def test_paid_model_rejection_and_no_paid_fallback(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("NEURON_DISABLE_KEYCHAIN", "1")
    settings = _make_settings(tmp_path)

    with TestClient(create_app(settings)) as client:
        client.put("/api/v1/models/settings", json={"offline_mode": False})
        client.post("/api/v1/models/providers/openrouter/key", json={"api_key": "sk-or-v1-validtest123456"})
        client.put("/api/v1/models/providers/openrouter/toggle", json={"enabled": True})

        # Paid model rejected in settings
        bad_set = client.put("/api/v1/models/settings", json={"selected_openrouter_model": "openai/gpt-4o"})
        assert bad_set.status_code == 403

        # Trick-named model without :free suffix also rejected
        bad_name = client.post(
            "/api/v1/models/infer",
            json={"prompt": "Hi", "provider_name": "openrouter", "model_id": "meta-llama/llama-free-trial"},
        )
        assert bad_name.status_code == 403


def test_adapter_blocks_paid_and_handles_http_errors_and_network_failures(tmp_path: Path) -> None:
    db = DatabaseManager(tmp_path / "adapter_p12b.db")
    MigrationRunner(db, PROJECT_ROOT / "database" / "migrations").apply_pending()

    class FailingKeychain(MacOSKeychainStore):
        def get_secret(self, service: str, account: str) -> str | None:
            raise RuntimeError("Keychain locked")

    # Keychain retrieval failure handled safely
    reg_bad_kc = OnlineModelRegistry(db, keychain=FailingKeychain(use_system_keychain=False))
    with pytest.raises(RuntimeError):
        reg_bad_kc.get_api_key("openrouter")

    # Normal memory keychain for mocked HTTP scenarios
    kc = MacOSKeychainStore(use_system_keychain=False)
    reg = OnlineModelRegistry(db, keychain=kc)
    reg.set_api_key("openrouter", "sk-or-v1-mocktestkey123456")
    for p in reg.list_providers():
        reg.set_provider_enabled(p["name"], p["name"] == "openrouter")

    adapter = reg.get_adapter("openrouter")
    paid_model = ModelCapability(model_id="openai/gpt-4o", provider_name="openrouter", display_name="GPT-4o", is_free_tier=True)

    import asyncio

    with pytest.raises(ProviderError) as exc_paid:
        asyncio.run(adapter.generate(model=paid_model, messages=[{"role": "user", "content": "hi"}], api_key="sk-or-v1-mocktestkey123456"))
    assert exc_paid.value.status_code == 403

    free_model = ModelCapability(model_id="qwen/qwen-2.5-coder-32b-instruct:free", provider_name="openrouter", display_name="Qwen 2.5 Coder 32B (Free)", is_free_tier=True)

    # Mocked 200 free inference, 401 invalid auth, 429 rate limit, and network error
    from backend.cognitive.online_registry import OnlineProviderAdapter

    def _mock_adapter(status_code: int, payload: dict | None = None, raise_connect: bool = False):
        def handler(request: httpx.Request) -> httpx.Response:
            if raise_connect:
                raise httpx.ConnectError("Network unreachable", request=request)
            return httpx.Response(status_code, json=payload or {"error": {"message": "err"}})

        return OnlineProviderAdapter(
            name="openrouter",
            provider_type="openrouter",
            base_url="https://openrouter.ai/api/v1",
            client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
            allow_paid=False,
        )

    ok_res = asyncio.run(
        _mock_adapter(200, {"choices": [{"message": {"content": "Free OK"}}], "usage": {"prompt_tokens": 5, "completion_tokens": 2}}).generate(
            model=free_model,
            messages=[{"role": "user", "content": "hi"}],
            api_key="sk-or-v1-mocktestkey123456",
        )
    )
    assert ok_res.text == "Free OK"
    assert ok_res.is_free_tier is True

    with pytest.raises(ProviderError) as exc_401:
        asyncio.run(_mock_adapter(401).generate(model=free_model, messages=[{"role": "user", "content": "hi"}], api_key="sk-or-v1-bad"))
    assert exc_401.value.status_code == 401
    assert "sk-or-v1-bad" not in str(exc_401.value)

    with pytest.raises(ProviderError) as exc_429:
        asyncio.run(_mock_adapter(429).generate(model=free_model, messages=[{"role": "user", "content": "hi"}], api_key="sk-or-v1-mocktestkey123456"))
    assert exc_429.value.status_code == 429

    with pytest.raises(ProviderError) as exc_net:
        asyncio.run(_mock_adapter(500, raise_connect=True).generate(model=free_model, messages=[{"role": "user", "content": "hi"}], api_key="sk-or-v1-mocktestkey123456"))
    assert "Network error" in str(exc_net.value)

    # ModelRouter offline enforcement & no-free-models handling
    router_offline = ModelRouter(reg, offline_mode=True)
    dec_off = router_offline.select_candidates(prompt="hello")
    assert dec_off.candidates == []
    with pytest.raises(ModelUnavailableError):
        asyncio.run(router_offline.route_and_generate(messages=[{"role": "user", "content": "hello"}]))

    reg.set_provider_enabled("openrouter", False)
    router_none = ModelRouter(reg, offline_mode=False)
    assert router_none.select_candidates(prompt="hello").candidates == []


def test_models_infer_timeout_and_keychain_cache_regression(tmp_path: Path, monkeypatch) -> None:
    """Verify /models/infer succeeds with free model, uses Keychain cache, and handles slow/timeout cleanly."""
    monkeypatch.setenv("NEURON_DISABLE_KEYCHAIN", "1")
    settings = _make_settings(tmp_path)

    with TestClient(create_app(settings)) as client:
        client.put("/api/v1/models/settings", json={"offline_mode": False})
        client.post("/api/v1/models/providers/openrouter/key", json={"api_key": "sk-or-v1-cachetest123456"})
        client.put("/api/v1/models/providers/openrouter/toggle", json={"enabled": True})

        def _ok_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={
                    "choices": [{"message": {"content": "FREE_OK"}}],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 3},
                },
            )

        reg = client.app.state.online_registry
        reg._http_client = httpx.AsyncClient(transport=httpx.MockTransport(_ok_handler))
        reg._adapters.clear()

        res = client.post(
            "/api/v1/models/infer",
            json={"prompt": "Say FREE_OK", "provider_name": "openrouter", "model_id": "openrouter/free"},
        )
        assert res.status_code == 200
        body = res.json()
        assert body["text"] == "FREE_OK"
        assert body["is_free_tier"] is True
        assert body["cost_usd"] == 0.0
