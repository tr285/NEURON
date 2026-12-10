# NEURON TITAN X — Living World Complete Architecture Audit

**Audit Date:** 2026-12-07  
**Repository:** /Users/tukaramgore/Projects/NEURON  
**Active Branch:** titan-x (HEAD 5c224a0)  
**Services Running:** Backend (uvicorn :8765), Frontend (Vite :1420)

---

## 1. CURRENT 3D ENGINE & RENDERING ARCHITECTURE

### Framework Stack
- **React 18** + **TypeScript** (strict mode)
- **@react-three/fiber** (R3F) — React renderer for Three.js
- **@react-three/drei** — R3F helpers (Html, OrbitControls, useGLTF, etc.)
- **Three.js r158+** — Core 3D engine (WebGL2)
- **Vite** — Dev server & production bundler
- **Tauri 2** — Desktop app wrapper (Rust backend + WebView)

### Rendering Pipeline
- **Canvas** with shadows enabled (configurable per quality tier)
- **DPR handling**: Mobile=[1,1], Low=[1,1], Medium/High=[1,2], Cinematic=[1,2]
- **Quality tiers**: `low` | `medium` | `high` | `cinematic` (mapped from settings: low/medium/high/ultra)
- **Shadow maps**: 1024² (medium) → 2048² (high/ultra)
- **Post-processing**: None currently (raw Three.js materials)
- **Fog**: None (depth-based atmospheric via sky dome gradient)

### Scene Graph Architecture
```
Canvas
├── ArchitecturalSkyDome (procedural CanvasTexture gradient)
├── DirectionalLight (sun) + PointLights (atrium accent)
├── FuturisticHQ3D (main 11-floor building group)
│   ├── 11 Floor Slabs (ExtrudeGeometry, 0.24m thin, instanced mullions)
│   ├── Central Spire + Waterfalls + Gold Rings
│   ├── Atrium Pool + Fountain + Stepping Stones
│   ├── Dual Glass Elevators (animated)
│   ├── 5 Tech Labs (F5 Ops, F6 Innovation, F7 Data, F8 AI, F9 Robotics, F10 Boardroom)
│   ├── HQTechLabs (specialized environments)
│   ├── HQLandscaping (instanced trees, benches, planters)
│   ├── HQOfficeFurnishing (instanced workstations, monitors, chairs, conference rooms, credenzas)
│   └── HQHumanWorkforce3D (120 employees: rigged GLB tier + distant cohort tier)
├── NeuralCommandCenter3D (10 curved screens, dept nodes, exec ring)
├── UnifiedVisitorController (first-person WASD + mouse)
├── WorldCameraRig (16+ presets, smooth transitions)
├── CinematicTourOverlay (guided tour stops)
├── WorldPerfProbe (FPS, draw calls, tris, heap)
└── BottomActivityDock (live event stream)
```

### Performance Characteristics (Measured)
| Metric | Overview | Floor | Command Center |
|--------|----------|-------|----------------|
| FPS | 60 | 60 | 60.2 |
| Draw Calls | 470 | 389 | 76 |
| Triangles | 705,786 | 418,746 | 7,730 |
| Geometries | 372 | 367 | 178 |
| Textures | 196 | 288 | 558 |
| JS Heap | 114 MB | 145 MB | 156 MB |
| Skinned Meshes | 99 | 102 | 0 |

---

## 2. EXISTING BUILDING MODEL & FLOOR HIERARCHY

### 11 Floors (0–10) — From `backend/company/catalog.py` & `hqGeometry.ts`

