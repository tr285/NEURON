# NEURON Phase 12 — Audit & Implementation Plan

## 1. Repository Audit (Post-Phase 11)
- **Existing Coding Pipeline (`backend/coding/coding_engine.py`)**: Coordinates ORION, ATLAS, AEGIS, NOVA, ECHO, SAGE with structured output (`structured_output.py`), bounded JSON repair, Git checkpoints, `FilePatchEngine`, `ExecutionEngine`, and `VerificationEngine`.
- **Existing Repo Intelligence (`backend/coding/repo_intelligence.py`, `architecture_analyzer.py`, `impact_analyzer.py`)**: Deep multi-language scanner, dependency graph builder, FTS5 semantic search, architecture detection, cross-file context builder, and 2-hop impact analysis.
- **Gaps for Phase 12**:
  1. No dedicated `FeaturePlanningEngine` converting natural-language requests into structured requirements, technical specs, DB/API/frontend/testing plans, and acceptance criteria.
  2. No `DatabaseMigrationIntelligence` for schema inspection, migration planning/validation, rollback SQL planning, and destructive-change approval gates.
  3. `AutonomousDebuggingEngine` needs cross-module error tracing and persistent failed-fix tracking.
  4. No dedicated `CodeQualityEngine` (SAGE + AEGIS) distinguishing confirmed vulnerabilities from possible risks across correctness, security, performance, maintainability, and test coverage.
  5. `AutonomousCodingEngine` needs to integrate Feature Planning, Impact Analysis, Migration Intelligence, file-lock conflict prevention, Code Quality Review, and persistent outcome recording into one cohesive pipeline.
  6. Desktop UI needs Feature Planner, Implementation Progress, Multi-file Change Explorer, Dependency Impact View, Database Migration Preview, Code Review, Test Coverage, and Debugging History.

## 2. Phase 12 Implementation Plan

### Milestone 1: FeaturePlanningEngine (`backend/coding/feature_planner.py`)
- Uses detected stack (`ArchitectureReport` + `RepositoryMap`) without imposing a new stack.
- Produces `FeaturePlan`: requirements, technical_specs, implementation_tasks, file_modification_plan, dependencies, database_changes, api_changes, frontend_changes, testing_requirements, acceptance_criteria.

### Milestone 2: DatabaseMigrationIntelligence (`backend/coding/migration_intelligence.py`)
- Inspects existing SQLite/SQL/SQLAlchemy schemas, plans forward & rollback SQL migrations, validates SQL syntax & compatibility, and flags destructive operations (`DROP TABLE`, `DROP COLUMN`, `TRUNCATE`, `ALTER ... TYPE`) requiring explicit approval.

### Milestone 3: CodeQualityEngine (`backend/coding/code_quality.py`)
- SAGE + AEGIS static & security reviewer checking correctness, security (`SecretDetector`, `eval`/`exec`, `shell=True`, SQL string interpolation), performance, maintainability, error handling, and test coverage, separating `confirmed_vulnerabilities` from `possible_risks`.

### Milestone 4: Advanced Debugging & Autonomous Feature Pipeline (`debugging_engine.py`, `coding_engine.py`)
- Upgrade `AutonomousDebuggingEngine` with cross-module trace resolution and persistent failed-attempt avoidance.
- Upgrade `AutonomousCodingEngine` with per-file lock guards (preventing conflicting simultaneous modifications), Feature Plan + Impact Analysis + Migration Check + Code Quality Review + Persistent Outcome Recording.

### Milestone 5: API & Desktop Dashboard (`coding_routes.py`, `AutonomousCodingPage.tsx`)
- Expose `/api/v1/coding/tasks/{task_id}/review`, `/api/v1/coding/projects/{project_id}/plan`, `/api/v1/coding/projects/{project_id}/migrations/analyze`.
- Add Phase 12 Feature Planner, Implementation Progress, Multi-file Change Explorer, Migration Preview, Code Review, Test Coverage, and Debugging History panels in `AutonomousCodingPage.tsx`.

### Milestone 6: Verification (`tests/test_phase12_autonomous_dev.py` & `docs/PHASE_12_VERIFICATION.md`)
- Integration tests for multi-file full-stack feature development (API + Frontend + SQLite migration), regression detection, error recovery, security review, and Git rollback, plus full regression suite.
