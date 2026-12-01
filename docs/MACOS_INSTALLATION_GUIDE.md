# NEURON — macOS Installation & User Guide (`MACOS_INSTALLATION_GUIDE.md`)

## 1. System Requirements
- Apple Silicon Mac (M1 / M2 / M3 / M4, `arm64`)
- macOS 12.0 or later
- 8 GB+ unified memory

## 2. Installing from DMG
1. Double-click `NEURON_0.1.0_aarch64.dmg` (located at `apps/desktop/src-tauri/target/release/bundle/dmg/NEURON_0.1.0_aarch64.dmg`).
2. Drag **NEURON.app** into **Applications**.
3. On first launch (if unsigned/ad-hoc), right-click **NEURON.app** → **Open** (or allow in **System Settings → Privacy & Security**).
4. **No terminal or Python virtual environment is required** — `NEURON.app` automatically starts its embedded ARM64 FastAPI sidecar (`neuron-backend`) on `127.0.0.1:8765` and stops it cleanly on quit.

## 3. Persistent Data & Migration
- Runtime data is stored in: `~/Library/Application Support/com.tukaramgore.neuron/`
  - `neuron.db`: SQLite WAL database
  - `backups/`: Automatic pre-migration seed backups
  - `logs/backend.log`: Backend sidecar logs
  - `window-state.json`: Saved window size & position
- On first launch, if `~/Projects/NEURON/data/neuron.db` exists and App Support `neuron.db` does not, NEURON safely copies it (leaving the original `data/neuron.db` intact).

## 4. Browser Development Mode (Google Chrome)
- Start web runtime: `./scripts/start-web.sh` → open `http://127.0.0.1:1420`
- Check status: `./scripts/status.sh`
- Stop NEURON processes: `./scripts/stop.sh`

## 5. Troubleshooting
- **Backend not responding**: Check `~/Library/Application Support/com.tukaramgore.neuron/logs/backend.log`.
- **Code Signing / Notarization (Release)**: Set `APPLE_SIGNING_IDENTITY` and Apple notarization credentials before running `npx tauri build`.
