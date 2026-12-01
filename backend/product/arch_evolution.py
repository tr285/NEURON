"""Module 4: Architecture Evolution Engine."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.coding.repo_intelligence import RepositoryMap


class ArchitectureEvolutionEngine:
    """Identifies technical debt, tight coupling, duplication, and refactoring opportunities."""

    def analyze_evolution(self, repo_map: RepositoryMap) -> dict[str, Any]:
        root = Path(repo_map.root_path)
        bottlenecks: list[dict[str, Any]] = []
        refactoring_opportunities: list[dict[str, Any]] = []

        # 1. Tightly coupled files (high outgoing import fan-out)
        fan_out: dict[str, int] = {}
        for edge in repo_map.import_edges:
            fan_out[edge["from"]] = fan_out.get(edge["from"], 0) + 1
        for fpath, count in sorted(fan_out.items(), key=lambda x: -x[1])[:10]:
            if count >= 12:
                bottlenecks.append(
                    {
                        "file": fpath,
                        "type": "high_coupling",
                        "detail": f"{count} imports detected; consider splitting responsibilities.",
                        "migration_risk": "medium",
                    }
                )

        # 2. Large source files (>400 lines)
        for fpath in sorted({fn["file"] for fn in repo_map.functions}):
            p = root / fpath
            if p.is_file():
                lines = len(p.read_text(encoding="utf-8", errors="replace").splitlines())
                if lines > 400:
                    refactoring_opportunities.append(
                        {
                            "file": fpath,
                            "type": "large_module",
                            "detail": f"{lines} lines; candidate for modular extraction.",
                            "regression_risk": "medium",
                        }
                    )

        debt_score = min(100, len(bottlenecks) * 15 + len(refactoring_opportunities) * 10)
        return {
            "project_id": repo_map.project_id,
            "technical_debt_score": debt_score,
            "bottlenecks": bottlenecks,
            "refactoring_opportunities": refactoring_opportunities,
        }
