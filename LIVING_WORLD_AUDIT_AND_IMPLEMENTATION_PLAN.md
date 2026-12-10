# NEURON TITAN X Living World Complete Audit & Implementation Plan

**Audit Date:** 2026-12-06
**Repository:** /Users/tukaramgore/Projects/NEURON
**Active Branch:** titan-x (HEAD 8579330, synced with origin/titan-x)
**Working Tree Status:** Modified backend files, new migration 017, new test file

---

## 1. CAPABILITY MATRIX

| Feature Area | Status | Classification | Evidence |
|--------------|--------|----------------|----------|
| LivingWorldPage.tsx | WORKING | A | 150+ state vars, multiple modes, WebSocket |
| FuturisticHQ3D.tsx | WORKING | A | 11-floor HQ, atrium, waterfalls, elevators |
| NeuralCommandCenter3D.tsx | WORKING | A | 10 curved screens, dept nodes, exec ring |
| UnifiedVisitorController.tsx | WORKING | B | WASD+mouse, floor nav, no collision mesh |
| AgentCharacter3D.tsx + characterCatalog120.ts | WORKING | B | 120 unique profiles, animations not connected to backend |
| Floor Navigation | PARTIAL | B | Selector G+1-10, no interior exploration |
| Department Navigation | PARTIAL | C | Panels only, no 3D environments |
| Employee Interaction | PARTIAL | C | Profile panel only, no real state |
| Company Dashboard Integration | WORKING | A | Real API calls to /company/* |
| WebSocket Live Events | WORKING | A | createEventsWebSocket with reconnection |
| WorldCameraRig.tsx | WORKING | A | 16+ presets, smooth transitions |
| CinematicTourOverlay.tsx | WORKING | A | Multi-stop guided tour |
| LivingWorldSettingsModal.tsx | WORKING | A | Quality, lighting, crowd persistence |
| WorldPerfProbe.tsx | WORKING | A | FPS, draw calls, triangles |
| Real Backend Employee State | BROKEN | D | status field never updated by worker |
| Real Task Assignment | MISSING | E | No UI to assign tasks from Living World |
| Meeting System Integration | MISSING | E | No 3D meeting room visualization |
| Workflow/Task Visualization | MISSING | E | No 3D DAG representation |
| Executive HQ Mode Floor 10 | PARTIAL | C | Camera preset only, no interior |
| System Monitoring Mode | MISSING | E | No real backend health data |
| Dept 3D Environments | MISSING | E | Only 5 of 12 depts have tech labs |
| Memory Namespace Display | MISSING | E | Never shown in UI |
| Tools Allowlist Display | MISSING | E | Never shown in UI |
| Org Chart Visualization | MISSING | E | manager_id not in 3D |
| Visitor Mode Authorization | PARTIAL | B | Floor restriction only |

---

## 2. ARCHITECTURE MAP

LivingWorldPage.tsx (1500+ lines, 150+ state vars)
  3D Scenes: FuturisticHQ3D, NeuralCommandCenter3D, BuildingExterior3D, LabEnvironment3D, WorldDistricts3D
  Entities: AgentCharacter3D, VisitorCharacter3D, characterCatalog120, bodyProfiles, characterProfiles
  Controllers: UnifiedVisitorController, WorldCameraRig, characterController, characterIntelligence (UNUSED)
  Environment: hqGeometry, hqMaterials, hqLandscaping, hqOfficeFurnishing, hqTechLabs
  UI Overlays: BottomActivityDock, CinematicTourOverlay, LivingWorldSettingsModal, WorldPerfProbe
  Services: Company API, World API (legacy), Collective API, Lab API, Coding API
  Navigation: worldNavigation (UNUSED)

---

## 3. BROKEN / INCOMPLETE / MISSING FUNCTIONALITY

### 3.1 Critical Gaps (Must Fix)

| # | Issue | Impact | Root Cause |
|---|-------|--------|------------|
| 1 | Employee status never reflects real backend state | Users see fake idle for all 120 | AutonomousEmployeeWorker updates company_employees.status but Living World reads from legacy world_agents OR maps is_paused incorrectly |
| 2 | No floor interior exploration | Cannot walk into Floor 8 AI Lab | FuturisticHQ3D only shows exterior shells; HQOfficeFurnishing instances desks but no room boundaries |
| 3 | No department-specific 3D environments | 7 of 12 departments have no visual representation | Only F5, F6, F8, F9, F10 have HQTechLabs |
| 4 | Employee interaction is read-only | Cannot assign tasks, view memory namespace, see tools allowlist | Profile panel shows static data; no Assign Task button |
| 5 | Meeting system disconnected from 3D | Backend creates meetings but no 3D room, no attendee visualization | /company/meetings/all-hands creates messages only |
| 6 | Workflow/task DAG not visualized | Cannot see active pipelines in 3D | CompanyOrchestrator runs tasks but Living World only shows summary counts |
| 7 | Visitor mode lacks collision | Can walk through walls, floors, elevator shafts | UnifiedVisitorController only clamps X/Z bounds, no NavMesh collision |
| 8 | No executive floor interior Floor 10 | Floor 10 is just a camera preset | FuturisticHQ3D has exec_boardroom preset but no dedicated executive office geometry |

### 3.2 Architecture Problems

| # | Problem | Location | Recommendation |
|---|---------|----------|----------------|
| 1 | Single massive LivingWorldPage.tsx (1500+ lines) | LivingWorldPage.tsx | Split into mode-specific components, shared state context |
| 2 | Two disconnected agent systems | world_agents (6 legacy) vs company_employees (120 TITAN X) | Deprecate world_agents; unify on company_employees |
| 3 | Hardcoded employee-to-location mapping | LivingWorldPage.tsx:408-442 | Use actual workstation_id from backend |
| 4 | No shared world state management | Scattered useState across page | Implement WorldState context with registry integration |
| 5 | Duplicate 3D scenes for different modes | worldMode switches between HQ/Command/Office/Visitor | Single scene with mode-based visibility/camera changes |

### 3.3 Missing Backend APIs

| Endpoint | Purpose | Priority |
|----------|---------|----------|
| GET /company/floors/{floor}/rooms | Room-level layout for floor exploration | HIGH |
| GET /company/departments/{dept}/environment | Department-specific 3D config | HIGH |
| GET /company/employees/{id}/execution-state | Real-time task, status, progress | HIGH |
| GET /company/employees/{id}/memory-namespace | Authorized memory browser | MEDIUM |
| GET /company/meetings/active | Active meetings with 3D room data | MEDIUM |
| GET /company/workflows/active | Running DAGs with task status | MEDIUM |
| GET /company/system/health | Real backend health for monitoring mode | MEDIUM |
| WS /company/events | Company-scoped events (replaces world WS) | HIGH |

---

## 4. IMPLEMENTATION PLAN — Stage by Stage

### STAGE 0 — COMPLETE AUDIT (This Document)
Deliverables: Capability matrix, architecture map, broken-function list, missing API list, implementation plan

### STAGE 1 — SHARED WORLD FOUNDATION (Week 1-2)

#### 1.1 Create Shared World State Context
**Files to Create:**
- apps/desktop/src/components/world/core/WorldStateContext.tsx
- apps/desktop/src/components/world/core/WorldRegistry.ts
- apps/desktop/src/components/world/core/WorldEventBus.ts
- apps/desktop/src/components/world/core/WorldNavigation.ts
- apps/desktop/src/components/world/core/WorldPermissions.ts

#### 1.2 Refactor LivingWorldPage.tsx
**Files to Modify:**
- LivingWorldPage.tsx to split into:
  - LivingWorldPage.tsx (thin orchestrator, ~200 lines)
  - LivingWorldViewport.tsx (3D canvas + scene)
  - LivingWorldToolbar.tsx (top control bar)
  - LivingWorldSidePanel.tsx (collapsible intelligence panel)
  - modes/OverviewMode.tsx, FloorMode.tsx, DepartmentMode.tsx, EmployeeMode.tsx, CommandCenterMode.tsx, ExecutiveMode.tsx, VisitorMode.tsx, MeetingMode.tsx, WorkflowMode.tsx, MonitoringMode.tsx

#### 1.3 Unify Agent Systems
**Backend:** Deprecate world_agents table, update fetchWorldState() to return company_employees data
**Frontend:** Update LivingWorldPage.tsx to use CompanyEmployee type everywhere, remove hqWorldAgents mapping logic

#### 1.4 Real Employee State Synchronization
**Backend:** Ensure AutonomousEmployeeWorker updates status field with real values: idle, working, thinking, communicating, waiting_approval, blocked, paused, failed
**Frontend:** Poll /company/dashboard every 10s and update 3D entities

### STAGE 2 — HEADQUARTERS & FLOOR SYSTEM (Week 2-3)

#### 2.1 Floor Interior Exploration
**Files to Create:**
- apps/desktop/src/components/world/scene/FloorInterior3D.tsx
- apps/desktop/src/components/world/scene/Room3D.tsx
- apps/desktop/src/components/world/scene/ElevatorShaft3D.tsx
**Files to Modify:**
- FuturisticHQ3D.tsx add onEnterFloor handler
- hqGeometry.ts add room definitions per floor
- hqOfficeFurnishing.tsx make workstation positions match actual workstation_id

#### 2.2 Floor Navigation Mesh
**Files to Create:**
- apps/desktop/src/components/world/navigation/FloorNavMesh.ts
- apps/desktop/src/components/world/navigation/VisitorCollision.ts

#### 2.3 Department-Specific Environments (All 12)
**Files to Create:**
- apps/desktop/src/components/world/environments/DeptEngineering3D.tsx
- apps/desktop/src/components/world/environments/DeptAIResearch3D.tsx
- apps/desktop/src/components/world/environments/DeptData3D.tsx
- apps/desktop/src/components/world/environments/DeptSecurity3D.tsx
- apps/desktop/src/components/world/environments/DeptQA3D.tsx
- apps/desktop/src/components/world/environments/DeptProductDesign3D.tsx
- apps/desktop/src/components/world/environments/DeptMarketing3D.tsx
- apps/desktop/src/components/world/environments/DeptSales3D.tsx
- apps/desktop/src/components/world/environments/DeptFinance3D.tsx
- apps/desktop/src/components/world/environments/DeptHRSupport3D.tsx
- apps/desktop/src/components/world/environments/DeptOperations3D.tsx
- apps/desktop/src/components/world/environments/DeptExecutive3D.tsx

### STAGE 3 — DEPARTMENTS & EMPLOYEES (Week 3-4)

#### 3.1 Department Mode Implementation
**Files to Create:**
- apps/desktop/src/components/world/modes/DepartmentMode.tsx
- apps/desktop/src/components/world/ui/DepartmentPanel.tsx
  - Manager card, Employee grid (10), Active tasks, Completed tasks, Performance metrics, Communication channel link

#### 3.2 Employee Interaction Mode
**Files to Create:**
- apps/desktop/src/components/world/modes/EmployeeMode.tsx
- apps/desktop/src/components/world/ui/EmployeeProfilePanel.tsx
  - Identity (ID, name, role, department, floor)
  - Reporting relationship (manager + direct reports)
  - Skills & responsibilities
  - Tools allowlist (from backend)
  - Memory namespace (authorized view only)
  - Current assignment (task link)
  - Execution history (recent tasks)
  - Voice profile
  - Actions: Assign Task, Pause/Resume, View Memory, Communicate

**Backend API Needed:**
- GET /company/employees/{id}/execution-state
- GET /company/employees/{id}/memory-namespace

#### 3.3 Real Employee Presence System
**Files to Modify:**
- HQOfficeFurnishing.tsx connect employee mesh to real status field
- AgentCharacter3D.tsx animation state driven by status: working=typing, thinking=idle pose, communicating=speaking, waiting_approval=waiting, blocked=blocked indicator, failed=error, idle=breathing

### STAGE 4 — OPERATIONAL MODES (Week 4-5)

#### 4.1 Command Center Mode (Enhanced)
**Files to Modify:**
- NeuralCommandCenter3D.tsx add real-time data binding:
  - Active executions panel (from /company/workflows/active)
  - Task queue visualization
  - Department status rings (real active_count)
  - Employee availability ring
  - Approval gates with task links
  - Model/provider status (from /ai/providers/status)

#### 4.2 Executive Headquarters Mode (Floor 10)
**Files to Create:**
- apps/desktop/src/components/world/modes/ExecutiveMode.tsx
- apps/desktop/src/components/world/environments/ExecutiveFloor3D.tsx
- apps/desktop/src/components/world/ui/ExecutiveDashboard.tsx

#### 4.3 Meeting Mode
**Files to Create:**
- apps/desktop/src/components/world/modes/MeetingMode.tsx
- apps/desktop/src/components/world/environments/MeetingRoom3D.tsx
- apps/desktop/src/components/world/ui/MeetingPanel.tsx
**Backend:** Add GET /company/meetings/active

#### 4.4 Workflow/Task Mode
**Files to Create:**
- apps/desktop/src/components/world/modes/WorkflowMode.tsx
- apps/desktop/src/components/world/ui/WorkflowVisualization.tsx (DAG viz)
**Backend:** Add GET /company/workflows/active

#### 4.5 System Monitoring Mode
**Files to Create:**
- apps/desktop/src/components/world/modes/MonitoringMode.tsx
- apps/desktop/src/components/world/ui/SystemHealthPanel.tsx
  - FastAPI status, SQLite WAL, AI providers, Models, WebSocket, Resources, Errors

### STAGE 5 — VISITOR EXPERIENCE (Week 5-6)

#### 5.1 Enhanced Visitor Controller
**Files to Modify:**
- UnifiedVisitorController.tsx add:
  - NavMesh-based collision (integrate FloorNavMesh)
  - Stair navigation (detect stair proximity, auto-transition floors)
  - Door interaction (approach door prompt transition)
  - Smooth floor transitions via elevator animation
  - Authorization-aware interaction prompts

#### 5.2 Visitor Authorization
**Files to Modify:**
- UnifiedVisitorController.tsx filter interactables by auth:
  - Hide executive floor interactables for non-admin
  - Hide memory/credential interactables entirely
  - Show Access Denied for restricted areas

#### 5.3 Visitor Customization Persistence
Already Working: visitorAppearance in localStorage verify persistence across sessions

### STAGE 6 — DESIGN & PERFORMANCE (Week 6-7)

#### 6.1 Design Token Unification
**Files to Modify:**
- index.css define V7 design tokens (#080B12, #101722, #48DDF5, #3987FF, Space Grotesk + Inter)
- Update all world components to use tokens instead of hardcoded colors
- Standardize panel styling, button variants, typography

#### 6.2 Performance Optimization
**Measurements to Take:**
- Initial load time (target < 3s)
- Scene memory (target < 500MB on M1 8GB)
- Frame rate (target 60fps on M1)
- Draw calls (target < 100)
- Triangle count (target < 500k)

**Optimizations to Implement:**
- Lazy-load department environments (only when floor entered)
- Dispose Three.js resources on mode switch (already in useEffect cleanup)
- Reduce useFrame frequency for non-critical animations
- Instance all repeated geometry (already done for mullions, stairs, trees, chairs)
- Compress textures (use .ktx2 or resize)

#### 6.3 Accessibility
- Keyboard navigation for all toolbar controls
- Screen reader labels for 3D entities (use Html with ARIA)
- Reduced motion support (already partially implemented)
- Color contrast compliance

### STAGE 7 — TESTING & RELEASE CANDIDATE (Week 7-8)

#### 7.1 Test Suite Creation
**Files to Create:**
- tests/test_living_world_functional.py
  - All 11 floors selectable, 12 departments explorable, employee search, profile selection, mode switching, camera controls, visitor navigation, search/filters, API errors
- tests/test_living_world_data_integrity.py
  - Employee count 120, department count 12, floor assignments match, employee states match runtime, unauthorized data hidden
- tests/test_living_world_3d.py (Playwright + WebGL)
  - Main scene loads, all modes render, no WebGL errors, no memory leaks, no broken transitions, resources disposed

#### 7.2 Regression Testing
- Run full backend pytest suite (95+ tests)
- Run frontend tsc && vite build (0 TS errors)
- Run 3D world unit tests (4/4 passed)
- Verify macOS Tauri bundle builds

#### 7.3 Performance Benchmarking
- Measure and document: cold start load time, scene memory at idle, frame rate visitor mode, frame rate command center, memory after 10 mode switches, draw calls per mode

---

## 5. BACKEND INTEGRATION REQUIREMENTS

### 5.1 New API Endpoints Needed

| Endpoint | Method | Response | Auth Required |
|----------|--------|----------|---------------|
| /company/floors/{floor}/rooms | GET | { rooms: Room[] } | Yes |
| /company/departments/{dept}/environment | GET | { config: DeptEnvironmentConfig } | Yes |
| /company/employees/{id}/execution-state | GET | { status, current_task, progress, tool_calls, latency } | Yes |
| /company/employees/{id}/memory-namespace | GET | { memories: Memory[] } | Yes (owner/admin) |
| /company/meetings/active | GET | { meetings: Meeting3D[] } | Yes |
| /company/workflows/active | GET | { dags: WorkflowDAG[] } | Yes |
| /company/system/health | GET | { backend, db, providers, models, ws } | Yes |
| /company/events/ws | WS | Company-scoped events | Yes |

### 5.2 Backend Implementation Notes
- All new endpoints must follow existing patterns in company_routes.py
- Use existing CompanyRegistryService, CompanyOrchestrator, MemoryEngine
- Preserve user_scope isolation
- Add to database/migrations/018_living_world_extensions.sql if schema changes needed
- Add tests in tests/test_v7_phase2_living_world.py

---

## 6. FILES TO MODIFY / CREATE — SUMMARY

### New Files (~50)


### Modified Files (~15)




### Modified Files (~15)


---

## 7. KNOWN RISKS & MITIGATIONS

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Performance on M1 8GB | High | High | Lazy loading, dispose resources, reduce draw calls, measure at each stage |
| Backend API changes break frontend | Medium | High | Integration tests, TypeScript types from OpenAPI spec |
| Three.js resource leaks | Medium | High | Strict useEffect cleanup, WorldPerfProbe monitoring |
| Authentication complexity in visitor mode | Medium | Medium | Reuse existing AuthService, test with multiple users |
| Migration 018 schema conflicts | Low | High | Idempotent migration, test on fresh + migrated DB |
| WebGL context loss in Tauri | Low | Medium | Error boundary, WebGL fallback view (already exists) |
| Animation state desync | Medium | Medium | Single source of truth in WorldStateContext, sync on poll |

---

## 8. SUCCESS CRITERIA (Definition of Done)

### Stage 1 Complete When:
- [ ] LivingWorldPage.tsx < 300 lines
- [ ] 10 mode components exist and switch without remount
- [ ] Single WorldStateContext provides all company data
- [ ] Legacy world_agents deprecated, all 120 employees from company_employees
- [ ] Employee 3D status reflects real backend status field

### Stage 2 Complete When:
- [ ] Double-click floor enters floor interior with rooms
- [ ] All 11 floors have room-level geometry
- [ ] Visitor mode collision works (walls, floors, elevators)
- [ ] All 12 departments have unique 3D environments

### Stage 3 Complete When:
- [ ] Department mode shows manager, 10 employees, tasks, metrics
- [ ] Employee profile shows tools allowlist, memory namespace (auth), execution state
- [ ] Employee animations driven by real status

### Stage 4 Complete When:
- [ ] Command Center shows live executions, queue, approvals
- [ ] Executive Floor 10 has dedicated interior
- [ ] Meeting mode shows real meetings in 3D rooms
- [ ] Workflow mode shows DAG with task status
- [ ] Monitoring mode shows real system health

### Stage 5 Complete When:
- [ ] Visitor can walk all floors, use stairs, enter rooms
- [ ] Authorization respected (no executive access for visitors)

### Stage 6 Complete When:
- [ ] Design tokens unified across all components
- [ ] Performance targets met on M1 8GB
- [ ] Accessibility audit passes

### Stage 7 Complete When:
- [ ] All functional tests pass
- [ ] All data integrity tests pass
- [ ] All 3D tests pass
- [ ] Full regression suite passes (95+ backend, 0 TS errors, 4/4 3D tests)
- [ ] Tauri build succeeds

---

## 9. NEXT STEPS

1. **Immediate:** Begin Stage 1 — Create WorldStateContext and split LivingWorldPage.tsx
2. **Parallel:** Design new backend API endpoints (can be done by backend agent)
3. **Week 2:** Start Stage 2 floor interior system
4. **Continuous:** Run regression tests after each stage

---

**Report Generated By:** Cline (Living World Engineering Owner)
**Branch:** titan-x
**Commit:** 8579330 (docs: add NEURON V7 master audit and roadmap)
