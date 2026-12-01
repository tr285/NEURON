# NEURON — Phase 9.1 Engineering Report: The Living Digital Laboratory

**Developer:** Tukaram Gore  
**Project:** NEURON — The Second Brain  
**Target:** macOS Apple Silicon (M1, 8 GB RAM)  
**Repository:** `~/Projects/NEURON`

---

## 1. Architecture & Subsystems Implemented

1. **Database Migration & Backup**:
   - Backed up `data/neuron.db` to `data/neuron.db.bak.pre_phase9_1`.
   - Applied `database/migrations/009_phase9_1_digital_lab.sql`, adding 9 tables: `mac_sources`, `mac_activity_events`, `digital_twin_entities`, `digital_twin_relationships`, `workstation_sessions`, `agent_voice_events`, `mac_command_history`, `computer_control_sessions`, and `computer_action_audit`.
2. **Realistic 3D Digital Laboratory (`LabEnvironment3D.tsx`, `WorldDistricts3D.tsx`)**:
   - Full architectural research facility interior: tiled metallic floor, perimeter glass-partition walls, overhead ceiling lighting trusses, 4 North-wall server racks with status LEDs, 6-chair Collaboration Center meeting table, and dedicated agent workstations (desk, legs, ergonomic chair, keyboard, mouse, and clickable illuminated computer monitor synced with `WorkstationService`).
3. **Interactive 4-Level Mac Digital Twin Neural Graph (`backend/lab/digital_twin.py`, `NeuralCore3D.tsx`)**:
   - Progressive 4-level graph (`L1` Workspace Overview, `L2` Projects/Apps/Sources, `L3` Files/Agents/Tasks/Memories, `L4` Code Symbols & Relationships) backed by real provenance in `digital_twin_entities` and `digital_twin_relationships`.
   - Clickable 3D nodes open the Entity Detail Inspector (label, type, identifier, parent/child relationships).
4. **Opt-In Mac Digital Twin & Activity Monitor (`backend/lab/digital_twin.py`)**:
   - Explicit source authorization (`register_source`, `pause`, `revoke`) with `validate_project_path` boundary enforcement.
   - Opt-in monitoring state (`active` / `paused` / `stopped`) and safe read-only `/Applications` & `ps` metadata discovery.
5. **Voice Layer (`backend/lab/voice.py`)**:
   - Lightweight offline macOS `say` TTS integration with per-agent voices (`Daniel`, `Oliver`, `Alex`, `Samantha`, `Karen`, `Fred`), adjustable rate (`110–300 WPM`), per-agent mute, and honest status logging (`spoken` / `muted` / `queued` / `unavailable`).
   - Web Speech API Push-to-Talk microphone trigger in `MacTwinCommandPage.tsx` with visible listening indicator.
6. **Mac Command Center & GUI Computer Control (`backend/lab/command_center.py`, `backend/lab/computer_control.py`, `MacTwinCommandPage.tsx`)**:
   - Allowlisted 12-step command pipeline with sequential step execution (`next`, `skip`, `retry`, `approve`, `reject`, `cancel`) and approval gates for dangerous keywords (`delete`, `move`, `overwrite`, `install`, `script`, `shell`).
   - Opt-in GUI Computer Control checking macOS Accessibility via `osascript` (`System Events`), gated behind explicit enablement + `Stop Immediately` + `computer_action_audit`.

---

## 2. Verification & Measured Performance (Apple Silicon M1)

- **Backend Test Suite**: `.venv/bin/pytest -v` — **46 passed in 7.38s** (Phases 1–9.1, including `tests/test_phase9_1_digital_lab.py`).
- **Frontend Production Build**: `cd apps/desktop && npm run build` (`tsc && vite build`) — **0 errors** (`index-Dh-F6EQb.css` `28.72 kB`, `index-DZI9qREQ.js` `1,382.48 kB`).
- **Tauri / Rust Check**: `cd apps/desktop/src-tauri && cargo check` — **Finished `dev` profile in 0.62s** with 0 errors.
- **Live Frame Rate (`requestAnimationFrame` 1s sample)**: **60 FPS** (`61` frames) in `ULTRA` mode with full Digital Laboratory interior, 6 rigged digital human GLBs, and synced L3 Neural Graph.
- **Measured Process Resources (`ps`)**:
  - `uvicorn` backend (`PID 5370`): `16,496 KB` RSS (~16.1 MB), `0.1% CPU`, `0.2% MEM`.
  - Vite dev server (`npm exec vite` + `node`): `16,064 KB` RSS (~15.7 MB), `0.0% CPU`, `0.2% MEM`.

---

## 3. Known Limitations & Honest Scope

- **macOS Accessibility & Microphone Permissions**: `ComputerControlService.check_macos_accessibility()` checks live `osascript` `System Events` access; full OS-level Accessibility / Microphone permission prompts depend on the host macOS Privacy & Security grants for the running Terminal/Tauri app.
- **Visual Monitor & Graph Scope**: Workstation monitors illuminate and open live backend `WorkstationSession` data on click; high-density code symbol rendering is bounded by `max_level` (L1–L4) and `limit` (up to 250 nodes) to preserve 60 FPS on M1 8 GB RAM.
