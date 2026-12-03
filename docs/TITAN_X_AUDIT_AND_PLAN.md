# NEURON PROJECT TITAN X — Technical Audit, Architecture Map & Implementation Plan

**Repository**: `/Users/tukaramgore/Projects/NEURON`  
**Target Hardware**: Apple MacBook Air M1 (8GB Unified Memory)  
**Baseline State**: 15 SQLite migrations (`001`–`015`), 84 passing backend tests, AAA 3D Living World (`living-world-aaa` branch), Tauri 2 + React 18 + Vite + Three.js (`0.169.0`), FastAPI (`127.0.0.1:8765`).

---

## 1. Existing Architecture Audit (Milestone 1)

| Subsystem | Existing Implementation | Current Capacity / Findings | Reuse Strategy for TITAN X |
|---|---|---|---|
| **Desktop Shell** | `apps/desktop/src-tauri/` (`Cargo.toml`, `src/lib.rs`, `tauri.conf.json`) | Tauri 2 + bundled PyInstaller sidecar `neuron-backend-aarch64-apple-darwin` on `:8765`; CSP includes `'wasm-unsafe-eval'`. | Preserve Tauri shell & sidecar lifecycle untouched. |
| **Frontend UI** | `apps/desktop/src/App.tsx`, `Sidebar.tsx`, 20 pages (`OrganizationPage.tsx`, `LivingWorldPage.tsx`, `DirectorModePage.tsx`, etc.) | Sidebar has 20 sections; `OrganizationPage` manages 11 employees; `LivingWorldPage` renders 11 3D characters on a single floor. | Upgrade `LivingWorldPage` to 11-floor HQ (Ground + Floors 1–10) and add `CompanyPage` (Enterprise Dashboard & CEO Console). |
| **3D Engine & Characters** | `apps/desktop/src/components/world/` (`AgentCharacter3D.tsx`, `LabEnvironment3D.tsx`, `WorldDistricts3D.tsx`, `WorldCameraRig.tsx`, `characterController.ts`, `animationRetarget.ts`, `pbrTextures.ts`, `WorldPerfProbe.tsx`) | 60 FPS on Apple M1; rest-pose-aware retargeting; 13-state FSM; 13 actions; 19 postures; `InstancedMesh` batching; 9 GLBs (`readyplayer.me.glb`, `Michelle.glb`, `Soldier.glb`, `Xbot.glb`, 5 employee GLBs). | Reuse character controller, retargeting, PBR textures, and `WorldPerfProbe`; render **active floor + instanced/LOD** characters so 120 employees never overload 8GB M1 GPU. |
| **Organization & Agents** | `backend/organization/service.py` (11 members), `backend/world/simulation.py` (11 world agents, 15 locations), `backend/collective/` (`engine.py`, `planner.py`, `reasoning.py`, `memory.py`, `capabilities.py`, `workspace.py`) | `org_employees` has 11 seeded rows; `CollectiveIntelligenceEngine` has DAG planner (`ObjectivePlanner`) and `AgentMemoryService`. | Extend with **120 specialized AI employees** across **12 departments (10 each)** and **11 headquarters floors (Ground + F1–F10)** via reversible Migration `016_titan_x_company.sql`. |
| **Memory & Learning** | `backend/memory/service.py` (`MemoryEngine` FTS5 + versions/links/conflicts), `backend/collective/memory.py` (`AgentMemoryService`) | Supports individual & project memory with provenance & confidence. | Add **department memory**, **company knowledge base**, **lessons learned**, **skill improvement records**, and **8-stage self-learning pipeline** (`Observe→Record→Analyze→Evaluate→Validate→Store→Retrieve→Apply`) with approval gating. |
| **Voice Engine** | `backend/lab/voice.py` (`VoiceService`) | Offline macOS `say` CLI (`25` English voices available via `say -v "?"`) + Web Speech fallback, turn-taking queue, per-agent mute, captions, `agent_voice_events`. | Upgrade to **120 individual voice profiles** (mapped across the 25 real macOS `say` voices + distinct pitch/rate/style parameters — no false claims of 120 cloned human voices), **priority voice scheduler** (CEO > Meetings > Alerts > Requested), volume & interruption controls, and concurrency caps. |
| **AI Inference & Models** | `backend/cognitive/router.py`, `backend/cognitive/online_registry.py`, `backend/cognitive/engine.py` | Offline-first local cognitive engine + optional OpenRouter free-tier routing via Keychain. | Reuse `ModelRouter` with **shared model instances, lazy loading, concurrency semaphore, and task queue** so 120 profiles run safely in 8GB RAM. |
| **Auth, Isolation & Security** | `backend/auth/` (`service.py`, `isolation.py`), `backend/security/` (`autonomous.py`, `boundaries.py`, `keychain.py`, `secrets.py`) | `AuthService`, `UserProfileContext`, `AutonomousPermissionManager` (`LEVEL_1..4`), audit logs. | Enforce `user_id` scoping / isolation and `AutonomousPermissionManager` approval gates across all TITAN X tasks, self-learning updates, and CEO actions. |

