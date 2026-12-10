"""Per-employee specialist model configuration for NEURON TITAN X.

Each of the 120 employees receives:
  * employee-specific model configuration (primary + fallback model)
  * role-based model assignment derived from verified OpenRouter model performance
  * task permissions and an independent usage counter

The four verified free OpenRouter models are the only eligible candidates:
  * nvidia/nemotron-3-ultra-550b-a55b:free   -> orchestration / architecture / complex reasoning
  * recursive/flint-v1.1:free              -> coding / debugging / codebase analysis / tests
  * nvidia/nemotron-3.5-lightning:free     -> general-purpose high-throughput tasks
  * nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free -> image/audio/document understanding

Free-only policy: allow_paid=False is enforced everywhere. Paid model IDs and paid
fallbacks are rejected.
"""
from __future__ import annotations

import json
import uuid
from dataclasses import asdict, dataclass
from typing import Any

from backend.cognitive.online_registry import ModelCapability, OnlineModelRegistry
from backend.core.exceptions import NeuronError, ResourceNotFoundError
from backend.company.registry import CompanyRegistryService
from database.connection import DatabaseManager

# Verified free OpenRouter model identifiers (validated against live catalog).
MODEL_ULTRA = "nvidia/nemotron-3-ultra-550b-a55b:free"   # orchestration / reasoning
MODEL_FLINT = "recursive/flint-v1.1:free"                # coding / debugging / tests
MODEL_LIGHTNING = "nvidia/nemotron-3.5-lightning:free"   # high-throughput general
MODEL_NANO = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"  # omni / documents

ALL_FREE_MODELS = (MODEL_ULTRA, MODEL_FLINT, MODEL_LIGHTNING, MODEL_NANO)
OPENROUTER_PROVIDER = "openrouter"

