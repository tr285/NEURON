"""Phase 12 Feature Planning Engine grounded in detected repository stack."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from backend.coding.architecture_analyzer import ArchitectureReport
from backend.coding.repo_intelligence import RepositoryMap


@dataclass
class FeaturePlan:
    """Comprehensive full-stack feature plan derived from request + repo stack."""

    prompt: str
    detected_stack: dict[str, Any]
    requirements: list[str] = field(default_factory=list)
    technical_specifications: list[str] = field(default_factory=list)
    implementation_tasks: list[dict[str, str]] = field(default_factory=list)
    file_modification_plan: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    database_changes: list[str] = field(default_factory=list)
    api_changes: list[str] = field(default_factory=list)
    frontend_changes: list[str] = field(default_factory=list)
    testing_requirements: list[str] = field(default_factory=list)
    acceptance_criteria: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class FeaturePlanningEngine:
    """Converts natural-language requests into stack-respecting feature plans."""

    def create_plan(
        self,
        *,
        prompt: str,
        repo_map: RepositoryMap,
        architecture: ArchitectureReport,
        relevant_files: list[str] | None = None,
    ) -> FeaturePlan:
        low = prompt.lower()
        targets = list(relevant_files or [])

        requirements = [
            f"Implement requested feature: {prompt.strip()}",
            "Preserve existing repository architecture, interfaces, and unrelated tests.",
        ]
        tech_specs = [
            f"Backend stack: {architecture.backend_framework}",
            f"Frontend stack: {architecture.frontend_framework}",
            f"Database layer: {architecture.database}",
            f"Testing framework: {architecture.testing_framework}",
        ]

        db_changes: list[str] = []
        if any(k in low for k in ("table", "schema", "database", "migration", "column", "sql", "model")):
            db_changes.append(
                f"Inspect existing schema ({len(repo_map.database_tables)} table/model signal(s)) and add backward-compatible migration."
            )

        api_changes: list[str] = []
        if any(k in low for k in ("api", "endpoint", "route", "rest", "post", "get", "put", "delete")):
            api_changes.append(
                f"Extend {architecture.api_architecture} using existing router and validation patterns."
            )

        frontend_changes: list[str] = []
        if architecture.frontend_framework != "None detected" and any(
            k in low for k in ("ui", "page", "component", "frontend", "react", "next", "button", "dashboard", "view")
        ):
            frontend_changes.append(
                f"Update {architecture.frontend_framework} components and typed API client."
            )

        tasks: list[dict[str, str]] = [
            {"agent": "agent-atlas", "task": "Inspect relevant files, symbols, and dependency edges."},
            {"agent": "agent-orion", "task": "Coordinate multi-file plan and dependency ordering."},
        ]
        if db_changes:
            tasks.append({"agent": "agent-nova", "task": "Author validated database migration and rollback plan."})
        if api_changes or not (db_changes or frontend_changes):
            tasks.append({"agent": "agent-nova", "task": "Implement backend/core module changes."})
        if frontend_changes:
            tasks.append({"agent": "agent-nova", "task": "Implement frontend UI and API integration."})
        tasks.extend(
            [
                {"agent": "agent-sage", "task": "Execute automated tests and code quality review."},
                {"agent": "agent-aegis", "task": "Validate security boundaries, secrets, and patch safety."},
            ]
        )

        testing_reqs = [
            f"Run {architecture.testing_framework if architecture.testing_framework != 'None detected' else 'project tests'} covering new behavior and regressions.",
        ]
        acceptance = [
            "All planned file patches apply cleanly without conflicts.",
            "Syntax, static checks, and automated tests pass.",
            "Security and quality review reports zero confirmed vulnerabilities.",
        ]

        return FeaturePlan(
            prompt=prompt,
            detected_stack={
                "frontend": architecture.frontend_framework,
                "backend": architecture.backend_framework,
                "database": architecture.database,
                "testing": architecture.testing_framework,
                "languages": list(repo_map.languages.keys()),
            },
            requirements=requirements,
            technical_specifications=tech_specs,
            implementation_tasks=tasks,
            file_modification_plan=targets,
            dependencies=repo_map.dependencies[:20],
            database_changes=db_changes,
            api_changes=api_changes,
            frontend_changes=frontend_changes,
            testing_requirements=testing_reqs,
            acceptance_criteria=acceptance,
        )
