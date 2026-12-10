"""Cross-Department Team Orchestration for Project Collaboration."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from backend.company.registry import CompanyRegistryService
from backend.core.events import EventBus
from backend.company.comms import CompanyCommsService
from database.connection import DatabaseManager


@dataclass
class TeamMember:
    """Member of a cross-department team."""
    employee_id: str
    role: str  # lead, specialist, reviewer
    department_id: str
    skills: list[str]
    allocation_pct: int = 100


@dataclass
class TeamHandoff:
    """Structured handoff between team members."""
    handoff_id: str
    from_employee_id: str
    to_employee_id: str
    deliverable_title: str
    deliverable_content: str
    artifacts: list[str] = field(default_factory=list)
    verification_status: str = "pending"  # pending, verified, rejected
    feedback: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    verified_at: str | None = None


TEAM_TYPES = {
    "software_product": {
        "name": "Software Product Team",
        "roles": [
            {"role": "lead", "department": "dept-product-design", "title": "Product Manager", "skills": ["product_specs", "ux_research"]},
            {"role": "architect", "department": "dept-engineering", "title": "Software Architect", "skills": ["system_architecture", "api_design"]},
            {"role": "frontend", "department": "dept-engineering", "title": "Frontend Developer", "skills": ["code_analysis", "frontend"]},
            {"role": "backend", "department": "dept-engineering", "title": "Backend Developer", "skills": ["code_analysis", "api_design"]},
            {"role": "qa", "department": "dept-qa", "title": "QA Engineer", "skills": ["test_planning", "regression_testing"]},
            {"role": "security", "department": "dept-security", "title": "Security Engineer", "skills": ["security_audit", "threat_modeling"]},
            {"role": "devops", "department": "dept-operations", "title": "DevOps Engineer", "skills": ["ci_cd", "build_orchestration"]},
        ]
    },
    "ai_development": {
        "name": "AI Development Team",
        "roles": [
            {"role": "lead", "department": "dept-ai-research", "title": "AI Research Lead", "skills": ["model_evaluation", "experiment_design"]},
            {"role": "ml_engineer", "department": "dept-ai-research", "title": "ML Engineer", "skills": ["model_evaluation", "experiment_design"]},
            {"role": "data_engineer", "department": "dept-data", "title": "Data Engineer", "skills": ["etl_pipelines", "data_quality"]},
            {"role": "mlops", "department": "dept-operations", "title": "MLOps Engineer", "skills": ["ci_cd", "sre_monitoring"]},
            {"role": "qa", "department": "dept-qa", "title": "ML QA Engineer", "skills": ["test_planning", "api_verification"]},
        ]
    },
    "game_development": {
        "name": "Game Development Team",
        "roles": [
            {"role": "lead", "department": "dept-product-design", "title": "Game Designer", "skills": ["product_specs", "3d_asset_design"]},
            {"role": "gameplay", "department": "dept-engineering", "title": "Gameplay Developer", "skills": ["code_analysis", "game_dev"]},
            {"role": "artist", "department": "dept-product-design", "title": "3D Artist", "skills": ["3d_asset_design", "design_systems"]},
            {"role": "animation", "department": "dept-product-design", "title": "Animation Specialist", "skills": ["3d_asset_design"]},
            {"role": "qa", "department": "dept-qa", "title": "Game QA", "skills": ["test_planning", "perf_benchmarking"]},
        ]
    },
    "cloud_engineering": {
        "name": "Cloud Engineering Team",
        "roles": [
            {"role": "lead", "department": "dept-operations", "title": "Cloud Architect", "skills": ["sre_monitoring", "ci_cd"]},
            {"role": "infra", "department": "dept-engineering", "title": "Infrastructure Engineer", "skills": ["code_analysis", "system_architecture"]},
            {"role": "network", "department": "dept-security", "title": "Network Security Engineer", "skills": ["security_audit", "threat_modeling"]},
            {"role": "security", "department": "dept-security", "title": "Cloud Security Engineer", "skills": ["security_audit", "rbac_verification"]},
        ]
    },
    "data_engineering": {
        "name": "Data Engineering Team",
        "roles": [
            {"role": "lead", "department": "dept-data", "title": "Data Engineering Lead", "skills": ["sql_modeling", "etl_pipelines"]},
            {"role": "architect", "department": "dept-data", "title": "Data Architect", "skills": ["sql_modeling", "schema_governance"]},
            {"role": "etl", "department": "dept-data", "title": "ETL Developer", "skills": ["etl_pipelines", "data_quality"]},
            {"role": "analytics", "department": "dept-data", "title": "Analytics Engineer", "skills": ["data_quality", "analytics"]},
            {"role": "dba", "department": "dept-data", "title": "Database Administrator", "skills": ["schema_governance", "backup_verify"]},
        ]
    },
    "security_audit": {
        "name": "Security Audit Team",
        "roles": [
            {"role": "lead", "department": "dept-security", "title": "Security Manager", "skills": ["security_audit", "threat_modeling"]},
            {"role": "appsec", "department": "dept-security", "title": "Application Security Engineer", "skills": ["security_audit", "threat_modeling"]},
            {"role": "vuln", "department": "dept-security", "title": "Vulnerability Analyst", "skills": ["security_audit", "threat_modeling"]},
            {"role": "iam", "department": "dept-security", "title": "IAM Engineer", "skills": ["rbac_verification", "privacy_compliance"]},
            {"role": "compliance", "department": "dept-security", "title": "Compliance Analyst", "skills": ["privacy_compliance", "policy_verify"]},
        ]
    },
}


class TeamOrchestrator:
    """Orchestrates cross-department team formation and collaboration."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        registry: CompanyRegistryService,
        comms: CompanyCommsService,
        event_bus: EventBus | None = None,
    ) -> None:
        self.db = db_manager
        self.registry = registry
        self.comms = comms
        self.event_bus = event_bus

    def form_team(
        self,
        project_id: str,
        team_type: str,
        user_scope: str = "default",
        custom_name: str | None = None,
    ) -> dict[str, Any]:
        """Form a cross-department team for a project."""
        if team_type not in TEAM_TYPES:
            raise ValueError(f"Unknown team type: {team_type}")

        template = TEAM_TYPES[team_type]
        team_id = f"team-{uuid.uuid4().hex[:10]}"
        team_name = custom_name or template["name"]

        # Select employees for each role
        members = []
        for role_def in template["roles"]:
            dept_emps = self.registry.list_employees(
                user_scope=user_scope,
                department_id=role_def["department"],
                limit=5,
            )
            if not dept_emps:
                continue

            # Select best match based on skills
            selected = self._select_best_employee(dept_emps, role_def["skills"])
            if selected:
                members.append(TeamMember(
                    employee_id=selected["id"],
                    role=role_def["role"],
                    department_id=role_def["department"],
                    skills=role_def["skills"],
                ))

        if not members:
            raise ValueError("Could not form team - no suitable employees found")

        # Designate lead
        lead = next((m for m in members if m.role == "lead"), members[0])
        lead.role = "lead"

        # Create team record
        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO company_teams (id, user_scope, project_id, team_type, name, lead_employee_id, member_ids_json, shared_context_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    team_id,
                    user_scope,
                    project_id,
                    team_type,
                    team_name,
                    lead.employee_id,
                    json.dumps([m.employee_id for m in members]),
                    json.dumps({"team_type": team_type, "handoffs": []}),
                ),
            )

        # Notify members
        for member in members:
            self.comms.post_message(
                channel_id=f"{user_scope}:chan-{project_id}",
                sender_id=lead.employee_id,
                purpose="team_formation",
                content=f"You have been assigned to team '{team_name}' ({team_type}) as {member.role}. Lead: {lead.employee_id}",
                user_scope=user_scope,
            )

        if self.event_bus:
            self.event_bus.emit(
                event_type="team_formed",
                project_id=project_id,
                source_entity=lead.employee_id,
                target_entity=team_id,
                operation_status="completed",
                metadata={"team_type": team_type, "member_count": len(members)},
            )

        return {
            "team_id": team_id,
            "name": team_name,
            "type": team_type,
            "lead": lead.employee_id,
            "members": [
                {
                    "employee_id": m.employee_id,
                    "role": m.role,
                    "department": m.department_id,
                    "skills": m.skills,
                }
                for m in members
            ],
        }

    def _select_best_employee(self, employees: list[dict], required_skills: list[str]) -> dict | None:
        """Select employee with best skill match."""
        best = None
        best_score = -1
        for emp in employees:
            emp_skills = set(emp.get("skills", []))
            score = len(emp_skills.intersection(required_skills))
            if score > best_score:
                best_score = score
                best = emp
        return best

    def create_handoff(
        self,
        team_id: str,
        from_employee_id: str,
        to_employee_id: str,
        deliverable_title: str,
        deliverable_content: str,
        artifacts: list[str] | None = None,
        user_scope: str = "default",
    ) -> TeamHandoff:
        """Create a structured handoff between team members."""
        handoff = TeamHandoff(
            handoff_id=f"handoff-{uuid.uuid4().hex[:10]}",
            from_employee_id=from_employee_id,
            to_employee_id=to_employee_id,
            deliverable_title=deliverable_title,
            deliverable_content=deliverable_content,
            artifacts=artifacts or [],
        )

        # Update team shared context
        with self.db.transaction() as conn:
            team = conn.execute(
                "SELECT * FROM company_teams WHERE id = ? AND user_scope = ?;",
                (team_id, user_scope),
            ).fetchone()
            if team:
                context = json.loads(team["shared_context_json"] or "{}")
                handoffs = context.get("handoffs", [])
                handoffs.append({
                    "handoff_id": handoff.handoff_id,
                    "from": from_employee_id,
                    "to": to_employee_id,
                    "title": deliverable_title,
                    "status": "pending",
                    "created_at": handoff.created_at,
                })
                conn.execute(
                    "UPDATE company_teams SET shared_context_json = ? WHERE id = ?;",
                    (json.dumps(context), team_id),
                )

        # Notify recipient
        self.comms.post_message(
            channel_id=f"{user_scope}:chan-team-{team_id}",
            sender_id=from_employee_id,
            purpose="handoff",
            content=f"Handoff: {deliverable_title}. Please review and verify.",
            user_scope=user_scope,
        )

        return handoff

    def verify_handoff(
        self,
        team_id: str,
        handoff_id: str,
        verified_by: str,
        status: str,  # verified, rejected
        feedback: str = "",
        user_scope: str = "default",
    ) -> bool:
        """Verify a handoff deliverable."""
        with self.db.transaction() as conn:
            team = conn.execute(
                "SELECT * FROM company_teams WHERE id = ? AND user_scope = ?;",
                (team_id, user_scope),
            ).fetchone()
            if not team:
                return False

            context = json.loads(team["shared_context_json"] or "{}")
            handoffs = context.get("handoffs", [])

            for h in handoffs:
                if h["handoff_id"] == handoff_id:
                    h["status"] = status
                    h["verified_by"] = verified_by
                    h["verified_at"] = datetime.now(timezone.utc).isoformat()
                    h["feedback"] = feedback
                    break

            conn.execute(
                "UPDATE company_teams SET shared_context_json = ? WHERE id = ?;",
                (json.dumps(context), team_id),
            )

        # Notify sender
        self.comms.post_message(
            channel_id=f"{user_scope}:chan-team-{team_id}",
            sender_id=verified_by,
            purpose="handoff_verification",
            content=f"Handoff {handoff_id} {status}. Feedback: {feedback}",
            user_scope=user_scope,
        )

        return True

    def get_team(self, team_id: str, user_scope: str = "default") -> dict[str, Any] | None:
        """Get team details with members."""
        with self.db.connection() as conn:
            team = conn.execute(
                "SELECT * FROM company_teams WHERE id = ? AND user_scope = ?;",
                (team_id, user_scope),
            ).fetchone()
            if not team:
                return None

            member_ids = json.loads(team["member_ids_json"] or "[]")
            members = []
            for mid in member_ids:
                emp = self.registry.get_employee(mid, user_scope=user_scope)
                if emp:
                    members.append({
                        "employee_id": emp["id"],
                        "name": emp["name"],
                        "role": emp["role"],
                        "department": emp["department_id"],
                    })

            context = json.loads(team["shared_context_json"] or "{}")
            return {
                "team_id": team["id"],
                "name": team["name"],
                "type": team["team_type"],
                "project_id": team["project_id"],
                "lead": team["lead_employee_id"],
                "status": team["status"],
                "members": members,
                "handoffs": context.get("handoffs", []),
                "created_at": team["created_at"],
            }

    def list_teams(self, project_id: str | None = None, user_scope: str = "default") -> list[dict[str, Any]]:
        """List teams, optionally filtered by project."""
        with self.db.connection() as conn:
            if project_id:
                rows = conn.execute(
                    "SELECT * FROM company_teams WHERE user_scope = ? AND project_id = ? ORDER BY created_at DESC;",
                    (user_scope, project_id),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM company_teams WHERE user_scope = ? ORDER BY created_at DESC;",
                    (user_scope,),
                ).fetchall()

        return [dict(r) for r in rows]

    def complete_team(self, team_id: str, user_scope: str = "default") -> bool:
        """Mark team as completed."""
        with self.db.transaction() as conn:
            conn.execute(
                "UPDATE company_teams SET status = 'completed', completed_at = ? WHERE id = ? AND user_scope = ?;",
                (datetime.now(timezone.utc).isoformat(), team_id, user_scope),
            )
        return True