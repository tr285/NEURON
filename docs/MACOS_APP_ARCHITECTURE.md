# NEURON — Native macOS App Architecture (`MACOS_APP_ARCHITECTURE.md`)

## 1. Overview
`NEURON.app` is a native Apple Silicon (`aarch64-apple-darwin`) Tauri 2 desktop application embedding:
1. **Frontend**: React 18 + TypeScript + Vite 6 + TailwindCSS + lazy-loaded Three.js (`frontendDist: ../dist`).
2. **Native Host (Rust / Tauri 2)**: `apps/desktop/src-tauri/src/lib.rs` managing:
   - Native macOS Menu Bar (`NEURON`, `Edit`, `View`, `Window`) and shortcuts (`Alt+Space` Quick Brain, `Cmd+Q`, `Cmd+R`).
   - Window state persistence (size/position saved in macOS Application Support).
   - Native macOS file/folder selection dialogs (`pick_folder`, `pick_file`), native notifications (`send_native_notification`), and clipboard access (`read_clipboard`, `write_clipboard`).
   - Backend sidecar lifecycle (`neuron-backend`) with health polling, automatic restart on recoverable crash, and clean termination on app exit (`RunEvent::Exit` / `ExitRequested`).
3. **Embedded Backend Sidecar (Python / FastAPI / PyInstaller ARM64)**:
   - Standalone `neuron-backend-aarch64-apple-darwin` binary built from `scripts/neuron_backend_entry.py` via PyInstaller `--onedir` or `--onefile`.
   - Binds strictly to `127.0.0.1:8765`, never requiring a user-activated `.venv`.
   - Reuses an existing healthy NEURON backend on `127.0.0.1:8765` if already running (e.g., dev mode), without killing unrelated Python processes.

## 2. Persistent Storage Layout (macOS)
- **App Data Directory**: `~/Library/Application Support/com.tukaramgore.neuron/`
  - `neuron.db` (SQLite WAL database)
  - `backups/` (timestamped pre-migration backups)
  - `logs/backend.log`
  - `window-state.json`
- **Secrets**: macOS Keychain (`ai.neuron.provider.*`) — never stored in bundle or frontend.
- **Migration Safety**: Existing `~/Projects/NEURON/data/neuron.db` is never deleted or overwritten; on first standalone launch, if App Support `neuron.db` does not exist, NEURON safely copies `data/neuron.db` (if present) after creating a backup.
