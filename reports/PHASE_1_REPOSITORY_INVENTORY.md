# NEURON TITAN X — PHASE 1 REPOSITORY INVENTORY

**Audit Date:** 2026-12-11  
**Git Commit:** 32a9b51 (docs(living-world): add verification screenshots (batch 17))  
**Branch:** titan-x (up to date with origin/titan-x)  
**Database:** data/neuron.db (2.25 MB, WAL mode, integrity OK, schema version 20)

---

## 1. Repository Structure Overview

```
NEURON/
├── .github/workflows/ci-release.yml       # CI/CD pipeline (macOS ARM64)
├── apps/
│   ├── desktop/                           # Tauri 2 + React + Three.js desktop app
│   │   ├── src/
│   │   │   ├── components/                # UI components (spatial, world, ErrorBoundary)
│   │   │   ├── lib/                       # API, Tauri, runtime, diagnostics
│   │   │   ├── pages/                     # 18+ Control Center pages
│   │   │   └── App.tsx                    # Main SpatialControlCenter
│   │   ├── src-tauri/                     # Rust backend (sidecar management, menus)
│   │   └── package.json                   # React 18, Three.js, Framer Motion
│   └── web/                               # Public marketing/auth website
│       ├── src/App.tsx                    # Multi-page SPA (home, features, download, auth)
│       └── package.json                   # React 18, Tailwind, Vite
├── backend/                               # FastAPI application
│   ├── api/                               # 100+ route handlers (v1 + company)
│   ├── autonomous/                        # Monitoring, health, scheduler, audit
│   ├── cognitive/                         # AI model router, providers, inference pool
│   ├── company/                           # 120-employee registry, orchestrator, workforce
│   ├── integrations/                      # Antigravity, NVIDIA NIM, MCP
│   ├── memory/                            # Memory engine, consolidation
│   ├── graph/                             # Knowledge graph
│   ├── tools/                             # 18 registered tool classes
│   ├── execution/                         # Sandbox, sandboxes
│   └── core/                              # Config, events, WS auth, rate limit
├── database/
│   ├── connection.py                      # SQLite WAL manager
│   ├── migrator.py                        # Migration runner with checksums
│   ├── backup.py                          # WAL-safe backup/restore
│   └── migrations/                        # 20 migration SQL files (001-020)
├── tests/                                 # 129 passing tests (3 failed, 2 skipped)
└── reports/                               # Phase 0.1 and Phase 1 reports
```

---

## 2. Database Inventory (Verified)

**Schema Version:** 20 (20 migrations applied)  
**Journal Mode:** WAL  
**Integrity:** PASS  
**Size:** 2,252,800 bytes  

### Core Tables (Row Counts)

| Table | Rows | Description |
|-------|------|-------------|
| **company_employees** | 120 | 120 AI employees across 12 departments |
| **company_departments** | 12 | 12 departments (Executive, Engineering, AI Research, Data, Product/Design, Security, QA, Operations, Marketing, Sales, Finance, HR/Support) |
| **company_floors** | 11 | Ground Floor + Floors 1-10 (Executive HQ) |
| **company_projects** | 8 | Active company projects |
| **company_tasks** | 8 | Task DAG with approval gates |
| **company_channels** | 14 | Communication channels |
| **company_messages** | 50 | Inter-agent messages |
| **company_meetings** | 2 | Active meetings |
| **company_learning_records** | 7 | Self-learning records |
| **company_audit_log** | 15 | Audit events |
| **company_inference_log** | 0 | Model inference logging (empty) |
| **employee_model_assignments** | 0 | Per-employee model config (empty) |

### Knowledge & Memory Tables

| Table | Rows |
|-------|------|
| memories | 2 |
| decisions | 0 |
| knowledge_entities | 55 |
| knowledge_relationships | 51 |
| context_packages | 20 |
| intelligence_cache | 20 |
| intelligence_metrics | 28 |

### File Intelligence Tables

| Table | Rows |
|-------|------|
| projects | 1 |
| files | 11 |
| code_symbols | 10 |
| indexing_jobs | 3 |

### AI Provider Tables

| Table | Rows |
|-------|------|
| online_providers | 6 |
| employee_model_assignments | 0 |

### World Simulation Tables

