# NEURON — Chrome & Desktop Runtime Audit (`CHROME_RUNTIME_AUDIT.md`)

**Timestamp**: 2026-12-01T12:56:00+05:30  
**Scope**: Read-only system audit of `scripts/`, `apps/desktop/`, `backend/`, `database/`, and active port listeners (`1420`, `8765`).

---

## 1. Confirmed Findings & Root Causes

1. **Port 1420 Conflict (Confirmed)**:
   - `lsof -nP -iTCP:1420 -iTCP:8765 -sTCP:LISTEN` showed PID `93182` (`node .../Projects/NEURON/apps/desktop/node_modules/.bin/vite`, started `12:49:30`) listening on `127.0.0.1:1420`.
   - `apps/desktop/vite.config.ts` sets `port: 1420, strictPort: true, host: "127.0.0.1"`.
   - `apps/desktop/src-tauri/tauri.conf.json` sets `"beforeDevCommand": "npm run dev"` and `"devUrl": "http://127.0.0.1:1420"`.
   - Therefore, running `scripts/dev.sh` launches FastAPI on `8765`, then `npm run tauri dev` runs `npm run dev`, which fails because `1420` is already bound by PID `93182`. When Tauri exits with error, `scripts/dev.sh`'s `trap cleanup EXIT` terminates the FastAPI backend.

2. **Tauri-Only Runtime Coupling (Confirmed)**:
   - `apps/desktop/src/lib/tauri.ts` statically imports `invoke` from `@tauri-apps/api/core`. While guarded by `"__TAURI_INTERNALS__" in window`, there is no unified `src/lib/runtime/` abstraction (`runtime.ts`, `browser.ts`, `tauri.ts`, `capabilities.ts`) to cleanly separate browser vs desktop capabilities and surface user-friendly explanations in Chrome.

3. **Eager 3D / Heavy Bundle Initialization (Confirmed)**:
   - `apps/desktop/src/App.tsx` eagerly imports all 18 pages including `LivingWorldPage` (`Three.js`, `@react-three/fiber`, `@react-three/drei`), resulting in a ~1.5 MB main JS chunk (`dist/assets/index-*.js`).
   - `App.tsx` defaults `active` to `"world"`, immediately initializing WebGL `<Canvas>` and GLB preloading on startup.

4. **Missing Startup Screen, Global Error Capture & WebGL/CSP Hardening (Confirmed)**:
   - `main.tsx` does not register global `error` or `unhandledrejection` handlers for runtime diagnostics.
   - `App.tsx` has no dedicated startup/connection screen with retry when the backend is starting or unreachable.
   - `tauri.conf.json` CSP (`img-src 'self' data:`) lacks `blob:` (needed by Three.js `GLTFLoader` object URLs in WKWebView).

5. **Missing Browser Startup/Stop/Status Scripts (Confirmed)**:
   - Only `scripts/dev.sh` exists. There are no `start-web.sh`, `stop.sh`, or `status.sh` scripts for safe browser development, owned-process cleanup, or health/port reporting.

## 2. Database & Backend State (Confirmed)
- `data/neuron.db` is preserved untouched.
- FastAPI `backend/main.py` binds to `127.0.0.1:8765` with CORS allowing `http://localhost:1420` and `http://127.0.0.1:1420` (`backend/core/config.py`).
- All Phase 1–14 routers (`v1_router`, `coding_router`, `product_router`) are registered.
