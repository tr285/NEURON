# 14. Implementation Roadmap (`IMPLEMENTATION_ROADMAP.md`)

## Purpose
Phased, low-risk engineering plan to evolve NEURON from TITAN X (current verified baseline) to a fully intelligent autonomous AI company—only after blueprint approval.

## Phases

### Phase A — Regression & Middleware Stabilization (Effort: S, 1–2 days)
- **Deliverables**: Fix `backend/core/csrf.py` and `backend/core/rate_limit.py` test-harness compatibility so all 93+ pytest tests pass; reconcile `CHRO` (`titan-emp-010`) + Legal/Compliance & Documentation catalog entries in Migration `017`.
- **Dependencies**: Existing `tests/` suite.
- **Risks**: Weakening CSRF in browser mode (mitigate: enforce CSRF strictly on browser cookie sessions, exempt stateless `TestClient`/API-key calls cleanly).
- **Tests & Rollback**: `.venv/bin/pytest -q`; revert middleware config if regressions occur.

### Phase B — Intelligent 9-Stage Worker Runtime & Model Attribution (Effort: L, 3–5 days)
- **Deliverables**: `backend/company/worker.py` (`EmployeeWorkerRuntime` implementing `UNDERSTAND -> ... -> REPORT`), `company_inference_logs`, `EmployeeToolSandbox` enforcing `tools_allowlist`, bounded self-correction (`max_retries=2`), and `ModelRouter` + `NvidiaModelRegistry` integration (`allow_paid=False`).
- **Dependencies**: Phase A, `ModelRouter`, `NvidiaModelRegistry`, `AutonomousCodingEngine`.
- **Risks**: Free-tier rate limits (`429`) under parallel load (mitigate: `Semaphore(2)` + exponential backoff + local fallback).
- **Tests & Rollback**: Mocked LLM/tool unit tests + `test_nvidia_nim_mcp.py`; feature-flag fallback to deterministic local analyzer.

### Phase C — Executive Review & Department Manager Orchestration (Effort: M, 3–4 days)
- **Deliverables**: `DepartmentManagerPlanner` with bounded delegation (`depth <= 3`), cycle/duplicate checks, CEO + Executive Review stage (`CTO`, `CPO`, `CISO`, `CFO`), Security/QA sign-off gates, and real deliverable artifacts for `"Build a production-ready e-commerce application"`-style objectives.
- **Dependencies**: Phase B.
- **Tests & Rollback**: End-to-end multi-department DAG acceptance test; keep `CompanyOrchestrator` backward-compatible API.

### Phase D — Memory Governance, Threaded Comms & Enterprise Dashboard Sync (Effort: M, 2–3 days)
- **Deliverables**: 4-layer memory retrieval in worker context, contradiction detection, threaded `team`/`manager` comms (`max_turns=4`), `CompanyPage.tsx` model usage / inference cost / task trace tabs, and Living World meeting/working animation sync.
- **Dependencies**: Phase C.
- **Tests & Rollback**: `tests/test_titan_x_company.py` + `npm run build` + `tauri build` + live `NEURON.app` check.
