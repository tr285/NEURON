"""Autonomous Thinking & Planning Engine — Structured Work Process for AI Employees."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class PlanningPhase(Enum):
    """Phases of the autonomous work process."""
    RECEIVE_OBJECTIVE = "receive_objective"
    UNDERSTAND_REQUIREMENTS = "understand_requirements"
    CONTEXT_RETRIEVAL = "context_retrieval"
    TASK_DECOMPOSITION = "task_decomposition"
    TECHNICAL_PLANNING = "technical_planning"
    DEPENDENCY_IDENTIFICATION = "dependency_identification"
    TOOL_SELECTION = "tool_selection"
    RISK_ASSESSMENT = "risk_assessment"
    EXECUTION_PLANNING = "execution_planning"
    EXECUTE = "execute"
    VERIFY_RESULT = "verify_result"
    ERROR_ANALYSIS = "error_analysis"
    CONTINUOUS_IMPROVEMENT = "continuous_improvement"
    COMPLETE = "complete"


@dataclass
class PlanningStep:
    """A single step in the execution plan."""
    step_id: str
    phase: PlanningPhase
    description: str
    tool: str | None = None
    tool_params: dict[str, Any] = field(default_factory=dict)
    depends_on: list[str] = field(default_factory=list)
    estimated_duration_seconds: int = 60
    verification_criteria: str = ""
    risk_level: str = "low"  # low, medium, high, critical
    assigned_skill: str | None = None


@dataclass
class ExecutionPlan:
    """Complete structured execution plan."""
    plan_id: str
    objective: str
    employee_id: str
    department_id: str
    steps: list[PlanningStep] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    status: str = "draft"  # draft, approved, executing, completed, failed
    total_estimated_duration: int = 0
    risk_summary: dict[str, int] = field(default_factory=dict)


@dataclass
class PlanDecision:
    """A key decision made during planning."""
    decision_id: str
    phase: PlanningPhase
    question: str
    rationale: str
    chosen_option: str
    alternatives_considered: list[str]
    confidence: float  # 0.0 - 1.0
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class PlanningEngine:
    """
    Autonomous Thinking & Planning Engine.

    Implements structured work process:
    1. RECEIVE_OBJECTIVE - Accept and parse the objective
    2. UNDERSTAND_REQUIREMENTS - Extract explicit and implicit requirements
    3. CONTEXT_RETRIEVAL - Gather relevant codebase, docs, prior work
    4. TASK_DECOMPOSITION - Break into atomic, verifiable steps
    5. TECHNICAL_PLANNING - Design technical approach per step
    6. DEPENDENCY_IDENTIFICATION - Map inter-step and external dependencies
    7. TOOL_SELECTION - Choose appropriate tools for each step
    8. RISK_ASSESSMENT - Identify and mitigate risks
    9. EXECUTION_PLANNING - Create ordered, timed execution plan
    10. EXECUTE - Run steps with verification
    11. VERIFY_RESULT - Validate against criteria
    12. ERROR_ANALYSIS - Analyze failures, learn
    13. CONTINUOUS_IMPROVEMENT - Update skills, patterns
    """

    def __init__(
        self,
        cognitive_engine=None,
        tool_registry=None,
        skill_registry=None,
        model_router=None,
    ) -> None:
        self.cognitive_engine = cognitive_engine
        self.tool_registry = tool_registry
        self.skill_registry = skill_registry
        self.model_router = model_router

    def create_plan(
        self,
        objective: str,
        employee: dict[str, Any],
        project_id: str | None = None,
        upstream_deliverables: list[dict[str, Any]] | None = None,
    ) -> ExecutionPlan:
        """Create a structured execution plan for an objective."""
        plan_id = f"plan-{uuid.uuid4().hex[:12]}"
        dept_id = employee.get("department_id", "unknown")
        emp_id = employee.get("id", "unknown")

        plan = ExecutionPlan(
            plan_id=plan_id,
            objective=objective,
            employee_id=emp_id,
            department_id=dept_id,
        )

        # Phase 1: RECEIVE_OBJECTIVE
        plan.steps.append(self._create_step(
            phase=PlanningPhase.RECEIVE_OBJECTIVE,
            description=f"Parse and understand objective: {objective[:200]}",
            verification_criteria="Objective parsed into structured requirements",
        ))

        # Phase 2: UNDERSTAND_REQUIREMENTS
        requirements = self._extract_requirements(objective)
        plan.steps.append(self._create_step(
            phase=PlanningPhase.UNDERSTAND_REQUIREMENTS,
            description=f"Extract requirements: {len(requirements)} identified",
            verification_criteria=f"All {len(requirements)} requirements documented",
        ))

        # Phase 3: CONTEXT_RETRIEVAL
        if project_id and self.cognitive_engine:
            plan.steps.append(self._create_step(
                phase=PlanningPhase.CONTEXT_RETRIEVAL,
                description=f"Retrieve relevant codebase context for project {project_id}",
                tool="repo_search",
                tool_params={"query": objective, "project_id": project_id, "limit": 10},
                depends_on=[plan.steps[-1].step_id],
                verification_criteria="Relevant files and symbols identified",
                assigned_skill="code_analysis",
            ))

        # Phase 4: TASK_DECOMPOSITION
        tasks = self._decompose_into_tasks(objective, requirements, employee)
        for i, task in enumerate(tasks):
            plan.steps.append(self._create_step(
                phase=PlanningPhase.TASK_DECOMPOSITION,
                description=f"Task {i+1}: {task['description']}",
                depends_on=[plan.steps[-1].step_id] if i > 0 else [plan.steps[-1].step_id],
                verification_criteria=task.get("criteria", "Task completed"),
                estimated_duration_seconds=task.get("duration", 120),
                assigned_skill=task.get("skill"),
            ))

        # Phase 5: TECHNICAL_PLANNING
        for task_step in [s for s in plan.steps if s.phase == PlanningPhase.TASK_DECOMPOSITION]:
            plan.steps.append(self._create_step(
                phase=PlanningPhase.TECHNICAL_PLANNING,
                description=f"Technical design for: {task_step.description[:100]}",
                depends_on=[task_step.step_id],
                verification_criteria="Technical approach documented with alternatives",
                assigned_skill=task_step.assigned_skill,
            ))

        # Phase 6: DEPENDENCY_IDENTIFICATION
        plan.steps.append(self._create_step(
            phase=PlanningPhase.DEPENDENCY_IDENTIFICATION,
            description="Map inter-task dependencies and external requirements",
            depends_on=[s.step_id for s in plan.steps if s.phase == PlanningPhase.TECHNICAL_PLANNING],
            verification_criteria="Dependency graph complete with no circular dependencies",
        ))

        # Phase 7: TOOL_SELECTION
        plan.steps.append(self._create_step(
            phase=PlanningPhase.TOOL_SELECTION,
            description="Select optimal tools for each task based on skills and availability",
            depends_on=[s.step_id for s in plan.steps if s.phase == PlanningPhase.DEPENDENCY_IDENTIFICATION],
            verification_criteria="All tasks have assigned tools with validated access",
        ))

        # Phase 8: RISK_ASSESSMENT
        plan.steps.append(self._create_step(
            phase=PlanningPhase.RISK_ASSESSMENT,
            description="Assess technical, security, and operational risks",
            depends_on=[s.step_id for s in plan.steps if s.phase == PlanningPhase.TOOL_SELECTION],
            verification_criteria="Risk register complete with mitigations",
            risk_level="medium",
        ))

        # Phase 9: EXECUTION_PLANNING
        plan.steps.append(self._create_step(
            phase=PlanningPhase.EXECUTION_PLANNING,
            description="Create final ordered execution plan with timelines",
            depends_on=[s.step_id for s in plan.steps if s.phase == PlanningPhase.RISK_ASSESSMENT],
            verification_criteria="Executable plan with checkpoints and rollback points",
        ))

        # Calculate totals
        plan.total_estimated_duration = sum(s.estimated_duration_seconds for s in plan.steps)
        plan.risk_summary = {
            "low": len([s for s in plan.steps if s.risk_level == "low"]),
            "medium": len([s for s in plan.steps if s.risk_level == "medium"]),
            "high": len([s for s in plan.steps if s.risk_level == "high"]),
            "critical": len([s for s in plan.steps if s.risk_level == "critical"]),
        }

        return plan

    def _create_step(
        self,
        phase: PlanningPhase,
        description: str,
        tool: str | None = None,
        tool_params: dict[str, Any] | None = None,
        depends_on: list[str] | None = None,
        estimated_duration_seconds: int = 60,
        verification_criteria: str = "",
        risk_level: str = "low",
        assigned_skill: str | None = None,
    ) -> PlanningStep:
        return PlanningStep(
            step_id=f"step-{uuid.uuid4().hex[:8]}",
            phase=phase,
            description=description,
            tool=tool,
            tool_params=tool_params or {},
            depends_on=depends_on or [],
            estimated_duration_seconds=estimated_duration_seconds,
            verification_criteria=verification_criteria,
            risk_level=risk_level,
            assigned_skill=assigned_skill,
        )

    def _extract_requirements(self, objective: str) -> list[dict[str, Any]]:
        """Extract structured requirements from objective."""
        # Simple heuristic extraction - in production would use LLM
        requirements = []
        sentences = [s.strip() for s in objective.split(".") if s.strip()]
        for i, sent in enumerate(sentences):
            req = {
                "id": f"req-{i+1}",
                "description": sent,
                "type": self._classify_requirement(sent),
                "priority": "high" if any(k in sent.lower() for k in ["must", "required", "critical", "security"]) else "medium",
            }
            requirements.append(req)
        return requirements

    def _classify_requirement(self, text: str) -> str:
        """Classify requirement type."""
        text_lower = text.lower()
        if any(k in text_lower for k in ["api", "endpoint", "rest", "graphql"]):
            return "api"
        if any(k in text_lower for k in ["ui", "frontend", "interface", "design", "component"]):
            return "frontend"
        if any(k in text_lower for k in ["database", "schema", "migration", "sql", "data"]):
            return "database"
        if any(k in text_lower for k in ["test", "testing", "qa", "verify", "validate"]):
            return "testing"
        if any(k in text_lower for k in ["security", "auth", "permission", "encrypt", "vuln"]):
            return "security"
        if any(k in text_lower for k in ["deploy", "docker", "kubernetes", "ci/cd", "pipeline"]):
            return "devops"
        if any(k in text_lower for k in ["model", "ml", "ai", "train", "inference", "embedding"]):
            return "ai_ml"
        return "general"

    def _decompose_into_tasks(
        self,
        objective: str,
        requirements: list[dict[str, Any]],
        employee: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Decompose requirements into executable tasks."""
        tasks = []
        skills = employee.get("skills", [])

        # Map requirement types to task templates
        task_templates = {
            "api": [
                {"description": "Design API specification (OpenAPI)", "skill": "api_design", "duration": 180},
                {"description": "Implement API endpoints", "skill": "code_analysis", "duration": 300},
                {"description": "Add validation and error handling", "skill": "code_analysis", "duration": 120},
            ],
            "frontend": [
                {"description": "Create component architecture", "skill": "system_architecture", "duration": 180},
                {"description": "Implement UI components", "skill": "code_analysis", "duration": 300},
                {"description": "Add styling and responsiveness", "skill": "code_analysis", "duration": 180},
            ],
            "database": [
                {"description": "Design database schema", "skill": "sql_modeling", "duration": 180},
                {"description": "Create migrations", "skill": "schema_governance", "duration": 120},
                {"description": "Implement data access layer", "skill": "code_analysis", "duration": 240},
            ],
            "testing": [
                {"description": "Write unit tests", "skill": "test_planning", "duration": 240},
                {"description": "Write integration tests", "skill": "api_verification", "duration": 180},
                {"description": "Run test suite and verify coverage", "skill": "regression_testing", "duration": 120},
            ],
            "security": [
                {"description": "Threat model the feature", "skill": "threat_modeling", "duration": 180},
                {"description": "Implement security controls", "skill": "security_audit", "duration": 240},
                {"description": "Run security scans", "skill": "security_audit", "duration": 120},
            ],
            "devops": [
                {"description": "Create Dockerfile and build config", "skill": "ci_cd", "duration": 120},
                {"description": "Configure CI/CD pipeline", "skill": "ci_cd", "duration": 180},
                {"description": "Prepare deployment manifests", "skill": "ci_cd", "duration": 120},
            ],
            "ai_ml": [
                {"description": "Design model architecture", "skill": "model_evaluation", "duration": 240},
                {"description": "Implement training pipeline", "skill": "experiment_design", "duration": 300},
                {"description": "Evaluate and validate model", "skill": "model_evaluation", "duration": 180},
            ],
            "general": [
                {"description": "Research and design approach", "skill": "research_synthesis", "duration": 180},
                {"description": "Implement solution", "skill": "code_analysis", "duration": 300},
                {"description": "Test and validate", "skill": "test_planning", "duration": 120},
            ],
        }

        # Assign tasks based on requirements
        for req in requirements:
            req_type = req.get("type", "general")
            templates = task_templates.get(req_type, task_templates["general"])
            for tmpl in templates:
                # Check if employee has required skill
                has_skill = tmpl["skill"] in skills or any(tmpl["skill"] in s for s in skills)
                task = {
                    "description": f"{req['description'][:80]} - {tmpl['description']}",
                    "criteria": f"{tmpl['description']} completed and verified",
                    "duration": tmpl["duration"],
                    "skill": tmpl["skill"] if has_skill else "general",
                }
                tasks.append(task)

        # Limit to reasonable number
        return tasks[:8]

    def record_decision(self, plan: ExecutionPlan, decision: PlanDecision) -> None:
        """Record a planning decision (in practice, persist to DB)."""
        # Would store in company_execution_traces_extended.decisions_json
        pass

    def to_json(self, plan: ExecutionPlan) -> str:
        """Serialize plan to JSON."""
        return json.dumps({
            "plan_id": plan.plan_id,
            "objective": plan.objective,
            "employee_id": plan.employee_id,
            "department_id": plan.department_id,
            "status": plan.status,
            "created_at": plan.created_at,
            "total_estimated_duration": plan.total_estimated_duration,
            "risk_summary": plan.risk_summary,
            "steps": [
                {
                    "step_id": s.step_id,
                    "phase": s.phase.value,
                    "description": s.description,
                    "tool": s.tool,
                    "tool_params": s.tool_params,
                    "depends_on": s.depends_on,
                    "estimated_duration_seconds": s.estimated_duration_seconds,
                    "verification_criteria": s.verification_criteria,
                    "risk_level": s.risk_level,
                    "assigned_skill": s.assigned_skill,
                }
                for s in plan.steps
            ],
        }, indent=2)

    @staticmethod
    def from_json(json_str: str) -> ExecutionPlan:
        """Deserialize plan from JSON."""
        data = json.loads(json_str)
        plan = ExecutionPlan(
            plan_id=data["plan_id"],
            objective=data["objective"],
            employee_id=data["employee_id"],
            department_id=data["department_id"],
            status=data.get("status", "draft"),
            total_estimated_duration=data.get("total_estimated_duration", 0),
            risk_summary=data.get("risk_summary", {}),
        )
        for s_data in data.get("steps", []):
            plan.steps.append(PlanningStep(
                step_id=s_data["step_id"],
                phase=PlanningPhase(s_data["phase"]),
                description=s_data["description"],
                tool=s_data.get("tool"),
                tool_params=s_data.get("tool_params", {}),
                depends_on=s_data.get("depends_on", []),
                estimated_duration_seconds=s_data.get("estimated_duration_seconds", 60),
                verification_criteria=s_data.get("verification_criteria", ""),
                risk_level=s_data.get("risk_level", "low"),
                assigned_skill=s_data.get("assigned_skill"),
            ))
        return plan


