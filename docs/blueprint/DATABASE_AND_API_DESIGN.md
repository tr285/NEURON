# 13. Database and API Design (`DATABASE_AND_API_DESIGN.md`)

## Purpose
Specify additive SQLite schema extensions (Migration `017`) and REST/WebSocket API additions on `/api/v1/company/*` while preserving all existing `001`–`016` tables and endpoints.

## Verified Existing Implementation
- **Database (`database/migrations/016_titan_x_company.sql`)**: Schema version `16` with 10 tables: `company_floors`, `company_departments`, `company_employees`, `company_projects`, `company_tasks`, `company_channels`, `company_messages`, `company_learning_records`, `company_instruction_proposals`, `company_audit_log`.
- **API (`backend/api/company_routes.py`)**: Exposes `/api/v1/company/dashboard`, `/floors`, `/departments`, `/employees` (+ `/pause`, `/resume`), `/org-chart`, `/objectives`, `/projects`, `/tasks/{id}/approve|cancel`, `/channels`, `/messages`, `/meetings/all-hands`, `/learning` (+ `/proposals`), `/voice/speak|interrupt`, `/audit-logs`.

## Missing Capabilities / Proposed Changes (Migration `017_titan_x_company_v2.sql`)
- **`company_employees` (ADD columns)**:
  - `job_description TEXT NOT NULL DEFAULT ''`
  - `team_id TEXT`
  - `decision_scope_json TEXT NOT NULL DEFAULT '{}'`
  - `escalation_rules_json TEXT NOT NULL DEFAULT '{}'`
  - `deliverable_types_json TEXT NOT NULL DEFAULT '[]'`
- **`company_projects` (ADD columns)**:
  - `token_budget INTEGER NOT NULL DEFAULT 50000`
  - `tokens_used INTEGER NOT NULL DEFAULT 0`
  - `executive_reviews_json TEXT NOT NULL DEFAULT '[]'`
- **`company_tasks` (ADD columns)**:
  - `requesting_manager_id TEXT`
  - `delegation_depth INTEGER NOT NULL DEFAULT 1`
  - `expected_output TEXT NOT NULL DEFAULT ''`
  - `plan_json TEXT NOT NULL DEFAULT '{}'`
  - `execution_logs_json TEXT NOT NULL DEFAULT '[]'`
  - `validation_report_json TEXT NOT NULL DEFAULT '{}'`
  - `deliverable_artifact_path TEXT`
  - `retry_count INTEGER NOT NULL DEFAULT 0`
  - `model_used TEXT`
  - `tokens_used INTEGER NOT NULL DEFAULT 0`
- **New Table `company_inference_logs`**:
  - `(id, user_scope, project_id, task_id, employee_id, provider, model_id, prompt_tokens, completion_tokens, latency_ms, estimated_cost_usd, status, created_at)`
- **New/Extended API Endpoints**:
  - `POST /api/v1/company/employees` — Dynamically register additional specialists (121+)
  - `GET /api/v1/company/tasks/{task_id}/trace` — Full 9-stage execution plan, logs, validation, and model attribution
  - `GET /api/v1/company/inference-logs` — Model usage, latency, token budgets, and `$0.00` cost verification

## Files Affected / Tests / Acceptance Criteria
- **Files**: `database/migrations/017_titan_x_company_v2.sql`, `backend/api/company_routes.py`, `backend/api/schemas.py`.
- **Tests**: Update `tests/test_database.py` expected schema version to `17`; test all new endpoints with per-user isolation.
