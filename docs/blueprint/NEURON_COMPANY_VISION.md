# 1. NEURON Company Vision (`NEURON_COMPANY_VISION.md`)

## Purpose
Transform NEURON from a local-first AI workstation and visual 3D headquarters into a verifiable, autonomous virtual AI company owned by the user (Super Admin) and coordinated by a 10-member Founding Executive Core Team and 110+ specialized AI employees.

## Verified Existing Implementation
- **Desktop & 3D HQ (`apps/desktop`)**: Tauri v2 + React/TypeScript + Three.js/R3F Living World 2.1 (`LivingWorldPage.tsx`, `LabEnvironment3D.tsx`, `BuildingExterior3D.tsx`, `VisitorCharacter3D.tsx`, `AgentCharacter3D.tsx`, `CompanyPage.tsx`).
- **Backend (`backend/`)**: FastAPI + SQLite (`schema_version = 16`, WAL mode), `CompanyRegistryService` (120 seeded employees, 12 departments, 11 floors), `CompanyOrchestrator`, `CompanyCommsService`, `SelfLearningService`, `AutonomousCodingEngine`, `CollectiveIntelligenceEngine`, `OnlineModelRegistry`, `ModelRouter`, `NvidiaNIMClient` + MCP server.
- **Verified Gap**: Currently, `CompanyOrchestrator._run_single_task()` (`backend/company/orchestrator.py`) executes indexing/context lookups for 4 departments and returns static formatted strings for the remaining 8 departments; employees do not yet run the full 9-stage intelligent work cycle (`UNDERSTAND -> ... -> REPORT`) backed by `ModelRouter` and tool allowlists.

## Missing Capabilities
- Unified execution bridge connecting `CompanyOrchestrator` tasks to `ModelRouter`, `AutonomousCodingEngine`, `ExecutionEngine`, and department toolsets.
- Deliverable artifact persistence and automated acceptance validation per task.
- Reconciled 10-member Founding Core Team (including CHRO) + Legal & Compliance + Documentation & Knowledge Management + DevOps specializations without duplicating existing `titan-emp-001`..`titan-emp-120` IDs.

## Proposed Design
- **Company Owner**: User / Super Admin (absolute authority, approval gates, zero autonomous spending/publishing/destructive actions).
- **Two-Layer Workforce**: 10 Founding Executives (Floor 10) + 110+ Specialized Employees (Floors 1–9) executing real, traceable deliverables.
- **Measure of Success**: Verifiable software, research, data, security, QA, and business artifacts—not profile count or 3D animations.

## Files Affected / DB / API / Dependencies / Security / Performance / Tests / Acceptance Criteria
- **Files**: Blueprint across `backend/company/`, `backend/cognitive/`, `backend/coding/`, `database/migrations/`, `apps/desktop/src/pages/CompanyPage.tsx`.
- **DB/API**: Additive columns/tables in migration `017+` (see `DATABASE_AND_API_DESIGN.md`).
- **Security & Performance**: Strict `allow_paid = False`, M1 8GB concurrency cap (`max_concurrent_workers = 2`), per-user `user_scope` isolation.
- **Acceptance Criteria**: User submits `"Build a production-ready e-commerce application"` -> CEO + Executives + Departments produce traceable, validated, artifact-backed deliverables under human approval gates.