| Floor | Name | Department | Accent | Rooms |
|-------|------|------------|--------|-------|
| 10 | Executive Headquarters | dept-executive | #f59e0b | CEO Office, Boardroom, Command Centre, Monitoring Wall, CTO/COO Offices, Strategy Room, Visitor Lounge, Collaboration Space |
| 9 | Engineering & DevOps | dept-engineering | #34d399 | Dev Workstations, Programming Stations, Architecture Workspace, DevOps Control, Build Displays, Collab Room |
| 8 | AI Research & Development | dept-ai-research | #38bdf8 | AI Lab, Model Evaluation, Experimentation, ML Workstations, Research Collab |
| 7 | Data Engineering | dept-data | #a78bfa | Data Arch Workspace, DB Monitoring, ETL Stations, Analytics Room, Viz Displays |
| 6 | Cybersecurity | dept-security | #fbbf24 | SOC, Threat Wall, Analyst Stations, Incident Response, Access Control |
| 5 | Product & Design | dept-product-design | #f472b6 | Design Studio, UI/UX Workspace, 3D Studio, Character Modelling, Animation Review |
| 4 | Quality Assurance | dept-qa | #2dd4bf | Testing Lab, Auto Dashboards, Device Testing, Perf Testing, Release Validation |
| 3 | Marketing & Sales | dept-marketing | #fb7185 | Creative Studio, Social Media, Sales Offices, Client Presentation, BD Workspace |
| 2 | Finance & Administration | dept-finance | #60a5fa | Finance Dept, Budget Office, Accounting, Admin, Procurement |
| 1 | HR & Customer Support | dept-hr-support | #22d3ee | Recruitment, Training, Support Centre, KB Workspace, Collab Area |
| 0 | Ground Floor Lobby | (none) | #94a3b8 | Reception, Security, Visitor Waiting, Atrium, Lobby Meetings |

### Floor Geometry (`hqGeometry.ts`)
- **Floor height**: 4.4m
- **Slab thickness**: 0.24m (ExtrudeGeometry, curveSegments=16)
- **Organic non-cylindrical wings**: Bezier curves with per-floor cantilever variation
- **Atrium void**: Central canyon (|x| < 10.3, z > -5.5) on Floors 1–9
- **Skybridges**: Floors 2, 5, 8 (diagonal, with hanging greenery)
- **Executive Floor 10**: Smaller skylight void, solid south pavilion boardroom
- **Instanced mullions**: 16 vertical fins → 1 draw call
- **Instanced stairs**: 12 steps → 1 draw call

---

## 3. CURRENT LIVING WORLD COMPONENTS

### Core Components (`apps/desktop/src/components/world/`)

| Component | Lines | Purpose |
|-----------|-------|---------|
| `LivingWorldPage.tsx` | ~2000 | Main page orchestrator, 150+ state vars, 10 modes |
| `FuturisticHQ3D.tsx` | 748 | 11-floor HQ exterior + interior + tech labs |
| `NeuralCommandCenter3D.tsx` | 466 | 10 curved screens, dept nodes, exec ring |
| `HQHumanWorkforce3D.tsx` | 910 | 120 employees (rigged GLB + distant cohort) |
| `AgentCharacter3D.tsx` | 1065 | Individual rigged human with animation retargeting |
| `UnifiedVisitorController.tsx` | 202 | First-person WASD + mouse navigation |
| `HQOfficeFurnishing.tsx` | 412 | Instanced workstations, monitors, chairs, conference rooms |
| `HQTechLabs.tsx` | 298 | 5 specialized lab environments |
| `WorldCameraRig.tsx` | ~300 | 16+ camera presets, smooth transitions |
| `CinematicTourOverlay.tsx` | ~200 | Guided tour with 15 stops |
| `WorldPerfProbe.tsx` | ~100 | Real-time performance HUD |
| `characterCatalog120.ts` | 492 | 120 unique profiles (body, hair, clothing, voice) |
| `hqGeometry.ts` | 168 | Floor geometry generation + workstation positioning |
| `hqFloorNavigation.ts` | 238 | Collision, pathfinding, meeting seats, lounge waypoints |
| `characterAnimator.ts` | ~300 | Procedural posture, facial morphs, bone retargeting |
| `characterController.ts` | ~200 | AI behavior state machine |
| `WorldStateContext.tsx` | 476 | Shared React context (reducer + WebSocket) |

### 10 Living World Modes
| Mode | Description | Camera Preset |
|------|-------------|---------------|
| `overview` | Full HQ exterior, atrium view | `three_quarter` |
| `floor` | Floor interior, department view | `upper_floor` / `atrium` |
| `department` | Department panel + 10 employees | `upper_floor` |
| `employee` | Employee focus, profile, task | `employee` |
| `command-center` | 10-screen neural command center | `overview` |
| `executive` | Floor 10 executive HQ | `exec_boardroom` |
| `visitor` | First-person ground-up exploration | `third_person_visitor` |
| `meeting` | Active meeting room view | `upper_floor` / `exec_boardroom` |
| `workflow` | Project DAG + task status | `three_quarter` |
| `monitoring` | System health + perf HUD | `ops_center` |

---

## 4. 120 AI EMPLOYEES & 12 DEPARTMENTS

