# NEURON — Known Issues & Findings

**Audit Date:** 2026-12-01

## P1 — Release Blockers

1. **Orphaned PyInstaller `neuron-backend` Child Process on `NEURON.app` Quit**
   - **Evidence:** After `osascript -e 'tell application "NEURON" to quit'`, the outer PyInstaller bootloader exited while its forked child (`PID 11052`, `PPID 1`, `~73 MB` RSS) stayed alive holding `127.0.0.1:8765`.
   - **Impact:** Subsequent launches or `./scripts/start-web.sh` fail to bind port `8765` or connect to a stale backend.
   - **Recommended Fix:** Package `neuron-backend` as `--onedir` (or send `SIGTERM` to the entire process group / PID recorded by the backend) and terminate any child processes in `src-tauri/src/lib.rs` on `ExitRequested` / `Exit`.

2. **`scripts/stop.sh` Misclassifies `neuron-backend` & Reports False Port Release**
   - **Evidence:** When `neuron-backend` (`PID 9771`) held port `8765`, `./scripts/stop.sh` printed `Skipping non-NEURON process on port 8765 (PID 9771).`, showed `neuron-ba 9771` still listening in `lsof`, and then printed `Ports 1420 and 8765 are released.`
   - **Recommended Fix:** Include `neuron-backend` in `stop.sh`'s recognized NEURON process patterns and only print `Ports 1420 and 8765 are released.` when `lsof` confirms both ports are free.

3. **OpenRouter Live Chat Completions Returning `HTTP 401 Unauthorized`**
   - **Evidence:** `tests/test_phase10_openrouter.py::test_openrouter_live_verification_if_configured` received `200 OK` on `GET /api/v1/models` but `401 Unauthorized` on `POST /api/v1/chat/completions` for all 4 free models.
   - **Impact:** Live cloud AI inference is non-functional until a valid OpenRouter API key is stored in macOS Keychain (`ai.neuron.provider.openrouter`).

## P2 — Non-Blocking Observations

4. **Large Frontend Chunk Warning (`LivingWorldPage`)**
   - `npm run build` outputs `LivingWorldPage-x-7lRETx.js` at `1,054.21 kB` (gzip `292.12 kB`), triggering Vite's `>500 kB` chunk warning due to Three.js / React Three Fiber.
5. **Empty `data/backups/` Directory**
   - `data/backups/` currently contains `0` automated backup files.
6. **Chrome DevTools Remote Debugging Unavailable During Audit**
   - Live browser UI verification (`http://127.0.0.1:1420`) could not run because `DevToolsActivePort` was absent (`BLOCKED`).
