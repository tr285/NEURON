# NEURON TITAN X — Phase 5 Extension A: Autonomous Technology Company Engine
## Implementation Architecture & Execution Plan

---

## Executive Summary

Transform the existing 120-employee visual simulation into an **operational autonomous technology workforce** capable of:
- Real software engineering (code generation, debugging, testing, refactoring)
- Complete website/application development
- Game development (Godot/Unity/Unreal)
- AI/ML engineering (RAG, fine-tuning, inference optimization)
- Data engineering (ETL, Spark, Kafka, warehouses)
- Cloud/DevOps (Docker, K8s, Terraform, CI/CD)
- Cybersecurity (SAST, DAST, threat modeling, incident response)
- Project management (WBS, dependencies, cross-team coordination)

**Constraints**: Offline-first, free models only (`allow_paid=False`), tenant isolation, RBAC, Apple Silicon M1 8GB target.

---

## Current Architecture Assessment

### Existing Strengths
| Component | Status | Notes |
|-----------|--------|-------|
| 120 Employee Catalog | ✅ Complete | 12 departments, 11 floors, unique roles/skills/tools |
| Company Orchestrator | ✅ Complete | DAG task decomposition, approval gates, CEO→Dept→Employee |
| Autonomous Worker | ✅ Complete | LLM routing, lesson recall, self-evaluation, learning |
| Cognitive Engine | ✅ Complete | Context preparation, retrieval, caching, budgeting |
| Model Router | ✅ Complete | Free-tier only, complexity-based selection, fallback |
| Coding Engine (Phase 10) | ✅ Complete | Task planning, patch application, verification, rollback |
| Project Intelligence | ✅ Complete | Architecture analysis, dependency graphs, repo mapping |
| EventBus & Comms | ✅ Complete | Company channels, messages, live events |
| 3D Living World | ✅ Complete | 11-floor HQ, department labs, building view modes |
| Database Schema | ✅ Complete | Projects, tasks, employees, audit, learning records |

### Critical Gaps for Phase 5
| Gap | Impact | Priority |
|-----|--------|----------|
| **No sandboxed execution environment** | Cannot run code, tests, builds safely | CRITICAL |
| **Tools are stubs** | `repo_search`, `ast_symbols`, `build_check`, `test_runner` not implemented | CRITICAL |
| **No skill verification** | Skills listed but not validated/proven | HIGH |
| **No cross-department teams** | Cannot form temporary project teams | HIGH |
| **No Unified Project Builder** | High-level requests → deliverables not automated | HIGH |
| **No game dev / cloud / security tooling** | Major capability gaps | MEDIUM |
| **Visual integration is passive** | 3D doesn't reflect real work activity | HIGH |
| **Audit trails incomplete** | Missing execution traces, artifact tracking | HIGH |

---

## Architecture Decisions

### 1. Autonomous Execution Environment (AEE)
**Design**: Process-isolated sandbox using `subprocess` with resource limits
- **Isolation**: Per-task working directory, no host filesystem access outside workspace
- **Resources**: CPU time limit (60s default), memory limit (512MB), no network by default
- **Tools Available**: `python3`, `node`, `npm`, `cargo`, `go`, `docker` (if approved), `git`
- **Artifact Collection**: Stdout/stderr, exit code, generated files, test results
- **Rollback**: Git-based workspace snapshots before destructive operations

**Implementation**: New `backend/execution/sandbox.py` with `SandboxExecutor` class

### 2. Real Workforce Skill Registry
**Design**: Persistent skill registry with verification evidence
- **Schema**: `employee_skills` table with `skill_id`, `employee_id`, `proficiency`, `verified_at`, `evidence_json`
- **Verification**: Automated via test execution (e.g., "Python" skill verified by running Python benchmark)
- **Gap Analysis**: Report missing skills per department vs. required capabilities
- **Tool Binding**: Skills → allowed tools mapping (not all employees get all tools)

