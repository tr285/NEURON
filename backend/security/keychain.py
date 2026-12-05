"""Secure API key storage backed by macOS Keychain with safe fallback."""

from __future__ import annotations

import os
import platform
import subprocess
from typing import Protocol


class KeychainBackend(Protocol):
    """Protocol for secret credential storage."""

    def set_secret(self, service: str, account: str, secret: str) -> None: ...
    def get_secret(self, service: str, account: str) -> str | None: ...
    def delete_secret(self, service: str, account: str) -> bool: ...


class MacOSKeychainStore:
    """Stores API keys in macOS Keychain via the `security` CLI."""

    SERVICE_PREFIX = "ai.neuron.provider"

    def __init__(self, use_system_keychain: bool | None = None) -> None:
        if use_system_keychain is None:
            self._use_system = (
                platform.system() == "Darwin"
                and os.environ.get("NEURON_DISABLE_KEYCHAIN", "0") != "1"
            )
        else:
            self._use_system = use_system_keychain
        self._memory_fallback: dict[tuple[str, str], str] = {}
        self._missing_cache: set[tuple[str, str]] = set()

    def _service_name(self, service: str) -> str:
        return f"{self.SERVICE_PREFIX}.{service}"

    def set_secret(self, service: str, account: str, secret: str) -> None:
        if not secret:
            raise ValueError("Secret value must not be empty.")
        svc = self._service_name(service)
        self._missing_cache.discard((svc, account))
        if not self._use_system:
            self._memory_fallback[(svc, account)] = secret
            return
        try:
            subprocess.run(
                [
                    "security",
                    "add-generic-password",
                    "-U",
                    "-s",
                    svc,
                    "-a",
                    account,
                    "-w",
                    secret,
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=5,
            )
            self._memory_fallback[(svc, account)] = secret
        except Exception:
            # Fallback to process-local memory store if Keychain is locked/unavailable
            self._memory_fallback[(svc, account)] = secret

    def get_secret(self, service: str, account: str) -> str | None:
        svc = self._service_name(service)
        if (svc, account) in self._memory_fallback:
            return self._memory_fallback[(svc, account)]
        if (svc, account) in self._missing_cache or not self._use_system:
            return None
        try:
            proc = subprocess.run(
                [
                    "security",
                    "find-generic-password",
                    "-s",
                    svc,
                    "-a",
                    account,
                    "-w",
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=5,
            )
            val = proc.stdout.strip()
            if val:
                self._memory_fallback[(svc, account)] = val
                return val
            self._missing_cache.add((svc, account))
            return None
        except Exception:
            self._missing_cache.add((svc, account))
            return None

    def delete_secret(self, service: str, account: str) -> bool:
        svc = self._service_name(service)
        removed = self._memory_fallback.pop((svc, account), None) is not None
        self._missing_cache.add((svc, account))
        if not self._use_system:
            return removed
        try:
            subprocess.run(
                [
                    "security",
                    "delete-generic-password",
                    "-s",
                    svc,
                    "-a",
                    account,
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=5,
            )
            return True
        except Exception:
            return removed