| Table | Rows |
|-------|------|
| world_agents | 11 |
| world_locations | 15 |
| world_events | 221 |
| world_messages | 90 |
| world_tasks | 12 |

---

## 3. Backend API Inventory

### Main API Routes (`/api/v1`) — 70+ endpoints
- **Health & System:** `/health`, `/system/resources`, `/database/overview`, `/database/backups`, `/overview`, `/settings`
- **Projects & Indexing:** `/projects`, `/projects/{id}/index`, `/jobs`, `/search/files`, `/search/memory`
- **Memory & Graph:** `/memory`, `/decisions`, `/issues`, `/graph`, `/graph/nodes`, `/graph/edges`, `/projects/{id}/memory`
- **Cognitive Engine:** `/intelligence/classify`, `/intelligence/context`, `/intelligence/analyze`, `/intelligence/reports`, `/intelligence/metrics`
- **Antigravity MCP:** `/antigravity/status`, `/antigravity/install`, `/antigravity/test`
- **Dashboard & WebSocket:** `/dashboard/summary`, `/events/recent`, `/events/ws`
- **Autonomous:** `/autonomous/projects/{id}/monitoring`, `/autonomous/projects/{id}/insights`, `/autonomous/projects/{id}/health`, `/autonomous/jobs`, `/autonomous/audit`, `/notifications`
- **Living World:** `/world/state`, `/world/agents`, `/world/tasks`, `/world/messages`, `/world/events`, `/world/neural/activity`, `/world/simulation/pause|resume|reset`, `/world/settings`, `/world/cnn/inspect`
- **Collective:** `/collective/capabilities`, `/collective/objectives`, `/collective/approvals`, `/collective/conflicts`, `/collective/agents/{id}/memory`
- **Digital Lab:** `/lab/workstations`, `/lab/twin/sync`, `/lab/graph`, `/lab/sources`, `/lab/monitoring`, `/lab/voice/settings`

### Company API Routes (`/api/v1/company`) — 60+ endpoints
- **Dashboard:** `/dashboard`, `/floors`, `/departments`, `/employees`, `/org-chart`
- **Objectives & Commands:** `/objectives`, `/command` (autonomous execution)
- **Projects & Tasks:** `/projects`, `/projects/{id}`, `/tasks/{id}/approve`, `/tasks/{id}/cancel`
- **Communication:** `/channels`, `/messages`, `/meetings/all-hands`, `/meetings/active`, `/meetings`
- **Learning:** `/learning`, `/learning/proposals`
- **Voice:** `/voice/speak`, `/voice/interrupt`
- **Audit:** `/audit/events`, `/audit/summary`, `/audit/employee/{id}/metrics`, `/audit/department/{id}/metrics`, `/audit/export`
- **Training:** `/training/status`, `/training/employee/{id}`, `/training/department/{id}`, `/training/all`, `/training/export-sft`
- **Living World Activity:** `/living-world/activity`, `/living-world/floor/{floor}`
- **Workforce Engine:** `/workforce/activate`, `/workforce/employees/{id}/model`, `/workforce/tasks`, `/workforce/inference-log`, `/workforce/status`
- **Model Discovery:** `/models/discover`, `/inference/pool/status`, `/inference/providers/local/health`

---

## 4. Frontend Pages Inventory (Desktop)

| Page | Description |
|------|-------------|
| OverviewPage | System health telemetry |
| BrainPage | Neural core & memory |
| ProjectsPage | Project management |
| ExplorerPage | File/symbol explorer |
| MemoryPage | Memory & knowledge graph |
| KnowledgeGraphPage | Graph visualization |
| IntelligencePage | Cognitive engine metrics |
| NeuralModelLabPage | Model lab & discovery |
| AutonomousCodingPage | Autonomous coding (6-agent panel) |
| ProductIntelligencePage | Product metrics & evolution |
| ReportsPage | Technical reports |
| ActivityPage | Live activity feed |
| CompanyPage | 120-employee dashboard (6 tabs) |
| OrganizationPage | Org chart |
| DirectorModePage | Director mode |
| LivingWorldPage | 3D Living World (1231 lines) |
| MacTwinCommandPage | Mac digital twin |
| ExecutiveCommandPage | CEO command center |
| SettingsPage | Application settings |
| AccountPage | User account |
| AdminPage | Super Admin console |