**Implementation**: Extend `company_learning_records` or new `employee_skills` table

### 3. Autonomous Thinking & Planning Engine
**Design**: Structured work process as explicit state machine
```
RECEIVE_OBJECTIVE → UNDERSTAND_REQUIREMENTS → CONTEXT_RETRIEVAL → TASK_DECOMPOSITION
    → TECHNICAL_PLANNING → DEPENDENCY_IDENTIFICATION → TOOL_SELECTION → RISK_ASSESSMENT
    → EXECUTION_PLANNING → EXECUTE → VERIFY_RESULT → ERROR_ANALYSIS → CONTINUOUS_IMPROVEMENT
```
- Each phase produces auditable artifact (JSON/YAML)
- Decision summaries stored in `company_execution_traces`
- No hidden chain-of-thought; only concise summaries

**Implementation**: New `backend/autonomous/planning_engine.py`

### 4. Tool Implementation Layer
**Current Stubs → Real Implementations**:
| Tool | Department | Implementation |
|------|------------|----------------|
| `repo_search` | Engineering | Semantic code search via indexing pipeline |
| `ast_symbols` | Engineering | Python AST + TypeScript/JavaScript parsing |
| `build_check` | Engineering/Operations | Run project build command, parse results |
| `test_runner` | QA | Execute pytest/jest/cargo test, collect JUnit XML |
| `security_scan` | Security | Bandit, Semgrep, npm audit, cargo audit |
| `db_inspect` | Data | SQL schema introspection, query EXPLAIN |
| `schema_check` | Data | Migration validation, drift detection |
| `model_router` | AI Research | Route to free LLM, track latency/cost |
| `benchmark_runner` | AI Research | Run model benchmarks (perplexity, latency) |
| `asset_inspector` | Product/Design | GLB/USDZ validation, texture analysis |
| `spec_writer` | Product/Design | Generate markdown specs from requirements |

**Implementation**: New `backend/tools/` package with tool registry

### 5. Cross-Department Collaboration & Team Formation
**Design**: Dynamic team formation for projects
- **Team Types**: `software_product`, `ai_development`, `game_development`, `cloud_engineering`, `data_engineering`, `security_audit`
- **Formation**: Orchestrator creates `company_teams` with members, roles, shared context
- **Communication**: Dedicated EventBus channels per team
- **Handoffs**: Structured deliverable passing with validation gates
- **Escalation**: Automatic to department head → CEO

**Implementation**: New `company_teams` table, `TeamOrchestrator` class

### 6. Unified Project Builder
**Design**: High-level request → verified deliverable pipeline
```
USER REQUEST → REQUIREMENTS_ANALYSIS → PRODUCT_SPECS → ARCHITECTURE_DESIGN
    → WORK_BREAKDOWN → TEAM_FORMATION → TASK_ASSIGNMENT → DEPENDENCY_RESOLUTION
    → DEVELOPMENT_SPRINTS → TESTING → SECURITY_REVIEW → BUILD_ARTIFACTS
    → DEPLOYMENT_PREP → APPROVAL_GATES → DELIVERY
```
- Each phase has mandatory deliverables and verification
- Workspace for user inspection at each stage
- No "complete" declaration without all deliverables verified

**Implementation**: New `ProjectBuilder` orchestrating existing engines

### 7. Game Development Support
**Detection**: Check for Godot/Unity/Unreal in PATH or configured paths
- **Godot**: Headless export, GDScript linting, scene validation
- **Unity**: Batch mode builds, C# compilation, test runner
- **Unreal**: UnrealBuildTool, Python API automation
- **Blender**: Python API for asset pipeline
- **Capability Reporting**: Honest about what's actually available

**Implementation**: `backend/tools/game_dev.py` with engine detectors

