# NEURON — M1 Performance & Bundle Benchmark (Phase 15.1)

**Audit Date:** 2026-12-01  
**Target Hardware:** Apple Silicon M1 (`arm64`), macOS, 8 GB unified memory  
**Overall Status:** **PASS**

## 1. Frontend Bundle Optimization (`apps/desktop/vite.config.ts`)

Added `build.rollupOptions.output.manualChunks` to separate `vendor-three-core`, `vendor-three-r3f`, and `vendor-motion` while preserving `lazyWithRetry`:

| Chunk | Before (Phase 15) | After (Phase 15.1) | Gzip (After) |
|---|---|---|---|
| `LivingWorldPage` | `1,054.21 kB` (gzip `292.12 kB`) | **`56.67 kB`** | `16.48 kB` |
| `index` (main entry) | `415.94 kB` (gzip `117.68 kB`) | **`156.67 kB`** | `33.44 kB` |
| `vendor-motion` | bundled in entry | `122.37 kB` | `40.57 kB` |
| `vendor-three-r3f` | bundled in LivingWorldPage | `451.48 kB` | `144.76 kB` |
| `vendor-three-core` | bundled in LivingWorldPage | `684.49 kB` | `176.56 kB` |
| **Build Time (`tsc && vite build`)** | `4.10 s` | **`3.85 s`** | — |

Three.js chunks (`vendor-three-core`, `vendor-three-r3f`) are lazy-loaded only when 3D routes (`Living World`, `Neural Core`) are opened.

## 2. Runtime Process Footprint & Latency

- **Web Runtime (`./scripts/start-web.sh`):**
  - Uvicorn backend RSS: `~25.8 MB`; Vite + esbuild RSS: `~63.0 MB`; Total: `~88.8 MB`.
  - `GET /api/v1/health`: `41.33 ms`; `GET /api/v1/projects`: `3.26 ms`; `GET http://127.0.0.1:1420/`: `5.40 ms`.
- **Native `NEURON.app` (3-cycle verified):**
  - `neuron-desktop` RSS: `~64.6 MB`–`92.2 MB`; `neuron-backend` RSS: `~83.2 MB`–`95.5 MB`.
  - Startup to `/api/v1/health` `200 OK`: `16s` (cold PyInstaller unpack), `10s`, `7s`.