class SkillRegistry:
    """Persistent skill registry with verification."""

    def __init__(self, db_manager) -> None:
        self.db = db_manager

    def register_skill(
        self,
        employee_id: str,
        skill_id: str,
        skill_category: str,
        proficiency: int = 1,
        user_scope: str = "default",
    ) -> str:
        """Register a skill for an employee."""
        import uuid
        skill_record_id = f"skill-{uuid.uuid4().hex[:12]}"
        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO employee_skills (id, user_scope, employee_id, skill_id, skill_category, proficiency)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (skill_record_id, user_scope, employee_id, skill_id, skill_category, proficiency),
            )
        return skill_record_id

    def verify_skill(
        self,
        employee_id: str,
        skill_id: str,
        verification_method: str,
        test_command: str,
        sandbox_executor,
        user_scope: str = "default",
    ) -> dict[str, Any]:
        """Run skill verification test."""
        import uuid
        job_id = f"svj-{uuid.uuid4().hex[:12]}"

        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO skill_verification_jobs (id, user_scope, employee_id, skill_id, status, verification_method, test_command)
                VALUES (?, ?, ?, ?, 'running', ?, ?);
                """,
                (job_id, user_scope, employee_id, skill_id, verification_method, test_command),
            )

        try:
            result = sandbox_executor.execute(test_command, timeout_seconds=120)
            success = result.exit_code == 0
            proficiency = 5 if success else 1

            evidence = {
                "test_command": test_command,
                "exit_code": result.exit_code,
                "stdout": result.stdout[-2000:],
                "stderr": result.stderr[-2000:],
                "duration_ms": result.duration_ms,
            }

            with self.db.transaction() as conn:
                conn.execute(
                    """
                    UPDATE employee_skills
                    SET proficiency = ?, verified_at = ?, verification_method = ?, evidence_json = ?
                    WHERE user_scope = ? AND employee_id = ? AND skill_id = ?;
                    """,
                    (proficiency, datetime.now(timezone.utc).isoformat(), verification_method, json.dumps(evidence), user_scope, employee_id, skill_id),
                )
                conn.execute(
                    """
                    UPDATE skill_verification_jobs
                    SET status = 'completed', result_json = ?, completed_at = ?
                    WHERE id = ?;
                    """,
                    (json.dumps(evidence), datetime.now(timezone.utc).isoformat(), job_id),
                )

            return {"success": success, "proficiency": proficiency, "evidence": evidence}
        except Exception as e:
            with self.db.transaction() as conn:
                conn.execute(
                    "UPDATE skill_verification_jobs SET status = 'failed', result_json = ?, completed_at = ? WHERE id = ?;",
                    (json.dumps({"error": str(e)}), datetime.now(timezone.utc).isoformat(), job_id),
                )
            return {"success": False, "error": str(e)}

    def get_employee_skills(self, employee_id: str, user_scope: str = "default") -> list[dict[str, Any]]:
        """Get all skills for an employee."""
        with self.db.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM employee_skills WHERE user_scope = ? AND employee_id = ?;",
                (user_scope, employee_id),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_skill_gaps(self, department_id: str, user_scope: str = "default") -> list[dict[str, Any]]:
        """Analyze skill gaps for a department."""
        # Define required skills per department
        required_skills = {
            "dept-engineering": ["python", "javascript", "typescript", "api_design", "ci_cd", "code_analysis", "system_architecture"],
            "dept-ai-research": ["python", "model_evaluation", "experiment_design", "nlp_retrieval", "research_synthesis"],
            "dept-data": ["sql", "python", "etl_pipelines", "data_quality", "schema_governance"],
            "dept-security": ["security_audit", "rbac_verification", "threat_modeling", "privacy_compliance"],
            "dept-qa": ["test_planning", "regression_testing", "api_verification", "perf_benchmarking"],
            "dept-operations": ["sre_monitoring", "build_orchestration", "resource_scheduling", "incident_triage"],
            "dept-product-design": ["product_specs", "ux_research", "3d_asset_design", "design_systems"],
            "dept-marketing": ["content_strategy", "brand_messaging", "seo_optimization", "growth_analytics"],
            "dept-sales": ["business_development", "proposal_drafting", "revenue_modeling", "partner_strategy"],
            "dept-finance": ["cost_estimation", "budget_planning", "contract_review", "procurement_control"],
            "dept-hr-support": ["workforce_planning", "training_curricula", "customer_triage", "kb_curation"],
            "dept-executive": ["executive_orchestration", "strategic_planning", "risk_governance", "capital_allocation"],
        }

        required = required_skills.get(department_id, [])
        gaps = []

        with self.db.connection() as conn:
            # Get all employees in department
            emps = conn.execute(
                "SELECT id FROM company_employees WHERE user_scope = ? AND department_id = ?;",
                (user_scope, department_id),
            ).fetchall()

            for emp in emps:
                emp_skills = conn.execute(
                    "SELECT skill_id FROM employee_skills WHERE user_scope = ? AND employee_id = ?;",
                    (user_scope, emp["id"]),
                ).fetchall()
                emp_skill_ids = {r["skill_id"] for r in emp_skills}

                for req_skill in required:
                    if req_skill not in emp_skill_ids:
                        gaps.append({
                            "employee_id": emp["id"],
                            "missing_skill": req_skill,
                            "department": department_id,
                        })

        return gaps