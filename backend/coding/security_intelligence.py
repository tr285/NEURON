"""Phase 13 AEGIS Security Intelligence Engine."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from backend.security.secrets import SecretDetector, is_sensitive_filename

SQLI_RE = re.compile(
    r"""execute\(\s*(?:f['"]|['"][^'"]*['"]\s*%\s*|['"][^'"]*['"]\s*\+)""",
    re.IGNORECASE,
)
UNSAFE_EXEC_RE = re.compile(
    r"""(?:\bos\.system\s*\(|subprocess\.[a-zA-Z_]+\([^)]*shell\s*=\s*True|\beval\s*\(|\bexec\s*\()"""
)


class SecurityIntelligenceEngine:
    """Comprehensive AEGIS static security, secret, SQLi, and auth/input review."""

    def __init__(self) -> None:
        self.secret_detector = SecretDetector()

    def scan_project(self, project_id: str, workspace_root: Path) -> dict[str, Any]:
        confirmed_vulnerabilities: list[dict[str, str]] = []
        potential_risks: list[dict[str, str]] = []
        files_scanned = 0

        for path in sorted(workspace_root.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(workspace_root).as_posix()
            if any(part in rel for part in (".venv", "node_modules", ".git", "__pycache__", "dist")):
                continue
            if is_sensitive_filename(path):
                potential_risks.append(
                    {"file": rel, "category": "sensitive_file", "detail": "Sensitive env/key file present in workspace."}
                )
                continue
            if path.suffix.lower() not in (".py", ".js", ".ts", ".tsx", ".jsx", ".sql", ".yaml", ".yml", ".json"):
                continue

            files_scanned += 1
            try:
                content = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue

            sec = self.secret_detector.scan_text(content)
            if sec.has_secret:
                confirmed_vulnerabilities.append(
                    {
                        "file": rel,
                        "category": "secret_exposure",
                        "detail": f"Secret pattern(s): {', '.join(sec.categories)}",
                    }
                )

            if path.suffix.lower() == ".py":
                if SQLI_RE.search(content):
                    confirmed_vulnerabilities.append(
                        {"file": rel, "category": "sql_injection", "detail": "Dynamic string interpolation in SQL execute()."}
                    )
                if UNSAFE_EXEC_RE.search(content):
                    confirmed_vulnerabilities.append(
                        {"file": rel, "category": "unsafe_command_execution", "detail": "Unsafe eval/exec/shell=True/os.system call."}
                    )
                if "@router.post" in content and "BaseModel" not in content and "Request" in content:
                    potential_risks.append(
                        {"file": rel, "category": "input_validation", "detail": "POST route uses raw Request without Pydantic BaseModel."}
                    )

        return {
            "project_id": project_id,
            "files_scanned": files_scanned,
            "secure": len(confirmed_vulnerabilities) == 0,
            "confirmed_vulnerabilities": confirmed_vulnerabilities,
            "potential_risks": potential_risks,
        }
