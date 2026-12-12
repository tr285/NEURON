# NEURON TITAN X — PHASE 1 PHASE 2 IMPLEMENTATION PLAN

**Audit Date:** 2026-12-11  
**Git Commit:** 32a9b51  
**Branch:** titan-x  

---

## Executive Summary

This plan translates the Phase 1 audit findings and target architecture into a **prioritized, sequenced implementation roadmap** for Phase 2. The plan respects the migration principle: **preserve and extend existing components; replace only where fundamentally insufficient**.

**Phase 2 Goal:** Unify the 120-employee company, autonomous coding engine, and Living World into a single end-to-end engineering loop that works on both desktop and hosted web.

---

## Phase 2 Structure

| Sprint | Theme | Duration | Focus |
|--------|-------|----------|-------|
| **Sprint 1-2** | Core Unification | 2 weeks | Runtime config, unified workforce, tool execution, Living World bridge |
| **Sprint 3-4** | AI Infrastructure | 2 weeks | Local providers, cross-provider fallback, rate limits, employee model chains |
| **Sprint 5-6** | NEURON Studio MVP | 2 weeks | Monaco, xterm.js, file tree, git, preview, multi-agent panel |
| **Sprint 7-8** | Hosted Readiness | 2 weeks | DB abstraction, sandbox backend, vault, deployment configs |

**Total: 8 weeks (2 months)**

---

## Sprint 1-2: Core Unification (Weeks 1-4)

### Sprint 1: Runtime Config + Unified Workforce Engine

#### Deliverables
1. **`runtimeConfig.ts`** (shared desktop/web)
   - `getApiBase()` / `getWsBase()` with priority: `VITE_API_BASE_URL` → Tauri → `window.location.origin`
   - Replace 5 hardcoded `http://127.0.0.1:8765/api/v1` occurrences
   
2. **Backend `runtime_mode` config** (`backend/core/config.py`)
   - `Literal["desktop", "server"]` with `bind_host`, `cors_origins`, `require_auth` properties
   - Desktop: loopback, no auth required; Server: `0.0.0.0`, auth required

3. **`UnifiedWorkforceEngine`** (new `backend/company/workforce_engine.py`)
   - Single async engine replacing `CompanyOrchestrator` + `ConcurrentWorkforceEngine`
   - Dependencies injected: `ToolRegistry`, `SandboxManager`, `FilePatchEngine`, `GitManagementEngine`, `VerificationGate`, `ModelRouter`, `InferencePool`, `EventBus`, `LivingWorldBridge`, `PermissionManager`
   - Iterative tool-calling loop per employee task

4. **Tool Allowlist Enforcement** (`backend/tools/registry.py`)
   - `ToolRegistry.execute(tool_name, params, employee_id)` checks `tools_allowlist_json`
   - Raises `PermissionDeniedError` if not allowed
   - Audit log entry on denial

#### Acceptance Criteria
- [ ] Desktop and web apps both use `runtimeConfig.ts` (no hardcoded URLs)
- [ ] Backend starts in `desktop` mode (loopback) and `server` mode (0.0.0.0 + auth)
- [ ] Single `UnifiedWorkforceEngine` executes employee tasks with tool calls
- [ ] Employee without `file_write` in allowlist → `write_file` denied → audit log

---

### Sprint 2: Workspace Tools + Verification + Living World Bridge

#### Deliverables
1. **7 Workspace Tools** (new in `backend/tools/engineering.py`)
   - `ReadFileTool` — read file content (with project boundary check)
   - `WriteFileTool` — create new file
   - `EditFileTool` — unified diff patch (uses `FilePatchEngine`)
   - `DeleteFileTool` — delete file
   - `ListFilesTool` — directory tree
   - `GrepSearchTool` — regex search in project
   - `GitOpsTool` — status, diff, commit, branch, log (uses `GitManagementEngine`)

2. **VerificationGate Repair** (`backend/company/verification_gate.py`)
   - Accept `commands_to_run` from task context (pytest, tsc, build, lint)
   - Execute in `SandboxManager` with project cwd
   - Attach real exit codes, stdout, stderr to task result
   - Fail task if verification commands fail

