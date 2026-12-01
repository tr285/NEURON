"""Phase 13 Performance Intelligence Analyzer."""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any

from backend.coding.execution_engine import ExecutionEngine

SELECT_STAR_RE = re.compile(r"SELECT\s+\*\s+FROM", re.IGNORECASE)


class PerformanceAnalyzer:
    """Measures execution timing and detects inefficient code/query patterns."""

    def __init__(self, execution_engine: ExecutionEngine) -> None:
        self.execution_engine = execution_engine

    def analyze_project(
        self,
        *,
        project_id: str,
        workspace_root: Path,
        benchmark_command: str | None = None,
        user_approved: bool = False,
    ) -> dict[str, Any]:
        findings: list[dict[str, str]] = []
        db_queries_flagged: list[dict[str, str]] = []

        for py_file in sorted(workspace_root.rglob("*.py")):
            rel = py_file.relative_to(workspace_root).as_posix()
            if any(part in rel for part in (".venv", "node_modules", ".git", "__pycache__")):
                continue
            try:
                src = py_file.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue

            if SELECT_STAR_RE.search(src):
                db_queries_flagged.append(
                    {"file": rel, "issue": "SELECT * query detected; select explicit columns to reduce I/O."}
                )

            try:
                tree = ast.parse(src, filename=rel)
            except SyntaxError:
                continue

            for node in ast.walk(tree):
                if isinstance(node, (ast.For, ast.AsyncFor)):
                    for child in ast.walk(node):
                        if child is not node and isinstance(child, (ast.For, ast.AsyncFor)):
                            findings.append(
                                {
                                    "file": rel,
                                    "line": str(node.lineno),
                                    "issue": "Nested loop detected; verify O(n^2) complexity on large inputs.",
                                }
                            )
                            break

        measured_duration_ms: float | None = None
        if benchmark_command and user_approved:
            res = self.execution_engine.run_command(
                command=benchmark_command,
                workspace_root=workspace_root,
                project_id=project_id,
                user_approved=user_approved,
                timeout_seconds=90,
            )
            measured_duration_ms = res.duration_ms

        return {
            "project_id": project_id,
            "measured_duration_ms": measured_duration_ms,
            "code_findings": findings[:30],
            "db_query_findings": db_queries_flagged[:20],
        }
