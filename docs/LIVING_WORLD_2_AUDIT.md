# NEURON TITAN X — LIVING WORLD 2.0: Phase 1 Audit Report

Date: `2026-12-03`  
Branch: `titan-x`

## 1. Executive Summary
An inspection of the existing NEURON TITAN X Living World (`apps/desktop/src/components/world/*`, `apps/desktop/src/pages/LivingWorldPage.tsx`, `apps/desktop/src/pages/CompanyPage.tsx`, `backend/company/catalog.py`) confirms that the backend 120-employee registry, 12-department hierarchy, 11-floor metadata, voice scheduler, and skeletal retargeting/FSM controller (`CharacterBehaviourController`) are solid. However, the 3D presentation, character uniqueness, exterior architecture, visitor gameplay, camera system, and graphics settings require a full Living World 2.0 upgrade.

## 2. Prioritized Audit Findings

### P0 — Critical Gaps
1. **120 Employees Fall Back to 1 Character Appearance (`characterProfiles.ts`, `LivingWorldPage.tsx`)**:
   - `CHARACTER_PROFILES` only defines 11 legacy profiles (`ORION`..`HARSHAL`). All 120 `titan-emp-*` employees fall back to `CHARACTER_PROFILES.ORION` (`readyplayer.me.glb`) with identical face/hair/suit/proportions.
2. **No Corporate Headquarters Exterior (`LabEnvironment3D.tsx`)**:
   - Only an interior `68x68` room exists. There is no 11-story glass skyscraper exterior, no NEURON facade signage, no entrance canopy/sliding doors, no drop-off plaza/vehicles/landscaping/lighting/clouds, and no exterior-to-interior transition.
3. **No NEURON Visitor Mode**:
   - No third-person or first-person playable visitor character with WASD + Shift + Space + E + Mouse look, AABB collision against walls/desks/elevator, stair/elevator traversal, reception/CEO-meeting interaction, or read-only visitor permission boundaries.
4. **No Dedicated Living World View Settings UI**:
   - Only a 4-tier quality toggle (`low | medium | high | cinematic`) and a single ambient slider exist. Missing: `ultra` tier, anti-aliasing, shadow quality, AO, reflections, texture/LOD/draw-distance, Morning/Day/Evening/Night/Auto-Cycle, camera FOV/sensitivity/distance/smoothing, crowd density, FPS limit, adaptive quality, Apply/Cancel/Reset/Save.

### P1 — Architectural & Character Quality Gaps
5. **Character Rig & Asset Pipeline Diversity (`AgentCharacter3D.tsx`)**:
   - Only 9 `.glb` files exist (`Michelle.glb`, `Soldier.glb`, `Xbot.glb`, `readyplayer.me.glb`, and 5 employee GLBs). While skeletal retargeting (`animationRetarget.ts`) and procedural posture/facial morphs (`characterAnimator.ts`) work well, 120 employees need a deterministic **120-character appearance & anatomy pipeline** combining base rigged meshes with distinct non-uniform body builds, heights, sculpted hairstyles, facial/eye/jaw/brow morphs, clothing silhouettes, department gear, and accessories—while documenting honestly that base GLBs are shared rigged meshes augmented with procedural anatomy/accessories rather than 120 bespoke scanned photogrammetry meshes.
6. **Floor-Specific Interior Architecture (`LabEnvironment3D.tsx`)**:
   - All 11 floors currently share the same lab floor geometry except for a basic reception desk (Floor 0) and boardroom table (Floor 10). Needs distinct department room layouts, animated elevator doors/floor indicator, office lighting transitions, and workstation monitors.
7. **Game Camera System (`WorldCameraRig.tsx`)**:
   - Needs 6 dedicated game-grade camera modes: Exterior Building View, Interior Overview, Third-Person Visitor (collision-aware), First-Person Visitor, Character Camera (focus/close-up/workstation), and Cinematic Camera.

### P2 — UI & Apple Silicon M1 (8GB) Optimization
8. **Game-Style Living World Navigation (`LivingWorldPage.tsx`)**:
   - Replace the crowded top toolbar with a clean game-style mode & navigation bar (Building Exterior, Living Office, Visitor Mode, Company HQ, Employee Directory, Dept/Floor Explorer, Camera & Graphics Settings, Character Inspector).
9. **M1 8GB Performance Guardrails**:
   - Keep active-floor rendering (never load 120 high-detail characters at once), add distance LOD (`computeAnimationLodStride`), adaptive quality scaling, frustum culling, instanced exterior/interior props, and clean GPU disposal.

## 3. Preserved Invariants
- All 120 employee IDs (`titan-emp-001`..`titan-emp-120`), 12 departments, 11 floors, manager hierarchy, memory namespaces, voice profiles, and backend `/api/v1/company/*` endpoints remain 100% intact.
