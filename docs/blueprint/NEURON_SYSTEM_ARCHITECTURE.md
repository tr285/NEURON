# 2. NEURON System Architecture (`NEURON_SYSTEM_ARCHITECTURE.md`)

## Purpose
Define the end-to-end architecture unifying NEURON's existing subsystems into a cohesive autonomous AI company without rewriting working modules.

## Verified Existing Implementation
- **API Layer (`backend/api/`)**: `routes.py`, `company_routes.py`, `coding_routes.py`, `product_routes.py`, `auth_routes.py`, `updater_routes.py`.
- **Middleware (`backend/core/`)**: `csrf.py`, `rate_limit.py` (SlowAPI), `ws_auth.py` — *Audit Note*: uncommitted `csrf.py` and `rate_limit.py` changes currently cause 47 `TestClient` failures (403/429) in full pytest runs.
- **Cognitive & Model Layer (`backend/cognitive/`, `backend/integrations/nvidia/`)**: `CognitiveIntelligenceEngine`, `OnlineModelRegistry` (Gemini, Groq, OpenRouter `:free`, Cloudflare, NVIDIA NIM), `ModelRouter` (`allow_paid=False`), `NvidiaNIMClient` & STDIO MCP server.
- **Execution & Collective Layer (`backend/collective/`, `backend/coding/`, `backend/company/`)**: `CollectiveIntelligenceEngine` (6-agent lab DAG), `AutonomousCodingEngine`, `CompanyRegistryService`, `CompanyOrchestrator`, `CompanyCommsService`, `SelfLearningService`.
- **Storage & Security (`database/`, `backend/security/`)**: SQLite WAL (`001`–`016` migrations), `MacOSKeychainStore`, `AutonomousPermissionManager`.
- **Presentation (`apps/desktop/src/`)**: `CompanyPage.tsx`, `LivingWorldPage.tsx` (11 floors + Exterior + Visitor Mode), `OrganizationPage.tsx` (legacy 11-member org — partial overlap with `CompanyPage.tsx`).

## Missing Capabilities
1. **Duplicate / Overlapping Systems**: Legacy 6-agent `world_agents` + 11-member `organization` (`backend/organization/service.py`) coexist alongside 120-employee `company_employees` (`backend/company/`).
2. **Real Agent Worker Runtime**: `CompanyOrchestrator` lacks a real `EmployeeWorkerRuntime` connecting each `company_tasks` item to `ModelRouter` + `ToolRegistry` + `VerificationEngine`.
3. **Middleware Test Compatibility**: `csrf.py` and `rate_limit.py` need clean test-mode/exempt handling so existing regression tests pass.

## Proposed Design
- **Single Company Execution Spine**:
  `Super Admin Objective` -> `CompanyOrchestrator` (CEO + Exec Review) -> `DepartmentManagerPlanner` -> `EmployeeWorkerRuntime` (9-stage cycle) -> `ModelRouter` (Local / Free Cloud / NVIDIA NIM) -> `Permitted Tool Sandbox` -> `VerificationEngine` -> `Deliverable Store` -> `Living World Sync` & `CompanyPage`.
- **Reconcile Legacy Orgs**: Keep `/api/v1/org/*` and `/api/v1/world/*` backward-compatible while routing TITAN X company operations exclusively through `/api/v1/company/*`.

## Files Affected / DB / API / Dependencies / Security / Performance / Tests / Acceptance Criteria
- **Files**: `backend/company/worker.py` (new), `backend/company/orchestrator.py`, `backend/core/csrf.py`, `backend/core/rate_limit.py`.
- **Security**: All tool calls pass `AutonomousPermissionManager` + per-employee `tools_allowlist`.
- **Performance**: Max 2 concurrent LLM/tool workers on M1 8GB; shared `httpx.AsyncClient` and `ModelRouter` instances.
- **Tests & Acceptance**: Full 93+ pytest suite green; end-to-end objective creates real verified deliverables.
