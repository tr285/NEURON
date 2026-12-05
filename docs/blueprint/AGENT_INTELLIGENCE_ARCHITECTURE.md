# 6. Agent Intelligence Architecture (`AGENT_INTELLIGENCE_ARCHITECTURE.md`)

## Purpose
Replace static task stubbing with a structured 9-stage professional work cycle so every AI employee understands objectives, plans, checks permissions, executes real tools/models, validates deliverables, self-corrects within bounded retries, learns, and reports.

## Verified Existing Implementation
- `backend/cognitive/engine.py`: Intent classification & token-budgeted context preparation (`prepare_task_context`).
- `backend/coding/coding_engine.py`: Real multi-step coding loop (`AutonomousCodingEngine` with `RepositoryIntelligenceEngine`, `FilePatchEngine`, `VerificationEngine`, `AutonomousDebuggingEngine`).
- `backend/company/orchestrator.py`: Currently runs `indexing_pipeline.search_files` / `cognitive_engine.prepare_task_context` / `memory_engine.list_memories` for 4 departments and static template text for 8 departments.

## Missing Capabilities
- `EmployeeWorkerRuntime` (`backend/company/worker.py`) implementing the 9-stage cycle for all 120 employees:
  `UNDERSTAND -> REASON -> PLAN -> CHECK PERMISSIONS -> EXECUTE -> OBSERVE RESULTS -> VALIDATE -> LEARN -> REPORT`
- Bounded self-correction loop (`max_retries = 2`) with root-cause analysis and manager escalation on exhaustion.
- Department-specific validators (tests/build/lint for Engineering/QA; static security scan for Cybersecurity; citation/evidence check for Research/Product).

## Proposed Design
1. **UNDERSTAND**: Load employee profile, `job_description`, task input, expected output, and scoped memories (`individual + department + project`).
2. **REASON & PLAN**: Call `ModelRouter` (or local structured planner when offline) to decompose the task into permitted tool steps and identify missing info (can raise `needs_clarification` to manager/user).
3. **CHECK PERMISSIONS**: Validate every planned tool against `employee.tools_allowlist` and `AutonomousPermissionManager` (Level 1 Read, Level 2 Safe Write, Level 3 Approval Gate).
4. **EXECUTE & OBSERVE**: Run permitted tools (`repo_search`, `read_file`, `run_tests`, `sql_query`, `report_gen`, `nvidia_nim` / `ModelRouter`) and record execution logs.
5. **VALIDATE & SELF-CORRECT**: Run output validator. If validation fails and `retry_count < 2`, analyze error, revise plan, and retry; otherwise mark `blocked` and escalate to manager.
6. **LEARN & REPORT**: Submit verified lesson candidate to `SelfLearningService` and persist `deliverable_artifact` + `execution_logs_json` + `model_used`.

## Files Affected / DB / API / Dependencies / Security / Performance / Tests / Acceptance Criteria
- **Files**: `backend/company/worker.py` (new), `backend/company/orchestrator.py`.
- **DB**: Add `plan_json`, `execution_logs_json`, `validation_report_json`, `retry_count`, `model_used`, `tokens_used` to `company_tasks`.
- **Tests**: Unit test 9-stage cycle with mocked `ModelRouter` showing planning, permission denial, bounded retry (max 2), escalation, and validated deliverable persistence.
