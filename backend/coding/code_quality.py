"""Phase 12 Code Quality & Security Intelligence (SAGE + AEGIS)."""

from __future__ import annotations

import ast
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from backend.security.secrets import SecretDetector

CONFIRMED_SECURITY_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("dynamic_eval_exec", re.compile(r"\b(?:eval|exec)\s*\(")),
    ("subprocess_shell_true", re.compile(r"subprocess\.[a-zA-Z_]+\([^)]*shell\s*=\s*True")),
    ("pickle_loads", re.compile(r"\bpickle\.loads?\s*\(")),
)
POSSIBLE_RISK_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("broad_except", re.compile(r"^\s*except\s*:\s*$", re.MULTILINE)),
    ("sql_fstring_interpolation", re.compile(r"""execute\(\s*f['"][^'"]*(?:SELECT|INSERT|UPDATE|DELETE)""", re.IGNORECASE)),
    ("todo_fixme", re.compile(r"#\s*(?:TODO|FIXME|XXX)\b")),
)


@dataclass
class QualityReviewReport:
    """Structured SAGE + AEGIS code quality and security review."""

    approved: bool
    files_reviewed: list[str] = field(default_factory=list)
    confirmed_vulnerabilities: list[dict[str, str]] = field(default_factory=list)
    possible_risks: list[dict[str, str]] = field(default_factory=list)
    maintainability_notes: list[str] = field(default_factory=list)
    test_coverage_present: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class CodeQualityEngine:
    """Reviews modified/created files for correctness, security, and maintainability."""

    def __init__(self) -> None:
        self.secret_detector = SecretDetector()

    def review_files(
        self,
        *,
        workspace_root: Path,
        modified_files: list[str],
        tests_passed: bool = False,
    ) -> QualityReviewReport:
        report = QualityReviewReport(approved=True, test_coverage_present=tests_passed)

        for rel in modified_files:
            target = (workspace_root / rel).resolve()
            if not target.is_file():
                continue
            report.files_reviewed.append(rel)
            content = target.read_text(encoding="utf-8", errors="replace")

            # 1. Secret detection (confirmed vulnerability)
            scan = self.secret_detector.scan_text(content)
            if scan.has_secret:
                report.confirmed_vulnerabilities.append(
                    {
                        "file": rel,
                        "issue": f"Hardcoded secret detected: {', '.join(scan.categories)}",
                        "severity": "critical",
                    }
                )

            # 2. Confirmed dangerous patterns
            for label, pat in CONFIRMED_SECURITY_PATTERNS:
                if pat.search(content):
                    report.confirmed_vulnerabilities.append(
                        {"file": rel, "issue": f"Unsafe construct: {label}", "severity": "high"}
                    )

            # 3. Possible risks
            for label, pat in POSSIBLE_RISK_PATTERNS:
                if pat.search(content):
                    report.possible_risks.append(
                        {"file": rel, "issue": f"Possible risk: {label}", "severity": "medium"}
                    )

            # 4. Python maintainability & syntax check
            if target.suffix.lower() == ".py":
                try:
                    tree = ast.parse(content, filename=rel)
                    long_funcs = [
                        n.name
                        for n in ast.walk(tree)
                        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                        and (getattr(n, "end_lineno", n.lineno) - n.lineno) > 120
                    ]
                    if long_funcs:
                        report.maintainability_notes.append(
                            f"{rel}: large function(s) >120 lines: {', '.join(long_funcs[:5])}"
                        )
                except SyntaxError as exc:
                    report.confirmed_vulnerabilities.append(
                        {"file": rel, "issue": f"SyntaxError line {exc.lineno}: {exc.msg}", "severity": "high"}
                    )

        if not tests_passed:
            report.possible_risks.append(
                {"file": "*", "issue": "Automated tests did not pass or were not executed.", "severity": "medium"}
            )

        report.approved = len(report.confirmed_vulnerabilities) == 0
        return report
