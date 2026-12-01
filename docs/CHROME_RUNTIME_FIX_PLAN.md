# NEURON — Chrome & Desktop Runtime Fix Plan (`CHROME_RUNTIME_FIX_PLAN.md`)

## 1. Runtime Abstraction (`apps/desktop/src/lib/runtime/`)
- Create `runtime.ts`, `browser.ts`, `tauri.ts`, `capabilities.ts`.
- Detect `"__TAURI_INTERNALS__" in window` cleanly; never call Tauri APIs in Chrome; return structured capability status (`floatingWindow`, `globalShortcuts`, `macKeychain`, etc.) and clear notices for desktop-only actions.

## 2. White Screen Prevention, Error Boundary & Diagnostics
- Upgrade `ErrorBoundary.tsx` with development stack trace details and recovery actions.
- Add global `window.onerror` / `unhandledrejection` diagnostic ring buffer (`src/lib/runtime/diagnostics.ts`) + a lightweight toggleable **Diagnostics** drawer/badge in `TopBar` (never exposing secrets).
- Add a clean startup/backend-status banner with **Retry Connection** in `App.tsx` when backend is unreachable.
- Default `App.tsx` to `"overview"` (lightweight 2D dashboard) in browser mode or lazy-load `LivingWorldPage` (`React.lazy` + `Suspense`) so Three.js/WebGL never blocks initial app mount, while preserving `LivingWorldPage`'s WebGL fallback.
- Add `blob:` to `tauri.conf.json` CSP `img-src` and `connect-src`.

## 3. Process & Port Management Scripts (`scripts/`)
- `scripts/start-web.sh`: Starts FastAPI (`8765`), reuses or starts NEURON Vite (`1420`) safely (refusing to hijack if a non-NEURON process owns `1420`), waits for `/api/v1/health`, prints Chrome URL `http://127.0.0.1:1420`, and cleans up child PIDs on exit.
- `scripts/dev.sh`: Reuses existing NEURON Vite or starts Tauri dev cleanly, waits for backend health, and cleans up owned PIDs on exit.
- `scripts/stop.sh`: Stops ONLY NEURON-owned backend (`8765`) and Vite (`1420`) processes using PID files + command verification, then verifies ports are released.
- `scripts/status.sh`: Reports backend health, frontend status, active ports, PIDs, DB file status, and runtime mode.

## 4. Verification
- Run `pytest` backend & regression tests.
- Run `npm run build` (`tsc && vite build`).
- Start `./scripts/start-web.sh`, open `http://127.0.0.1:1420` in real Google Chrome (via `browser` subagent if available, or curl + Playwright/Chrome), verify rendering, zero fatal JS errors, backend health, navigation across Overview / Autonomous Coding / Project Engineering / Product Intelligence, and record exact results in `docs/CHROME_RUNTIME_VERIFICATION.md`.
