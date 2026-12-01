"""Phase 11 Architecture Analyzer & PROJECT_ARCHITECTURE.md generator."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from backend.coding.repo_intelligence import RepositoryMap


@dataclass
class ArchitectureReport:
    """Detected software architecture of a repository."""

    project_id: str
    frontend_framework: str = "None detected"
    backend_framework: str = "None detected"
    database: str = "None detected"
    api_architecture: str = "None detected"
    authentication_design: str = "None detected"
    state_management: str = "None detected"
    testing_framework: str = "None detected"
    build_system: str = "None detected"
    deployment_config: list[str] = field(default_factory=list)
    entry_points: list[str] = field(default_factory=list)
    markdown: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ArchitectureAnalyzer:
    """Detects architectural layers from verified repository signals."""

    def analyze(self, repo_map: RepositoryMap) -> ArchitectureReport:
        root = Path(repo_map.root_path)
        deps_low = {d.lower() for d in repo_map.dependencies}
        fws = set(repo_map.frameworks)
        configs_low = {c.lower() for c in repo_map.config_files}

        # Frontend
        if "Next.js" in fws:
            frontend = "Next.js (React)"
        elif "React" in fws and "Tauri" in fws:
            frontend = "React + Tauri 2 Desktop"
        elif "React" in fws:
            frontend = "React"
        elif "html" in repo_map.languages:
            frontend = "Static HTML/CSS/JS"
        else:
            frontend = "None detected"

        # Backend
        if "FastAPI" in fws:
            backend = "FastAPI (Python)"
        elif "Django" in fws:
            backend = "Django (Python)"
        elif "Flask" in fws:
            backend = "Flask (Python)"
        elif "Express" in fws:
            backend = "Express (Node.js)"
        elif "rust" in repo_map.languages:
            backend = "Rust"
        elif "go" in repo_map.languages:
            backend = "Go"
        elif "python" in repo_map.languages:
            backend = "Python"
        else:
            backend = "None detected"

        # Database
        if repo_map.database_tables or any("sqlite" in c or c.endswith(".sql") for c in configs_low):
            database = f"SQL / SQLite ({len(repo_map.database_tables)} table/model signal(s))"
        elif any("postgres" in d or "psycopg" in d or "sqlalchemy" in d for d in deps_low):
            database = "PostgreSQL / SQLAlchemy"
        elif any("prisma" in d or "mongoose" in d for d in deps_low):
            database = "ORM / Document Store"
        else:
            database = "None detected"

        # API Architecture
        if repo_map.api_endpoints:
            api_arch = f"REST HTTP API ({len(repo_map.api_endpoints)} discovered endpoint(s))"
        else:
            api_arch = "None detected"

        # Auth design
        auth_signals = [
            f["file"] for f in repo_map.functions if any(k in f["name"].lower() for k in ("auth", "token", "keychain", "jwt", "login"))
        ]
        if auth_signals:
            auth_design = f"Token / Keychain / Auth handlers ({len(auth_signals)} symbol(s))"
        else:
            auth_design = "None detected"

        # State management
        if any("redux" in d or "zustand" in d or "recoil" in d for d in deps_low):
            state_mgmt = "External Store (Zustand/Redux)"
        elif "React" in fws:
            state_mgmt = "React Hooks / Local State"
        else:
            state_mgmt = "Stateless / Server-side"

        # Testing framework
        if "pytest" in fws or any("pytest" in d for d in deps_low):
            testing = "pytest"
        elif "JS-Test" in fws:
            testing = "Vitest / Jest"
        else:
            testing = "None detected"

        # Build system
        builds: list[str] = []
        if (root / "pyproject.toml").exists():
            builds.append("Python PEP 621 (pyproject.toml)")
        if (root / "package.json").exists():
            builds.append("npm / Vite" if "Vite" in fws else "npm")
        if (root / "Cargo.toml").exists():
            builds.append("Cargo")
        if (root / "go.mod").exists():
            builds.append("Go Modules")
        build_system = ", ".join(builds) if builds else "None detected"

        # Deployment
        deploy: list[str] = []
        for candidate in ("Dockerfile", "docker-compose.yml", "docker-compose.yaml", ".github/workflows", "apphosting.yaml", "firebase.json"):
            if (root / candidate).exists():
                deploy.append(candidate)
        if any("tauri.conf.json" in c for c in configs_low):
            deploy.append("Tauri Desktop Bundle")

        report = ArchitectureReport(
            project_id=repo_map.project_id,
            frontend_framework=frontend,
            backend_framework=backend,
            database=database,
            api_architecture=api_arch,
            authentication_design=auth_design,
            state_management=state_mgmt,
            testing_framework=testing,
            build_system=build_system,
            deployment_config=deploy,
            entry_points=repo_map.entry_points[:10],
        )
        report.markdown = self.render_markdown(repo_map, report)
        return report

    def render_markdown(self, repo_map: RepositoryMap, report: ArchitectureReport) -> str:
        langs = ", ".join(f"{k} ({v})" for k, v in repo_map.languages.items()) or "None"
        deps = ", ".join(repo_map.dependencies[:25]) or "None"
        deploy = ", ".join(report.deployment_config) or "None detected"
        entries = "\n".join(f"- `{e}`" for e in report.entry_points) or "- None detected"
        endpoints = "\n".join(
            f"- `{ep['method']} {ep['path']}` (`{ep['file']}`)"
            for ep in repo_map.api_endpoints[:20]
        ) or "- None detected"
        return (
            f"# PROJECT_ARCHITECTURE.md\n\n"
            f"## Overview\n"
            f"- **Root Path**: `{repo_map.root_path}`\n"
            f"- **Total Scanned Files**: {repo_map.total_files}\n"
            f"- **Languages**: {langs}\n\n"
            f"## Detected Stack\n"
            f"- **Frontend Framework**: {report.frontend_framework}\n"
            f"- **Backend Framework**: {report.backend_framework}\n"
            f"- **Database**: {report.database}\n"
            f"- **API Architecture**: {report.api_architecture}\n"
            f"- **Authentication Design**: {report.authentication_design}\n"
            f"- **State Management**: {report.state_management}\n"
            f"- **Testing Framework**: {report.testing_framework}\n"
            f"- **Build System**: {report.build_system}\n"
            f"- **Deployment Config**: {deploy}\n\n"
            f"## Entry Points\n{entries}\n\n"
            f"## Key Dependencies\n{deps}\n\n"
            f"## Discovered API Endpoints\n{endpoints}\n"
        )