3. **LivingWorldBridge Replacement** (`backend/autonomous/living_world_bridge.py`)
   - **REMOVE** `get_simulated_activity()` entirely
   - **STRICT CONTRACT** matching `WorkActivityVisual.tsx`:
     ```typescript
     interface WorkActivity {
       employee_id: string;           // UUID, not name
       employee_name: string;
       task_type: "coding" | "researching" | "debugging" | "reviewing" | "testing" | "collaborating" | "meeting" | "waiting" | "offline";
       description: string;
       timestamp: string;             // ISO 8601
       build_status: { status: "passing" | "failing" | "building"; last_run: string };
       test_status: { status: "passing" | "failing" | "running"; last_run: string };
       deploy_status: { status: "deployed" | "failed" | "pending"; last_run: string };
       modified_files: string[];
       active_tool: string | null;
       progress: number;              // 0-100
     }
     ```
   - `emit_work_activity(activity)` called by all executors
   - `get_visual_state(user_scope)` queries DB (no simulation)

4. **Event Producers Wired** (all executors)
   - `UnifiedWorkforceEngine` → task start/complete, tool call, file change
   - `AutonomousCodingEngine` → patch, test, build, lint
   - `SandboxManager` → terminal command, exit code
   - `VerificationGate` → verification result

#### Acceptance Criteria
- [ ] Employee assigned coding task → uses `EditFileTool` → `FilePatchEngine` applies → `GitOpsTool` commits
- [ ] `VerificationGate` runs `pytest` → real exit code attached → task fails if tests fail
- [ ] Living World shows **zero simulated data** — only real employee activity
- [ ] Click 3D employee → opens Studio at their active file/terminal
- [ ] All 14+ work states visualized distinctly (color, posture, badge)

---

## Sprint 3-4: AI Infrastructure (Weeks 5-8)

### Sprint 3: Local Providers + Cross-Provider Routing

#### Deliverables
1. **Local Provider Registration** (`backend/cognitive/online_registry.py`)
   - `register_local_providers()` called on startup
   - Registers Ollama, llama.cpp, MLX, ONNX models from `discover_free_models()`
   - Stores in DB with `provider_name="local"`, `tier="local"` (Tier 0 priority)

2. **Model Capability Extensions** (`backend/cognitive/online_registry.py`)
   - Add `supports_tool_calling: bool`, `max_output_tokens: int`, `cost_per_1m_*_usd: float`
   - Populate for all 100+ models

3. **ModelRouter Enhancements** (`backend/cognitive/router.py`)
   - Score `supports_tool_calling` for agent tasks
   - Cross-provider fallback chain (not just single provider)
   - Employee-aware routing (respects `EmployeeModelAssignment.fallback_chain`)

4. **InferencePool Local Adapter** (`backend/cognitive/inference_pool.py`)
   - Instantiate `LocalModelAdapter` for local models
   - Priority queue: Local (Tier 0) → Cloud Free (Tier 1) → Cloud Paid (Tier 4, opt-in)

#### Acceptance Criteria
- [ ] Start Ollama with `llama3.2:3b` → model appears in `OnlineModelRegistry` → employee routes to it
- [ ] Employee with `supports_tool_calling=true` model → tool calls work
- [ ] OpenRouter rate limited → employee auto-failover to NVIDIA NIM / Gemini / Local
- [ ] Local models have zero cost, zero latency priority

---

### Sprint 4: Employee Model Chains + Rate Limit Engine

#### Deliverables
1. **EmployeeModelAssignment Fallback Chains** (`backend/company/employee_model_service.py`)
   - Populate `employee_model_assignments` for all 120 employees
   - Per-employee `fallback_chain`: `[{provider, model, trigger}, ...]`
   - Triggers: `rate_limit`, `failure`, `cost`, `capability`
   - `rate_limit_tier` per employee for quota allocation

