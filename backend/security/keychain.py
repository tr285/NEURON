"""Direct local API key storage for NEURON (owner-only 0600 file, no macOS Keychain prompts)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Protocol


class KeychainBackend(Protocol):
    """Protocol for secret credential storage."""

    def set_secret(self, service: str, account: str, secret: str) -> None: ...
    def get_secret(self, service: str, account: str) -> str | None: ...
    def delete_secret(self, service: str, account: str) -> bool: ...


def _default_secrets_file() -> Path:
    data_dir = Path(os.environ.get("NEURON_DATA_DIR", Path(__file__).resolve().parents[2] / "data"))
    return data_dir / "provider_keys.json"


class MacOSKeychainStore:
    """Stores provider API keys directly in NEURON's local owner-only (0600) store.

    Preserves the `MacOSKeychainStore` class name and interface for backward compatibility,
    without invoking macOS `security` CLI / Keychain prompts.
    """

    SERVICE_PREFIX = "ai.neuron.provider"

    def __init__(self, use_system_keychain: bool | None = None, store_path: Path | None = None) -> None:
        # In unit tests (NEURON_DISABLE_KEYCHAIN=1 or use_system_keychain=False), keep in-memory only.
        in_test_memory_only = (
            use_system_keychain is False
            or os.environ.get("NEURON_DISABLE_KEYCHAIN", "0") == "1"
        )
        self._persist_to_disk = not in_test_memory_only
        self._store_path = store_path or _default_secrets_file()
        self._memory_fallback: dict[tuple[str, str], str] = {}
        if self._persist_to_disk:
            self._load_from_disk()

    def _service_name(self, service: str) -> str:
        return f"{self.SERVICE_PREFIX}.{service}"

    def _load_from_disk(self) -> None:
        try:
            if not self._store_path.exists():
                return
            raw = json.loads(self._store_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for composite_key, val in raw.items():
                    if isinstance(val, str) and "::" in composite_key:
                        svc, acc = composite_key.split("::", 1)
                        self._memory_fallback[(svc, acc)] = val
        except Exception:
            pass

    def _save_to_disk(self) -> None:
        if not self._persist_to_disk:
            return
        try:
            self._store_path.parent.mkdir(parents=True, exist_ok=True)
            serialized = {f"{svc}::{acc}": val for (svc, acc), val in self._memory_fallback.items()}
            self._store_path.write_text(json.dumps(serialized, indent=2), encoding="utf-8")
            os.chmod(self._store_path, 0o600)
        except Exception:
            pass

    def set_secret(self, service: str, account: str, secret: str) -> None:
        if not secret:
            raise ValueError("Secret value must not be empty.")
        svc = self._service_name(service)
        self._memory_fallback[(svc, account)] = secret
        self._save_to_disk()

    def get_secret(self, service: str, account: str) -> str | None:
        svc = self._service_name(service)
        return self._memory_fallback.get((svc, account))

    def delete_secret(self, service: str, account: str) -> bool:
        svc = self._service_name(service)
        existed = (svc, account) in self._memory_fallback
        self._memory_fallback.pop((svc, account), None)
        if existed:
            self._save_to_disk()
        return existed