### Employee Data Model (`CompanyEmployee` from `api.ts`)
```typescript
interface CompanyEmployee {
  id: string;                    // "titan-emp-001" .. "titan-emp-120"
  employee_code: string;         // "NX-001" .. "NX-120"
  name: string;                  // "ORION (CEO)" / generated names
  role: string;                  // Department-specific role
  department_id: string;         // 12 dept IDs
  department_name: string;       // Human-readable
  manager_id: string | null;     // Org hierarchy
  floor_number: number;          // 0–10
  workstation_id: string;        // "ws-f{fl:02d}-{dept+1:02d}-{idx+1:02d}"
  status: string;                // idle | working | thinking | communicating | waiting_approval | blocked | failed | paused
  current_task_id: string | null;
  tasks_completed: number;
  tasks_failed: number;
  performance_score: number;
  is_paused: number;             // 0 | 1
  skills: string[];
  tools_allowlist: string[];
  appearance: Record<string, unknown>;
  voice_profile: { voice_name, speaking_rate_wpm, style };
  character_asset: string;       // GLB path
  memory_namespace: string;
  system_prompt: string;
  personality: string;
}
```

### Character Visual Pipeline (`characterCatalog120.ts`)
- **16 Body Profiles**: 7 masc + 7 fem + 5 andro → explicit assignment per employee
- **7 GLB Assets**: readyplayer.me, tukaram, yash, harshal, vaishu, shrushti, Soldier
- **6 Hair Styles**, **6 Hair Colors**, **14 Skin Tints**, **11 Accessories**
- **Department Visual Themes**: 12 dept color palettes + clothing silhouettes
- **25 Real macOS `say` Voices** + 8 Voice Styles + per-employee pitch/rate
- **Executive Overrides**: CEO, CTO, COO, CFO, CIO, CSO, CPO, CMO, CRO, Strategy Analyst

### Department Assignments (10 employees each)
| Dept | Floor | Roles (10) |
|------|-------|------------|
| dept-executive | 10 | CEO, CTO, COO, CFO, CIO, CSO, CPO, CMO, CRO, Exec Strategy Analyst |
| dept-engineering | 9 | Architect, Frontend, Backend, Full Stack, API, Mobile, Desktop, DevOps, Cloud, Integration |
| dept-ai-research | 8 | AI Lead, ML Eng, DL Eng, NLP Eng, CV Eng, Research Analyst, Experiment Eng, Model Eval, Innovation, Tech Writer |
| dept-data | 7 | Data Lead, Data Architect, SQL Eng, Python Eng, ETL Dev, Spark Eng, Databricks Eng, Quality Eng, Analytics Eng, DBA |
| dept-product-design | 5 | PM, Product Analyst, UX Researcher, UI Designer, UX Designer, 3D Artist, Character Designer, Animation Designer, Graphics Eng, Design System Eng |
| dept-security | 6 | Security Mgr, AppSec Eng, Auditor, Vuln Analyst, Threat Intel, Network Sec, IAM Eng, Privacy Eng, Incident Response, Compliance |
| dept-qa | 4 | QA Mgr, Manual, Automation, API, Performance, UI, Integration, Regression, Security, Release Validation |
| dept-operations | 9 | Ops Mgr, Infra Monitor, SRE, Deployment Coord, Build Eng, Automation Eng, Resource Mgr, Process Analyst, Incident Coord, Tech Support |
| dept-marketing | 3 | Marketing Dir, SEO, Content Strategist, Social Media, Copywriter, Video Planner, Ad Analyst, Brand Mgr, Market Researcher, Growth Strategist |
| dept-sales | 3 | Sales Dir, BD Mgr, Lead Researcher, Sales Analyst, CRM Specialist, Partnership Mgr, Market Analyst, Proposal Writer, Revenue Analyst, CRM Mgr |
| dept-finance | 2 | Finance Mgr, Financial Analyst, Budget Analyst, Cost Controller, Accounting Asst, Procurement Analyst, Resource Planner, Documentation Spec, Contract Analyst, Admin Coord |
| dept-hr-support | 1 | HR Mgr, Recruitment, Training Coord, Workforce Planner, Employee Exp, Support Mgr, Support Agent, Helpdesk Agent, Feedback Analyst, KB Specialist |

---

## 5. EMPLOYEE STATUS & ACTIVITY MANAGEMENT

### Backend Status Values (from `registry.py` dashboard query)
```sql
status IN ('working','thinking','communicating') → active
status = 'idle' AND is_paused = 0 → idle
status IN ('waiting_approval','blocked','paused') OR is_paused = 1 → blocked
status = 'failed' → failed
```

