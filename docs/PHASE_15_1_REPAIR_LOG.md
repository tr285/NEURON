# NEURON — Phase 15.1 Repair Log

**Date:** 2026-12-01  
**Git Checkpoint:** `d3575fb` (`checkpoint: pre-phase-15.1 production blocker repair`)

---

## 1. Native macOS Process Lifecycle Orphan (`NEURON.app`)

- **Original Defect:** Quitting `NEURON.app` terminated `neuron-desktop` and the outer PyInstaller bootloader `neuron-backend`, leaving the forked inner `neuron-backend` child reparented to `PID 1` still listening on `127.0.0.1:8765`.
- **Root Cause:** PyInstaller `--onefile` forks a child server process from its bootloader; `child.kill()` in `src-tauri/src/lib.rs` sent `SIGKILL` only to the bootloader PID, and `neuron_backend_entry.py` had no parent-liveness watchdog if the GUI terminated via signal.
- **Files Changed:**
  - `apps/desktop/src-tauri/src/lib.rs`
  - `scripts/neuron_backend_entry.py`
  - `apps/desktop/src-tauri/.cargo/config.toml` (removed `-Wl,-ld_classic` which caused `mis-aligned LINKEDIT string pool` proc-macro dylib errors)
- **Repair Implemented:**
  - Placed `neuron-backend` in its own Unix process group (`cmd.process_group(0)`), passed `NEURON_PARENT_PID`, and updated `stop_owned_backend` to send `SIGTERM` to `-<pgid>`, poll up to 3s, and only then send `SIGKILL` to `-<pgid>`.
  - Added `_start_parent_watchdog()` in `scripts/neuron_backend_entry.py` to terminate cleanly if `NEURON_PARENT_PID` exits unexpectedly.
- **Actual Test Command:** 3-cycle isolated `/tmp/NEURON_TEST_INSTALL/NEURON.app` launch/quit + `lsof` + `ps` check.
- **Actual Output:** Cycles 1, 2, 3 all reached `/api/v1/health` (`200 OK`) and after quit printed `NO_OWNED_PROCESSES_REMAIN` and `PORT_8765_FREE` (exit code `0`).
- **Final Status:** **PASS**

---

## 2. `scripts/stop.sh` Misclassification & False Port-Release Message

- **Original Defect:** `scripts/stop.sh` skipped `neuron-backend` on port `8765` as a non-NEURON process and printed `Ports 1420 and 8765 are released.` even while `8765` remained bound.
- **Root Cause:** Port `8765` check only matched `backend.main:app`, and final `lsof` output did not fail on remaining listeners.
- **Files Changed:** `scripts/stop.sh`
- **Repair Implemented:** Added graceful `SIGTERM` -> 3s wait -> `SIGKILL` helper, matched both `backend.main:app` and `neuron-backend` on port `8765`, and exited `1` if `lsof` still reports listeners on `1420` or `8765`.
- **Actual Test Command:** `./scripts/stop.sh` against a live `NEURON.app` instance.
- **Actual Output:** `Stopping NEURON Backend (8765) (PID 33426)...` -> `Ports 1420 and 8765 are released.` (`STOP_SH_EXIT: 0`).
- **Final Status:** **PASS**

---

## 3. OpenRouter Live Authentication (`HTTP 401`)

- **Original Defect:** `GET /api/v1/models` returned `200 OK`, but `POST /api/v1/chat/completions` returned `HTTP 401 Unauthorized` across all 4 free models.
- **Root Cause:** Safe non-printing inspection of macOS Keychain (`ai.neuron.provider.openrouter`, `api_key`) showed `KEY_FOUND: True`, `KEY_LEN: 11`, `HAS_LEADING_TRAILING_WS: False`, `STARTS_WITH_SK_OR: False`, and `GET https://openrouter.ai/api/v1/auth/key` returned `401 {"error":{"message":"Missing Authentication header","code":401}}`. The stored Keychain entry is an invalid 11-character placeholder/corrupted value rather than a valid `sk-or-v1-...` OpenRouter API key.
- **Files Changed:** None (per rule: never overwrite credentials automatically or expose keys).
- **Actual Test Command:** `.venv/bin/pytest -q`
- **Actual Output:** `1 failed, 68 passed in 24.49s` (`test_openrouter_live_verification_if_configured` failed with `HTTP 401 Unauthorized`; `AutonomousCodingEngine` safely returned `status: "unavailable"` with zero paid fallback).
- **Final Status:** **FAIL / BLOCKED (Invalid Keychain Credential — User Action Required via Settings UI)**

---

## 4. Chrome Web UI Verification (Isolated Profile CDP)

- **Original Defect:** Previous audit was blocked because `DevToolsActivePort` was absent in the user's Chrome profile.
- **Files Changed:** None (used isolated `--user-data-dir` temp profile with `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome --headless=new --remote-debugging-port=9222`).
- **Actual Test Command:** `.venv/bin/python .../scratch/chrome_ui_audit.py` against live `./scripts/start-web.sh` (`http://127.0.0.1:1420`).
- **Actual Output:** Command exited `0`. All 18 sidebar sections rendered (`recovery=False`), `Living World` and `Neural Core` rendered WebGL `<canvas>` (`canvas=1`), page reload succeeded (`RELOAD_BODY_LEN: 2625`), `TOTAL_CONSOLE_ERRORS: 0`, `TOTAL_EXCEPTIONS: 0`, `TOTAL_HTTP_ERRORS: 0`, `TOTAL_FAILED_REQUESTS: 0`.
- **Final Status:** **PASS**

---

## 5. WAL-Safe SQLite Backup & Restore

- **Original Defect:** `data/backups/` was empty and no verified online SQLite backup/restore manager existed.
- **Files Changed:** `database/backup.py`, `backend/api/routes.py`, `tests/test_database_backup.py`
- **Repair Implemented:** Added `DatabaseBackupManager` using `sqlite3.Connection.backup()`, timestamped + schema-versioned filenames, `PRAGMA integrity_check` verification, non-overwrite path allocation, retention pruning that never deletes the last valid backup, schema compatibility checks, pre-restore snapshot, and API routes (`/api/v1/database/backups`, `/api/v1/database/restore`).
- **Actual Test Command:** `.venv/bin/pytest -v tests/test_database_backup.py`
- **Actual Output:** `2 passed in 0.20s` (`test_sqlite_backup_and_restore_cycle`, `test_corrupt_backup_rejected_on_restore`).
- **Final Status:** **PASS**

---

## 6. Living World Bundle Code Splitting

- **Original Defect:** `LivingWorldPage` production chunk was `1,054.21 kB` (gzip `292.12 kB`).
- **Files Changed:** `apps/desktop/vite.config.ts`
- **Repair Implemented:** Added `build.rollupOptions.output.manualChunks` separating `vendor-three-core`, `vendor-three-r3f`, and `vendor-motion` while preserving `lazyWithRetry`.
- **Actual Test Command:** `cd apps/desktop && npm run build`
- **Actual Output:** Exited `0` in `3.85s`. `LivingWorldPage` reduced from `1,054.21 kB` (`292.12 kB` gzip) to `56.67 kB` (`16.48 kB` gzip); `index` entry reduced from `415.94 kB` (`117.68 kB` gzip) to `156.67 kB` (`33.44 kB` gzip).
- **Final Status:** **PASS**
