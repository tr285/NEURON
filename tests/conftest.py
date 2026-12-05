"""Pytest fixtures for NEURON backend and database tests."""

from __future__ import annotations

from pathlib import Path
from typing import Iterator

import pytest
from fastapi.testclient import TestClient

from backend.core.config import PROJECT_ROOT, Settings
from backend.main import create_app


@pytest.fixture(autouse=True)
def _isolate_keychain(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prevent test runs from overwriting real macOS Keychain credentials."""
    monkeypatch.setenv("NEURON_DISABLE_KEYCHAIN", "1")


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    """Create isolated test settings pointing to a temporary SQLite database."""
    data_dir = tmp_path / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return Settings(
        environment="test",
        host="127.0.0.1",
        port=8765,
        base_dir=PROJECT_ROOT,
        data_dir=data_dir,
        db_path=data_dir / "neuron_test.db",
        migrations_dir=PROJECT_ROOT / "database" / "migrations",
        log_level="WARNING",
        offline_mode=True,
    )


@pytest.fixture()
def online_test_settings(tmp_path: Path) -> Settings:
    """Create isolated test settings with online_mode enabled for provider tests."""
    data_dir = tmp_path / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return Settings(
        environment="test",
        host="127.0.0.1",
        port=8765,
        base_dir=PROJECT_ROOT,
        data_dir=data_dir,
        db_path=data_dir / "neuron_test.db",
        migrations_dir=PROJECT_ROOT / "database" / "migrations",
        log_level="WARNING",
        offline_mode=False,
    )


@pytest.fixture()
def client(test_settings: Settings) -> Iterator[TestClient]:
    """Yield a FastAPI TestClient with lifespan startup/shutdown executed (offline mode)."""
    app = create_app(test_settings)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def online_client(online_test_settings: Settings) -> Iterator[TestClient]:
    """Yield a FastAPI TestClient with lifespan startup/shutdown executed (online mode for provider tests)."""
    app = create_app(online_test_settings)
    with TestClient(app) as test_client:
        yield test_client