2. **Rate Limit Engine Repair** (`backend/cognitive/online_registry.py`)
   - Parse `Retry-After` header (seconds or HTTP-date)
   - Exponential backoff with jitter (base 2s, max 60s)
   - Per-model counters (not just per-provider)
   - Auto-expiry of cooldown (no permanent `quota_exhausted=1`)
   - Cross-provider fallback on rate limit

3. **Inference Logging** (`company_inference_log` table)
   - Log every inference: employee_id, task_id, provider, model, tokens, latency, cost, status
   - Per-employee quota tracking

#### Acceptance Criteria
- [ ] All 120 employees have `employee_model_assignments` with fallback chains
- [ ] Simulated 429 with `Retry-After: 30` → provider recovers in 30s → employees route to next provider
- [ ] Per-model rate limits tracked independently
- [ ] Inference logs show zero-cost local model usage

---

## Sprint 5-6: NEURON Studio MVP (Weeks 9-12)

### Sprint 5: Editor + Terminal + File Tree

#### Deliverables
1. **Monaco Editor Integration** (`apps/desktop/src/components/studio/`)
   - `@monaco-editor/react` with multi-tab buffer management
   - Syntax highlighting, dirty-state tracking, save/revert
   - Employee edit lock indicators (file locked by employee X)
   - **Monaco DiffEditor** for inspecting employee patches before approval

2. **xterm.js PTY Terminal** (`apps/desktop/src/components/studio/Terminal.tsx`)
   - `@xterm/xterm` + `@xterm/addon-fit` + `@xterm/addon-web-links`
   - WebSocket PTY stream (`ws://.../terminal/ws`) backed by `SandboxManager`
   - Per-project cwd confinement + secret redaction
   - Test/build output streaming with ANSI colors

3. **Project File Tree** (`apps/desktop/src/components/studio/FileTree.tsx`)
   - Hierarchical lazy-loaded (`GET /projects/{id}/tree?path=`)
   - File CRUD: create, rename, delete (permission-gated)
   - Context menu: open in editor, reveal in finder, copy path

4. **Studio Layout** (`apps/desktop/src/pages/StudioPage.tsx` — NEW)
   - Replaces `AutonomousCodingPage` as primary IDE
   - Resizable panels: File Tree | Editor (tabs) | Terminal | AI Chat | Multi-Agent
   - Persists panel sizes in localStorage

#### Acceptance Criteria
- [ ] Open project → file tree loads → click file → opens in Monaco tab
- [ ] Edit file → dirty indicator → Save → `WriteFileTool` called → file updated
- [ ] Terminal runs `npm test` → streaming output → exit code shown
- [ ] Employee patches file → DiffEditor shows changes → Approve/Reject buttons

---

### Sprint 6: Git + Preview + Multi-Agent Panel

#### Deliverables
1. **Git Panel** (`apps/desktop/src/components/studio/GitPanel.tsx`)
   - Branch selector, status (staged/unstaged), diff view
   - Commit message input + commit
   - Rollback to checkpoint (uses `GitManagementEngine` checkpoints)
   - Push/pull (if remote configured)

2. **Live App Preview** (`apps/desktop/src/components/studio/PreviewPane.tsx`)
   - Managed dev server per project (port allocation + health check)
   - Sandboxed `<iframe>` with `Content-Security-Policy`
   - Console/error bridge (capture `console.error` → show in Studio)
   - Responsive viewport toggle (mobile/desktop)

3. **Multi-Agent Panel** (`apps/desktop/src/components/studio/MultiAgentPanel.tsx`)
   - Live view: which employees hold file locks
   - Active tool calls per employee (streaming)
   - Thinking stage indicators (from `ThinkingCycleViz`)
   - Handoff visualization (employee A → employee B)

4. **AI Conversation Panel** (`apps/desktop/src/components/studio/AIChatPanel.tsx`)
   - Multi-turn chat with streaming (`ModelRouter.route_and_stream`)
   - Context: active file, selection, terminal errors
   - Tool call inspection (expandable JSON)
   - "Apply to file" button for code suggestions

