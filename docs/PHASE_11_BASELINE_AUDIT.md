# NEURON Phase 11 — Baseline Character & Living World Audit

**Date:** 2026-12-02  
**Baseline Screenshot:** `docs/screenshots/baseline_living_world.png`

## 1. Existing Character & World Architecture

- **Frontend 3D Characters (`apps/desktop/src/components/world/AgentCharacter3D.tsx`):**
  - 11 characters (`ORION`, `ATLAS`, `NOVA`, `ECHO`, `SAGE`, `AEGIS`, `TUKARAM`, `YASH`, `VAISHU`, `SHRUSHTI`, `HARSHAL`) loaded from `.glb` rigs (`readyplayer.me.glb`, `Soldier.glb`, `tukaram.glb`, `yash.glb`, `vaishu.glb`, `shrushti.glb`, `harshal.glb`), animated via retargeted `Xbot.glb` Mixamo clips (`retargetClipForRig` in `animationRetarget.ts`).
- **Workstations & Chairs (`apps/desktop/src/components/world/WorldDistricts3D.tsx`):**
  - District desks at `z = -1.55`, keyboard at `[-0.1, 1.03, -1.32]`, mouse at `[0.38, 1.03, -1.32]`, ergonomic chair at `[0, 0.31, -0.78]`.
  - Collaboration room table with 6 conference chairs at radius `1.95`.
- **Backend Simulation (`backend/world/simulation.py`):**
  - Drives `WorldAgent` states (`Idle`, `Working`, `Researching`, `Reviewing`, `Communicating`, `Collaborating`, `Waiting`, `Completed`, `Failed`).

## 2. Identified Bugs & Deficiencies

1. **Sitting & Chair Alignment Bugs:**
   - Workstation chair is at `z = -0.78` while `AgentCharacter3D` targets `z = -0.82`.
   - `paused` mode mutates bone quaternions without guaranteeing a clean base pose reset when `mixer.setTime` doesn't dirty tracks, and `Soldier.glb` (`AEGIS`) never sits or aligns to a seated/standing console pose cleanly.
   - Collaboration room chairs (`WorldDistricts3D.tsx:107`) use `rotation={[0, -ang + Math.PI / 2, 0]}`, facing tangentially instead of toward the meeting table center.
   - Characters immediately drop `modelGroupRef.position.y = -0.34` on arrival even when `SPEAKING` to a nearby partner instead of sitting at a desk.
2. **Missing Anatomy & Articulation Constraints:**
   - No neck, spine, wrist, or ankle/foot ground-contact pose modulation, and no joint angle clamping.
3. **Zero Facial Intelligence:**
   - No eye blinking, eye/head tracking, eyebrow movement, lip synchronization, or emotion-driven morph targets (`mouthSmile`, `browInnerUp`, `jawOpen`, etc.).
4. **Limited Action Library & Role Profiles:**
   - Only basic `WALKING`, `WORKING_TYPING`, `READING`, `SPEAKING`, `IDLE_SITTING` overlays exist — missing `turn`, `sit`, `stand`, `use_mouse`, `think`, `write_notes`, `inspect_screen`, `discuss`, `point`, `present`, `collaborate`, `stretch`, `celebrate`, `rest`, `run`, role-specific profiles (`MANAGER`, `DEVELOPER`, `DATA ANALYST`, `RESEARCHER`, `DESIGNER`, `TESTER`), and Animation LOD.