### 8. Cloud/DevOps Tools
**Implementation**: Leverage existing local tooling
- **Docker**: `docker build`, `docker run`, compose (if daemon available)
- **Kubernetes**: `kubectl` dry-run, kustomize, helm template
- **Terraform**: `plan`/`apply` with approval gates
- **CI/CD**: GitHub Actions/GitLab CI yaml generation + local act runner
- **Linux Admin**: SSH (authorized only), systemd, journalctl

### 9. Cybersecurity Tools
**Defensive Only**: No external scanning without explicit scope
- **SAST**: Bandit (Python), Semgrep (multi-lang), ESLint security rules
- **DAST**: OWASP ZAP baseline (local only)
- **Dependency Scanning**: `pip-audit`, `npm audit`, `cargo audit`, `govulncheck`
- **Secret Detection**: `truffleHog`, `git-secrets`
- **IAM/RBAC**: Policy verification against catalog
- **Incident Response**: Log analysis, timeline reconstruction

### 10. AI/Data Engineering Tools
- **RAG**: Local vector DB (Chroma/SQLite-VSS), embedding generation via free models
- **Fine-tuning**: LoRA/QLoRA workflows (if GPU available)
- **Inference Optimization**: ONNX export, quantization, TensorRT (if NVIDIA)
- **Pipelines**: Apache Airflow DAG generation, Dagster, Prefect
- **Data Quality**: Great Expectations, Soda Core
- **Warehousing**: DuckDB, ClickHouse local, PostgreSQL

### 11. Living World Visual Integration
**Real-time Activity Mapping**:
| Department | Visual Indicator | Data Source |
|------------|------------------|-------------|
| Engineering | Code editor activity, build status | `company_tasks` status + build results |
| AI Research | Model training curves, GPU utilization | `benchmark_runner` metrics |
| Data Eng | Pipeline DAG status, data volume | `db_inspect` + pipeline runs |
| Security | Alert count, vuln severity | `security_scan` results |
| QA | Test pass/fail, coverage | `test_runner` JUnit XML |
| DevOps | Deployment status, infra health | `build_check` + monitoring |
| Product/Design | Prototype screens, asset thumbnails | `asset_inspector` output |

**Implementation**: WebSocket feed from EventBus → 3D scene state updates

### 12. Auditability & Performance
**Enhanced Execution Traces**:
```sql
CREATE TABLE company_execution_traces (
    execution_id TEXT PRIMARY KEY,
    -- existing fields --
    plan_json TEXT,              -- Structured plan
    decisions_json TEXT,         -- Key decisions with rationale
    tool_calls_json TEXT,        -- All tool invocations with args/results
    artifacts_json TEXT,         -- Generated files, test results
    verification_json TEXT,      -- Verification steps & results
    rollback_point TEXT,         -- Git commit for rollback
    resource_usage_json TEXT     -- CPU, memory, time per phase
);
```

---

## Implementation Phases

### Phase 5A: Foundation (Weeks 1-3)
**Goal**: Core execution environment + skill registry + tool implementations

| Task | Deliverable | Validation |
|------|-------------|------------|
| 1.1 SandboxExecutor | `backend/execution/sandbox.py` | Run python/node tests in isolation |
| 1.2 Skill Registry Schema + API | `employee_skills` table, CRUD endpoints | Skill verification via test execution |
| 1.3 Tool Registry + Core Tools | `backend/tools/` with 10+ tools | Each tool has integration test |
| 1.4 Planning Engine | `backend/autonomous/planning_engine.py` | Produces structured plan for test objective |
| 1.5 Enhanced Execution Traces | Extended `company_execution_traces` table | Full trace for sample task |

### Phase 5B: Collaboration & Project Builder (Weeks 4-6)
**Goal**: Cross-department teams + Unified Project Builder

| Task | Deliverable | Validation |
|------|-------------|------------|
| 2.1 Team Formation API | `company_teams` table, TeamOrchestrator | Form software_product team, assign tasks |
| 2.2 Handoff Protocol | Structured deliverable passing | Upstream → downstream validation |
| 2.3 Project Builder | `ProjectBuilder` class | "Build website" → specs + code + tests |
| 2.4 Workspace Inspection UI | Frontend panel for project artifacts | User can browse files at each stage |

