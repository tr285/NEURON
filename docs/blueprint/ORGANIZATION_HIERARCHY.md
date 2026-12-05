# 5. Organization Hierarchy (`ORGANIZATION_HIERARCHY.md`)

## Purpose
Establish a real, bounded management hierarchy from Company Owner (Super Admin) -> CEO & Founding Core -> Department Managers -> Team Leaders -> Specialized Employees, preventing circular or unlimited delegation.

## Verified Existing Implementation
- `backend/company/catalog.py` sets `manager_id` for all 120 employees: department heads report to `titan-emp-001` (CEO) or C-suite executives, and department members report to their department head.
- **Verified Gap**: `CompanyOrchestrator` currently assigns tasks directly to `dept_emps[0]` (`backend/company/orchestrator.py:121`) without passing through a Department Manager planning step, Team Leader assignment, dependency check, or deliverable review.

## Missing Capabilities
- `DepartmentManagerPlanner`: Department managers converting executive objectives into department-level subtasks and selecting qualified employees based on `skills` and current queue load.
- `TeamLeader` tier within large departments (e.g. Engineering, AI R&D, QA).
- Delegation depth limit (`max_delegation_depth = 3`) and cycle/duplicate task detection.

## Proposed Design
- **4-Tier Bounded Hierarchy**:
  1. **Owner (Super Admin)**: Approves sensitive/external/destructive actions and sets company objectives.
  2. **Executive Core (Depth 0–1)**: CEO decomposes objective, requests executive review from relevant C-suite members, assigns departments.
  3. **Department Managers & Team Leads (Depth 2)**: Break department scope into concrete deliverable tasks, assign specialists, check blockers, review outputs.
  4. **Specialists (Depth 3)**: Execute tasks (cannot re-delegate further; can only request peer review or escalate blockers upward).
- **Cycle & Duplicate Guard**: Enforce DAG topological validation before task insertion and reject duplicate active tasks `(project_id, assigned_employee_id, title_hash)`.

## Files Affected / DB / API / Dependencies / Security / Performance / Tests / Acceptance Criteria
- **Files**: `backend/company/orchestrator.py`, `backend/company/registry.py`.
- **DB**: Add `requesting_manager_id`, `delegation_depth`, `reviewed_by_manager_id` to `company_tasks`.
- **Tests**: Verify delegation depth > 3 is rejected, circular dependencies raise `422`, and managers review specialist deliverables before marking department work complete.
