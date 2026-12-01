# NEURON — macOS Installation & Lifecycle Verification

**Audit Date:** 2026-12-01  
**Target Architecture:** Apple Silicon (`arm64`)  
**Overall Status:** **FAIL (Lifecycle Orphan Bug on Quit)**

## 1. Build Artifacts Verified

- **Bundle (`NEURON.app`):** `apps/desktop/src-tauri/target/release/bundle/macos/NEURON.app`
  - `Contents/MacOS/neuron-desktop`: `8.8 MB`, `Mach-O 64-bit executable arm64`
  - `Contents/MacOS/neuron-backend`: `26 MB`, `Mach-O 64-bit executable arm64`
- **Disk Image (`.dmg`):** `apps/desktop/src-tauri/target/release/bundle/dmg/NEURON_0.1.0_aarch64.dmg` (`29 MB`)

## 2. Clean-Location Launch & Health Verification

- Copied `NEURON.app` to `/tmp/NEURON_TEST_INSTALL/NEURON.app` and launched via `open -n`.
- **Startup Time to `/api/v1/health`:** `1s` (`APP_HEALTH_READY_SEC: 1`).
- **Health Response (`GET http://127.0.0.1:8765/api/v1/health`):**
  - `{"status":"healthy","service":"NEURON","version":"0.1.0","environment":"development","offline_mode":true,...,"database":{"connected":true,"journal_mode":"wal","integrity_ok":true,"schema_version":13,"size_bytes":1384448}}`
- **Backend Log Verified:** `~/Library/Application Support/com.tukaramgore.neuron/logs/backend.log` recorded startup, initialization, and `Uvicorn running on http://127.0.0.1:8765`.
  - Note: Backend DB path in bundled mode resolved to `/Users/tukaramgore/Library/Application Support/com.tukaramgore.neuron/neuron.db`.

## 3. Quit & Process Cleanup Verification (**FAIL**)

- Executed `osascript -e 'tell application "NEURON" to quit'` and waited 3 seconds.
- **Observed Defect:**
  - `neuron-desktop` and the outer PyInstaller bootloader `neuron-backend` exited, **but the forked inner `neuron-backend` child process (`PID 11052`, `PPID 1`) remained alive and listening on `127.0.0.1:8765`**.
  - An earlier `neuron-backend` orphan (`PID 9771`, `PPID 1`, `36.4 MB` RSS) was also found running on port `8765` at the start of the audit.
  - Additionally, `open -n /tmp/NEURON_TEST_INSTALL/NEURON.app` interacted with an existing `/Applications/NEURON.app` install via LaunchServices, leaving `PID 11084` (`/private/tmp/NEURON_TEST_INSTALL/NEURON.app/Contents/MacOS/neuron-desktop`) running after `osascript` quit.
- **Root Cause:** PyInstaller `--onefile` forks a child process from its bootloader; killing the bootloader handle (`CommandChild::kill()` / `SIGKILL`) does not terminate the forked child process.
- **Cleanup:** Both test processes (`11052`, `11084`) were terminated manually after verification (`ALL_PORTS_FREE`).
