"""Content-based and filename-based secret screening for NEURON."""

from __future__ import annotations

import fnmatch
import re
from dataclasses import dataclass
from pathlib import Path

SENSITIVE_FILENAME_PATTERNS: tuple[str, ...] = (
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "*.jks",
    "*.keystore",
    "id_rsa",
    "id_rsa.*",
    "id_ed25519",
    "id_ed25519.*",
    "credentials.json",
    "secrets.json",
    "secrets.yaml",
    "secrets.yml",
    ".npmrc",
    ".pypirc",
    ".netrc",
)

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("aws_access_key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("openai_api_key", re.compile(r"\bsk-[A-Za-z0-9_-]{24,}\b")),
    ("github_token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b")),
    ("stripe_key", re.compile(r"\b(?:sk|rk)_(?:live|test)_[0-9A-Za-z]{16,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b")),
    ("private_key_block", re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----")),
    (
        "database_credential_uri",
        re.compile(r"\b(?:postgres|postgresql|mysql|mongodb(?:\+srv)?|redis)://[^:\s/]+:[^@\s]+@[^\s]+"),
    ),
    (
        "bearer_or_jwt_token",
        re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
    ),
    (
        "password_assignment",
        re.compile(
            r"""(?i)\b(?:password|passwd|db_password|secret_key|api_secret|access_token|auth_token)\b\s*[:=]\s*['"][^'"\n]{6,}['"]"""
        ),
    ),
)


@dataclass(frozen=True)
class SecretScanResult:
    """Result of secret screening; never contains raw secret values."""

    has_secret: bool
    categories: list[str]


def is_sensitive_filename(path: Path) -> bool:
    """Return True if filename is an environment or credential file."""
    name = path.name.lower()
    return any(fnmatch.fnmatch(name, pat.lower()) for pat in SENSITIVE_FILENAME_PATTERNS)


class SecretDetector:
    """Detects secret patterns in text without retaining secret values."""

    def __init__(self, extra_patterns: dict[str, str] | None = None) -> None:
        self._patterns: list[tuple[str, re.Pattern[str]]] = list(SECRET_PATTERNS)
        if extra_patterns:
            for label, regex in extra_patterns.items():
                self._patterns.append((label, re.compile(regex)))

    def scan_text(self, text: str) -> SecretScanResult:
        """Scan text for secret categories and return only category labels."""
        if not text:
            return SecretScanResult(has_secret=False, categories=[])

        matched: list[str] = []
        for label, pattern in self._patterns:
            if pattern.search(text):
                matched.append(label)

        return SecretScanResult(has_secret=bool(matched), categories=matched)