---

## 2. Dependency Map

```text
DatabaseManager (SQLite WAL + Migrations 001..016)
  ├── AuthService & UserProfileContext (per-user isolation)
  ├── AutonomousPermissionManager (RBAC, tool allowlists, approvals, audit logs)
  ├── MemoryEngine + SelfLearningService (individual, dept, project, company KB, lessons)
  ├── VoiceService + PriorityVoiceScheduler (120 voice profiles, macOS `say`, captions)
  ├── ModelRouter + CognitiveEngine (local-first + optional online, concurrency-capped)
  ├── CompanyRegistryService (12 departments, 120 employees, manager hierarchy, 11 floors)
  ├── CompanyCommsService (dept rooms, project rooms, exec room, 1:1 manager, loop/token guards)
  └── CompanyOrchestrator (CEO decomposition -> dept/employee tasks -> validation -> deliverables)
        └── WorldSimulationEngine (syncs active floor, elevators, workstation state, 3D animations)
              └── FastAPI Routes (/api/v1/company/*) + WebSocket (/api/v1/events/ws)
                    └── React Desktop UI (CompanyPage Dashboard + 11-Floor 3D Living World)
```

---

## 3. Phased Implementation Plan (Milestones 2–13)

- **Milestone 2 & 3 (120-Employee Registry & Hierarchy)**: Migration `016_titan_x_company.sql`, `backend/company/catalog.py` (exact 12 departments × 10 roles = 120 employees, distinct skills, personalities, memory namespaces, floor assignments F1–F10, manager chain to CEO), `backend/company/registry.py`.
- **Milestone 4 & 5 (Task Orchestration & Internal Comms)**: `backend/company/orchestrator.py` (CEO decomposition, dependency DAG, priority queue, concurrency cap, retries, cancellation, deliverable verification, approval gates) + `backend/company/comms.py` (department/project/executive/1:1 channels, purpose & anti-loop guards, token/message budgets, CEO all-hands meetings).
- **Milestone 6 & 7 (Self-Learning & 120-Voice Scheduler)**: `backend/company/learning.py` (8-stage Observe→Apply pipeline, individual/dept/project/company memory, proposal approval gate, untrusted input rejection) + upgrade `backend/lab/voice.py` (120 voice profiles across 25 real macOS `say` voices + pitch/rate/style, priority queue, interrupt/clear, preview, volume, mute).
- **Milestone 8–11 (11-Floor Corporate HQ & 3D Sync)**: Upgrade `LabEnvironment3D.tsx`, `WorldDistricts3D.tsx`, `LivingWorldPage.tsx` with Floor Selector (`Ground` + `F1`–`F10`, Floor 10 Executive HQ default), working **elevators & staircases**, floor-specific department workspaces, **active-floor rendering + LOD** for all 120 employees (zero 8GB M1 slowdown), real-time task/voice/caption sync, and distinct non-cloned character styling.
- **Milestone 12 (Enterprise Company Dashboard & CEO Controls)**: Create `apps/desktop/src/pages/CompanyPage.tsx` with live 120-employee metrics, Employee & Department Directories, Agent Profile Inspector, CEO Objective Dispatcher, Approval Queue, Meeting & Audit Log Viewers, Voice Scheduler Panel, and Self-Learning Knowledge Inspector.
- **Milestone 13 (Testing, Perf, Security & E2E Verification)**: Comprehensive pytest suite (`tests/test_titan_x_company.py`), frontend TypeScript & Vite build, live Apple M1 GPU capture across Floor 10 + department floors, and final verification report.