### Frontend Visual State Mapping (`HQHumanWorkforce3D.tsx` + `AgentCharacter3D.tsx`)
| Backend Status | Visual Activity Mode | Animation | Badge |
|----------------|---------------------|-----------|-------|
| `working` / `running` / `executing` | `working` | `work` (typing) | "LIVE WORKING" (cyan) |
| `communicating` / `collaborating` | `meeting` | `talk` / `listen` | "IN MEETING" |
| `waiting_approval` / `blocked` | `waiting_approval` | `gesture` | "APPROVAL NEEDED" (amber) |
| `failed` | `failed` | `alert_error` (headshake) | Red ring |
| `paused` / `is_paused=1` | `paused` | Frozen idle | Gray ring |
| `idle` (seated) | `idle_seated` | `idle` + procedural breathe | Emerald ring |
| `idle` (lounge) | `idle_lounge` | Periodic patrol to lounge | Emerald ring |

### Real-time Sync
- **WebSocket**: `/api/v1/events/ws?after_seq=N` → `company_task_started`, `company_task_completed`, `company_meeting_started`, `company_meeting_ended`, `company_employee_status`
- **Polling**: `loadCompanyData()` refreshes dashboard, employees, floors on events
- **Local State**: `WorldStateContext` reducer holds 120 employees, 12 depts, 11 floors

---

## 6. EXISTING BACKEND APIs & EVENT STREAMING