---

## 5. 3D Living World Components

| Component | Lines | Description |
|-----------|-------|-------------|
| LivingWorldPage.tsx | 1,231 | Main 3D page with toolbar, modes, camera |
| HQHumanWorkforce3D.tsx | 910 | 120 employees (rigged + instanced tiers) |
| FuturisticHQ3D.tsx | ~800 | Building exterior with organic floors |
| NeuralCommandCenter3D.tsx | ~500 | Floor 10 executive center |
| WorldCameraRig.tsx | 287 | 28 camera modes |
| hqGeometry.ts | 168 | Procedural floor geometry |
| hqFloorNavigation.ts | 238 | Pathfinding, collision, seats |
| characterCatalog120.ts | ~800 | 120 unique character profiles |
| AgentCharacter3D.tsx | ~500 | GLB loading, retargeting, styling |
| characterAnimator.ts | ~400 | Procedural animation, morph targets |
| bodyProfiles.ts | ~300 | Anatomical body variations |
| WorkActivityVisual.tsx | ~200 | Live activity overlays |
| UnifiedVisitorController.tsx | ~400 | First/third person visitor |

---

## 6. AI Provider Configuration (Database)

| Provider ID | Name | Type | Status | Models | API Key |
|-------------|------|------|--------|--------|---------|
| prov-gemini | gemini | gemini | configured | 2 (2.5-flash, 2.5-pro) | GEMINI_API_KEY |
| prov-groq | groq | openai_compatible | unconfigured | 2 | GROQ_API_KEY |
| prov-openrouter | openrouter | openrouter | healthy | 32+ free models | OPENROUTER_API_KEY |
| prov-cloudflare | cloudflare | cloudflare | configured | 2 | CLOUDFLARE_API_TOKEN |
| prov-nvidia | nvidia | openai_compatible | configured | 35+ (dynamic) | NVIDIA_API_KEY |
| prov-huggingface | huggingface | huggingface | unavailable | 80+ | HF_TOKEN |

**Total Free Models Available:** 100+ across all providers  
**Nemotron 3 Ultra 550B:** Available via OpenRouter (`nvidia/nemotron-3-ultra-550b-a55b:free`) and NVIDIA NIM

---

## 7. Key Configuration Files

| File | Purpose |
|------|---------|
| pyproject.toml | Python package config (backend) |
| apps/desktop/package.json | Desktop UI dependencies |
| apps/desktop/vite.config.ts | Vite build config |
| apps/desktop/tsconfig.json | TypeScript config |
| apps/desktop/src-tauri/Cargo.toml | Rust dependencies |
| apps/desktop/src-tauri/tauri.conf.json | Tauri bundle config |
| apps/web/package.json | Web app dependencies |
| .github/workflows/ci-release.yml | CI/CD pipeline |

---

## 8. Git State

```
Branch: titan-x
Status: Clean (1 untracked file: reports/PHASE_1_CORE_PRODUCT_VISION_REPORT.md)
Latest Commit: 32a9b51
Remote: origin/titan-x (up to date)
Tags: None
```

---

## 9. Verified System Inventory (Against Expected)

| Component | Expected | Actual | Status |
|-----------|----------|--------|--------|
| AI Employees | 120 | **120** ✅ | Verified |
| Departments | 12 | **12** ✅ | Verified |
| Floors | 11 (Ground + 1-10) | **11** ✅ | Verified |
| Projects | 8 | **8** ✅ | Verified |
| Memory Engine | Exists | **Exists** ✅ | Functional |
| Knowledge Graph | Exists | **Exists** ✅ | 55 entities, 51 relationships |
| Autonomous Coding Engine | Exists | **Exists** ✅ | 6-agent collective |
| AI Provider Integrations | Multiple | **6 providers** ✅ | 3 configured, 1 healthy |
| macOS Desktop App | Exists | **Exists** ✅ | Builds successfully |
| Web Application | Exists | **Exists** ✅ | Builds successfully |

**No duplicates found in employee registry.** All 120 employees have unique IDs and department assignments are consistent.

---

## 10. Files Created/Modified During Audit

- `pyproject.toml` — Fixed package discovery for setuptools (added `tool.setuptools.packages.find`)
- No application code modified
- No database records modified
- No destructive operations performed