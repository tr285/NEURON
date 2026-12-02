# NEURON — Known Issues & Status (Phase 15.1)

**Audit Date:** 2026-12-01

## Resolved in Phase 15.1

1. **FIXED — Orphaned `neuron-backend` Child on `NEURON.app` Quit:** Fixed via Unix `process_group(0)` + `SIGTERM`->wait->`SIGKILL` in `src-tauri/src/lib.rs` and `NEURON_PARENT_PID` watchdog in `scripts/neuron_backend_entry.py` (3/3 launch/quit cycles verified).
2. **FIXED — `scripts/stop.sh` Misclassification:** Now recognizes `neuron-backend` on port `8765`, shuts down gracefully, and exits nonzero if `1420` or `8765` remain bound.
3. **FIXED — Chrome UI Verification:** Verified all 18 sidebar pages + 3D WebGL `<canvas>` via isolated headless Chrome CDP (`0` console/JS/HTTP errors).
4. **FIXED — Empty Backup Implementation:** Implemented WAL-safe `DatabaseBackupManager` (`database/backup.py`) + API routes + `tests/test_database_backup.py` (`2 passed`).
5. **FIXED — Large `LivingWorldPage` Chunk:** Reduced `1,054.21 kB` → `56.67 kB` via `manualChunks` in `apps/desktop/vite.config.ts`.

## Remaining Open Items

1. **P1 (External Credential) — OpenRouter Keychain Credential Invalid (`HTTP 401`):**
   - The stored macOS Keychain item (`ai.neuron.provider.openrouter`, `api_key`) is `11` characters and does not start with `sk-or-`, causing `POST /chat/completions` to return `HTTP 401`.
   - **Action:** Replace via NEURON Settings UI with a valid `sk-or-v1-...` OpenRouter key.
2. **P2 (Distribution) — Ad-Hoc Code Signing / Notarization:**
   - `NEURON.app` is ad-hoc signed (`Signature=adhoc`, `TeamIdentifier=not set`) and not Apple-notarized.
3. **P2 (Bundle Warning) — `vendor-three-core` Chunk (`684.49 kB`):**
   - `three` itself exceeds Rollup's 500 kB warning threshold, though it is now isolated and lazy-loaded only on 3D pages.
