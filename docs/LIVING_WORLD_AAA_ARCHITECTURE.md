# NEURON — AAA 3D Living World Technical Architecture

**Branch**: `living-world-aaa`  
**Audit Report**: [LIVING_WORLD_AUDIT.md](file:///Users/tukaramgore/Projects/NEURON/docs/LIVING_WORLD_AUDIT.md)  
**Performance Report**: [LIVING_WORLD_PERFORMANCE_REPORT.md](file:///Users/tukaramgore/Projects/NEURON/docs/LIVING_WORLD_PERFORMANCE_REPORT.md)

---

## 1. Architecture Overview (All 10 Phases)

NEURON's Living World runs inside the React 18 + Three.js (`three 0.169.0`, `@react-three/fiber 8.18.0`, `@react-three/drei 9.122.0`) desktop viewport backed by FastAPI (`127.0.0.1:8765`), SQLite WAL (Migration `015_living_world_aaa.sql`), and live WebSocket events.

### Core Modules
1. **Character Redesign & Archetype Profiles** (`apps/desktop/src/components/world/characterProfiles.ts`):
   - Unique identities for all 11 members across distinct archetypes:
     - `ORION` (`main_assistant`), `ATLAS` (`research_agent`), `NOVA` (`coding_specialist`), `ECHO` (`creative_agent`), `SAGE` (`knowledge_specialist`), `AEGIS` (`security_monitor`), `TUKARAM` (`executive`), `YASH` (`operations`), `VAISHU` (`developer`), `SHRUSHTI` (`analyst`), `HARSHAL` (`recruiter`).
   - Non-uniform `proportionScale` variation (`0.94–1.03`), physically based skin & woven fabric materials, sculpted hairstyles (`slick_back`, `short_part`, `textured_crop`, `bob`, `swept_wave`), and role-distinct accessories (`earpiece`, `titanium_glasses`, `ar_glasses`, `round_glasses`, `sunglasses`, `lanyard`, `watch`, `security_rig`), preserving pre-baked native textures (`preserveNativeTextures`) on custom employees.
2. **Rest-Pose-Aware Skeleton Retargeting** (`apps/desktop/src/components/world/animationRetarget.ts`):
   - `normalizeBoneName` strips all `GLTFLoader`-sanitized Mixamo prefixes (`mixamorig`, `mixamorig:`, `mixamorig_`).
   - `captureRigRestFrames` captures root-relative local, parent-world, and limb-direction quaternions.
   - `retargetClipForRig` strips all `.position`, `.scale`, and root `Hips` tracks, converts keyframe deltas through source/target parent-world bases, and aligns T-pose arms onto A-pose rigs cleanly without torso interpenetration.
   - `applyCharacterSpaceRotation` applies character-space `+X/+Y/+Z` Euler increments safely across 180°-rolled ReadyPlayerMe legs and `-90° X` Mixamo Michelle hips.
3. **19-Animation Procedural Rig & Facial Intelligence** (`apps/desktop/src/components/world/characterAnimator.ts`):
   - Resets animated bones via `resetBonesToRest` prior to clip evaluation every frame.
   - Supports `idle`, `walk`, `run`, `turn`, `look_around`, `look_at`, `sit`, `stand_up`, `talk`, `listen`, `point`, `gesture`, `react`, `work`, `interact`, `follow`, `celebrate`, `think`, and `alert_error` with chest breathing, eye saccades, head tracking, clamped joint constraints (`JOINT_CONSTRAINTS`), and ARKit facial morph targets (`eyeBlinkLeft/Right`, `browInnerUp`, `browDownLeft/Right`, `mouthSmileLeft/Right`, `jawOpen`, `mouthFunnel`).
4. **Validated Character FSM & Action Controller** (`apps/desktop/src/components/world/characterController.ts`):
   - Enforces a 13-state finite-state machine (`IDLE`, `THINKING`, `WALKING`, `RUNNING`, `WORKING`, `TALKING`, `LISTENING`, `INTERACTING`, `FOLLOWING`, `WAITING`, `SLEEPING`, `ALERT`, `ERROR`).
   - Exposes all 13 validated action methods (`move_to`, `look_at`, `follow`, `stop`, `walk`, `run`, `interact`, `speak`, `listen`, `perform_task`, `change_animation`, `report_status`, `react`) with invalid-transition blocking, duplicate-task prevention, stuck-movement watchdog, and strict reconciliation against backend agent state (never faking `WORKING` when backend is `Idle`).
5. **Obstacle-Aware A* Navigation** (`apps/desktop/src/components/world/worldNavigation.ts`):
   - `buildWorldNavGrid` constructs a 2D occupancy grid blocking the Central Neural Core (`r=4.1`), workstation desks, collaboration conference table, and perimeter racks, smoothed via line-of-sight string pulling in `findWorldPath`.
6. **PBR Materials, Instanced Rendering & Atmospheric Lighting** (`pbrTextures.ts`, `LabEnvironment3D.tsx`, `WorldDistricts3D.tsx`, `NeuralCore3D.tsx`):
   - Cached procedural 512×512 PBR albedo/bump/roughness maps (`floor`, `wood`, `wall`, `metal`, `fabric`).
   - GPU `InstancedMesh` batches for 20 perimeter columns, 6 server racks, 24 status LED strips, 4 ceiling beams, 4 light diffusers, 6 planters/foliage clusters, and all Neural Core graph nodes (`1` draw call + `1` `LineSegments` draw call).
   - Shared geometries & materials across all 14 workstation districts and `±32m` shadow frustum with `<ContactShadows frames={1} />` and day/night lighting.
7. **Collision-Aware Camera System** (`apps/desktop/src/components/world/WorldCameraRig.tsx`):
   - Syncs `OrbitControls.target` smoothly (`controlsRef.current.update()`), clamps inside the 14.5m atrium ceiling (`y <= 13.6`), resolves desk/monitor/Neural Core AABBs, supports adjustable distance & FOV, and provides `overview`, `third_person`, `cinematic`, `character_focus`, `workstation`, `top_down`, `free`, and portrait views.
8. **Backend Integration & Permission Safety** (`database/migrations/015_living_world_aaa.sql`, `backend/world/simulation.py`, `backend/organization/service.py`, `backend/api/routes.py`):
   - Adds per-agent `is_paused`, 4 quality presets (`low`, `medium`, `high`, `cinematic`), `/world/agents/{id}/pause`, `/resume`, and `/command` (`move`, `return_home`, `interact`, `assign_task`) gated by `AutonomousPermissionManager` and paused-state `409` guards.
   - Fixes `hold_meeting()` so completed meetings return participants cleanly to `Idle` at their `home_location_id`.

---

## 2. Launching & Testing the Updated Living World

```bash
# 1. Run Frontend Living World unit tests
node apps/desktop/src/components/world/characterIntelligence.test.mjs
node apps/desktop/src/components/world/animationRetarget.test.mjs
node apps/desktop/src/components/world/characterController.test.mjs

# 2. Run Backend Living World & Full Regression tests
.venv/bin/pytest -q -k "not test_openrouter_live_verification_if_configured"

# 3. Launch Desktop App (or capture live GPU metrics)
open apps/desktop/src-tauri/target/release/bundle/macos/NEURON.app
```
