# 9. Agent Memory and Learning (`AGENT_MEMORY_AND_LEARNING.md`)

## Purpose
Provide 4-layer governed memory (Individual, Department, Project, Company) and an 8-stage controlled self-learning pipeline (`OBSERVE -> RECORD -> ANALYZE -> EVALUATE -> VALIDATE -> STORE -> RETRIEVE -> APPLY`) that improves performance safely without prompt-injection or unverified drift.

## Verified Existing Implementation
- `backend/memory/service.py` & `backend/collective/memory.py`: SQLite + FTS5 persistent memory with provenance and secret rejection.
- `backend/company/learning.py`: `SelfLearningService` implementing `company_learning_records` (scopes: `individual`, `department`, `project`, `company`; auto-rejects `trusted=False` to `stage='rejected'`; versioning, edit/delete) and `company_instruction_proposals` (requires Super Admin approval).
- **Verified Gap**: `CompanyOrchestrator` does not yet automatically feed task outcomes into `SelfLearningService`, nor does `EmployeeWorkerRuntime` retrieve scoped memories (`individual` + `department` + `project` + `company`) before planning; `contradiction detection` and `retention policies` are not yet implemented in `SelfLearningService`.

## Missing Capabilities
- Automatic post-task `OBSERVE -> RECORD` hook when a task fails, self-corrects, or passes QA.
- Pre-task scoped memory retrieval injected into `EmployeeWorkerRuntime` context budget.
- Contradiction detection (flagging conflicting lessons in the same `(scope, scope_id)`) and retention/TTL archival.
- Sandbox/regression test requirement before an approved `company_instruction_proposals` change is applied to an employee's `system_prompt`.

## Proposed Design
- **4-Layer Retrieval**: On task start, query top-K validated (`stage='validated'` or `'applied'`) records for `(individual: emp_id)`, `(department: dept_id)`, `(project: project_id)`, `(company: company)` within a 600-token memory budget.
- **Governance**: Untrusted chat/external inputs are always stored as `stage='rejected'`; instruction modifications require `status='approved'` from Super Admin + passing validation check before updating `company_employees.system_prompt`.

## Files Affected / DB / API / Dependencies / Security / Performance / Tests / Acceptance Criteria
- **Files**: `backend/company/learning.py`, `backend/company/worker.py`, `backend/api/company_routes.py`.
- **DB**: Add `contradiction_of_id` and `expires_at` to `company_learning_records`.
- **Tests**: Verify untrusted rejection, contradiction flagging, scoped retrieval, and gated instruction proposal application.
