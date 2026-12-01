"""Deterministic Task Intent Understanding Engine for NEURON."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

INTENT_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("bug_fixing", ("fix", "bug", "error", "crash", "fail", "failing", "broken", "exception", "traceback", "issue")),
    ("security_analysis", ("security", "auth", "authentication", "secret", "token", "vulnerability", "xss", "sql injection", "csrf", "permission")),
    ("performance_optimization", ("performance", "slow", "latency", "optimize", "memory", "cpu", "cache", "bottleneck", "benchmark")),
    ("testing", ("test", "pytest", "unit test", "integration test", "coverage", "assert", "mock")),
    ("database_modification", ("database", "sqlite", "sql", "migration", "schema", "table", "index", "fts5", "query")),
    ("dependency_analysis", ("dependency", "dependencies", "import", "package", "requirements", "pyproject", "package.json", "version")),
    ("architecture_analysis", ("architecture", "design", "structure", "overview", "system", "component", "diagram", "module")),
    ("refactoring", ("refactor", "clean up", "cleanup", "simplify", "extract", "rename", "restructure")),
    ("documentation", ("document", "docs", "readme", "explain how to", "guide", "handover", "report")),
    ("code_explanation", ("explain", "how does", "what does", "understand", "walkthrough", "why does")),
    ("project_exploration", ("explore", "find", "where is", "locate", "list", "discover", "search")),
    ("code_implementation", ("implement", "add", "create", "build", "write", "feature", "endpoint", "support")),
)

KNOWN_TECHNOLOGIES: tuple[str, ...] = (
    "python",
    "fastapi",
    "pydantic",
    "sqlite",
    "fts5",
    "react",
    "typescript",
    "javascript",
    "tauri",
    "tailwind",
    "rust",
    "java",
    "pytest",
    "uvicorn",
    "tree-sitter",
    "docker",
)

STOPWORDS: frozenset[str] = frozenset(
    {
        "the", "a", "an", "in", "on", "at", "to", "for", "of", "and", "or", "is", "are",
        "my", "this", "that", "with", "from", "how", "why", "what", "where", "fix", "add",
        "create", "build", "explain", "application", "app", "project", "code", "file",
    }
)


@dataclass
class TaskIntent:
    """Structured task understanding extracted deterministically."""

    category: str
    confidence: float
    objective: str
    active_project_id: str | None = None
    active_project_name: str | None = None
    technologies: list[str] = field(default_factory=list)
    target_components: list[str] = field(default_factory=list)
    expected_outcome: str = ""
    constraints: list[str] = field(default_factory=list)
    context_requirements: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "category": self.category,
            "confidence": self.confidence,
            "objective": self.objective,
            "active_project_id": self.active_project_id,
            "active_project_name": self.active_project_name,
            "technologies": self.technologies,
            "target_components": self.target_components,
            "expected_outcome": self.expected_outcome,
            "constraints": self.constraints,
            "context_requirements": self.context_requirements,
        }


def classify_task_intent(
    task: str,
    projects: list[dict[str, Any]] | None = None,
    explicit_project_id: str | None = None,
) -> TaskIntent:
    """Classify user task into an intent category and extract structured targets."""
    cleaned = task.strip()
    lower = cleaned.lower()

    best_category = "project_exploration"
    best_hits = 0
    for cat, keywords in INTENT_RULES:
        hits = sum(1 for kw in keywords if kw in lower)
        if hits > best_hits:
            best_hits = hits
            best_category = cat

    confidence = min(0.95, 0.45 + 0.15 * best_hits) if best_hits > 0 else 0.4

    # Identify active project
    active_id = explicit_project_id
    active_name: str | None = None
    if projects:
        if explicit_project_id:
            match = next((p for p in projects if p["id"] == explicit_project_id), None)
            if match:
                active_name = match["name"]
        else:
            for p in projects:
                if p["name"].lower() in lower or p["slug"].lower() in lower:
                    active_id = p["id"]
                    active_name = p["name"]
                    break
            if not active_id and len(projects) == 1:
                active_id = projects[0]["id"]
                active_name = projects[0]["name"]

    techs = [t for t in KNOWN_TECHNOLOGIES if t in lower]

    # Extract meaningful target component tokens
    raw_tokens = re.findall(r"[A-Za-z0-9_./-]{2,}", cleaned)
    targets: list[str] = []
    for tok in raw_tokens:
        t_low = tok.lower()
        if t_low in STOPWORDS or t_low in techs:
            continue
        if active_name and t_low == active_name.lower():
            continue
        if tok not in targets:
            targets.append(tok)
    targets = targets[:10]

    req_map = {
        "bug_fixing": ["relevant_files", "symbols", "known_issues", "verified_solutions", "recent_changes"],
        "security_analysis": ["relevant_files", "decisions", "known_issues", "dependencies"],
        "architecture_analysis": ["project_summary", "decisions", "dependencies", "relevant_files"],
        "database_modification": ["relevant_files", "decisions", "symbols", "known_issues"],
    }
    context_reqs = req_map.get(
        best_category, ["project_summary", "relevant_files", "symbols", "decisions"]
    )

    constraints = ["Preserve read-only source access", "Enforce per-project isolation"]
    if "offline" in lower:
        constraints.append("Maintain strict offline operation")

    return TaskIntent(
        category=best_category,
        confidence=round(confidence, 2),
        objective=cleaned,
        active_project_id=active_id,
        active_project_name=active_name,
        technologies=techs,
        target_components=targets,
        expected_outcome=f"Prepare grounded context for {best_category.replace('_', ' ')}",
        constraints=constraints,
        context_requirements=context_reqs,
    )
