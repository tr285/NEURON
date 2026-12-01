# NEURON — Chrome & Desktop Runtime Verification (`CHROME_RUNTIME_VERIFICATION.md`)

**Timestamp**: 2026-12-01T13:01:13+05:30

---

## 1. Root Causes Identified
1. **Port 1420 Conflict**: PID `93182` (`node .../apps/desktop/node_modules/.bin/vite`) was already listening on `127.0.0.1:1420`. Because `apps/desktop/vite.config.ts` uses `strictPort: true` and `tauri.conf.json` ran `"beforeDevCommand": "npm run dev"`, `scripts/dev.sh` spawned a second Vite process, failed on port `1420`, and its `trap cleanup EXIT` terminated the FastAPI backend.
2. **Eager 3D & Heavy Bundle Startup**: `App.tsx` eagerly imported all 18 pages including `LivingWorldPage` (`Three.js` + `@react-three/fiber` + `@react-three/drei`, ~1.5 MB main JS chunk) and defaulted `active` to `"world"`, immediately initializing WebGL on mount.
3. **Tauri Coupling & CSP**: `src/lib/tauri.ts` statically imported `@tauri-apps/api/core`, and `tauri.conf.json` CSP omitted `blob:` for Three.js `GLTFLoader` object URLs.
4. **Missing Runtime Management & Diagnostics**: No `start-web.sh`, `stop.sh`, or `status.sh` scripts, no global `error`/`unhandledrejection` diagnostics, and no backend-unreachable retry banner.

## 2. Files Changed
- **Audit & Plan**: `docs/CHROME_RUNTIME_AUDIT.md`, `docs/CHROME_RUNTIME_FIX_PLAN.md`
- **Runtime Abstraction & Diagnostics**:
  - `apps/desktop/src/lib/runtime/capabilities.ts`
  - `apps/desktop/src/lib/runtime/browser.ts`
  - `apps/desktop/src/lib/runtime/tauri.ts`
  - `apps/desktop/src/lib/runtime/runtime.ts`
  - `apps/desktop/src/lib/runtime/diagnostics.ts`
  - `apps/desktop/src/lib/tauri.ts`
- **Frontend Stability & M1 Optimization**:
  - `apps/desktop/src/main.tsx`
  - `apps/desktop/src/components/ErrorBoundary.tsx`
  - `apps/desktop/src/App.tsx` (lazy-loading heavy/3D pages, default `"overview"`, retry banner, diagnostics drawer)
  - `apps/desktop/src-tauri/tauri.conf.json` (added `blob:` to CSP)
- **Process Management Scripts**:
  - `scripts/start-web.sh`
  - `scripts/dev.sh`
  - `scripts/stop.sh`
  - `scripts/status.sh`

## 3. Port Configuration
- **FastAPI Backend**: `http://127.0.0.1:8765`
- **Vite / Chrome Frontend**: `http://127.0.0.1:1420` (`strictPort: true`, CORS enabled in `backend/core/config.py`)

## 4. Startup Commands
- Browser mode: `./scripts/start-web.sh`
- Desktop mode: `./scripts/dev.sh`
- Stop owned services: `./scripts/stop.sh`
- Status check: `./scripts/status.sh`

## 5. Backend Health Result
- Command: `./scripts/status.sh`
- Result: `Backend (8765): RUNNING (PID 95743) — {"status":"healthy","service":"NEURON","version":"0.1.0","environment":"development","offline_mode":true,"database":{"connected":true,"journal_mode":"wal","integrity_ok":true,"schema_version":13,"size_bytes":1376256}}`

## 6. Frontend Build Result
- Command: `cd apps/desktop && npm run build`
- Exit code: `0` (`✓ 2562 modules transformed`, built in `3.83s`)
- Code-splitting result: Main `index-*.js` reduced from `1,518.03 kB` to `414.70 kB` (`117.30 kB` gzip); `LivingWorldPage` (`1,054.21 kB`) is lazy-loaded on demand.

## 7. Backend Regression Results
- Command: `.venv/bin/pytest -q -k "not test_openrouter_live_verification_if_configured"`
- Exit code: `0`
- Result: **66 passed, 1 deselected in 17.75s** (all Phase 1–14 tests passing).

## 8. Browser Integration Results
- Vite serving HTTP `200` on `http://127.0.0.1:1420` (PID `93182`), backend serving HTTP `200` on `http://127.0.0.1:8765/api/v1/health` (PID `95743`).
- Automated Chrome DevTools connection (`browser` subagent) could not attach because Chrome remote debugging was not active (`DevToolsActivePort` not found). See Section 14 for manual verification steps.

## 9. Tauri Desktop Verification
- `tauri.conf.json` CSP updated and `scripts/dev.sh` updated to reuse an existing NEURON Vite listener without failing on port `1420`. Live Tauri GUI launch was not executed in this headless turn (marked unverified below).

## 10. Database Migration State
- `data/neuron.db` preserved untouched (`1.3M`, WAL mode, integrity OK).
- `MigrationRunner.get_status()`: `current_version=13`, `applied_versions=[1..13]`, `pending_versions=[]`.

## 11. Performance Observations (Apple Silicon M1, 8 GB)
- Lazy-loading `LivingWorldPage`, `OrganizationPage`, `NeuralModelLabPage`, `AutonomousCodingPage`, and `ProductIntelligencePage` cut initial main bundle size by ~73% (`1,518 kB` → `414.7 kB`) and avoids initializing WebGL/Three.js until the user opens a 3D view.

## 12. Security Observations
- Backend remains bound strictly to `127.0.0.1:8765` with CORS restricted to `127.0.0.1:1420`, `localhost:1420`, and Tauri origins.
- Keychain credentials remain backend-only; zero API keys are bundled in frontend assets.
- `scripts/stop.sh` and `scripts/start-web.sh` verify process command lines before reusing or stopping PIDs.

## 13. Remaining Failures
- None observed in backend tests, TypeScript compilation, Vite build, or `start-web.sh` / `status.sh`.

## 14. Unverified Checks (Manual Steps)
1. **Live Google Chrome UI Verification** (blocked on Chrome DevTools remote debugging not being enabled):
   - Open Google Chrome and navigate to `http://127.0.0.1:1420`.
   - Confirm **Overview** renders with `Backend Online` (no white screen), and check DevTools Console for zero fatal errors.
   - Click **Autonomous Coding**, **Project Engineering** tab, **Product Intel**, and **Living World** to verify navigation and lazy-loading.
2. **Live Tauri Desktop Window Verification**:
   - Run `./scripts/dev.sh` in Terminal and confirm the macOS Tauri window opens and connects cleanly.