### Company API (`/api/v1/company/*`)

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/dashboard` | GET | Full metrics: employees (120), projects, tasks, messages, learning, 11 floors, 12 depts |
| `/floors` | GET | List 11 floors with employee counts |
| `/floors/{n}` | GET | Floor detail + 10 employees |
| `/departments` | GET | 12 depts with active/failed/completed stats |
| `/employees` | GET | Filterable list (dept, floor, status, search, limit) |
| `/employees/{id}` | GET | Full profile + direct reports |
| `/employees/{id}/pause` | POST | Set `is_paused=1`, status=paused |
| `/employees/{id}/resume` | POST | Set `is_paused=0`, status=idle |
| `/employees/{id}/assign` | POST | Direct task assignment → creates project+task, executes |
| `/org-chart` | GET | CEO + depts + hierarchy |
| `/projects` | GET | List company projects |
| `/projects/{id}` | GET | Project + tasks with assignee names |
| `/tasks/{id}/approve` | POST | Approve waiting_approval task |
| `/tasks/{id}/cancel` | POST | Cancel queued/running task |
| `/channels` | GET | Executive, All-Hands, 12 dept channels |
| `/messages` | GET | Channel messages with sender info |
| `/messages` | POST | Post message (budget/loop guards) |
| `/meetings/all-hands` | POST | CEO all-hands → 12 dept head reports |
| `/meetings/active` | GET | Active meetings with participants |
| `/meetings` | POST | Convene dept meeting (8 participants) |
| `/meetings/{id}/end` | POST | End meeting → release participants to idle |
| `/learning` | GET/POST/PUT/DELETE | 8-stage verified learning records |
| `/learning/proposals` | GET/POST | Instruction change proposals |
| `/voice/speak` | POST | macOS `say` for employee |
| `/audit-logs` | GET | Last 60 audit entries |
| `/training/*` | POST | Employee/dept/all training runs |

### Event Bus (`backend/core/events.py`)
- **EventBus**: In-memory, max 250 events, async emit
- **Event Types**: `company_task_started`, `company_task_completed`, `company_task_failed`, `company_task_waiting_approval`, `company_project_updated`, `company_meeting_started`, `company_meeting_ended`, `company_employee_status`, `company_message_posted`, `company_task_started`
- **WebSocket**: Streams events to frontend with `seq` for resume

---

## 7. DATABASE ENTITIES & EMPLOYEE RECORDS

### Key Tables (from migrations)
- `company_floors` — 11 rows, layout_json
- `company_departments` — 12 rows, head_employee_id
- `company_employees` — 120 rows per user_scope, full profile JSON
- `company_tasks` — DAG with dependencies_json, requires_approval, validation_passed
- `company_projects` — CEO objectives decomposed into dept tasks
- `company_channels` — executive, all-hands, 12 dept channels
- `company_messages` — Token/message budgets, loop guards
- `company_meetings` — In-memory active meetings (expires_at)
- `company_learning_records` — 8-stage verified lessons
- `company_audit_log` — All mutations with actor/target/details
- `company_execution_traces` — Provider, model, latency, self-eval

### Per-User Isolation
- `user_scope` column on all tables
- Default scope: `"default"`
- Seeded on first access via `CompanyRegistryService.ensure_seeded()`

---

## 8. FRONTEND ROUTING & EXISTING DASHBOARDS

### Routes (`apps/desktop/src/App.tsx`)
| Route | Page | Purpose |
|-------|------|---------|
| `/` | `OverviewPage` | Main dashboard |
| `/living-world` | `LivingWorldPage` | **Primary 3D Living World** |
| `/company` | `CompanyPage` | 2D company dashboard |
| `/command-center` | `DirectorModePage` | Director mode |
| `/brain` | `BrainPage` | Neural interface |
| `/intelligence` | `IntelligencePage` | AI metrics |
| `/projects` | `ProjectsPage` | Project management |
| `/reports` | `ReportsPage` | Technical reports |
| `/knowledge-graph` | `KnowledgeGraphPage` | Graph visualization |
| `/memory` | `MemoryPage` | Memory browser |
| `/activity` | `ActivityPage` | Event timeline |
| `/autonomous-coding` | `AutonomousCodingPage` | Coding engine |
| `/mac-twin` | `MacTwinCommandPage` | Mac digital twin |
| `/settings` | `SettingsPage` | App settings |
| `/account` | `AccountPage` | User account |

### Living World Integration
- `LivingWorldWrapper.tsx` — Provides `WorldStateProvider` + lazy loading
- `LivingWorldPage.tsx` — Self-contained 2000-line orchestrator

---

## 9. TAURI DESKTOP INTEGRATION

### Configuration (`apps/desktop/src-tauri/`)
- `tauri.conf.json` — Window config, bundle identifier, permissions
- `main.rs` — Rust entry, menu, system tray, window management
- `lib.rs` — Commands: `fetch_system_info`, `open_external`, `show_item_in_folder`
- **Sidecar**: `neuron-backend-aarch64-apple-darwin` (embedded FastAPI binary)

### Desktop-Specific Features
- Native menu bar (File, View, Window, Help)
- System tray with backend status
- File system access via Tauri commands
- Auto-update via `UpdaterService`

---

## 10. CURRENT PERFORMANCE & RENDERING LIMITATIONS

### Known Constraints
| Limitation | Impact | Mitigation |
|------------|--------|------------|
| **Single massive `LivingWorldPage.tsx`** | 2000+ lines, hard to maintain | Split into mode components (Phase 1 of audit plan) |
| **No LOD system for geometry** | Full detail at all distances | Distance-based quality tiers only |
| **Instanced meshes only for repeated elements** | Unique objects (spire, waterfalls) not instanced | Acceptable at current scale |
| **No frustum culling on GLB characters** | All 120 rigged meshes in scene | Tier split: rigged (8–26) + distant cohort |
| **CanvasTexture for screens** | CPU-side texture rebuild on metric change | 10 screens × 512×256 = acceptable |
| **No texture compression** | 196+ textures, some procedural | KTX2/BasisU not implemented |
| **Animation mixer per character** | 120 mixers (rigged tier) | Stride updates (1–2 frames) |
| **WebGL2 only** | No WebGPU path | Future migration target |
| **No offline 2D fallback** | WebGL failure → blank screen | `WebGLFallbackView` shows dashboard only |

### Apple Silicon M1 8GB Targets
- **Current**: 114–170 MB JS heap, 60 FPS, <500 draw calls
- **Budget**: <500 MB total, 60 FPS sustained, <100 draw calls (command center achieves 76)
- **Memory Growth**: ~1 MB/min soak test (minor accumulation)

---

## 11. ARCHITECTURE ASSESSMENT SUMMARY

### ✅ WHAT ALREADY WORKS
1. **Complete 11-floor HQ** with organic architecture, atrium, waterfalls, elevators, skybridges
2. **120 unique employees** with body profiles, clothing, hair, accessories, voices
3. **12 departments** properly mapped to floors with visual themes
4. **Real backend integration** — Dashboard, employees, tasks, meetings, events all live
4. **10 Living World modes** with smooth camera transitions
5. **First-person visitor mode** with collision, elevator access, floor navigation
6. **Meeting system** — Real backend meetings with 3D visualization, participant status sync
7. **Task dispatch** — Direct employee assignment with working→idle transitions
8. **Command Center** — 10 curved screens with live metrics, dept nodes, exec ring
9. **Instanced rendering** — Mullions, stairs, chairs, workstations, conference rooms
10. **WebGL fallback** — 2D dashboard when 3D unavailable
11. **Tauri desktop** — Native app with embedded backend
12. **Event-driven updates** — WebSocket + polling keep UI in sync

### ⚠️ VISUALLY OUTDATED / NEEDS UPGRADE
1. **Building exterior** — Good but could be more "premium corporate" (less cyberpunk)
2. **Floor interiors** — Conference rooms exist but no executive offices, labs, collaboration spaces
3. **Employee animations** — Procedural only, no motion-capture quality
4. **Lighting** — Single directional + point lights, no GI, no lightmaps
4. **Materials** — Procedural CanvasTextures, no PBR texture maps
5. **Atmosphere** — Sky dome gradient only, no volumetric fog, no particle systems
6. **UI Panels** — Floating HTML buttons, no cohesive 4-panel professional layout

### 🔴 INCOMPLETE / MISSING
1. **Floor-by-floor interior exploration** — Click floor → enter interior (currently camera preset only)
2. **Department-specific 3D environments** — Only 5 tech labs, 7 depts have no unique 3D space
3. **Employee interaction depth** — Profile panel only, no task history, memory namespace, tools allowlist UI
4. **Executive Floor 10 interior** — Camera preset only, no dedicated executive office geometry
5. **System Monitoring Mode** — No real backend health data (CPU, memory, DB, providers)
6. **Workflow/Task DAG visualization** — 3D DAG not implemented
7. **Visitor collision** — Only X/Z bounds clamping, no NavMesh, can walk through walls
8. **Quality selector UI** — Buttons exist in dev tools but not in main UI
9. **Building systems** — No access control, room booking, lighting controls connected to state

### 🔧 MUST BE UPGRADED
1. **Split `LivingWorldPage.tsx`** into mode components + shared context
2. **Unify agent systems** — Deprecate legacy `world_agents`, use `company_employees` everywhere
3. **Real employee state sync** — Animation driven by backend `status` field
4. **Floor interior system** — Room-level geometry, navigable spaces
5. **Department 3D environments** — All 12 depts need unique visual identity
6. **Professional 4-panel layout** — Left (building nav), Center (3D), Right (context), Bottom (activity)
7. **Camera system** — Professional orbit/pan/zoom/focus with keyboard shortcuts
8. **Performance optimization** — LOD, texture compression, lazy loading, disposal

### 🛡️ MUST BE PRESERVED
1. **All 120 employees** — IDs, names, roles, departments, floors, workstations
2. **All 12 departments** — IDs, names, floors, heads, descriptions, accent colors
3. **All 11 floors** — Numbers, names, department assignments, room layouts
4. **Backend APIs** — All `/api/v1/company/*` endpoints
5. **Database schema** — Tables, migrations, user_scope isolation
6. **Event bus** — WebSocket streaming, event types
7. **Authentication/Authorization** — Tenant isolation, RBAC, audit logs
8. **Tauri integration** — Sidecar backend, native menus, system tray
9. **Offline-first** — Local SQLite, no paid AI dependencies
10. **WebGL fallback** — 2D operational view when 3D fails

---

## 12. EVOLUTION ROADMAP (12 Phases)

| Phase | Focus | Key Deliverables |
|-------|-------|------------------|
| 1 | **Audit Complete** | This document |
| 2 | **Futuristic Building** | Premium materials, glass, lighting, branding |
| 3 | **Interactive Floors** | 4 building modes, floor selection, exploded view |
| 4 | **Professional Interiors** | Executive offices, dept workspaces, labs, meeting rooms |
| 5 | **Real Employee Viz** | 120 employees with backend-driven states |
| 6 | **Command Center** | Real-time ops dashboard with search/filter/drill-down |
| 7 | **Building Systems** | Access control, navigation, booking, monitoring |
| 8 | **Executive HQ** | Floor 10 premium environment |
| 9 | **Camera & UX** | Professional controls, 4-panel layout |
| 10 | **Performance** | LOD, instancing, lazy loading, fallbacks |
| 11 | **Security** | Tenant isolation, RBAC, authorization |
| 12 | **Testing** | Regression, build, integration tests |

---

**Next Step**: Begin Phase 2 — Rebuild the Futuristic Building Experience with premium materials, advanced glass, realistic lighting, and NEURON branding.