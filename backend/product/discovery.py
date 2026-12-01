"""Module 2: Feature Discovery Engine."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.coding.repo_intelligence import RepositoryMap


class FeatureDiscoveryEngine:
    """Detects incomplete, duplicate, or disconnected features and broken workflows."""

    def discover_opportunities(self, repo_map: RepositoryMap) -> dict[str, Any]:
        root = Path(repo_map.root_path)
        confirmed_issues: list[dict[str, Any]] = []
        inferred_opportunities: list[dict[str, Any]] = []

        # 1. Duplicate function names across different files
        fn_locations: dict[str, list[str]] = {}
        for fn in repo_map.functions:
            if fn["name"].startswith(("test_", "_")):
                continue
            fn_locations.setdefault(fn["name"], []).append(fn["file"])
        for name, files in fn_locations.items():
            uniq = sorted(set(files))
            if len(uniq) > 1:
                inferred_opportunities.append(
                    {
                        "type": "duplicate_feature_logic",
                        "title": f"Duplicate function '{name}' across {len(uniq)} files",
                        "evidence": uniq[:5],
                        "status": "inferred",
                    }
                )

        # 2. Incomplete features (NotImplementedError / TODO stubs)
        for fn in repo_map.functions[:120]:
            fpath = root / fn["file"]
            if not fpath.is_file():
                continue
            try:
                text = fpath.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if "NotImplementedError" in text:
                confirmed_issues.append(
                    {
                        "type": "incomplete_feature",
                        "title": f"Unimplemented stub (NotImplementedError) in {fn['file']}",
                        "evidence": [fn["file"]],
                        "status": "confirmed",
                    }
                )
                break

        # 3. Disconnected UI / API workflows
        if repo_map.api_endpoints and not any(
            f.endswith((".tsx", ".jsx", ".html")) for f in [e["file"] for e in repo_map.exports]
        ):
            inferred_opportunities.append(
                {
                    "type": "missing_ui_for_api",
                    "title": "API endpoints exist without corresponding frontend UI exports",
                    "evidence": [ep["path"] for ep in repo_map.api_endpoints[:5]],
                    "status": "inferred",
                }
            )

        if not (root / "README.md").exists():
            confirmed_issues.append(
                {
                    "type": "missing_documentation",
                    "title": "Missing README.md onboarding documentation",
                    "evidence": [repo_map.root_path],
                    "status": "confirmed",
                }
            )

        return {
            "project_id": repo_map.project_id,
            "confirmed_issues": confirmed_issues,
            "inferred_opportunities": inferred_opportunities,
        }
