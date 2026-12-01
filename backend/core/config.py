"""Application configuration using Pydantic Settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import sys
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    PROJECT_ROOT = Path(sys._MEIPASS)
else:
    PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """NEURON runtime configuration loaded from environment or defaults."""

    model_config = SettingsConfigDict(
        env_prefix="NEURON_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "NEURON"
    app_version: str = "0.1.0"
    environment: Literal["development", "production", "test"] = "development"

    host: str = Field(default="127.0.0.1", description="Local-only bind address")
    port: int = Field(default=8765, ge=1024, le=65535)

    base_dir: Path = Field(default=PROJECT_ROOT)
    data_dir: Path = Field(default=PROJECT_ROOT / "data")
    db_path: Path = Field(default=PROJECT_ROOT / "data" / "neuron.db")
    migrations_dir: Path = Field(default=PROJECT_ROOT / "database" / "migrations")

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    offline_mode: bool = True

    allowed_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:1420",
            "http://127.0.0.1:1420",
            "tauri://localhost",
            "http://tauri.localhost",
            "https://tauri.localhost",
        ]
    )

    @field_validator("host")
    @classmethod
    def validate_localhost_only(cls, v: str) -> str:
        """Enforce local-first security boundary: bind only to loopback."""
        if v not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError(
                f"Security boundary violation: host '{v}' is not a loopback address."
            )
        return v


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
