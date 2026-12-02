# NEURON — macOS Installation & Lifecycle Verification (Phase 15.1)

**Audit Date:** 2026-12-01  
**Target Architecture:** Apple Silicon (`arm64`)  
**Overall Status:** **PASS**

## 1. Fresh ARM64 Build Artifacts

- **Bundle:** `apps/desktop/src-tauri/target/release/bundle/macos/NEURON.app` (`48.69 MiB`)
  - `Contents/MacOS/neuron-desktop`: `Mach-O 64-bit executable arm64`
  - `Contents/MacOS/neuron-backend`: `26M`, `Mach-O 64-bit executable arm64`
- **Installer DMG:** `apps/desktop/src-tauri/target/release/bundle/dmg/NEURON_0.1.0_aarch64.dmg` (`42.89 MiB`)

## 2. Code Signing & Notarization Status

Checked via `codesign -dv --verbose=2`:
- `Signature=adhoc` (`flags=0x20002(adhoc,linker-signed)`)
- `TeamIdentifier=not set`
- **Notarization Status:** **Not signed with Developer ID / Not notarized** (local ad-hoc signature only).

## 3. Isolated 3-Cycle Launch & Quit Verification

Copied `NEURON.app` to `/tmp/NEURON_TEST_INSTALL/NEURON.app` and executed `/tmp/NEURON_TEST_INSTALL/NEURON.app/Contents/MacOS/neuron-desktop` directly (preventing LaunchServices from opening `/Applications/NEURON.app`):

| Cycle | Launch PIDs (`desktop` -> `backend` -> `child`) | Health Ready | After Quit Processes | Port `8765` |
|---|---|---|---|---|
| Cycle 1 | `33287` -> `33303` -> `33304` | `16s` (`200 OK`) | `NO_OWNED_PROCESSES_REMAIN` | `PORT_8765_FREE` |
| Cycle 2 | `33344` -> `33353` -> `33356` | `10s` (`200 OK`) | `NO_OWNED_PROCESSES_REMAIN` | `PORT_8765_FREE` |
| Cycle 3 | `33384` -> `33393` -> `33394` | `7s` (`200 OK`) | `NO_OWNED_PROCESSES_REMAIN` | `PORT_8765_FREE` |

## 4. `scripts/stop.sh` Verification

- Launched `NEURON.app` (4th instance, backend `PID 33426` on `8765`) and ran `./scripts/stop.sh`:
  - Output: `Stopping NEURON Backend (8765) (PID 33426)...` → `Ports 1420 and 8765 are released.`
  - Exit Code: `0`