#### Acceptance Criteria
- [ ] Git panel shows branch, diff, commit works, rollback to checkpoint works
- [ ] Preview pane loads `npm run dev` app → console errors appear in Studio
- [ ] Multi-agent panel shows 120 employees, file locks, thinking stages
- [ ] AI chat suggests code → "Apply" → writes to file via `EditFileTool`

---

## Sprint 7-8: Hosted Readiness (Weeks 13-16)

### Sprint 7: Abstractions + Deployment Configs

#### Deliverables
1. **DatabaseRepository Abstraction** (`backend/database/repository.py`)
   - `SQLiteRepository` (current, sync)
   - `PostgresRepository` (asyncpg + pool, for hosted)
   - Factory: `get_repository(settings)` returns correct impl

2. **SandboxBackend Abstraction** (`backend/execution/sandbox_backend.py`)
   - `LocalProcessSandbox` (current subprocess)
   - `ContainerSandbox` (Docker `--network=none`, CPU/memory cgroups, ephemeral workspace)
   - Factory: `get_sandbox_backend(settings)`

3. **KeyStore Abstraction** (`backend/security/keystore.py`)
   - `MacOSKeyStore` (encrypted JSON + Keychain, desktop)
   - `VaultKeyStore` (HashiCorp Vault / AWS Secrets Manager, hosted)
   - Factory: `get_keystore(settings)`

4. **Deployment Configs**
   - `fly.toml` / `railway.json` for API + Workers
   - `wrangler.toml` for Cloudflare Pages (web app)
   - Dockerfile for API (multi-stage: builder → runtime)
   - GitHub Actions workflow for hosted deployment

#### Acceptance Criteria
- [ ] `NEURON_RUNTIME_MODE=server` → FastAPI uses Postgres, ContainerSandbox, VaultKeyStore
- [ ] `NEURON_RUNTIME_MODE=desktop` → SQLite, LocalProcessSandbox, MacOSKeyStore
- [ ] Docker image builds → runs on Fly.io/Railway → health check passes
- [ ] Web app deploys to Cloudflare Pages → calls production API

---

### Sprint 8: Multi-Tenant Auth + Monitoring + Polish

#### Deliverables
1. **Multi-Tenant Auth** (`backend/auth/`)
   - OAuth/OIDC providers (GitHub, Google, Microsoft)
   - MFA (TOTP)
   - Tenant isolation: `tenant_id` on all tables, row-level security
   - Super Admin: organization management, user impersonation

2. **Monitoring Stack**
   - Prometheus metrics endpoint (`/metrics`)
   - Grafana dashboards: API latency, queue depth, inference costs, employee utilization
   - Alerting: rate limits, error rates, disk space, queue backlog

3. **Structured Logging**
   - JSON logs to stdout (Loki compatible)
   - Correlation IDs across request/WS/task
   - Audit log export (GDPR/CCPA)

4. **Documentation + Polish**
   - Update `docs/INSTALL_GUIDE.md`, `USER_GUIDE.md`, `ADMIN_SETUP_GUIDE.md`
   - API reference (OpenAPI/Swagger UI)
   - Architecture decision records (ADRs)

#### Acceptance Criteria
- [ ] New user registers → OAuth → MFA → isolated workspace
- [ ] Super Admin creates tenant → invites users → manages quotas
- [ ] Grafana shows real-time employee utilization, inference costs
- [ ] Logs queryable in Loki with correlation IDs
- [ ] All Phase 1 reports updated with Phase 2 status

---

## Dependencies & Sequencing

```
Sprint 1 (Runtime + Unified Engine)
    │
    ├──→ Sprint 2 (Tools + Verification + Living World Bridge)
    │         │
    │         ├──→ Sprint 3 (Local Providers + Routing)
    │         │         │
    │         │         ├──→ Sprint 4 (Employee Chains + Rate Limits)
    │         │         │
    │         │         └──→ Sprint 5 (Studio: Editor + Terminal + File Tree)
    │         │                   │
    │         │                   └──→ Sprint 6 (Studio: Git + Preview + Multi-Agent)
    │         │
    │         └──→ Sprint 7 (Abstractions + Deploy Configs)
    │                   │
    │                   └──→ Sprint 8 (Multi-Tenant + Monitoring + Polish)
    │
    └──→ (Parallel) Sprint 3-4 can start after Sprint 1 delivers UnifiedWorkforceEngine
```

