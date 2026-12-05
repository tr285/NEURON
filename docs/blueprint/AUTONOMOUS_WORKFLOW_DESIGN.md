# 8. Autonomous Workflow Design (`AUTONOMOUS_WORKFLOW_DESIGN.md`)

## Purpose
Enable a single high-level Super Admin objective (e.g. `"Build a production-ready e-commerce application"`) to flow through executive review, department planning, parallel specialist execution, security/QA gates, and consolidated verified reporting.

## Verified Existing Implementation
- `backend/company/orchestrator.py`: `create_and_run_objective()` creates a `company_projects` row, seeds 9 fixed `DEPARTMENT_WORKFLOW` tasks across priority tiers 1–6, gates `dept-operations` and `dept-marketing` when `SENSITIVE_TERMS` appear, and runs `execute_project_tasks()` under `Semaphore(2)`.
- **Verified Gap**: `DEPARTMENT_WORKFLOW` is a fixed 9-step template rather than dynamic CEO + Executive Review decomposition; there is no intermediate Manager breakdown into specialist tasks, no real artifact files/patches attached to deliverables, and no automated QA/Security sign-off gate before completion.

## Missing Capabilities
1. **Stage 1 — CEO Intake & Executive Review**: CEO creates project and requests brief reviews from CTO, CPO, CISO, CFO (bounded to 1 turn each in `#executive`).
2. **Stage 2 — Dynamic Department Decomposition**: Based on objective type (`software_build`, `research`, `security_audit`, `business_ops`), CEO assigns relevant departments; each Department Manager creates 1–4 specialist tasks with explicit `expected_output` and `dependencies`.
3. **Stage 3 — Parallel Bounded Execution (`Semaphore(2)`)**: Specialists execute their 9-stage cycle, producing real deliverables (code patches via `AutonomousCodingEngine`, SQL schemas, test reports, security audit findings, financial estimates).
4. **Stage 4 — Security & QA Verification Gate**: CISO (`dept-security`) and QA Manager (`dept-qa`) verify deliverables before Operations (`dept-operations`) prepares build/deployment readiness (gated by Super Admin approval!).
5. **Stage 5 — Consolidated CEO Report**: Traceable report linking every `task_id` -> `employee_id` -> `deliverable` -> `validation_status`.

## Files Affected / DB / API / Dependencies / Security / Performance / Tests / Acceptance Criteria
- **Files**: `backend/company/orchestrator.py`, `backend/company/worker.py`, `backend/api/company_routes.py`.
- **DB**: Add `requesting_manager_id`, `expected_output`, `deliverable_artifact_path`, `executive_reviews_json` to `company_tasks`/`company_projects`.
- **Tests**: End-to-end test of `"Build a production-ready e-commerce application"` verifying executive reviews, multi-department DAG, security/QA gates, Super Admin approval gate, and traceable deliverable artifacts.