### Phase 5C: Specialized Capabilities (Weeks 7-10)
**Goal**: Game dev, Cloud/DevOps, Security, AI/Data tooling

| Task | Deliverable | Validation |
|------|-------------|------------|
| 3.1 Game Dev Tools | Engine detectors, build/test runners | Godot project builds headless |
| 3.2 Cloud/DevOps Tools | Docker, K8s, Terraform, CI/CD yaml gen | Local `act` runs GitHub Actions |
| 3.3 Security Tools | SAST, DAST, dep scan, secrets | Scan test repo, find planted vulns |
| 3.4 AI/Data Tools | RAG pipeline, vector DB, ETL gen | End-to-end data pipeline runs |

### Phase 5D: Visual Integration & Polish (Weeks 11-12)
**Goal**: Living World reflects real work + auditability

| Task | Deliverable | Validation |
|------|-------------|------------|
| 4.1 Real-time Activity Feed | EventBus → 3D state mapping | 3D shows live build/test status |
| 4.2 Audit Dashboard | Frontend trace viewer | Complete trace for any execution |
| 4.3 Performance Baselines | Resource tracking per task type | M1 8GB: <512MB, <60s typical task |

### Phase 5E: Acceptance Tests (Weeks 13-14)
**Goal**: Demonstrate TEST A-H with evidence

| Test | Description | Evidence Required |
|------|-------------|-------------------|
| TEST A | Build working website from spec | HTML/CSS/JS files, browser test |
| TEST B | Bug detect → fix → regression pass | Before/after code, test logs |
| TEST C | API + database | OpenAPI spec, migration, integration tests |
| TEST D | Playable game prototype | Godot/Unity build, gameplay video |
| TEST E | Data pipeline + validation | DAG, sample data, quality report |
| TEST F | Multi-employee project plan | WBS, dependencies, assignments |
| TEST G | Security scan + remediation | Vuln report, fixed code, re-scan |
| TEST H | Controlled deployment + approval | Build artifact, approval log, deploy script |

---

## Database Schema Extensions

```sql
-- Employee Skills Registry
CREATE TABLE IF NOT EXISTS employee_skills (
    id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    employee_id TEXT NOT NULL,
    skill_id TEXT NOT NULL,
    skill_category TEXT NOT NULL,  -- 'language', 'framework', 'tool', 'domain'
    proficiency INTEGER NOT NULL DEFAULT 1,  -- 1-5
    verified_at TEXT,
    verification_method TEXT,  -- 'test', 'peer_review', 'certification'
    evidence_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (user_scope, employee_id, skill_id)
);

-- Team Formation
CREATE TABLE IF NOT EXISTS company_teams (
    id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    project_id TEXT NOT NULL,
    team_type TEXT NOT NULL,  -- 'software_product', 'ai_development', etc.
    name TEXT NOT NULL,
    lead_employee_id TEXT NOT NULL,
    member_ids_json TEXT NOT NULL DEFAULT '[]',
    shared_context_json TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'forming',  -- forming, active, completed, archived
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    completed_at TEXT
);

-- Project Builder Workspaces
CREATE TABLE IF NOT EXISTS project_builder_workspaces (
    id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    project_id TEXT NOT NULL,
    phase TEXT NOT NULL,  -- requirements, specs, architecture, wbs, development, testing, delivery
    artifacts_json TEXT NOT NULL DEFAULT '{}',
    verification_json TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'in_progress',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    completed_at TEXT
);

-- Enhanced Execution Traces (extend existing)
ALTER TABLE company_execution_traces ADD COLUMN plan_json TEXT;
ALTER TABLE company_execution_traces ADD COLUMN decisions_json TEXT;
ALTER TABLE company_execution_traces ADD COLUMN tool_calls_json TEXT;
ALTER TABLE company_execution_traces ADD COLUMN artifacts_json TEXT;
ALTER TABLE company_execution_traces ADD COLUMN verification_json TEXT;
ALTER TABLE company_execution_traces ADD COLUMN rollback_point TEXT;
ALTER TABLE company_execution_traces ADD COLUMN resource_usage_json TEXT;
```

