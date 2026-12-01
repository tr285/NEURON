"""Tests for configuration loading and security boundaries."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.core.config import Settings
from backend.core.exceptions import SecurityBoundaryError
from backend.security.boundaries import is_loopback_host, validate_project_path


def test_settings_default_loopback_and_offline() -> None:
    settings = Settings()
    assert settings.host == "127.0.0.1"
    assert settings.offline_mode is True
    assert is_loopback_host(settings.host) is True


def test_settings_rejects_non_loopback_host() -> None:
    with pytest.raises(ValidationError, match="Security boundary violation"):
        Settings(host="0.0.0.0")


def test_validate_project_path_allows_valid_dir(tmp_path: Path) -> None:
    project_dir = tmp_path / "my_project"
    project_dir.mkdir()
    resolved = validate_project_path(project_dir)
    assert resolved == project_dir.resolve()


def test_validate_project_path_blocks_system_directories() -> None:
    with pytest.raises(SecurityBoundaryError):
        validate_project_path("/System")
    with pytest.raises(SecurityBoundaryError):
        validate_project_path("/etc")
