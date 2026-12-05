# 4. AI Employee Catalog (`AI_EMPLOYEE_CATALOG.md`)

## Purpose
Maintain and extend a non-duplicated, scalable registry of 120+ specialized AI employees (10 Founding Executives + 110+ Specialists) with authentic job descriptions, tool allowlists, memory namespaces, voice profiles, and 3D visual profiles.

## Verified Existing Implementation
- `backend/company/catalog.py` defines **120 employees** (`titan-emp-001`..`titan-emp-120`) across **12 departments** (10 per department).
- `apps/desktop/src/components/world/characterCatalog120.ts` + `bodyProfiles.ts` assign 120 distinct visual configurations (60 masculine, 48 feminine, 12 androgynous across 15 body profiles and 7 base GLBs).
- **Verified Gap**: Missing explicit **Legal and Compliance** and **Documentation and Knowledge Management** sub-specializations (currently only 1 `Compliance Analyst` in Cybersecurity and 1 `Documentation Specialist` in Finance / `Knowledge Base Specialist` in HR). Also `catalog.py` stores `role` and `personality`, but lacks structured `job_description` and `deliverable_types` columns.

## Missing Capabilities
- Structured `job_description`, `expertise_tags`, and `deliverable_types` per employee.
- Dynamic registration API (`POST /api/v1/company/employees`) for scaling beyond 120 employees later without editing static tuples.
- Dedicated Legal & Compliance + Documentation & Knowledge Management team representation.

## Proposed Design
- **Preserve Existing IDs**: Keep `titan-emp-001`..`titan-emp-120` intact so existing memory, tasks, and 3D `characterCatalog120.ts` mappings never break.
- **Scalable Registry**: Add `POST /api/v1/company/employees` (Super Admin only) to register additional specialists (e.g. `titan-emp-121+` for Legal Counsel, Patent/License Analyst, Technical Knowledge Architect, DevOps Release Specialist) while keeping initial seed at 120+.
- **Distinct Job Specifications**: Every employee has: `id`, `employee_code`, `name`, `role`, `job_description`, `department_id`, `team_id`, `manager_id`, `skills`, `tools_allowlist`, `memory_namespace`, `voice_profile`, `workstation_id`, `body_profile_id`.

## Files Affected / DB / API / Dependencies / Security / Performance / Tests / Acceptance Criteria
- **Files**: `backend/company/catalog.py`, `backend/company/registry.py`, `backend/api/company_routes.py`.
- **DB**: Migration `017` adds `job_description`, `team_id`, `deliverable_types_json` to `company_employees`.
- **Tests**: Assert >= 120 unique employees, 0 duplicate roles within a department, and dynamic employee creation works with per-user isolation.
