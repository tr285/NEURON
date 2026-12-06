# NEURON TITAN X — V7 Staged Implementation Roadmap

> **Status:** Phase 0 (Audit & Architecture) Complete — **Awaiting User Approval before Phase 1.**  
> Every phase is independently verifiable, preserves all existing migrations (`001–016`) and tests (`95 passed`), and requires regression verification before advancing.

---

## Recommended Implementation Sequence

### Phase 1 — Security, Multi-User Memory Scoping & DB Migration `017`
- **Scope**:
  - Add idempotent migration `017_v7_intelligence_and_scoping.sql` (`user_scope`, `memory_namespace` on `memories`; `company_execution_traces` table; measurable performance columns on `company_employees`).
  - Enforce `user_scope` and `memory_namespace` filtering in `MemoryEngine` (preventing cross-user leakage).
  - Add prompt-injection delimiter hardening in `AutonomousEmployeeWorker` and production-mode auth guard on privileged company routes.
- **Acceptance Tests**: Migration idempotency test, cross-user memory isolation test, prompt-injection boundary test, full `pytest` regression (`95+ passed`).

### Phase 2 — Permissioned Tool Dispatcher & Bounded Agentic Reasoning Loop
- **Scope**:
  - Build `backend/company/tool_dispatcher.py` enforcing each employee's `tools_allowlist_json` + `AutonomousPermissionManager` levels.
  - Upgrade `AutonomousEmployeeWorker` with the bounded lifecycle (`PERCEIVE → RETRIEVE → PLAN → TOOL_LOOP → SYNTHESIZE → REFLECT`) with hard limits (`max_iterations`, `max_tool_calls`, `max_tokens`, `timeout`).
  - Persist traceable `execution_id` and tool/latency metrics into `company_execution_traces`.
- **Acceptance Tests**: Tool allowlist enforcement test (permitted vs denied tool), bounded loop termination test, trace persistence test.

### Phase 3 — Independent Verification Gate & Smallest-Effective-Team Orchestration
- **Scope**:
  - Add `backend/company/verifier.py` so completed tasks undergo independent peer review (e.g., QA / Security / Manager) instead of self-marking `validation_passed = 1`.
  - Upgrade `CompanyOrchestrator` with complexity-based team selection (`simple` / `medium` / `complex` / `high_risk`), parallel execution for independent DAG tiers, and per-resource concurrency locks.
  - Bridge Engineering coding tasks cleanly into `AutonomousCodingEngine` (controlled patch + `pytest` verification).
- **Acceptance Tests**: Independent reviewer rejection & rework test, smallest-effective-team routing test, parallel DAG concurrency lock test.

### Phase 4 — Unified Organizational Knowledge Graph & Context Engineering
- **Scope**:
  - Sync 12 departments, 120 employees, projects, and tasks into `KnowledgeGraphEngine` (`WORKS_IN`, `REPORTS_TO`, `ASSIGNED_TO`, `DEPENDS_ON`, `EXECUTED_BY`, `APPROVED_BY`).
  - Upgrade context engineering to rank memories + graph neighbors + validated lessons within a strict token budget with source attribution.
- **Acceptance Tests**: Graph traversal & permission-filtered retrieval tests, context budget enforcement test.

### Phase 5 — Enterprise UI/UX Unification & Observability
- **Scope**:
  - Unify `App.tsx` top bar to display real TITAN X 120-employee status (retiring legacy 6-agent mismatch).
  - Standardize global shell (`Sidebar`, `TopBar`, `OverviewPage`, `BrainPage`, `CompanyPage`, `LivingWorldPage`) on V7 design tokens (`#080B12` / `#101722` / `#48DDF5` / Space Grotesk + Inter).
  - Add **Execution Trace & Verification Inspector** in Neural Core / Company HQ showing `execution_id`, tool calls, independent review score, and model routing.
- **Acceptance Tests**: Frontend `tsc && vite build` (`0` errors), 3D world unit tests (`4/4`), live `NEURON.app` smoke verification.

### Phase 6 — Final Security Audit, Documentation & Full Regression
- **Scope**:
  - Update remaining V7 docs (`NEURON_V7_AGENT_INTELLIGENCE.md`, `NEURON_V7_SECURITY.md`, `NEURON_V7_TESTING.md`, `NEURON_V7_KNOWN_LIMITATIONS.md`).
  - Run full backend + frontend regression, rebuild macOS sidecar + `NEURON.app`, and verify live endpoints.

---

## Realistic Implementation Risks & Mitigations
1. **Free-Tier Cloud Rate Limits (429)**: Multi-step tool loops + independent verification increase LLM calls per command. *Mitigation*: Enforce strict `max_iterations=2` default on free tiers, automatic cross-provider fallback (`huggingface` → `openrouter` → `nvidia` → `gemini` → `groq`), and deterministic local verification fallback when offline.
2. **SQLite Write Contention During Parallel DAG Execution**: Parallel workers writing simultaneously can hit SQLite `database is locked`. *Mitigation*: Keep WAL mode + `busy_timeout`, serialize DB writes cleanly, and cap `max_concurrent_workers=2` by default.
3. **Backward Compatibility with 95 Existing Tests**: Changing default response shapes could break existing API contracts. *Mitigation*: Make all new V7 fields additive (`execution_id`, `verification`, `tool_calls`) and run the full `pytest` suite after every single phase.
