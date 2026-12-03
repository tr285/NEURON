# NEURON TITAN X — LIVING WORLD 2.1 Quality & Polish Report

Date: `2026-12-03`  
Branch: `titan-x`

## 1. Defects Discovered & Fixes Implemented

### Character Uniqueness & Executive Quality
- **Defect 1 — Military Asset & Locked Native Textures**: `Soldier.glb` was included in the corporate employee pool and `preserveNativeTextures` was enabled on `Soldier.glb` and `Michelle.glb`, preventing clothing/skin variation.
  - **Fix**: Removed `Soldier.glb` from corporate employee assignments in `apps/desktop/src/components/world/characterCatalog120.ts` (CSO `titan-emp-006` now uses `harshal.glb` with an `ops_vest` silhouette, `trimmed_fade` hair, `goatee`, and `sunglasses`), leaving 7 corporate humanoid base GLBs (`readyplayer.me.glb`, `tukaram.glb`, `vaishu.glb`, `yash.glb`, `shrushti.glb`, `Michelle.glb`, `harshal.glb`).
- **Defect 2 — Uniform Head Proportions, Double-Hair Clipping & Flat Silhouettes**: Characters sharing a base GLB had identical skull proportions and clothing silhouettes, and native GLB hair meshes were not hidden when attaching sculpted hairstyles.
  - **Fix**:
    - Added `headScale` (`[0.94..1.06]`), `clothingSilhouette` (`executive_suit`, `blazer`, `lab_coat`, `ops_vest`, `cardigan`, `standard`), and `facialHairStyle` (`none`, `goatee`, `full_beard`) in `characterProfiles.ts`, `characterCatalog120.ts`, and `AgentCharacter3D.tsx`.
    - Added `if (lowerName.includes("hair") && profile.hairStyle !== "none") mesh.visible = false;` in `AgentCharacter3D.tsx` to prevent native hair clipping with sculpted hairstyles.
    - Verified via `characterCatalog120.test.mjs`: **120 unique visual signatures** across 7 base GLBs, 10 hairstyles, and 6 clothing silhouettes.

### Building Exterior & 11-Floor Office Realism
- **Defect 3 — Plain Exterior Curtain Wall & Identical Department Floors**: Exterior glass lacked vertical mullions, and Floors 1–9 shared identical interior trim.
  - **Fix**:
    - Added vertical curtain-wall mullions on all 11 skyscraper stories in `BuildingExterior3D.tsx`.
    - Added per-floor color-coded architectural accent strips (`Floor 0`–`Floor 10`), glass department meeting partitions (`Floors 1–9`), Executive Boardroom conference chairs (`Floor 10`), and Ground Floor security turnstiles (`Floor 0`) in `LabEnvironment3D.tsx`.

### Visitor Gameplay & View Settings
- **Defect 4 — Missing Boardroom/Reception Desk Collisions & Disconnected Renderer Settings**: Visitor AABB collision did not block walking through Floor 10's boardroom table or Floor 0's reception desk, and `Canvas` DPR/shadows/fog/AA/indoor-brightness were not wired to `LivingWorldSettingsModal`.
  - **Fix**:
    - Added Floor 10 boardroom table and Floor 0 reception desk AABBs in `VisitorCharacter3D.tsx`.
    - Wired `viewSettings.quality` DPR, `viewSettings.shadowQuality` (`off | low | medium | high`), `viewSettings.antiAliasing`, `viewSettings.drawDistance`, `viewSettings.indoorBrightness`, `viewSettings.shadowIntensity`, and `viewSettings.showFps` directly into `<Canvas>`, `<fog>`, `<ambientLight>`, `<directionalLight>`, and `<WorldPerfProbe>` in `LivingWorldPage.tsx`.

## 2. Verification & Test Results
- **Living World Node Unit Tests** (`node --test apps/desktop/src/components/world/*.test.mjs`):
  - `4 passed, 0 failed` (`animationRetarget.test.mjs`, `characterCatalog120.test.mjs`, `characterController.test.mjs`, `characterIntelligence.test.mjs`).
- **Full Backend Regression** (`.venv/bin/pytest -q -k "not test_openrouter_live_verification_if_configured"`):
  - `88 passed, 1 deselected in 30.60s`.
- **Frontend & Tauri Build**:
  - `tsc && vite build` (`0` errors, `2579 modules transformed` in `5.43s`).
  - Built `NEURON.app` (`48.81 MiB`) and `NEURON_0.1.0_aarch64.dmg` (`43.02 MiB`).
- **Live Running App (`NEURON.app` on `http://127.0.0.1:8765`)**:
  - `GET /api/v1/health`: `healthy`, `schema_version: 16`, `offline_mode: true`
  - `GET /api/v1/company/dashboard`: `120` employees (`120` online, `120` idle), `12` departments, `11` floors
  - `GET /api/v1/company/floors/0`: `Ground Floor — Reception & Security Lobby`, `0` employees
  - `GET /api/v1/company/floors/10`: `Floor 10 — Executive Headquarters`, `10` employees

## 3. Remaining Limitations (Honest Assessment)
- **Automated Multi-Angle Screenshots & 120-Employee Contact Sheet**: Chrome DevTools MCP could not connect (`Could not find DevToolsActivePort`), so automated browser screenshots of every floor, exterior day/night, visitor 3rd/1st person, and the 120-employee contact sheet were not captured in this session.
- **Photorealism & Asset Pipeline**: The 120 employees use 7 shared rigged humanoid GLB base meshes augmented with procedural head/body proportions, skin/fabric PBR tints, 10 sculpted hairstyles, facial hair, clothing silhouettes, and accessories—rather than 120 bespoke photogrammetry-scanned meshes.
