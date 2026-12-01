# NEURON — Native macOS Packaging Plan (`MACOS_PACKAGING_PLAN.md`)

## 1. Packaging Strategy
- **Backend Sidecar**: PyInstaller ARM64 binary (`apps/desktop/src-tauri/binaries/neuron-backend-aarch64-apple-darwin`) bundling `backend/`, `database/`, `shared/`, FastAPI, Uvicorn, Pydantic, SQLite migrations, and Tree-sitter parsers.
- **Icons**: Generate full macOS `.icns` + PNG icon set in `apps/desktop/src-tauri/icons/` from `icon.png` via `npx tauri icon`.
- **Tauri Bundle (`tauri.conf.json`)**:
  - `productName: "NEURON"`, `identifier: "com.tukaramgore.neuron"`
  - `bundle.externalBin: ["binaries/neuron-backend"]`
  - `bundle.targets: ["app", "dmg"]`
  - `bundle.macOS.minimumSystemVersion: "12.0"`
  - Code signing & notarization left configurable via `APPLE_SIGNING_IDENTITY` / `APPLE_ID` environment variables (never hardcoded or fabricated).

## 2. Build Steps
1. Build frontend production assets: `cd apps/desktop && npm run build`.
2. Build ARM64 backend sidecar: `./scripts/build_macos_sidecar.sh`.
3. Build `.app` and `.dmg`: `cd apps/desktop && npx tauri build --target aarch64-apple-darwin`.
4. Verify outputs:
   - `apps/desktop/src-tauri/target/aarch64-apple-darwin/release/bundle/macos/NEURON.app`
   - `apps/desktop/src-tauri/target/aarch64-apple-darwin/release/bundle/dmg/NEURON_0.1.0_aarch64.dmg`
