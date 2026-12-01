# NEURON — M1 Performance & Resource Benchmark

**Audit Date:** 2026-12-01  
**Target Hardware:** Apple Silicon M1 (`arm64`), macOS, 8 GB unified memory  
**Overall Status:** **PASS**

## 1. Web Runtime Process Footprint (`./scripts/start-web.sh`)

| Component | Process | Observed RSS | Status |
|---|---|---|---|
| Backend API (`uvicorn`) | `python3` (PID 10815) | `26,384 KB` (`~25.8 MB`) | PASS |
| Frontend Dev Server (`vite`) | `node` (PID 10866) + `esbuild` (PID 10868) | `52,304 KB + 12,176 KB` (`~63.0 MB`) | PASS |
| **Total Web Runtime RSS** | — | **`~88.8 MB`** | **PASS** |

- **Vite Dev Ready Time:** `243 ms` (`VITE v6.4.6 ready in 243 ms`).

## 2. Native macOS App Footprint (`NEURON.app`)

| Component | Binary | Observed RSS | Startup to `/api/v1/health` |
|---|---|---|---|
| Tauri Desktop Shell | `neuron-desktop` (8.8 MB) | `44,528 KB` (`~43.5 MB`) | — |
| PyInstaller Backend Sidecar | `neuron-backend` (26 MB, parent + child) | `720 KB + 74,800 KB` (`~73.7 MB`) | `~1s` (`APP_HEALTH_READY_SEC: 1`) |
| **Total Native App RSS** | — | **`~117.2 MB`** | **PASS** |

*(Well within the 8 GB unified memory budget of MacBook Air M1.)*

## 3. HTTP Endpoint Latency (`127.0.0.1`)

| Endpoint | HTTP Status | Observed Latency | Payload Bytes |
|---|---|---|---|
| `GET http://127.0.0.1:8765/api/v1/health` | `200` | `41.33 ms` | `264` |
| `GET http://127.0.0.1:8765/api/v1/projects` | `200` | `3.26 ms` | `2` |
| `GET http://127.0.0.1:1420/` (Vite index) | `200` | `5.40 ms` | `856` |

## 4. Production Frontend Build (`npm run build`)

- **Command:** `cd apps/desktop && npm run build` (`tsc && vite build`)
- **Build Time:** `4.10 s` (`2563` modules transformed)
- **Key Bundle Artifacts (`apps/desktop/dist/assets/`):**
  - `LivingWorldPage-x-7lRETx.js`: `1,054.21 kB` (gzip `292.12 kB`) — Three.js / React Three Fiber lazy chunk (triggers Vite's >500 kB chunk warning)
  - `index-BFporIkl.js`: `415.94 kB` (gzip `117.68 kB`)
  - `index-Dw5v6x9y.css`: `31.14 kB` (gzip `6.14 kB`)
  - `AutonomousCodingPage-4LaSCoCZ.js`: `27.91 kB` (gzip `6.73 kB`)
  - `OrganizationPage-BhlxP8DY.js`: `11.07 kB` (gzip `3.27 kB`)
  - `ProductIntelligencePage-BbXxIW-f.js`: `8.94 kB` (gzip `2.62 kB`)
  - `NeuralModelLabPage-B9uXuynE.js`: `4.51 kB` (gzip `2.04 kB`)
