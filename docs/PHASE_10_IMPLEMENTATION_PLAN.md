# NEURON Phase 10 — Implementation Plan (`PHASE_10_IMPLEMENTATION_PLAN.md`)

## Milestones & Verification Gates

### Milestone 1: Audit & Database Foundation
- Complete repository audit and create `PHASE_10_AUDIT.md`, `PHASE_10_ARCHITECTURE.md`, `PHASE_10_IMPLEMENTATION_PLAN.md`.
- Add `database/migrations/011_phase10_autonomous_coding.sql` for:
  - `online_providers` (provider config, enabled flag, health, latency, usage/quota counters)
  - `coding_tasks` (natural-language request, project_id, status, mode, plan_json, selected_model, verification_json, error)
  - `coding_task_patches` (file_path, action, unified_diff, before_hash, after_hash, applied, rolled_back)
  - `coding_task_logs` (task_id, agent_id, level, message, timestamp)
  - `coding_command_history` (task_id, command, exit_code, stdout, stderr, duration_ms, allowed)
- Implement `backend/security/keychain.py` for secure API-key storage.

### Milestone 2: OnlineModelRegistry & ModelRouter
- Implement `backend/cognitive/online_registry.py` (Gemini, Groq, OpenRouter, Cloudflare Workers AI, generic OpenAI-compatible).
- Implement `backend/cognitive/router.py` (`ModelRouter` with complexity routing, free-tier enforcement, fallback, rate-limit cooldowns, streaming).
- Add unit tests with mocked HTTP responses.

### Milestone 3: RepositoryIntelligenceEngine & Security
- Implement `backend/coding/repo_intelligence.py` (framework/dependency/import/endpoint/schema discovery + secret-screened context builder).
- Add unit tests for indexing, secret exclusion, and context budgeting.

### Milestone 4: FilePatchEngine, GitManagementEngine, ExecutionEngine, VerificationEngine
- Implement `backend/coding/patch_engine.py`, `git_engine.py`, `execution_engine.py`, `verification_engine.py`.
- Add unit tests for unified diff application, conflict detection, rollback, Git checkpoints, command policy blocking, and verification reporting.

### Milestone 5: AutonomousCodingEngine, AutonomousDebuggingEngine & Multi-Agent Coordination
- Implement `backend/coding/debugging_engine.py` and `backend/coding/coding_engine.py`.
- Integrate ORION, ATLAS, NOVA, ECHO, SAGE, AEGIS using shared task state and one configured inference service.
- Add unit tests for end-to-end coding workflow, bounded debug retries, and agent coordination.

### Milestone 6: Backend FastAPI Endpoints
- Implement `backend/api/coding_routes.py` & schemas, wire into `backend/main.py` and `backend/api/routes.py`.
- Add API tests for all `/api/v1/coding/*` and `/api/v1/models/*` endpoints.

### Milestone 7: Tauri Desktop Dashboard Upgrade
- Add `AutonomousCodingPage.tsx` and update `Sidebar.tsx`, `App.tsx`, `lib/types.ts`, `lib/api.ts`.
- Verify `npm run build` (`tsc && vite build`).

### Milestone 8: Full Regression & Acceptance Verification
- Run full `pytest` suite (existing 53 tests + all new Phase 10 tests).
- Run frontend TypeScript + Vite build.
- Produce final verification report.