**Critical Path:** Sprint 1 → Sprint 2 → Sprint 5 → Sprint 6 → Sprint 7 → Sprint 8  
**Parallel Track:** Sprint 3-4 (AI Infra) can run in parallel with Sprint 5-6 (Studio) after Sprint 1-2 complete.

---

## Resource Requirements

| Role | Sprint 1-2 | Sprint 3-4 | Sprint 5-6 | Sprint 7-8 |
|------|------------|------------|------------|------------|
| Backend Engineer (Python/FastAPI) | 2 | 2 | 1 | 2 |
| Frontend Engineer (React/TypeScript) | 1 | 0 | 2 | 1 |
| DevOps/Platform Engineer | 0 | 0 | 0 | 2 |
| 3D/Three.js Engineer | 0 | 0 | 0.5 | 0 |
| QA/Testing | 0.5 | 0.5 | 1 | 1 |

---

## Risk Mitigation

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Tool-calling loop complexity | High | High | Start with single-tool tasks; add multi-tool iteration incrementally |
| Living World contract mismatch | Medium | High | Define TypeScript/Python shared types; contract tests |
| Local provider discovery reliability | Medium | Medium | Cache discovered models; fallback to cloud if local unavailable |
| Container sandbox on macOS CI | Low | Medium | Use GitHub Actions `ubuntu-latest` for container tests |
| Schema migrations for new tables | Low | High | Use `database/migrator.py` with checksums; test rollback |

---

## Definition of Done (Phase 2 Complete)

- [ ] **Unified Workforce:** 120 employees execute real coding tasks with tool calls
- [ ] **Living World Real-Time:** Zero simulation; click employee → Studio at their file
- [ ] **NEURON Studio:** Monaco + xterm.js + File Tree + Git + Preview + Multi-Agent + AI Chat
- [ ] **Free-First Inference:** Local (Tier 0) → Cloud Free (Tier 1) → Cross-provider fallback
- [ ] **Hosted Deployable:** `runtime_mode=server` works on Fly.io/Railway with Postgres, ContainerSandbox, Vault
- [ ] **Web App Live:** Cloudflare Pages deployment → production API
- [ ] **Tests Pass:** 129+ tests passing (update 3 schema version assertions)
- [ ] **Docs Updated:** All `docs/*.md` reflect Phase 2 architecture

---

## Immediate Next Steps (Week 1)

1. **Create `runtimeConfig.ts`** and replace 5 hardcoded URLs
2. **Add `runtime_mode` to `backend/core/config.py`**
3. **Begin `UnifiedWorkforceEngine` implementation** (skeleton with DI)
4. **Remove `get_simulated_activity()`** from `company_routes.py` and `living_world_bridge.py`
5. **Define `WorkActivity` TypeScript/Python shared types** for contract alignment

---

## Approval Gates

| Gate | Criteria | Reviewer |
|------|----------|----------|
| **Sprint 2 Complete** | Unified engine executes tool calls; Living World shows real data only | Tech Lead |
| **Sprint 4 Complete** | Local providers registered; cross-provider fallback works | AI Infra Lead |
| **Sprint 6 Complete** | Studio MVP functional end-to-end | Product + Eng Lead |
| **Sprint 8 Complete** | Hosted deployment works; multi-tenant auth; monitoring live | Platform Lead |
| **Phase 2 Complete** | All DoD criteria met; docs updated | Architecture Review Board |

---

**Phase 2 Start:** Upon approval of this plan  
**Target Phase 2 End:** 8 weeks from start  
**Phase 3 Planning:** Begins Sprint 6 (Living World visual redesign, realistic characters, PBR materials)