---

## API Endpoints to Add

| Endpoint | Purpose |
|----------|---------|
| `POST /api/v1/execution/run` | Execute code in sandbox |
| `GET /api/v1/skills/registry` | List all skills with verification status |
| `POST /api/v1/skills/verify` | Run skill verification for employee |
| `POST /api/v1/teams/form` | Form cross-department team |
| `GET /api/v1/teams/{id}/handoffs` | View team deliverable handoffs |
| `POST /api/v1/projects/build` | Unified Project Builder entry point |
| `GET /api/v1/projects/{id}/workspace` | Inspect project artifacts by phase |
| `GET /api/v1/traces/{execution_id}` | Full execution trace with artifacts |
| `POST /api/v1/game-dev/detect` | Detect available game engines |
| `POST /api/v1/cloud/docker/build` | Docker build in sandbox |
| `POST /api/v1/security/scan` | Run security scans on workspace |
| `POST /api/v1/ai/rag/build` | Build RAG pipeline |

---

## Resource & Performance Targets (Apple Silicon M1 8GB)

| Metric | Target | Measurement |
|--------|--------|-------------|
| Sandbox startup | <2s | Cold start python subprocess |
| Typical task execution | <60s | End-to-end autonomous task |
| Memory per sandbox | <256MB | RSS limit enforcement |
| Concurrent sandboxes | 2 | Semaphore limit |
| Context preparation | <500ms | Cognitive engine cache hit |
| 3D frame rate | 60 FPS | With 120 employees visible |
| Heap memory | <200MB | Three.js + React state |
| Draw calls | <500 | InstancedMesh optimization |

---

## Risk Mitigation

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Sandbox escape | Low | Critical | No network, no host FS, seccomp if Linux |
| Free model quality insufficient | Medium | High | Local grounded fallback, lesson learning |
| Tool implementation incomplete | Medium | High | Incremental delivery, each tool tested |
| Cross-team coordination complexity | High | Medium | Structured handoffs, EventBus channels |
| Visual performance degradation | Medium | Medium | InstancedMesh, LOD, frustum culling |
| Database migration conflicts | Low | High | Idempotent migrations, backup before apply |

---

## Success Criteria (Phase 5 Complete)

1. ✅ All 120 employees have verified skills in registry
2. ✅ Sandbox executes Python/Node/Go/Rust code safely
3. ✅ 15+ tools implemented and tested
4. ✅ Planning engine produces structured plans for TEST A-H
5. ✅ Cross-department teams form and collaborate via EventBus
6. ✅ Unified Project Builder delivers TEST A-H with evidence
6. ✅ Game dev detects Godot/Unity/Unreal honestly
7. ✅ Security scans find planted vulnerabilities in test repo
8. ✅ 3D HQ shows real-time work activity (not simulated)
9. ✅ Full audit trace for every autonomous execution
10. ✅ All TEST A-H pass with files, logs, artifacts documented

---

## Next Steps

1. **Immediate**: Create `backend/execution/sandbox.py` with `SandboxExecutor`
2. **Immediate**: Extend database with `employee_skills`, `company_teams`, enhanced traces
3. **Week 1**: Implement core tools (`repo_search`, `ast_symbols`, `build_check`, `test_runner`)
4. **Week 1**: Build `PlanningEngine` with structured work process
5. **Week 2**: Skill verification via automated test execution
6. **Week 2**: Team formation API and handoff protocol
7. **Week 3**: Project Builder MVP with workspace inspection
8. **Week 4+**: Specialized capability modules

---

*Document Version: 1.0*
*Author: NEURON Architecture Team*
*Classification: Internal - Implementation Plan*