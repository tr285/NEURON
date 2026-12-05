# NEURON — Living World Apple Silicon M1 Performance Report

**Hardware / Renderer**: Apple MacBook Air M1 (8GB Unified Memory) — `ANGLE (Apple, ANGLE Metal Renderer: Apple M1, Unspecified Version)`  
**Viewport**: `1600×1000` headless Chrome (with Metal GPU enabled)  
**Drivers**: `scripts/world_cdp_capture.mjs`  
**Raw Data**:
- Baseline: [docs/living_world/baseline/report.json](file:///Users/tukaramgore/Projects/NEURON/docs/living_world/baseline/report.json)
- Post-Transformation: [docs/living_world/after/report.json](file:///Users/tukaramgore/Projects/NEURON/docs/living_world/after/report.json)

---

## 1. Before vs After Comparison (Verified M1 Metal Telemetry)

| Metric | Baseline (Before) | AAA Transformation (After) | Delta / Impact |
|---|---|---|---|
| **Default FPS (Team Overview)** | 60.0 FPS | **60.0 FPS** | Sustained VSync cap |
| **Frame Time p95 (Default Overview)** | 17.3 – 17.4 ms | **18.1 – 18.7 ms** (17.3 ms Medium) | Smooth frame pacing |
| **Draw Calls (Overview / Medium)** | 248 – 251 | **222** | **-11.5%** draw calls |
| **Triangles Rendered** | 121,010 – 121,046 | **67,894** (High/Cin: 68,014) | **-43.9%** triangle load |
| **GPU Geometries (Across Quality Toggles)** | 255 → 450 → 460 (**Leaked +205**) | **208 → 213 → 217 → 217** | **Leak eliminated** |
| **GPU Textures (Across Quality Toggles)** | 122 → 226 → 268 (**Leaked +146**) | **194 → 198 → 198 → 198** | **Leak eliminated** |
| **Quality Tiers Supported** | 3 (`LOW`, `BALANCED`, `ULTRA`) | **4 (`LOW`, `MEDIUM`, `HIGH`, `CINEMATIC`)** | Full tier parity |
| **Console Errors / Exceptions / Failed Requests** | 0 / 0 / 0 | **0 / 0 / 0** | Clean runtime |

---

## 2. Per-Quality Tier Breakdown (`after/report.json`)

| Quality Tier | DPR | FPS | Frame p95 (ms) | Draw Calls | Triangles | Geometries | Textures | JS Heap (MB) |
|---|---|---|---|---|---|---|---|---|
| **LOW** | 1.0 | 60.0 | 17.0 – 17.3 | 220 | 67,892 | 208 | 194 | 113.4 – 113.6 |
| **MEDIUM** | 1.25 | 60.0 | 17.3 | 222 | 67,894 | 213 | 198 | 99.2 – 102.7 |
| **HIGH** | 1.5 | 60.0 | 16.8 – 17.0 | 229 | 68,014 | 217 | 198 | 92.5 – 98.8 |
| **CINEMATIC** | 2.0 | 60.0 | 17.4 – 17.5 | 229 | 68,014 | 217 | 198 | 110.3 – 116.6 |

---

## 3. 50-Second Continuous Soak Test (`after/report.json`)

| Elapsed (s) | FPS | JS Heap (MB) | Geometries | Textures | Draw Calls |
|---|---|---|---|---|---|
| 10s | 60 | 111.6 | 213 | 198 | 222 |
| 20s | 60 | 109.2 | 213 | 198 | 222 |
| 30s | 60 | 117.6 | 213 | 198 | 222 |
| 40s | 60 | 107.3 | 213 | 198 | 222 |
| 50s | 60 | 104.8 | 213 | 198 | 222 |

- **Result**: Zero monotonic heap growth (`111.6 → 104.8 MB`), zero geometry churn (`213` fixed), zero texture churn (`198` fixed), locked `60 FPS`.

---

## 4. Visual Before-and-After Screenshot Evidence

- **Overview**: `docs/living_world/baseline/01_overview_default.png` → `docs/living_world/after/01_overview_default.png`
- **ORION Full Body**: `docs/living_world/baseline/03_orion_full_body.png` → `docs/living_world/after/03_orion_full_body.png`
- **ATLAS Face Close-Up**: `docs/living_world/baseline/03_atlas_face_closeup.png` → `docs/living_world/after/03_atlas_face_closeup.png`
- **TUKARAM Full Body**: `docs/living_world/baseline/03_tukaram_full_body.png` → `docs/living_world/after/03_tukaram_full_body.png`
- **SHRUSHTI Full Body**: `docs/living_world/after/03_shrushti_full_body.png`