# Role -> (primary_model, fallback_model, role_category)
# Fallback is always a *different* eligible free model so an employee is never
# left without a path when their primary is rate-limited.
ROLE_MODEL_MAP: dict[str, tuple[str, str, str]] = {
    # --- Executive Leadership (complex reasoning / orchestration) ---
    "ceo": (MODEL_ULTRA, MODEL_LIGHTNING, "executive_orchestration"),
    "cto": (MODEL_ULTRA, MODEL_LIGHTNING, "executive_orchestration"),
    "coo": (MODEL_ULTRA, MODEL_LIGHTNING, "executive_orchestration"),
    "cfo": (MODEL_LIGHTNING, MODEL_FLINT, "executive_orchestration"),
    "cio": (MODEL_ULTRA, MODEL_LIGHTNING, "executive_orchestration"),
    "chief security officer": (MODEL_ULTRA, MODEL_FLINT, "executive_orchestration"),
    "chief product officer": (MODEL_NANO, MODEL_ULTRA, "executive_orchestration"),
    "chief marketing officer": (MODEL_LIGHTNING, MODEL_NANO, "executive_orchestration"),
    "chief research officer": (MODEL_ULTRA, MODEL_NANO, "executive_orchestration"),
    "executive strategy analyst": (MODEL_ULTRA, MODEL_LIGHTNING, "executive_orchestration"),
    # --- Engineering (coding / debugging / analysis) ---
    "software architect": (MODEL_ULTRA, MODEL_FLINT, "software_engineering"),
    "frontend developer": (MODEL_FLINT, MODEL_LIGHTNING, "software_engineering"),
    "backend developer": (MODEL_FLINT, MODEL_LIGHTNING, "software_engineering"),
    "full stack developer": (MODEL_FLINT, MODEL_LIGHTNING, "software_engineering"),
    "api engineer": (MODEL_FLINT, MODEL_LIGHTNING, "software_engineering"),
    "mobile developer": (MODEL_FLINT, MODEL_LIGHTNING, "software_engineering"),
    "desktop developer": (MODEL_FLINT, MODEL_LIGHTNING, "software_engineering"),
    "devops engineer": (MODEL_FLINT, MODEL_LIGHTNING, "software_engineering"),
    "cloud infrastructure engineer": (MODEL_FLINT, MODEL_LIGHTNING, "software_engineering"),
    "integration engineer": (MODEL_FLINT, MODEL_LIGHTNING, "software_engineering"),
    # --- AI Research (documents / reasoning) ---
    "ai research lead": (MODEL_ULTRA, MODEL_NANO, "ai_research"),
    "machine learning engineer": (MODEL_NANO, MODEL_ULTRA, "ai_research"),
    "deep learning engineer": (MODEL_NANO, MODEL_ULTRA, "ai_research"),
    "nlp engineer": (MODEL_NANO, MODEL_ULTRA, "ai_research"),
    "computer vision engineer": (MODEL_NANO, MODEL_ULTRA, "ai_research"),
    "research analyst": (MODEL_LIGHTNING, MODEL_NANO, "ai_research"),
    "experimentation engineer": (MODEL_LIGHTNING, MODEL_NANO, "ai_research"),
    "model evaluation engineer": (MODEL_NANO, MODEL_LIGHTNING, "ai_research"),
    "innovation researcher": (MODEL_NANO, MODEL_LIGHTNING, "ai_research"),
    "technical research writer": (MODEL_NANO, MODEL_LIGHTNING, "ai_research"),
    # --- Data Engineering (documents / pipelines) ---
    "data engineering lead": (MODEL_NANO, MODEL_LIGHTNING, "data_engineering"),
    "data architect": (MODEL_NANO, MODEL_LIGHTNING, "data_engineering"),
    "sql engineer": (MODEL_LIGHTNING, MODEL_FLINT, "data_engineering"),
    "python data engineer": (MODEL_LIGHTNING, MODEL_FLINT, "data_engineering"),
    "etl developer": (MODEL_LIGHTNING, MODEL_FLINT, "data_engineering"),
    "spark engineer": (MODEL_LIGHTNING, MODEL_FLINT, "data_engineering"),
    "databricks engineer": (MODEL_LIGHTNING, MODEL_FLINT, "data_engineering"),
    "data quality engineer": (MODEL_LIGHTNING, MODEL_FLINT, "data_engineering"),
    "analytics engineer": (MODEL_LIGHTNING, MODEL_FLINT, "data_engineering"),
    "database administrator": (MODEL_LIGHTNING, MODEL_FLINT, "data_engineering"),
    # --- Product & Design (documents / 3D / UX) ---
    "product manager": (MODEL_NANO, MODEL_LIGHTNING, "product_design"),
    "product analyst": (MODEL_LIGHTNING, MODEL_NANO, "product_design"),
    "ux researcher": (MODEL_NANO, MODEL_LIGHTNING, "product_design"),
    "ui designer": (MODEL_NANO, MODEL_LIGHTNING, "product_design"),
    "ux designer": (MODEL_NANO, MODEL_LIGHTNING, "product_design"),
    "3d artist": (MODEL_NANO, MODEL_LIGHTNING, "product_design"),
    "character designer": (MODEL_NANO, MODEL_LIGHTNING, "product_design"),
    "animation designer": (MODEL_NANO, MODEL_LIGHTNING, "product_design"),
    "graphics engineer": (MODEL_NANO, MODEL_LIGHTNING, "product_design"),
    "design system engineer": (MODEL_LIGHTNING, MODEL_NANO, "product_design"),
    # --- Cybersecurity (coding / analysis) ---
    "security manager": (MODEL_FLINT, MODEL_ULTRA, "security"),
    "application security engineer": (MODEL_FLINT, MODEL_ULTRA, "security"),
    "security auditor": (MODEL_FLINT, MODEL_ULTRA, "security"),
    "vulnerability analyst": (MODEL_FLINT, MODEL_LIGHTNING, "security"),
    "threat intelligence analyst": (MODEL_LIGHTNING, MODEL_FLINT, "security"),
    "network security engineer": (MODEL_FLINT, MODEL_LIGHTNING, "security"),
    "identity and access engineer": (MODEL_FLINT, MODEL_LIGHTNING, "security"),
    "privacy engineer": (MODEL_NANO, MODEL_FLINT, "security"),
    "incident response analyst": (MODEL_LIGHTNING, MODEL_FLINT, "security"),
    "compliance analyst": (MODEL_NANO, MODEL_LIGHTNING, "security"),
    # --- Quality Assurance (coding / tests) ---
    "qa manager": (MODEL_FLINT, MODEL_LIGHTNING, "qa"),
    "manual tester": (MODEL_FLINT, MODEL_LIGHTNING, "qa"),
    "automation tester": (MODEL_FLINT, MODEL_LIGHTNING, "qa"),
    "api tester": (MODEL_FLINT, MODEL_LIGHTNING, "qa"),
    "performance tester": (MODEL_LIGHTNING, MODEL_FLINT, "qa"),
    "ui tester": (MODEL_FLINT, MODEL_LIGHTNING, "qa"),
    "integration tester": (MODEL_FLINT, MODEL_LIGHTNING, "qa"),
    "regression tester": (MODEL_FLINT, MODEL_LIGHTNING, "qa"),
    "security tester": (MODEL_FLINT, MODEL_LIGHTNING, "qa"),
    "release validation engineer": (MODEL_FLINT, MODEL_LIGHTNING, "qa"),
    # --- Operations (high throughput) ---
    "operations manager": (MODEL_LIGHTNING, MODEL_FLINT, "operations"),
    "infrastructure monitor": (MODEL_LIGHTNING, MODEL_FLINT, "operations"),
    "site reliability engineer": (MODEL_FLINT, MODEL_LIGHTNING, "operations"),
    "deployment coordinator": (MODEL_LIGHTNING, MODEL_FLINT, "operations"),
    "build engineer": (MODEL_FLINT, MODEL_LIGHTNING, "operations"),
    "automation engineer": (MODEL_FLINT, MODEL_LIGHTNING, "operations"),
    "resource manager": (MODEL_LIGHTNING, MODEL_FLINT, "operations"),
    "process analyst": (MODEL_LIGHTNING, MODEL_FLINT, "operations"),
    "incident coordinator": (MODEL_LIGHTNING, MODEL_FLINT, "operations"),
    "technical support engineer": (MODEL_LIGHTNING, MODEL_FLINT, "operations"),
    # --- Marketing (high throughput) ---
    "marketing director": (MODEL_LIGHTNING, MODEL_NANO, "marketing"),
    "seo specialist": (MODEL_LIGHTNING, MODEL_NANO, "marketing"),
    "content strategist": (MODEL_LIGHTNING, MODEL_NANO, "marketing"),
    "social media manager": (MODEL_LIGHTNING, MODEL_NANO, "marketing"),
    "copywriter": (MODEL_LIGHTNING, MODEL_NANO, "marketing"),
    "video content planner": (MODEL_NANO, MODEL_LIGHTNING, "marketing"),
    "advertising analyst": (MODEL_LIGHTNING, MODEL_NANO, "marketing"),
    "brand manager": (MODEL_LIGHTNING, MODEL_NANO, "marketing"),
    "market researcher": (MODEL_LIGHTNING, MODEL_NANO, "marketing"),
    "growth strategist": (MODEL_LIGHTNING, MODEL_NANO, "marketing"),
    # --- Sales (high throughput) ---
    "sales director": (MODEL_LIGHTNING, MODEL_NANO, "sales"),
    "business development manager": (MODEL_LIGHTNING, MODEL_NANO, "sales"),
    "lead researcher": (MODEL_LIGHTNING, MODEL_NANO, "sales"),
    "sales analyst": (MODEL_LIGHTNING, MODEL_NANO, "sales"),
    "crm specialist": (MODEL_LIGHTNING, MODEL_NANO, "sales"),
    "partnership manager": (MODEL_LIGHTNING, MODEL_NANO, "sales"),
    "market analyst": (MODEL_LIGHTNING, MODEL_NANO, "sales"),
    "proposal writer": (MODEL_NANO, MODEL_LIGHTNING, "sales"),
    "revenue analyst": (MODEL_LIGHTNING, MODEL_NANO, "sales"),
    "customer relationship manager": (MODEL_LIGHTNING, MODEL_NANO, "sales"),
    # --- Finance (high throughput) ---
    "finance manager": (MODEL_LIGHTNING, MODEL_NANO, "finance"),
    "financial analyst": (MODEL_LIGHTNING, MODEL_NANO, "finance"),
    "budget analyst": (MODEL_LIGHTNING, MODEL_NANO, "finance"),
    "cost controller": (MODEL_LIGHTNING, MODEL_NANO, "finance"),
    "accounting assistant": (MODEL_LIGHTNING, MODEL_NANO, "finance"),
    "procurement analyst": (MODEL_LIGHTNING, MODEL_NANO, "finance"),
    "resource planner": (MODEL_LIGHTNING, MODEL_NANO, "finance"),
    "documentation specialist": (MODEL_NANO, MODEL_LIGHTNING, "finance"),
    "contract analyst": (MODEL_NANO, MODEL_LIGHTNING, "finance"),
    "administrative coordinator": (MODEL_LIGHTNING, MODEL_NANO, "finance"),
    # --- HR & Support (high throughput) ---
    "hr manager": (MODEL_LIGHTNING, MODEL_NANO, "hr_support"),
    "recruitment specialist": (MODEL_LIGHTNING, MODEL_NANO, "hr_support"),
    "training coordinator": (MODEL_LIGHTNING, MODEL_NANO, "hr_support"),
    "workforce planner": (MODEL_LIGHTNING, MODEL_NANO, "hr_support"),
    "employee experience specialist": (MODEL_LIGHTNING, MODEL_NANO, "hr_support"),
    "customer support manager": (MODEL_LIGHTNING, MODEL_NANO, "hr_support"),
    "customer support agent": (MODEL_LIGHTNING, MODEL_NANO, "hr_support"),
    "technical helpdesk agent": (MODEL_LIGHTNING, MODEL_FLINT, "hr_support"),
    "feedback analyst": (MODEL_LIGHTNING, MODEL_NANO, "hr_support"),
    "knowledge base specialist": (MODEL_NANO, MODEL_LIGHTNING, "hr_support"),
}



