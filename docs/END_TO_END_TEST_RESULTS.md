# NEURON — End-to-End Test Results (Phase 15.1)

**Audit Date:** 2026-12-01  

## 1. Complete Backend Test Suite (`.venv/bin/pytest -q`)

- **Command:** `.venv/bin/pytest -q` (no exclusions)
- **Exit Code:** `1`
- **Summary:** **`68 passed, 1 failed in 24.49s`**
  - `68 passed`: All unit, integration, migration, security, mocked OpenRouter, Phase 10–14, and new `tests/test_database_backup.py` tests passed.
  - `1 failed`: `tests/test_phase10_openrouter.py::test_openrouter_live_verification_if_configured` (`HTTP 401 Unauthorized` due to invalid 11-char OpenRouter Keychain credential).

## 2. Isolated Chrome Web UI End-to-End Audit

- **Command:** `.venv/bin/python .../scratch/chrome_ui_audit.py` against `./scripts/start-web.sh` (`http://127.0.0.1:1420`) using isolated `--user-data-dir` headless Chrome + CDP (`--enable-webgl --use-gl=angle --use-angle=swiftshader`).
- **Exit Code:** `0` (**PASS**)
- **All 18 Sidebar Sections Rendered (`recovery=False`):**
  - `Overview`, `Autonomous Coding`, `Product Intel`, `Organization`, `Director Mode`, `Mac Twin & Cmd`, `Living World` (`canvas=1`), `Neural Core` (`canvas=1`), `Projects`, `Explorer`, `Memory`, `Knowledge Graph`, `Intelligence`, `Neural Model Lab`, `Reports`, `Antigravity`, `Activity`, `Settings`.
- **Page Reload:** `RELOAD_BODY_LEN: 2625`
- **Errors:** `TOTAL_CONSOLE_ERRORS: 0`, `TOTAL_EXCEPTIONS: 0`, `TOTAL_HTTP_ERRORS: 0`, `TOTAL_FAILED_REQUESTS: 0`.

## 3. Isolated E2E Autonomous Coding Workflow (Stubbed Router + Disposable FastAPI Git Repo)

- **Exit Code:** `0` (**PASS**)
- Verified: `MemoryEngine` create/list/restart/get/hard-delete; `IndexingPipeline`; `RepositoryIntelligenceEngine`; offline `unavailable` state; `AutonomousCodingEngine` (`awaiting_approval` → `completed` with `pytest` pass); `SecurityIntelligenceEngine` (`0` vulns); failure injection + ECHO `AutonomousDebuggingEngine` fix on attempt `1`; `ReleaseManager` (`ready_for_approval`); `rollback_task` (`rolled_back`).

## 4. Disposable SQLite Backup & Restore

- **Command:** `.venv/bin/pytest -v tests/test_database_backup.py`
- **Exit Code:** `0` (**2 passed in 0.20s**)
