# 15. Acceptance Test Plan (`ACCEPTANCE_TEST_PLAN.md`)

## Purpose
Define concrete, automated and live verification criteria proving the autonomous AI company executes real work safely before any release is marked complete.

## Test Suites & Criteria

1. **Core Regression & Security Suite**:
   - `.venv/bin/pytest -q` (offline suite) must achieve **0 failures** (fixing the current 47 CSRF/rate-limit middleware failures).
   - Cross-user `user_scope` isolation tests verify zero data leakage.
   - Disallowed tool invocation by an employee raises `SecurityBoundaryError`.

2. **Workforce & Hierarchy Validation**:
   - At least **120+ employees** (10 Founding Executives including CHRO + 110+ Specialists) with unique IDs, job descriptions, tool allowlists, memory namespaces, and voice profiles.
   - Delegation depth > 3 and circular task dependencies are rejected (`422`).

3. **9-Stage Agent Intelligence & Model Routing**:
   - Mocked + optional live tests verify `UNDERSTAND -> REASON -> PLAN -> CHECK PERMISSIONS -> EXECUTE -> OBSERVE -> VALIDATE -> LEARN -> REPORT`.
   - Self-correction retries up to `max_retries = 2` on failed validation, then escalates (`blocked`).
   - `allow_paid = False` strictly blocks paid models; `company_inference_logs` records provider, model, tokens, latency, and `$0.00` cost.

4. **End-to-End Autonomous Company Objective**:
   - Dispatch `"Build a production-ready e-commerce application"` -> verify Executive Review, Product/Arch/Frontend/Backend/DB/Security/QA/Ops tasks, approval gate on deployment prep, real deliverable artifacts, and consolidated CEO report.

5. **3D Living World, Voice & Desktop Bundle**:
   - `node --test apps/desktop/src/components/world/*.test.mjs` passes (4/4).
   - `tsc && vite build` (`0` errors) + `bash scripts/build_macos_sidecar.sh` + `tauri build` produce `NEURON.app`.
   - Live `NEURON.app` health (`schema_version = 17`), `/api/v1/company/dashboard`, and 3D Living World character rendering verified.