@dataclass
class EmployeeModelAssignment:
    employee_id: str
    employee_name: str
    role: str
    department_id: str
    primary_model_id: str
    primary_provider: str
    fallback_model_id: str
    fallback_provider: str
    role_category: str
    task_permissions: list[str]
    is_active: bool
    usage_count: int
    last_used_at: str | None

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["primary_model"] = d.pop("primary_model_id")
        d["fallback_model"] = d.pop("fallback_model_id")
        return d


class EmployeeModelService:
    """Manages per-employee model assignment and free-only policy enforcement."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        registry: CompanyRegistryService,
        online_registry: OnlineModelRegistry,
    ) -> None:
        self.db_manager = db_manager
        self.registry = registry
        self.online_registry = online_registry

    # ------------------------------------------------------------------ setup
    def assign_employee(
        self,
        *,
        employee_id: str,
        user_scope: str = "default",
        primary_model_id: str | None = None,
        fallback_model_id: str | None = None,
        role_category: str | None = None,
        task_permissions: list[str] | None = None,
        is_active: bool = True,
    ) -> EmployeeModelAssignment:
        """Create or update a per-employee model assignment (no employee duplication)."""
        emp = self.registry.get_employee(employee_id, user_scope=user_scope)
        role_slug = str(emp["role"]).strip().lower()

        if primary_model_id is None:
            mapped = ROLE_MODEL_MAP.get(role_slug)
            if mapped is None:
                # Default to high-throughput Lightning with Flint fallback.
                primary_model_id, fallback_model_id, role_category = (
                    MODEL_LIGHTNING,
                    MODEL_FLINT,
                    "general",
                )
            else:
                primary_model_id, fallback_model_id, role_category = mapped

        self._validate_free_model(primary_model_id)
        self._validate_free_model(fallback_model_id)
        if primary_model_id == fallback_model_id:
            raise NeuronError(
                "Primary and fallback model must differ so the employee has a "
                "viable fallback when the primary is rate-limited.",
                code="VALIDATION_ERROR",
                status_code=422,
            )

        permissions = list(task_permissions or [])
        assignment_id = f"ema-{uuid.uuid4().hex[:12]}"
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO employee_model_assignments (
                    id, user_scope, employee_id, primary_model_id, primary_provider,
                    fallback_model_id, fallback_provider, role_category,
                    task_permissions_json, is_active, usage_count, last_used_at,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, NULL,
                        strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                        strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                ON CONFLICT(user_scope, employee_id) DO UPDATE SET
                    primary_model_id = excluded.primary_model_id,
                    primary_provider = excluded.primary_provider,
                    fallback_model_id = excluded.fallback_model_id,
                    fallback_provider = excluded.fallback_provider,
                    role_category = excluded.role_category,
                    task_permissions_json = excluded.task_permissions_json,
                    is_active = excluded.is_active,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now');
                """,
                (
                    assignment_id,
                    user_scope,
                    emp["id"],
                    primary_model_id,
                    OPENROUTER_PROVIDER,
                    fallback_model_id,
                    OPENROUTER_PROVIDER,
                    role_category,
                    json.dumps(permissions),
                    1 if is_active else 0,
                ),
            )
        return self.get_assignment(employee_id, user_scope=user_scope)


    # ------------------------------------------------------------------ lookup
    def get_assignment(self, employee_id: str, user_scope: str = "default") -> EmployeeModelAssignment:
        with self.db_manager.connection() as conn:
            row = conn.execute(
                """
                SELECT * FROM employee_model_assignments
                WHERE user_scope = ? AND employee_id = ?;
                """,
                (user_scope, employee_id),
            ).fetchone()
        if not row:
            raise ResourceNotFoundError(
                f"No model assignment for employee '{employee_id}' in scope '{user_scope}'."
            )
        emp = self.registry.get_employee(employee_id, user_scope=user_scope)
        return EmployeeModelAssignment(
            employee_id=str(row["employee_id"]),
            employee_name=str(emp["name"]),
            role=str(emp["role"]),
            department_id=str(emp["department_id"]),
            primary_model_id=str(row["primary_model_id"]),
            primary_provider=str(row["primary_provider"]),
            fallback_model_id=str(row["fallback_model_id"]),
            fallback_provider=str(row["fallback_provider"]),
            role_category=str(row["role_category"]),
            task_permissions=json.loads(row["task_permissions_json"] or "[]"),
            is_active=bool(row["is_active"]),
            usage_count=int(row["usage_count"] or 0),
            last_used_at=str(row["last_used_at"]) if row["last_used_at"] else None,
        )

    def list_assignments(self, user_scope: str = "default") -> list[EmployeeModelAssignment]:
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM employee_model_assignments
                WHERE user_scope = ? ORDER BY employee_id;
                """,
                (user_scope,),
            ).fetchall()
        out: list[EmployeeModelAssignment] = []
        for row in rows:
            try:
                emp = self.registry.get_employee(str(row["employee_id"]), user_scope=user_scope)
                name = str(emp["name"]); role = str(emp["role"])
            except ResourceNotFoundError:
                name = str(row["employee_id"]); role = "unknown"
            out.append(EmployeeModelAssignment(
                employee_id=str(row["employee_id"]),
                employee_name=name,
                role=role,
                department_id=str(row.get("employee_id") or ""),
                primary_model_id=str(row["primary_model_id"]),
                primary_provider=str(row["primary_provider"]),
                fallback_model_id=str(row["fallback_model_id"]),
                fallback_provider=str(row["fallback_provider"]),
                role_category=str(row["role_category"]),
                task_permissions=json.loads(row["task_permissions_json"] or "[]"),
                is_active=bool(row["is_active"]),
                usage_count=int(row["usage_count"] or 0),
                last_used_at=str(row["last_used_at"]) if row["last_used_at"] else None,
            ))
        return out

    # ------------------------------------------------------------------ capabilities
    def resolve_primary_capability(self, employee_id: str, user_scope: str = "default") -> ModelCapability:
        assign = self.get_assignment(employee_id, user_scope=user_scope)
        return self._lookup_capability(assign.primary_model_id, assign.primary_provider)

    def resolve_fallback_capability(self, employee_id: str, user_scope: str = "default") -> ModelCapability:
        assign = self.get_assignment(employee_id, user_scope=user_scope)
        return self._lookup_capability(assign.fallback_model_id, assign.fallback_provider)

    def _lookup_capability(self, model_id: str, provider_name: str) -> ModelCapability:
        for prov in self.online_registry.list_providers():
            if prov["name"] != provider_name:
                continue
            for m_dict in prov.get("models", []):
                cap = ModelCapability.from_dict(m_dict)
                if cap.model_id == model_id:
                    return cap
        raise ResourceNotFoundError(
            f"Model '{model_id}' not found in provider '{provider_name}' registry."
        )


    # ------------------------------------------------------------------ policy / usage
    def _validate_free_model(self, model_id: str) -> None:
        if not model_id:
            raise NeuronError("Model ID must not be empty.", code="VALIDATION_ERROR", status_code=422)
        cap: ModelCapability | None = None
        for prov in self.online_registry.list_providers():
            for m_dict in prov.get("models", []):
                c = ModelCapability.from_dict(m_dict)
                if c.model_id == model_id:
                    cap = c
                    break
            if cap is not None:
                break
        if cap is None:
            raise NeuronError(
                f"Model '{model_id}' is not registered in any provider.",
                code="VALIDATION_ERROR",
                status_code=422,
            )
        if not cap.is_free_tier:
            raise NeuronError(
                f"Paid model '{model_id}' is blocked by NEURON free-only policy (allow_paid=False).",
                code="POLICY_VIOLATION",
                status_code=403,
            )

    def record_usage(
        self,
        *,
        employee_id: str,
        model_id: str,
        provider_name: str,
        user_scope: str = "default",
        success: bool = True,
        latency_ms: float = 0.0,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
    ) -> None:
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                UPDATE employee_model_assignments
                SET usage_count = usage_count + 1,
                    last_used_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE user_scope = ? AND employee_id = ?;
                """,
                (user_scope, employee_id),
            )

