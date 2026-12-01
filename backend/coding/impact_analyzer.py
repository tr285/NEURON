"""Phase 11 Cross-File Change Impact Analysis Engine."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.autonomous.impact import ChangeImpactEngine
from backend.coding.repo_intelligence import RepositoryMap


class Phase11ImpactAnalyzer:
    """Computes direct, indirect, breaking-change, and test impact for proposed edits."""

    def __init__(self, base_impact: ChangeImpactEngine) -> None:
        self.base_impact = base_impact

    def analyze_files(
        self,
        *,
        project_id: str,
        target_files: list[str],
        repo_map: RepositoryMap,
    ) -> dict[str, Any]:
        direct: set[str] = set(target_files)
        indirect: set[str] = set()
        dependent_modules: set[str] = set()
        breaking_changes: list[str] = []
        required_tests: set[str] = set()

        # Build reverse import index: module_stem -> files importing it
        reverse_imports: dict[str, set[str]] = {}
        for edge in repo_map.import_edges:
            mod = edge["to"]
            src = edge["from"]
            stem = mod.split(".")[-1]
            reverse_imports.setdefault(stem, set()).add(src)
            reverse_imports.setdefault(mod, set()).add(src)

        for tf in target_files:
            base = self.base_impact.analyze_change(project_id, "modify", tf)
            for dep_file in base.get("direct_dependents", []):
                indirect.add(dep_file)
                dependent_modules.add(dep_file)

            stem = Path(tf).stem
            for importer in reverse_imports.get(stem, set()):
                if importer not in direct:
                    indirect.add(importer)
                    dependent_modules.add(importer)

            # 2-hop transitive dependents
            for hop1 in list(indirect):
                hop1_stem = Path(hop1).stem
                for hop2 in reverse_imports.get(hop1_stem, set()):
                    if hop2 not in direct:
                        indirect.add(hop2)

            # Breaking-change heuristics based on verified API/schema signals
            if any(ep["file"] == tf for ep in repo_map.api_endpoints):
                breaking_changes.append(f"API route contract file modified: {tf}")
            if any(tbl["file"] == tf for tbl in repo_map.database_tables) or tf.endswith(".sql"):
                breaking_changes.append(f"Database schema/model file modified: {tf}")
            if Path(tf).name in ("pyproject.toml", "package.json", "Cargo.toml", "go.mod"):
                breaking_changes.append(f"Dependency manifest modified: {tf}")

            # Match related test files
            for fn in repo_map.functions:
                fpath = fn["file"]
                if ("test_" in fpath or ".test." in fpath or fpath.startswith("tests/")) and (
                    stem in fpath or fpath in indirect
                ):
                    required_tests.add(fpath)

        # Include any test files matching stems from repo_map import_edges
        root = Path(repo_map.root_path)
        if (root / "tests").is_dir():
            for tp in sorted((root / "tests").glob("test_*.py")):
                rel_tp = tp.relative_to(root).as_posix()
                if any(Path(tf).stem in rel_tp for tf in target_files) or rel_tp in indirect:
                    required_tests.add(rel_tp)

        risk_level = "high" if breaking_changes or len(indirect) >= 5 else ("medium" if indirect else "low")
        return {
            "project_id": project_id,
            "directly_affected_files": sorted(direct),
            "indirectly_affected_files": sorted(indirect - direct),
            "dependent_modules": sorted(dependent_modules),
            "potential_breaking_changes": breaking_changes,
            "required_regression_tests": sorted(required_tests),
            "risk_level": risk_level,
        }
