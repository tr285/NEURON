"""Verification Engine producing structured pass/fail/skipped/unverified reports."""

from __future__ import annotations

import ast
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from backend.coding.execution_engine import ExecutionEngine


@dataclass
class VerificationCheck:
    """Single verification check outcome."""

    name: str
    category: str  # syntax | static | unit_test | build
    status: str    # passed | failed | skipped | unverified
    details: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "category": self.category,
            "status": self.status,
            "details": self.details,
        }


@dataclass
class VerificationReport:
    """Structured verification report separating passed, failed, skipped, and unverified."""

    verified: bool
    passed: list[VerificationCheck] = field(default_factory=list)
    failed: list[VerificationCheck] = field(default_factory=list)
    skipped: list[VerificationCheck] = field(default_factory=list)
    unverified: list[VerificationCheck] = field(default_factory=list)
    test_output: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "verified": self.verified,
            "summary": {
                "passed": len(self.passed),
                "failed": len(self.failed),
                "skipped": len(self.skipped),
                "unverified": len(self.unverified),
            },
            "passed": [c.to_dict() for c in self.passed],
            "failed": [c.to_dict() for c in self.failed],
            "skipped": [c.to_dict() for c in self.skipped],
            "unverified": [c.to_dict() for c in self.unverified],
            "test_output": self.test_output,
        }


class VerificationEngine:
    """Runs syntax, static, and test verification on modified workspace files."""

    def __init__(self, execution_engine: ExecutionEngine) -> None:
        self.execution_engine = execution_engine

    def verify_workspace(
        self,
        *,
        workspace_root: Path,
        modified_files: list[str],
        task_id: str | None = None,
        project_id: str | None = None,
        test_command: str | None = None,
        user_approved: bool = False,
    ) -> VerificationReport:
        report = VerificationReport(verified=False)

        if not modified_files:
            report.unverified.append(
                VerificationCheck(
                    name="no_modified_files",
                    category="syntax",
                    status="unverified",
                    details="No files were modified to verify.",
                )
            )
            return report

        # 1. Syntax validation per modified file
        for rel in modified_files:
            target = (workspace_root / rel).resolve()
            if not target.exists():
                report.skipped.append(
                    VerificationCheck(
                        name=f"syntax:{rel}",
                        category="syntax",
                        status="skipped",
                        details="File does not exist (deleted or not yet applied).",
                    )
                )
                continue

            suffix = target.suffix.lower()
            if suffix == ".py":
                try:
                    ast.parse(target.read_text(encoding="utf-8", errors="replace"), filename=rel)
                    report.passed.append(
                        VerificationCheck(name=f"syntax:{rel}", category="syntax", status="passed")
                    )
                except SyntaxError as exc:
                    report.failed.append(
                        VerificationCheck(
                            name=f"syntax:{rel}",
                            category="syntax",
                            status="failed",
                            details=f"Line {exc.lineno}: {exc.msg}",
                        )
                    )
            elif suffix == ".json":
                try:
                    json.loads(target.read_text(encoding="utf-8", errors="replace"))
                    report.passed.append(
                        VerificationCheck(name=f"syntax:{rel}", category="syntax", status="passed")
                    )
                except json.JSONDecodeError as exc:
                    report.failed.append(
                        VerificationCheck(
                            name=f"syntax:{rel}",
                            category="syntax",
                            status="failed",
                            details=str(exc),
                        )
                    )
            else:
                report.unverified.append(
                    VerificationCheck(
                        name=f"syntax:{rel}",
                        category="syntax",
                        status="unverified",
                        details=f"No built-in offline syntax parser for '{suffix}'.",
                    )
                )

        # 2. Test execution (if command provided or pytest tests exist)
        resolved_cmd = test_command
        if not resolved_cmd and (workspace_root / "tests").is_dir():
            resolved_cmd = "python3 -m pytest -q"

        if resolved_cmd and user_approved:
            try:
                res = self.execution_engine.run_command(
                    command=resolved_cmd,
                    workspace_root=workspace_root,
                    task_id=task_id,
                    project_id=project_id,
                    user_approved=user_approved,
                    timeout_seconds=90,
                )
                report.test_output = (res.stdout + "\n" + res.stderr).strip()
                if res.exit_code == 0:
                    report.passed.append(
                        VerificationCheck(
                            name=f"tests:{resolved_cmd}",
                            category="unit_test",
                            status="passed",
                            details="All tests passed.",
                        )
                    )
                else:
                    report.failed.append(
                        VerificationCheck(
                            name=f"tests:{resolved_cmd}",
                            category="unit_test",
                            status="failed",
                            details=f"Exit code {res.exit_code}",
                        )
                    )
            except Exception as exc:
                report.failed.append(
                    VerificationCheck(
                        name=f"tests:{resolved_cmd}",
                        category="unit_test",
                        status="failed",
                        details=str(exc),
                    )
                )
        else:
            report.skipped.append(
                VerificationCheck(
                    name="tests",
                    category="unit_test",
                    status="skipped",
                    details="Test execution skipped (no test suite or awaiting user approval).",
                )
            )

        report.verified = len(report.failed) == 0 and len(report.passed) > 0 and len(report.unverified) == 0
        return report
