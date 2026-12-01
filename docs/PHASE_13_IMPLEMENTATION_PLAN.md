# NEURON Phase 13 — Audit & Implementation Plan

## 1. Repository Audit (Post-Phase 12)
- **Existing Foundation**:
  - `AutonomousCodingEngine` (`backend/coding/coding_engine.py`): Plans, patches, executes, debugs, and reviews single coding tasks.
  - `RepositoryIntelligenceEngine`, `ArchitectureAnalyzer`, `FeaturePlanningEngine`, `CodeQualityEngine`, `ExecutionEngine`, `VerificationEngine`, `GitManagementEngine`.
  - Database schema at version `11` (`database/migrations/011_phase10_autonomous_coding.sql`).
- **Gaps for Phase 13**:
  1. No multi-milestone `ProjectOrchestrator` with persistent milestone state, dependency tracking, blocked-task detection, and resume across restarts.
  2. No `BuildManager` for build-system detection, approved build execution, error diagnosis, and persistent build history.
  3. No `TestGenerationEngine` for identifying untested functions, detecting missing assertions, generating unit/integration/edge-case tests, and reporting coverage.
  4. No `RegressionEngine` for recording baseline test results and detecting post-change regressions.
  5. No `PerformanceAnalyzer` for measuring execution time, AST complexity/memory-heavy patterns, and DB query inspection.
  6. `CodeQualityEngine` needs a dedicated `SecurityIntelligenceEngine` (AEGIS) covering dependency checks, auth/authz, input validation, SQLi, unsafe commands, and secrets.
  7. No `DocumentationEngine` for maintaining `README.md`, `PROJECT_ARCHITECTURE.md`, API docs, dev/env docs, and `CHANGELOG.md` without overwriting user docs blindly.
  8. No `ReleaseManager` for release checklists, build/test verification, release notes, and approval-gated release candidates.

## 2. Phase 13 Implementation Plan
1. **Migration `012_phase13_project_engineering.sql`**: Tables `project_milestones`, `project_builds`, `test_baselines`, `release_candidates`.
2. **Core Engines (`backend/coding/`)**: `project_orchestrator.py`, `build_manager.py`, `test_generator.py`, `regression_engine.py`, `performance_analyzer.py`, `security_intelligence.py`, `documentation_engine.py`, `release_manager.py`.
3. **API & UI**: `/api/v1/engineering/{project_id}/*` endpoints in `backend/api/coding_routes.py`, wired in `backend/main.py`, and surfaced in `AutonomousCodingPage.tsx` under **Project Engineering**.
4. **Verification**: `tests/test_phase13_project_engineering.py`, `tests/test_database.py` update, full `pytest` regression suite, `npm run build`, and `docs/PHASE_13_VERIFICATION.md`.
