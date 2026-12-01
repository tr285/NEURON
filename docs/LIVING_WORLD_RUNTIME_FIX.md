# NEURON — Living World Dynamic Import Fix (`LIVING_WORLD_RUNTIME_FIX.md`)

**Timestamp**: 2026-12-01T13:43:00+05:30

---

## 1. Error Before Repair
Opening **Living World** in Chrome produced:
```
Section 'world' Recovery
Failed to fetch dynamically imported module:
http://127.0.0.1:1420/src/pages/LivingWorldPage.tsx?t=1796110173613
```

## 2. Actual Root Cause
1. **Stale Pre-Edit Vite Server & Unbundled Lazy 3D Dependencies**:
   - The Vite server running on `127.0.0.1:1420` (PID `93182`, started at `12:49:30`) was started before `App.tsx` was switched to `React.lazy(...)` for `LivingWorldPage`.
   - `apps/desktop/vite.config.ts` did not list `three`, `@react-three/fiber`, or `@react-three/drei` in `optimizeDeps.include`. When `LivingWorldPage` was lazily imported for the first time, Vite's on-demand dependency pre-bundler re-optimized Three.js/R3F/Drei mid-session (producing `?t=...` / `Outdated Optimize Dep` invalidation), causing the browser's dynamic `import()` fetch to fail.
2. **Non-Retryable `React.lazy`**:
   - Standard `React.lazy()` caches a rejected dynamic import promise permanently, so clicking **Retry Component** in `ErrorBoundary` could not recover from a transient Vite HMR or dep-optimization failure.

## 3. Exact Files Changed
- `apps/desktop/vite.config.ts`: Added `optimizeDeps.include` for `react`, `react-dom`, `three`, `@react-three/fiber`, `@react-three/drei`, `framer-motion`, and `lucide-react` so Vite pre-bundles all 3D dependencies upfront on server start.
- `apps/desktop/src/lib/runtime/lazyWithRetry.ts`: Added `lazyWithRetry()` with bounded retry (2 retries, 300ms/600ms backoff, diagnostic logging, no infinite loops or full-page reload loops).
- `apps/desktop/src/App.tsx`: Switched all lazy-loaded pages (`LivingWorldPage`, `OrganizationPage`, `NeuralModelLabPage`, `AutonomousCodingPage`, `ProductIntelligencePage`) to use `lazyWithRetry()`.

## 4. Verification Results
- **Frontend Production Build** (`cd apps/desktop && npm run build`):
  - Exit code `0` (`✓ 2563 modules transformed`, built in `4.12s`).
- **Fresh Vite & Backend Restart** (`./scripts/stop.sh` → `./scripts/start-web.sh`):
  - Vite restarted cleanly with `optimizeDeps.include`.
  - `curl` checks against `http://127.0.0.1:1420`:
    - `200 -> /src/pages/LivingWorldPage.tsx`
    - `200 -> /models/agents/readyplayer.me.glb`
    - `200 -> /models/agents/Soldier.glb`
- **Browser & Tauri Verification Note**:
  - Automated Chrome DevTools attachment was unavailable (remote debugging not active in Chrome). Please refresh `http://127.0.0.1:1420` in Google Chrome and click **Living World** to confirm the 3D scene and all 6 agents render cleanly.
  - Tauri desktop compatibility is preserved (`vite.config.ts` keeps port `1420`, `strictPort: true`, and `tauri.conf.json` keeps `devUrl: http://127.0.0.1:1420`).
