"""Phase 13 Intelligent Test Generation & Coverage Gap Engine."""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

from backend.coding.execution_engine import ExecutionEngine


class TestGenerationEngine:
    """Identifies untested functions, missing assertions, and generates unit tests."""

    def __init__(self, execution_engine: ExecutionEngine) -> None:
        self.execution_engine = execution_engine

    def analyze_coverage_gaps(self, workspace_root: Path) -> dict[str, Any]:
        public_functions: list[dict[str, Any]] = []
        test_corpus = ""
        tests_missing_assertions: list[dict[str, Any]] = []

        for py_file in sorted(workspace_root.rglob("*.py")):
            rel = py_file.relative_to(workspace_root).as_posix()
            if any(part in rel for part in (".venv", "node_modules", ".git", "__pycache__")):
                continue
            try:
                src = py_file.read_text(encoding="utf-8", errors="replace")
                tree = ast.parse(src, filename=rel)
            except (OSError, SyntaxError):
                continue

            is_test = rel.startswith("tests/") or Path(rel).name.startswith("test_")
            if is_test:
                test_corpus += "\n" + src
                for node in ast.walk(tree):
                    if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                        has_assert = any(
                            isinstance(sub, (ast.Assert, ast.Raise))
                            or (isinstance(sub, ast.Attribute) and sub.attr == "raises")
                            for sub in ast.walk(node)
                        )
                        if not has_assert:
                            tests_missing_assertions.append({"file": rel, "test": node.name})
            else:
                for node in tree.body:
                    if isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
                        public_functions.append({"file": rel, "name": node.name, "line": node.lineno})

        untested = [
            fn for fn in public_functions if fn["name"] not in test_corpus
        ]
        total = len(public_functions)
        covered = total - len(untested)
        coverage_pct = round((covered / total) * 100.0, 1) if total else 100.0

        return {
            "total_public_functions": total,
            "covered_functions": covered,
            "coverage_percent": coverage_pct,
            "untested_functions": untested,
            "tests_missing_assertions": tests_missing_assertions,
        }

    def generate_unit_test_scaffold(
        self, workspace_root: Path, *, write_file: bool = False
    ) -> dict[str, Any]:
        gaps = self.analyze_coverage_gaps(workspace_root)
        untested = gaps["untested_functions"]
        if not untested:
            return {"generated": False, "reason": "No untested public functions found.", "gaps": gaps}

        by_file: dict[str, list[str]] = {}
        for fn in untested[:15]:
            by_file.setdefault(fn["file"], []).append(fn["name"])

        lines = ['"""Auto-generated regression test scaffold by NEURON Phase 13."""', ""]
        for rel, names in by_file.items():
            mod = rel[:-3].replace("/", ".")
            lines.append(f"import {mod}")
        lines.append("")
        for rel, names in by_file.items():
            mod = rel[:-3].replace("/", ".")
            for name in names:
                lines.append(f"def test_{name}_callable():")
                lines.append(f"    assert callable(getattr({mod}, '{name}'))")
                lines.append("")

        code = "\n".join(lines)
        target = workspace_root / "tests" / "test_generated_coverage.py"
        if write_file:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(code, encoding="utf-8")

        return {
            "generated": True,
            "target_file": "tests/test_generated_coverage.py",
            "written": write_file,
            "code": code,
            "gaps": gaps,
        }
