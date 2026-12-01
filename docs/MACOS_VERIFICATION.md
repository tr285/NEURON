# NEURON — Phase 15 Native macOS Verification Report (`MACOS_VERIFICATION.md`)

**Timestamp**: 2026-12-01T14:37:30+05:30  
**Target Hardware**: Apple Silicon `arm64` (MacBook Air M1, 8 GB RAM)

---

## 1. Packaging & Build Results
1. **ARM64 PyInstaller Backend Sidecar** (`./scripts/build_macos_sidecar.sh`):
   - Exit code: `0`
   - Output: `apps/desktop/src-tauri/binaries/neuron-backend-aarch64-apple-darwin` (`26 MB`, Mach-O `arm64`)
2. **macOS Icon Set** (`npx tauri icon src-tauri/icons/icon.png`):
   - Exit code: `0` (`icon.icns`, `32x32.png`, `128x128.png`, `128x128@2x.png`, `icon.png`)
3. **Frontend & Tauri Rust Release Build + `.app` Bundle**:
   - `npm run build` (`tsc && vite build`): `✓ built in 3.67s` (`2563 modules transformed`)
   - `cargo build --release` (with `-Wl,-ld_classic` in `.cargo/config.toml`): `Finished release profile [optimized] target(s) in 1m 47s`
   - `NEURON.app`: `apps/desktop/src-tauri/target/release/bundle/macos/NEURON.app` (`neuron-desktop` 8.8 MB + `neuron-backend` 26 MB)
4. **ARM64 DMG**:
   - `hdiutil create -volname "NEURON" ... -format UDZO`: Exit code `0`
   - Output: `apps/desktop/src-tauri/target/release/bundle/dmg/NEURON_0.1.0_aarch64.dmg` (`29 MB`)

---

## 2. Standalone `NEURON.app` Launch & Lifecycle Verification (`task-686`)
- Stopped all dev servers (`./scripts/stop.sh` → `Ports 1420 and 8765 are released`).
- Launched `NEURON.app` standalone via `open`.
- **Observed Sidecar Execution** (`~/Library/Application Support/com.tukaramgore.neuron/logs/backend.log`):
  - Sidecar started automatically on `127.0.0.1:8765` with zero terminal/venv activation.
  - Created `~/Library/Application Support/com.tukaramgore.neuron/` (`logs/`, `window-state.json`, `neuron.db`).
  - Served `200 OK` to the native `NEURON.app` WebView across `/api/v1/projects`, `/api/v1/graph`, `/api/v1/world/state`, `/api/v1/world/messages`, `/api/v1/collective/objectives`, `/api/v1/lab/workstations`, `/api/v1/lab/mac/metadata`, and WebSocket `/api/v1/events/ws`.
- **Clean Shutdown**:
  - `osascript -e 'quit app "NEURON"'` terminated both `neuron-desktop` and `neuron-backend` cleanly (`Port 8765 released cleanly`).

---

## 3. Preserved Data & Regression Checks
- Workspace `data/neuron.db` preserved untouched (`1.3M`).
- Browser runtime (`./scripts/start-web.sh` + `./scripts/status.sh` + `./scripts/stop.sh`) verified working.
- Remaining unverified interactive GUI checks: Manual DMG drag-to-Applications install & interactive click-through of all 13+ tabs inside the native `NEURON.app` window (the WebView's initial API calls and WebSocket stream were verified in `backend.log`).
