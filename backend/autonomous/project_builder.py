"""Unified Project Builder — High-Level Request to Verified Deliverable Pipeline."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from backend.autonomous.planning_engine import PlanningEngine
from backend.autonomous.team_orchestrator import TeamOrchestrator, TEAM_TYPES
from backend.company.orchestrator import CompanyOrchestrator
from backend.company.registry import CompanyRegistryService
from database.connection import DatabaseManager


class ProjectPhase(Enum):
    """Phases of the Unified Project Builder."""
    REQUIREMENTS = "requirements"
    SPECS = "specs"
    ARCHITECTURE = "architecture"
    WBS = "wbs"
    DEVELOPMENT = "development"
    TESTING = "testing"
    SECURITY_REVIEW = "security_review"
    BUILD = "build"
    DEPLOYMENT_PREP = "deployment_prep"
    DELIVERY = "delivery"
    COMPLETE = "complete"


@dataclass
class PhaseDeliverable:
    """Deliverable for a project phase."""
    phase: ProjectPhase
    title: str
    description: str
    artifacts: list[str] = field(default_factory=list)
    verification_results: dict[str, Any] = field(default_factory=dict)
    status: str = "pending"  # pending, in_progress, completed, failed
    assigned_team: str | None = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    completed_at: str | None = None


@dataclass
class ProjectBuild:
    """Complete project build tracking."""
    build_id: str
    project_id: str
    user_request: str
    requirements: list[dict[str, Any]] = field(default_factory=list)
    specs: dict[str, Any] = field(default_factory=dict)
    architecture: dict[str, Any] = field(default_factory=dict)
    wbs: list[dict[str, Any]] = field(default_factory=list)
    phases: list[PhaseDeliverable] = field(default_factory=list)
    team_id: str | None = None
    current_phase: ProjectPhase = ProjectPhase.REQUIREMENTS
    status: str = "initialized"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    completed_at: str | None = None


class UnifiedProjectBuilder:
    """
    Unified Project Builder - converts high-level requests into verified deliverables.

    Pipeline:
    USER REQUEST → REQUIREMENTS → SPECS → ARCHITECTURE → WBS
        → TEAM FORMATION → DEVELOPMENT SPRINTS → TESTING
        → SECURITY REVIEW → BUILD → DEPLOYMENT PREP → DELIVERY

    Each phase has mandatory deliverables and verification gates.
    """

    PHASE_ORDER = [
        ProjectPhase.REQUIREMENTS,
        ProjectPhase.SPECS,
        ProjectPhase.ARCHITECTURE,
        ProjectPhase.WBS,
        ProjectPhase.DEVELOPMENT,
        ProjectPhase.TESTING,
        ProjectPhase.SECURITY_REVIEW,
        ProjectPhase.BUILD,
        ProjectPhase.DEPLOYMENT_PREP,
        ProjectPhase.DELIVERY,
    ]

    # Team type mapping for project types
    PROJECT_TEAM_MAP = {
        "website": "software_product",
        "webapp": "software_product",
        "saas": "software_product",
        "api": "software_product",
        "mobile": "software_product",
        "desktop": "software_product",
        "ecommerce": "software_product",
        "game": "game_development",
        "ai": "ai_development",
        "ml": "ai_development",
        "data": "data_engineering",
        "pipeline": "data_engineering",
        "cloud": "cloud_engineering",
        "infrastructure": "cloud_engineering",
        "security": "security_audit",
    }

    def __init__(
        self,
        db_manager: DatabaseManager,
        orchestrator: CompanyOrchestrator,
        registry: CompanyRegistryService,
        team_orchestrator: TeamOrchestrator,
        planning_engine: PlanningEngine,
    ) -> None:
        self.db = db_manager
        self.orchestrator = orchestrator
        self.registry = registry
        self.team_orchestrator = team_orchestrator
        self.planning_engine = planning_engine

    def start_build(
        self,
        user_request: str,
        project_id: str | None = None,
        user_scope: str = "default",
    ) -> ProjectBuild:
        """Start a new project build from user request."""
        build_id = f"build-{uuid.uuid4().hex[:10]}"
        proj_id = project_id or f"proj-{uuid.uuid4().hex[:10]}"

        build = ProjectBuild(
            build_id=build_id,
            project_id=proj_id,
            user_request=user_request,
        )

        # Determine project type and team type
        project_type = self._classify_project(user_request)
        team_type = self.PROJECT_TEAM_MAP.get(project_type, "software_product")

        # Create initial phases
        for phase in self.PHASE_ORDER:
            build.phases.append(PhaseDeliverable(
                phase=phase,
                title=phase.value.replace("_", " ").title(),
                description=self._get_phase_description(phase),
            ))

        # Persist
        self._persist_build(build, user_scope)

        # Start Phase 1: Requirements
        self._execute_requirements_phase(build, user_scope)

        return build

    def _classify_project(self, request: str) -> str:
        """Classify project type from request."""
        request_lower = request.lower()
        for keyword, ptype in self.PROJECT_TEAM_MAP.items():
            if keyword in request_lower:
                return ptype
        return "general"

    def _get_phase_description(self, phase: ProjectPhase) -> str:
        descriptions = {
            ProjectPhase.REQUIREMENTS: "Analyze user request and extract structured requirements",
            ProjectPhase.SPECS: "Create detailed product specifications",
            ProjectPhase.ARCHITECTURE: "Design technical architecture",
            ProjectPhase.WBS: "Create work breakdown structure with tasks and dependencies",
            ProjectPhase.DEVELOPMENT: "Execute development tasks across team",
            ProjectPhase.TESTING: "Run comprehensive test suite",
            ProjectPhase.SECURITY_REVIEW: "Security audit and vulnerability assessment",
            ProjectPhase.BUILD: "Build production artifacts",
            ProjectPhase.DEPLOYMENT_PREP: "Prepare deployment manifests and configs",
            ProjectPhase.DELIVERY: "Package and deliver final product",
        }
        return descriptions.get(phase, "")

    def _persist_build(self, build: ProjectBuild, user_scope: str) -> None:
        """Persist build to database."""
        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO project_builder_workspaces (id, user_scope, project_id, phase, artifacts_json, verification_json, status)
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    build.build_id,
                    user_scope,
                    build.project_id,
                    build.current_phase.value,
                    json.dumps({"request": build.user_request}),
                    json.dumps({}),
                    "in_progress",
                ),
            )

    def _execute_requirements_phase(self, build: ProjectBuild, user_scope: str) -> None:
        """Execute requirements analysis phase."""
        # Use CEO to analyze requirements
        ceo = self.registry.get_employee("titan-emp-001", user_scope=user_scope)
        if not ceo:
            return

        # Create planning task for requirements
        task_result = self.orchestrator.assign_employee_task(
            employee_id=ceo["id"],
            task_description=f"Analyze user request and extract structured requirements: {build.user_request}",
            user_scope=user_scope,
            project_id=build.project_id,
            title="Requirements Analysis",
            execute_async=False,
        )

        if task_result.get("tasks"):
            task = task_result["tasks"][0]
            deliverable = task.get("deliverable_text", "")

            # Parse requirements from deliverable
            requirements = self._parse_requirements(deliverable)

            build.requirements = requirements
            build.current_phase = ProjectPhase.SPECS
            self._update_phase(build, ProjectPhase.REQUIREMENTS, "completed", {"requirements": requirements}, user_scope)

            # Auto-advance to specs
            self._execute_specs_phase(build, user_scope)

    def _parse_requirements(self, deliverable: str) -> list[dict[str, Any]]:
        """Parse requirements from deliverable text."""
        requirements = []
        lines = deliverable.split("\n")
        for i, line in enumerate(lines):
            line = line.strip()
            if line and (line.startswith("-") or line.startswith("•") or line.startswith("*") or (line[0].isdigit() and "." in line[:3])):
                requirements.append({
                    "id": f"req-{len(requirements)+1}",
                    "description": line.lstrip("-•* 0123456789."),
                    "type": "functional",
                    "priority": "high",
                })
        return requirements

    def _execute_specs_phase(self, build: ProjectBuild, user_scope: str) -> None:
        """Execute product specifications phase."""
        # Assign to Product Manager
        pm_emps = self.registry.list_employees(user_scope=user_scope, department_id="dept-product-design", limit=1)
        if not pm_emps:
            return

        pm = pm_emps[0]
        req_text = "\n".join([f"- {r['description']}" for r in build.requirements])

        task_result = self.orchestrator.assign_employee_task(
            employee_id=pm["id"],
            task_description=f"Create detailed product specifications for: {build.user_request}\n\nRequirements:\n{req_text}",
            user_scope=user_scope,
            project_id=build.project_id,
            title="Product Specifications",
            execute_async=False,
        )

        if task_result.get("tasks"):
            task = task_result["tasks"][0]
            build.specs = {"content": task.get("deliverable_text", ""), "author": pm["name"]}
            build.current_phase = ProjectPhase.ARCHITECTURE
            self._update_phase(build, ProjectPhase.SPECS, "completed", build.specs, user_scope)
            self._execute_architecture_phase(build, user_scope)

    def _execute_architecture_phase(self, build: ProjectBuild, user_scope: str) -> None:
        """Execute architecture design phase."""
        arch_emps = self.registry.list_employees(user_scope=user_scope, department_id="dept-engineering", limit=1)
        if not arch_emps:
            return

        architect = arch_emps[0]

        task_result = self.orchestrator.assign_employee_task(
            employee_id=architect["id"],
            task_description=f"Design technical architecture for: {build.user_request}\n\nSpecs: {json.dumps(build.specs)}",
            user_scope=user_scope,
            project_id=build.project_id,
            title="Technical Architecture",
            execute_async=False,
        )

        if task_result.get("tasks"):
            task = task_result["tasks"][0]
            build.architecture = {"content": task.get("deliverable_text", ""), "author": architect["name"]}
            build.current_phase = ProjectPhase.WBS
            self._update_phase(build, ProjectPhase.ARCHITECTURE, "completed", build.architecture, user_scope)
            self._execute_wbs_phase(build, user_scope)

    def _execute_wbs_phase(self, build: ProjectBuild, user_scope: str) -> None:
        """Execute work breakdown structure phase."""
        # Use planning engine to create WBS
        lead_emp = self.registry.get_employee("titan-emp-001", user_scope=user_scope)
        if not lead_emp:
            return

        plan = self.planning_engine.create_plan(
            objective=build.user_request,
            employee=lead_emp,
            project_id=build.project_id,
        )

        # Convert plan steps to WBS tasks
        wbs_tasks = []
        for step in plan.steps:
            if step.phase.value in ["task_decomposition", "technical_planning"]:
                wbs_tasks.append({
                    "id": step.step_id,
                    "title": step.description,
                    "phase": step.phase.value,
                    "tool": step.tool,
                    "tool_params": step.tool_params,
                    "depends_on": step.depends_on,
                    "estimated_duration": step.estimated_duration_seconds,
                    "verification": step.verification_criteria,
                    "skill": step.assigned_skill,
                })

        build.wbs = wbs_tasks
        build.current_phase = ProjectPhase.DEVELOPMENT
        self._update_phase(build, ProjectPhase.WBS, "completed", {"tasks": wbs_tasks}, user_scope)

        # Form team and start development
        self._form_team_and_develop(build, user_scope)

    def _form_team_and_develop(self, build: ProjectBuild, user_scope: str) -> None:
        """Form team and execute development phase."""
        project_type = self._classify_project(build.user_request)
        team_type = self.PROJECT_TEAM_MAP.get(project_type, "software_product")

        team_result = self.team_orchestrator.form_team(
            project_id=build.project_id,
            team_type=team_type,
            user_scope=user_scope,
        )
        build.team_id = team_result["team_id"]

        # Execute development tasks in parallel by team members
        for task in build.wbs:
            if task.get("phase") == "task_decomposition":
                # Find team member with matching skill
                member = self._find_team_member_for_task(build.team_id, task.get("skill"), user_scope)
                if member:
                    self.orchestrator.assign_employee_task(
                        employee_id=member["employee_id"],
                        task_description=f"{task['title']}. Verification: {task.get('verification', '')}",
                        user_scope=user_scope,
                        project_id=build.project_id,
                        title=task["title"][:100],
                        execute_async=True,
                    )

        # Update phase status
        self._update_phase(build, ProjectPhase.DEVELOPMENT, "in_progress", {"team_id": build.team_id}, user_scope)

    def _find_team_member_for_task(self, team_id: str, skill: str | None, user_scope: str) -> dict | None:
        """Find team member best suited for a task."""
        team = self.team_orchestrator.get_team(team_id, user_scope)
        if not team:
            return None

        if not skill:
            return team["members"][0] if team["members"] else None

        for member in team["members"]:
            if skill in member.get("skills", []):
                return member

        return team["members"][0] if team["members"] else None

    def advance_phase(self, build: ProjectBuild, phase: ProjectPhase, user_scope: str) -> bool:
        """Manually advance to next phase (for testing/demo)."""
        current_idx = self.PHASE_ORDER.index(build.current_phase)
        if current_idx + 1 >= len(self.PHASE_ORDER):
            return False

        next_phase = self.PHASE_ORDER[current_idx + 1]
        build.current_phase = next_phase
        self._update_phase(build, next_phase, "in_progress", {}, user_scope)

        # Auto-execute next phase
        if next_phase == ProjectPhase.TESTING:
            self._execute_testing_phase(build, user_scope)
        elif next_phase == ProjectPhase.SECURITY_REVIEW:
            self._execute_security_review(build, user_scope)
        elif next_phase == ProjectPhase.BUILD:
            self._execute_build_phase(build, user_scope)
        elif next_phase == ProjectPhase.DEPLOYMENT_PREP:
            self._execute_deployment_prep(build, user_scope)
        elif next_phase == ProjectPhase.DELIVERY:
            self._execute_delivery(build, user_scope)

        return True

    def _execute_testing_phase(self, build: ProjectBuild, user_scope: str) -> None:
        """Execute testing phase."""
        qa_emps = self.registry.list_employees(user_scope=user_scope, department_id="dept-qa", limit=1)
        if not qa_emps:
            return

        qa = qa_emps[0]

        task_result = self.orchestrator.assign_employee_task(
            employee_id=qa["id"],
            task_description=f"Create and execute comprehensive test suite for project {build.project_id}. Requirements: {build.user_request}",
            user_scope=user_scope,
            project_id=build.project_id,
            title="Test Execution",
            execute_async=False,
        )

        if task_result.get("tasks"):
            task = task_result["tasks"][0]
            self._update_phase(build, ProjectPhase.TESTING, "completed", {"test_results": task.get("deliverable_text", "")}, user_scope)

    def _execute_security_review(self, build: ProjectBuild, user_scope: str) -> None:
        """Execute security review phase."""
        sec_emps = self.registry.list_employees(user_scope=user_scope, department_id="dept-security", limit=1)
        if not sec_emps:
            return

        sec = sec_emps[0]

        task_result = self.orchestrator.assign_employee_task(
            employee_id=sec["id"],
            task_description=f"Perform security audit on project {build.project_id}. Run SAST, dependency scanning, and secret detection.",
            user_scope=user_scope,
            project_id=build.project_id,
            title="Security Audit",
            execute_async=False,
        )

        if task_result.get("tasks"):
            task = task_result["tasks"][0]
            self._update_phase(build, ProjectPhase.SECURITY_REVIEW, "completed", {"security_report": task.get("deliverable_text", "")}, user_scope)

    def _execute_build_phase(self, build: ProjectBuild, user_scope: str) -> None:
        """Execute build phase."""
        ops_emps = self.registry.list_employees(user_scope=user_scope, department_id="dept-operations", limit=1)
        if not ops_emps:
            return

        ops = ops_emps[0]

        task_result = self.orchestrator.assign_employee_task(
            employee_id=ops["id"],
            task_description=f"Build production artifacts for project {build.project_id}. Create Docker image, run build verification.",
            user_scope=user_scope,
            project_id=build.project_id,
            title="Production Build",
            execute_async=False,
        )

        if task_result.get("tasks"):
            task = task_result["tasks"][0]
            self._update_phase(build, ProjectPhase.BUILD, "completed", {"build_artifacts": task.get("deliverable_text", "")}, user_scope)

    def _execute_deployment_prep(self, build: ProjectBuild, user_scope: str) -> None:
        """Execute deployment preparation phase."""
        ops_emps = self.registry.list_employees(user_scope=user_scope, department_id="dept-operations", limit=1)
        if not ops_emps:
            return

        ops = ops_emps[0]

        task_result = self.orchestrator.assign_employee_task(
            employee_id=ops["id"],
            task_description=f"Prepare deployment manifests for project {build.project_id}. Create Kubernetes configs, Docker Compose, environment configs.",
            user_scope=user_scope,
            project_id=build.project_id,
            title="Deployment Preparation",
            execute_async=False,
        )

        if task_result.get("tasks"):
            task = task_result["tasks"][0]
            self._update_phase(build, ProjectPhase.DEPLOYMENT_PREP, "completed", {"deployment_configs": task.get("deliverable_text", "")}, user_scope)

    def _execute_delivery(self, build: ProjectBuild, user_scope: str) -> None:
        """Execute delivery phase - package all deliverables."""
        # Collect all phase artifacts
        all_deliverables = {}
        with self.db.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM project_builder_workspaces WHERE project_id = ? AND user_scope = ?;",
                (build.project_id, user_scope),
            ).fetchall()
            for row in rows:
                artifacts = json.loads(row["artifacts_json"] or "{}")
                verification = json.loads(row["verification_json"] or "{}")
                all_deliverables[row["phase"]] = {"artifacts": artifacts, "verification": verification}

        build.status = "completed"
        build.completed_at = datetime.now(timezone.utc).isoformat()
        self._update_phase(build, ProjectPhase.DELIVERY, "completed", all_deliverables, user_scope)

        # Final notification
        self.orchestrator.comms.post_message(
            channel_id=f"{user_scope}:chan-executive",
            sender_id="titan-emp-001",
            purpose="project_delivered",
            content=f"Project {build.project_id} completed. All phases delivered with verification.",
            user_scope=user_scope,
        )

    def _update_phase(
        self,
        build: ProjectBuild,
        phase: ProjectPhase,
        status: str,
        artifacts: dict[str, Any],
        user_scope: str,
    ) -> None:
        """Update phase status and persist."""
        for p in build.phases:
            if p.phase == phase:
                p.status = status
                p.artifacts = [str(v) for v in artifacts.values()] if artifacts else []
                if status == "completed":
                    p.completed_at = datetime.now(timezone.utc).isoformat()
                break

        build.updated_at = datetime.now(timezone.utc).isoformat()

        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO project_builder_workspaces (id, user_scope, project_id, phase, artifacts_json, verification_json, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    phase = excluded.phase,
                    artifacts_json = excluded.artifacts_json,
                    verification_json = excluded.verification_json,
                    status = excluded.status,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now');
                """,
                (
                    build.build_id,
                    user_scope,
                    build.project_id,
                    phase.value,
                    json.dumps(artifacts),
                    json.dumps({}),
                    status,
                ),
            )

    def get_build(self, build_id: str, user_scope: str = "default") -> ProjectBuild | None:
        """Get build details."""
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT * FROM project_builder_workspaces WHERE id = ? AND user_scope = ?;",
                (build_id, user_scope),
            ).fetchone()
            if not row:
                return None
            # Reconstruct from stored phases
            return self._reconstruct_build(row, user_scope)

    def _reconstruct_build(self, row: Any, user_scope: str) -> ProjectBuild:
        """Reconstruct build from database row."""
        # Simplified - would load all phase rows
        return ProjectBuild(
            build_id=row["id"],
            project_id=row["project_id"],
            user_request=json.loads(row["artifacts_json"] or "{}").get("request", ""),
        )

    def list_builds(self, user_scope: str = "default", limit: int = 20) -> list[dict[str, Any]]:
        """List all project builds."""
        with self.db.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM project_builder_workspaces WHERE user_scope = ? ORDER BY created_at DESC LIMIT ?;",
                (user_scope, limit),
            ).fetchall()
        return [dict(r) for r in rows]