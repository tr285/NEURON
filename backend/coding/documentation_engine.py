"""Phase 13 Documentation Intelligence Engine."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.coding.architecture_analyzer import ArchitectureReport
from backend.coding.repo_intelligence import RepositoryMap


class DocumentationEngine:
    """Maintains README, architecture, API, dev/env docs, and CHANGELOG safely."""

    def get_status(self, workspace_root: Path) -> dict[str, Any]:
        docs = ["README.md", "PROJECT_ARCHITECTURE.md", "CHANGELOG.md", "docs/API.md"]
        status = {d: (workspace_root / d).exists() for d in docs}
        return {"workspace_root": str(workspace_root), "files": status}

    def generate_docs(
        self,
        *,
        workspace_root: Path,
        project_name: str,
        repo_map: RepositoryMap,
        architecture: ArchitectureReport,
        write_missing_only: bool = True,
        overwrite_existing: bool = False,
    ) -> dict[str, Any]:
        endpoints_md = "\n".join(
            f"- `{ep['method']} {ep['path']}` (`{ep['file']}`)"
            for ep in repo_map.api_endpoints[:30]
        ) or "- No HTTP endpoints detected."

        readme_content = (
            f"# {project_name}\n\n"
            f"## Tech Stack\n"
            f"- Backend: {architecture.backend_framework}\n"
            f"- Frontend: {architecture.frontend_framework}\n"
            f"- Database: {architecture.database}\n"
            f"- Testing: {architecture.testing_framework}\n"
            f"- Build: {architecture.build_system}\n\n"
            f"## API Endpoints\n{endpoints_md}\n\n"
            f"## Development & Environment\n"
            f"- Config files detected: {', '.join(repo_map.config_files[:10]) or 'None'}\n"
            f"- Entry points: {', '.join(repo_map.entry_points[:5]) or 'None'}\n"
        )

        changelog_content = (
            f"# Changelog\n\n"
            f"## Unreleased\n"
            f"- Documentation and engineering verification synchronized by NEURON.\n"
        )

        candidates = {
            "README.md": readme_content,
            "PROJECT_ARCHITECTURE.md": architecture.markdown,
            "CHANGELOG.md": changelog_content,
        }

        written: list[str] = []
        skipped_existing: list[str] = []
        for rel, content in candidates.items():
            target = workspace_root / rel
            if target.exists() and (write_missing_only and not overwrite_existing):
                skipped_existing.append(rel)
                continue
            target.write_text(content, encoding="utf-8")
            written.append(rel)

        return {
            "written": written,
            "skipped_existing": skipped_existing,
            "status": self.get_status(workspace_root),
        }
