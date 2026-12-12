# NEURON TITAN X — PHASE 1 ARCHITECTURE & GAP AUDIT REPORT
## Core Product Vision Addendum Assessment (Discovery & Planning Only)

> **Phase 1 Scope Compliance:** No application code was modified or deleted during this audit. All findings are grounded in direct inspection of the NEURON repository and existing Phase 0.1 diagnostic artifacts (`reports/PHASE_0_1_*.md`).

---

## Executive Summary

NEURON TITAN X already possesses substantial foundational infrastructure across three separate subsystems:
1. **A 120-employee autonomous company registry & scheduler** (`backend/company/catalog.py`, `registry.py`, `orchestrator.py`, `workforce_engine.py`, `autonomous_worker.py`, SQLite migrations `016`–`020`).
2. **A deterministic multi-agent coding engine** (`backend/coding/coding_engine.py`, `patch_engine.py`, `execution_engine.py`, `git_engine.py`, `verification_engine.py`, `debugging_engine.py`) plus **sandboxed domain tool classes** (`backend/tools/*.py`, `backend/execution/sandbox.py`).
3. **A multi-provider free-tier AI model registry & 3D Living World UI** (`backend/cognitive/online_registry.py`, `router.py`, `inference_pool.py`, `apps/desktop/src/pages/LivingWorldPage.tsx`, `HQHumanWorkforce3D.tsx`, `AutonomousCodingPage.tsx`).

**Core Architectural Finding:** Today, these three subsystems are **not unified into an end-to-end engineering loop**.
- The **120 AI employees** (`AutonomousEmployeeWorker` and `ConcurrentWorkforceEngine`) only run single-shot LLM text generation with read-only FTS5 file search (`indexing_pipeline.search_files`) and produce Markdown deliverables — they are **not wired** to `tool_registry`, `SandboxExecutor`, `FilePatchEngine`, `ExecutionEngine`, or `GitManagementEngine`.
- Real file patching and test execution live exclusively inside `backend/coding/coding_engine.py`, which only orchestrates 6 legacy collective agent IDs (`agent-orion`, `agent-atlas`, `agent-nova`, `agent-echo`, `agent-sage`, `agent-aegis`) rather than the 120-employee workforce.
- The **frontend (`apps/desktop`)** lacks an interactive IDE (no Monaco editor, no file CRUD explorer, no xterm.js PTY terminal, no live app/browser preview, no inline diff review, no debugger) and hardcodes `http://127.0.0.1:8765/api/v1` across four separate files, preventing hosted web deployment.

---

## A. Existing vs. Required NEURON Studio Capabilities

| # | Required Capability | Current Repo State | Gap / Missing Capability |
|---|---|---|---|
| 1 | **Monaco code editor** | Not installed (`apps/desktop/package.json` has no Monaco dependency). `ExplorerPage.tsx` and `AutonomousCodingPage.tsx` only show metadata/diffs. | Add `@monaco-editor/react` (or `monaco-editor`), multi-tab buffer management, syntax highlighting, dirty-state tracking, save/revert, and employee edit lock indicators. |
| 2 | **Project & folder explorer** | `ExplorerPage.tsx` lists flat FTS5 `IndexedFile` rows & AST symbols read-only; `AutonomousCodingPage.tsx` shows `RepositoryMapData` aggregate counts only. | Hierarchical lazy-loaded directory tree API (`GET /projects/{id}/tree`) + file content read/write endpoints scoped to approved project roots. |
| 3 | **File create, edit, rename, delete** | `FilePatchEngine` (`backend/coding/patch_engine.py`) applies patches during coding tasks only; `UserProfileContext` (`backend/auth/isolation.py`) has profile-only file CRUD. No Studio file CRUD UI/API. | Expose permission-gated project file CRUD APIs (`POST/PUT/PATCH/DELETE /projects/{id}/files`) with `validate_project_path` traversal protection and audit logging. |
| 4 | **Integrated terminal** | `AutonomousCodingPage.tsx` (`tab === "terminal"`) renders read-only historical `cmdHistory` logs. No interactive shell/PTY exists. | Add `xterm.js` (`@xterm/xterm`) in frontend + WebSocket PTY stream (`ws://.../terminal/ws`) backed by `SandboxExecutor` / policy-checked PTY sessions. |
| 5 | **Git integration** | `GitManagementEngine` (`backend/coding/git_engine.py`) creates branches/checkpoints internally during `AutonomousCodingEngine` runs; `AutonomousCodingPage.tsx` displays `git_branch` badge only. | Expose Git status, staged/unstaged diff, branch switcher, commit, merge, and revert APIs + Studio Git panel. |
| 6 | **Live application preview** | None. | Managed dev-server runner per project (port allocation + stdout/stderr stream + embedded preview panel with reload/port indicator; reverse-proxied in hosted web mode). |
| 7 | **Browser preview** | None (`backend/lab/computer_control.py` is Mac UI control, not an embedded web preview). | Embedded Studio preview pane (sandboxed `<iframe>` / Tauri webview frame) with URL bar, console/network capture bridge, and responsive viewport toggle. |
| 8 | **AI conversation panel** | `AutonomousCodingPage.tsx` has a single `<textarea>` task dispatcher (`Run Task`); `AccountPage`/`CompanyPage` have command inputs. | Multi-turn contextual AI chat panel attached to active files/selections/terminal errors, supporting streaming (`ModelRouter.route_and_stream`) and tool-call inspection. |
| 9 | **Multi-agent coding panel** | `AutonomousCodingPage.tsx:413` hardcodes 6 static collective badges (`ORION`, `ATLAS`, `NOVA`, `ECHO`, `SAGE`, `AEGIS`). `EmployeeWorkspacePanel.tsx` inspects 120 employees separately. | Live multi-employee Studio panel showing which of the 120 employees hold file locks, active tool calls, thinking stages, and handoffs on the current project. |
| 10 | **Diff viewer** | `AutonomousCodingPage.tsx:728` renders raw `<pre>{p.unified_diff}</pre>` from `activeTask.plan.previews`. | Interactive side-by-side / inline Monaco DiffEditor with per-hunk and per-file accept/reject controls prior to disk commit/merge. |
| 11 | **Code review** | `AutonomousCodingPage.tsx:535` displays a single summary banner from `SAGE + AEGIS` (`approved` / vulnerability count). | Line-anchored review annotations linked to employee reviewers (`dept-qa`, `dept-security`, `dept-engineering`) with resolve/request-changes actions. |
| 12 | **Error diagnostics** | `diagnostics.ts` tracks frontend connectivity logs only. No compiler/linter/LSP diagnostics panel. | Aggregate `tsc`, `ruff`/`mypy`, `pytest`, and build stderr into structured file:line diagnostics rendered as Monaco markers + Studio Problems drawer. |
| 13 | **Debugging tools** | `AutonomousDebuggingEngine` (`backend/coding/debugging_engine.py`) performs automated LLM patch-retry loops on test failures; no interactive debugger. | Interactive stack-trace parser, test-failure jump-to-line, and optional DAP (Debug Adapter Protocol) integration for Python/Node in Phase 3+. |
| 14 | **Test execution** | `ExecutionEngine` (`backend/coding/execution_engine.py`) runs allowlisted test commands synchronously per task; `TestRunnerTool` exists in `backend/tools/engineering.py`. | Dedicated Studio Test Explorer panel with suite discovery, single-test/file re-run, live streaming output, and coverage badge. |
| 15 | **Build & deployment controls** | `BuildCheckTool`, `DockerTool`, `KubernetesTool`, `TerraformTool`, `CICDTool` exist in `backend/tools/`; `ReleaseManager` exists in `backend/coding/`; UI shows read-only counts (`engSummary`). | Interactive Build/Release/Deploy drawer wired to approval gates (`require_approval`), artifact logs, and environment target selection. |
| 16 | **Checkpoints & rollback** | Per-task rollback button (`rollbackCodingTask`) in `AutonomousCodingPage.tsx:501` using `git_checkpoint_sha`. | Timeline of named workspace checkpoints (pre-task, per-employee step, manual snapshot) with file-level diff & one-click restore. |
| 17 | **File change tracking** | `coding_tasks` stores `plan.previews` per collective task; 120-employee `company_tasks` tracks zero file changes. | Unified `project_file_changes` ledger attributing every create/modify/delete/patch event to `employee_id`, `task_id`, `tool_execution_id`, and `checkpoint_sha`. |
| 18 | **Task & agent activity monitoring** | Split across `ExecutiveCommandPage.tsx`, `CompanyPage.tsx`, `AutonomousCodingPage.tsx`, and `LivingWorldPage.tsx`; `CommandBar.tsx` omits `explorer`, `activity`, `reports`, `admin`, `account`. | Unified Studio activity drawer + consolidated navigation shell linking Studio directly to Executive Command and Living HQ. |

---

## B. Actual vs. Required 120 AI Employee Capabilities

### What Exists and Is Reusable
- **120-Employee Registry (`database/migrations/016_titan_x_company.sql`, `backend/company/catalog.py`, `backend/company/registry.py`):**
  - All 120 employees across 12 departments and 11 floors are seeded and verified in SQLite (`company_employees`, `company_departments`, `company_floors`).
  - Each record already stores: `id`, `employee_code`, `name`, `role` (job title), `department_id`, `manager_id`, `floor_number`, `workstation_id`, `personality`, `skills_json`, `tools_allowlist_json`, `system_prompt`, `memory_namespace`, `status`, `current_task_id`, `performance_score`, `tasks_completed`, `tasks_failed`, `is_paused`.
- **Per-Employee Model Config & Usage (`database/migrations/020_titan_x_employee_models.sql`, `backend/company/employee_model_service.py`):**
  - `employee_model_assignments` stores `primary_model_id`, `primary_provider`, `fallback_model_id`, `fallback_provider`, `role_category`, `task_permissions_json`, `usage_count`, `last_used_at`.
  - `company_inference_log` records per-employee inference calls, tokens, latency, and status.
- **Communication & Learning (`backend/company/comms.py`, `learning.py`, `training.py`, `database/migrations/016` & `019`):**
  - `company_channels`, `company_messages` (token/message budgets), `company_learning_records`, `company_instruction_proposals`, `employee_skills`, `skill_verification_jobs`.
- **Concurrent Scheduler (`backend/company/workforce_engine.py`):**
  - Priority heap queue, dependency checks (`depends_on`), duplicate-job prevention, circular-delegation tracking, bounded worker semaphore (`max_concurrent_workers=12`), bounded model semaphore (`max_concurrent_model_requests=4`).

### Critical Gaps Between Current and Required Capabilities
1. **No Real Tool Execution Loop for the 120 Employees:**
   - `AutonomousEmployeeWorker.execute_task()` (`backend/company/autonomous_worker.py:289-480`) only calls `indexing_pipeline.search_files()` (read-only) and runs one `model_router.route_and_generate()` call to produce text. It has **no** reference to `tool_registry`, `SandboxExecutor`, `FilePatchEngine`, or `ExecutionEngine`.
   - `ConcurrentWorkforceEngine._run_inference_task()` (`backend/company/workforce_engine.py:400-482`) similarly performs a single raw chat completion (`messages` with system + title), and `_run_deterministic_task()` / `_run_collaboration_task()` (`lines 483-496`) are placeholder `asyncio.sleep(...)` stubs returning static strings.
2. **Tools Exist in `backend/tools/` But Are Disconnected from Execution:**
   - 18 tool classes are registered in `backend/main.py:383-406` (`RepoSearchTool`, `ASTSymbolsTool`, `BuildCheckTool`, `TestRunnerTool`, `SecurityScanTool`, `RBACVerificationTool`, `ModelRouterTool`, `BenchmarkRunnerTool`, `RAGPipelineTool`, `DataPipelineTool`, `DockerTool`, `KubernetesTool`, `TerraformTool`, `CICDTool`, `GameEngineDetectorTool`, `GodotBuildTool`, `UnityBuildTool`, `BlenderTool`).
   - However, **no file-editing/writing/git tools** (`write_file`, `edit_file`, `delete_file`, `git_ops`) exist in `backend/tools/`, and neither `AutonomousEmployeeWorker`, `ConcurrentWorkforceEngine`, nor `PlanningEngine` (`backend/autonomous/planning_engine.py`, which stores `self.tool_registry` at line 102) actually invokes `tool.execute(...)`.
   - `tool_execution_logs` and `sandbox_execution_records` tables exist in `019_phase5_autonomous_engine.sql`, but are not populated by employee task runs.
3. **Dual Disconnected Orchestration Paths:**
   - `CompanyOrchestrator` (`backend/company/orchestrator.py`) uses `threading.Semaphore` + `AutonomousEmployeeWorker` (sync/threaded).
   - `ConcurrentWorkforceEngine` (`backend/company/workforce_engine.py`) uses `asyncio` workers + direct `ModelRouter` calls.
   - `UnifiedProjectBuilder` (`backend/autonomous/project_builder.py`) calls `CompanyOrchestrator.assign_employee_task()`, so its `DEVELOPMENT`, `TESTING`, `SECURITY_REVIEW`, `BUILD`, and `DEPLOYMENT_PREP` phases only generate prose descriptions instead of real code patches, tests, scans, and build artifacts.
4. **`tools_allowlist_json` & Communication Permissions Not Enforced at Tool Boundary:**
   - `company_employees.tools_allowlist_json` and `employee_model_assignments.task_permissions_json` exist in SQLite, but tool-level RBAC enforcement before executing sandbox commands/file writes is not yet wired into an agent tool-calling loop.

---

## C. Current vs. Required Distributed AI Infrastructure

### Evaluated Providers & Current Implementation (`backend/cognitive/`)
| Provider | Current State in Repo | Gaps / Required Enhancements |
|---|---|---|
| **Google Gemini** | Pre-seeded in `OnlineModelRegistry` (`gemini-2.5-flash`, `gemini-2.5-pro`, `https://generativelanguage.googleapis.com/v1beta`, `GEMINI_API_KEY`). | Not mapped in `EmployeeModelService.ROLE_MODEL_MAP`; lacks tool/function-calling schema adapter and per-minute RPM/TPM quota tracker. |
| **NVIDIA NIM** | Pre-seeded in `OnlineModelRegistry` (`prov-nvidia`, `https://integrate.api.nvidia.com/v1`, `NVIDIA_API_KEY`) + dynamic `/models` discovery in `backend/integrations/nvidia/registry.py`. | `DEFAULT_PROVIDER_CONFIGS` starts `nvidia.models = []` until explicit refresh; needs auto-discovery on startup when key is present + tool-calling format normalization. |
| **OpenRouter (Free)** | Pre-seeded (`:free` models including Nemotron Ultra/Lightning/Nano, Flint 1.1, Qwen 2.5 Coder 32B, Llama 3.3 70B, `openrouter/free`). Currently **hard-pinned** as the sole provider for all 120 employees in `employee_model_service.py:36`. | Over-reliance on a single provider (`openrouter`) causes 429 bottlenecks when multiple employees run concurrently. Must allow cross-provider fallback (OpenRouter ↔ Gemini ↔ NVIDIA ↔ Groq ↔ HF ↔ Local). |
| **Hugging Face Inference** | Pre-seeded (`https://router.huggingface.co/v1`, `HF_TOKEN`, Qwen 2.5 Coder 32B, DeepSeek V3/R1, Llama 3.3 70B) + `discover_free_models` in `model_discovery.py`. | `AutonomousEmployeeWorker._resolve_preferred_provider()` defaults to `"huggingface"` if available, bypassing `EmployeeModelService` assignments! Needs unified routing policy. |
| **Groq / Cloudflare** | Pre-seeded (`groq` OpenAI-compatible; `cloudflare` Workers AI). | Not included in employee routing policies or automatic cross-provider fallback tiers. |
| **Local Models (Ollama, llama.cpp, MLX, ONNX)** | Adapters implemented in `backend/cognitive/local_providers.py` + `model_discovery.py`. | **Not wired into `ModelRouter` or `OnlineModelRegistry`!** `ModelRouter.select_candidates()` only queries `OnlineModelRegistry.list_available_models()`, and `InferencePool` imports `LocalModelAdapter` without instantiating it. |
| **Custom OpenAI-Compatible Endpoints** | `OnlineProviderAdapter` supports `provider_type="openai_compatible"`, but only for hardcoded `DEFAULT_PROVIDER_CONFIGS`. | Add runtime provider registration API/UI (`POST /models/providers/custom`) with SSRF validation, base URL health probe, and `/models` discovery. |

### Cross-Cutting Model Infrastructure Gaps
1. **Quota & Rate-Limit Handling (`online_registry.py:980-1010`):**
   - `record_failure()` sets a static `60s` cooldown on `rate_limited` and permanently sets `quota_exhausted = 1` on any 429 containing `"quota"`/`"exceeded"`/`"insufficient"` with no automatic reset timer, no `Retry-After` header parsing, and no per-model (vs per-provider) rate tracking.
2. **Task-Based Capability & Tool-Use Selection (`router.py:142-160`):**
   - `ModelCapability` tracks `supports_code`, `supports_planning`, `supports_structured_outputs`, `is_thinking_heavy`, `context_window`, `tier`, but lacks `supports_tool_calling` and `max_output_tokens`, which are essential for reliable multi-step coding agents.
3. **API Key Security (`backend/security/keychain.py`):**
   - `MacOSKeychainStore` stores keys in plaintext JSON (`data/provider_keys.json` with `0600`). Acceptable for single-user desktop, **must** be replaced/augmented with per-user AES-GCM/KMS-encrypted secret storage for hosted web deployments.
4. **Retry & Backoff:**
   - `ModelRouter.route_and_generate()` falls through candidates once without exponential backoff + jitter on transient 429/5xx errors.

---

## D. Current vs. Required Living World Integration

### Current State (`backend/autonomous/living_world_bridge.py`, `backend/api/company_routes.py`, `apps/desktop/src/components/world/`)
- `LivingWorldPage.tsx` (3,024 lines) and `HQHumanWorkforce3D.tsx` render a full 11-floor 3D headquarters with 120 instanced/rigged characters (`characterCatalog120.ts`), meeting rooms, and tech labs.
- `WorldStateContext.tsx` subscribes to `ws://127.0.0.1:8765/api/v1/events/ws` and refreshes dashboard/employee/project state when `company_*`, `task_*`, `agent_*`, or `simulation_*` events arrive.
- `WorkforceEngine` calls `living_world_bridge.record_task_started()` / `record_task_completed()`.

### Identified Disconnects & Bugs
1. **Simulated Fallback Still Exists (`company_routes.py:743-780`, `living_world_bridge.py:317-356`):**
   - `get_simulated_activity()` generates `random.random()` fake states, fake employee names (`"Aarav Sharma"`, `"Elena Vance"`), and fake tools (`["vscode", "git", "terminal", "docker", "k8s"]`) whenever `living_world_bridge` is uninitialized. Must be removed/disabled in production so Living World never fabricates work.
2. **Schema Mismatch Between Backend Bridge & Frontend Overlay:**
   - `LivingWorldVisualBridge.get_visual_state()` returns `recent_activities` with `{activity_id, employee_name, activity_type, description, progress, status, tools_used}` and string `build_status`.
   - `WorkActivityVisual.tsx:14-26` expects `{employee_id, employee_name, task_type, description, timestamp}` and object `build_status: {status, last_run}`. Consequently, per-employee 3D activity overlays cannot bind cleanly to real `employee_id`s or build/test states.
3. **Missing Event Sources:**
   - `CompanyOrchestrator`, `AutonomousCodingEngine`, `AutonomousEmployeeWorker`, `SandboxExecutor`, and `backend/tools/*` do **not** emit `WorkActivity` updates to `LivingWorldVisualBridge` or `EventBus` for file writes, tool calls, terminal runs, or test/build status changes.
4. **State Granularity & Persistence:**
   - `LivingWorldVisualBridge` is in-memory only and not scoped by `user_scope`.
   - `HQHumanWorkforce3D.tsx:48` collapses states into `working | meeting | waiting_approval | paused | idle_seated | idle_lounge`, missing distinct visual states for **coding, researching, debugging, reviewing, testing, collaborating, waiting_for_tasks, offline** (many of which already exist in `apps/desktop/src/lib/employeeStatus.ts`).
   - `LivingWorldPage.tsx:301` polls `/company/living-world/activity` every 5 seconds via `setInterval` rather than streaming granular `employee_activity_updated` / `tool_call_recorded` WebSocket events.

---

## E. Missing Coding, Terminal, Browser & Execution Capabilities

1. **Workspace File & Git Tooling for Agents:**
   - `backend/tools/` lacks `read_file`, `write_file`, `edit_file`, `delete_file`, `list_dir`, `search_grep`, and `git_ops` tools bound to `AutonomousPermissionManager` + `FilePatchEngine` + project boundary checks (`validate_project_path`).
2. **Interactive PTY Terminal Streaming:**
   - `ExecutionEngine` (`backend/coding/execution_engine.py`) and `SandboxExecutor` (`backend/execution/sandbox.py`) only support batch `subprocess.run`/`Popen` and block shell operators (`[;&|<>]`, `BLOCKED_PATTERNS`). Real interactive development needs:
     - Streaming stdout/stderr over WebSocket for long-running builds, dev servers, and tests.
     - Controlled PTY session management for Studio's terminal tab with per-project `cwd` confinement and secret redaction (`redact_secrets`).
3. **macOS vs. Linux Sandbox Gaps (`backend/execution/sandbox.py:83-96`):**
   - `SandboxExecutor._apply_resource_limits()` uses `resource.RLIMIT_AS`, `RLIMIT_NPROC`, `RLIMIT_CPU` via `preexec_fn`, which does **not** enforce network isolation (`enable_network=False` is declared in `ResourceLimits` at line 28 but **not enforced** at OS level!) and `RLIMIT_AS` behaves inconsistently on macOS/Node/JVM runtimes. Hosted multi-tenant execution requires container/microVM isolation (Docker/gVisor/Firecracker) rather than host `subprocess`.
4. **Dev Server Lifecycle & Browser Preview Proxy:**
   - No process manager to start/stop/health-check generated web/API apps (`vite`, `next`, `uvicorn`, `node`), stream their logs, capture runtime console/network errors, and expose them safely in Studio's preview pane.
5. **Real Verification Gate Integration (`backend/company/verification_gate.py` & `autonomous_worker.py:466-477`):**
   - Currently `AutonomousEmployeeWorker` calls `_verification_gate.verify(..., commands_to_run=[])` — passing an empty command list! Verification must execute actual linters, typecheckers, builds, and tests in `SandboxExecutor`/`ExecutionEngine` and attach real exit codes/artifacts.

---

## F. Recommended Target Architecture

```text
+-----------------------------------------------------------------------------------+
|                        NEURON TITAN X UNIFIED CLIENT (React + Vite)               |
|  [Tauri Desktop Shell]  OR  [Hosted Web Browser]                                  |
|  RuntimeConfig (VITE_API_BASE / same-origin / WS token auth)                      |
|                                                                                   |
|  +-----------------------+  +-----------------------+  +-----------------------+  |
|  | NEURON Studio IDE     |  | Executive Command     |  | Living World 3D HQ    |  |
|  | - File Tree + CRUD    |  | - Objective Dispatch  |  | - 120 Employees       |  |
|  | - Monaco + DiffEditor |  | - 10-Phase Pipeline   |  | - Real Work States    |  |
|  | - xterm.js PTY        |  | - Approval Gates      |  | - Click -> Studio/Logs|  |
|  | - Live App Preview    |  | - Quota/Cost Monitor  |  | - Zero Simulated Data |  |
|  +-----------+-----------+  +-----------+-----------+  +-----------+-----------+  |
+--------------|--------------------------|--------------------------|--------------+
               | HTTPS + WSS (Bearer/Cookie JWT, per-user tenant scope)
+--------------v--------------------------v--------------------------v--------------+
|                        NEURON API & REALTIME GATEWAY (FastAPI)                    |
|  - Configurable Bind & CORS (Desktop: 127.0.0.1:8765 | Hosted: 0.0.0.0 + TLS)     |
|  - Auth & Tenant Isolation (JWT/Session + user_scope + per-user workspaces)       |
|  - Studio APIs: Files, Git, Diffs, Checkpoints, PTY WS, Preview Proxy, Events WS  |
+--------------+--------------------------+--------------------------+--------------+
               |
+--------------v--------------------------------------------------------------------+
|                  AUTONOMOUS ENGINEERING & WORKFORCE RUNTIME                       |
|                                                                                   |
|  UnifiedProjectBuilder (10-Phase DAG) <---> TeamOrchestrator (12 Depts / 120 Emp) |
|         |                                            |                            |
|         v                                            v                            |
|  ConcurrentWorkforceEngine (Single Unified Async Scheduler — deprecates sync dup) |
|         |                                                                         |
|         v                                                                         |
|  Agentic Tool-Calling Loop (per-employee role, system_prompt, tools_allowlist)    |
|    +--> ToolRegistry (read/write/edit/grep/git/test/build/security/devops/data)   |
|    +--> FilePatchEngine + Checkpoints + file-change ledger (employee attribution) |
|    +--> ExecutionEngine / SandboxManager (Desktop: local OS sandbox;              |
|                                           Hosted: per-tenant ephemeral container) |
|    +--> VerificationGate (real pytest/tsc/build exit codes before completion)     |
|         |                                                                         |
|         +--> EventBus (DB-backed sequence + user_scope) ---> WebSocket + Living   |
|                                                              World Visual State   |
+-----------------------------------------+-----------------------------------------+
                                          |
+-----------------------------------------v-----------------------------------------+
|                    DISTRIBUTED AI INFERENCE PLANE                                 |
|  EmployeeModelService (role policy) -> InferencePool (bounded concurrency/quotas) |
|    -> ModelRouter (capability + tool-use + retry/backoff + fallback chain)         |
|       +--> Cloud Free/API: Gemini | NVIDIA NIM | OpenRouter | HF | Groq | Custom  |
|       +--> Local Models:   Ollama | llama.cpp | MLX | ONNX (wired into registry!) |
|  Secrets Store: Desktop (0600 local store) | Hosted (Per-user KMS/AES-GCM vault)  |
|  Persistence:   Desktop (SQLite WAL)       | Hosted (PostgreSQL + S3/Volume store)|
+-----------------------------------------------------------------------------------+
```

### Web vs. Desktop Architecture Resolution
1. **Eliminate Hardcoded `127.0.0.1:8765`:** Centralize a single `getApiConfig()` module (`import.meta.env.VITE_API_BASE_URL` -> Tauri `127.0.0.1:8765` -> browser `window.location.origin`), removing hardcoded URLs in `apps/desktop/src/lib/api.ts`, `apps/desktop/src/api/client.ts`, `AdminPage.tsx`, and `AccountPage.tsx`.
2. **Backend Host & Auth:** Gate `validate_localhost_only` in `backend/core/config.py` so `desktop` mode enforces loopback while `server`/`hosted` mode binds `0.0.0.0` behind TLS reverse proxy, enforces JWT/session auth on all HTTP and WebSocket connections (`ws_auth.py`), and disables `get_simulated_activity` and unauthenticated dev bypasses when `environment == "production"`.
3. **Storage & Isolation:** Abstract `DatabaseManager` behind a dialect-neutral repository/pool layer (SQLite WAL for desktop, PostgreSQL for hosted multi-user) and isolate project workspaces per `(user_id, project_id)` with container/sandbox execution on hosted servers.

---

## G. Prioritized Phase 2 Implementation Plan

> Respects the migration principle: preserve the 120-employee registry, `OnlineModelRegistry`, `FilePatchEngine`, `ExecutionEngine`, `GitManagementEngine`, and 3D Living World assets; unify and extend rather than rewrite.

### Priority 1 — Connectivity, Runtime Stability & Environment-Agnostic Config (Unblocks Everything)
1. **Resolve Phase 0.1 Blockers (`RC-1`–`RC-6`):** Isolate `workforce_engine.start()` / `inference_pool.start()` event-loop blocking, fix WebSocket 403/middleware ordering in `backend/main.py` & `ws_auth.py`, remove silent `.catch(() => null)` swallowing, and surface Tauri sidecar spawn errors in `apps/desktop/src-tauri/src/lib.rs`.
2. **Unified API/WS Client Config:** Replace hardcoded `127.0.0.1:8765` in `lib/api.ts`, `api/client.ts`, `AdminPage.tsx`, and `AccountPage.tsx` with `runtimeConfig.ts` + authenticated WS token attachment.
3. **Backend Deployment Mode Config:** Add `runtime_mode: Literal["desktop", "server"]` in `backend/core/config.py` and configurable CORS origins via env.

### Priority 2 — Unify 120-Employee Execution with Real Coding & Tool Infrastructure
1. **Unify Scheduler & Coding Loop:** Give `AutonomousEmployeeWorker` / `ConcurrentWorkforceEngine` an iterative **tool-calling loop** backed by `ToolRegistry`, `FilePatchEngine`, `GitManagementEngine`, and `SandboxExecutor` (and deprecate the duplicate sync `CompanyOrchestrator` execution path or route it through the unified worker).
2. **Add Missing Workspace Tools:** Register `read_file`, `write_file`, `edit_file`, `delete_file`, `list_files`, `grep_search`, and `git_ops` in `backend/tools/engineering.py`, strictly enforcing `company_employees.tools_allowlist_json` and `validate_project_path`.
3. **Enforce Real Verification & Attribution:** Require `VerificationGate` to run actual project test/lint/build commands (`commands_to_run` populated from project stack) and record every modified file in a `project_file_changes` table linked to `employee_id`, `task_id`, and `git_checkpoint_sha`.
4. **Upgrade `UnifiedProjectBuilder`:** Wire its 10 phases (`Requirements -> Delivery`) to execute real code/test/security/build tools with user-visible pause/approve gates between phases.

### Priority 3 — NEURON Studio MVP (IDE Core in `apps/desktop`)
1. **Studio Workspace Layout:** Evolve `AutonomousCodingPage.tsx` into **NEURON Studio** (`studio` route) combining:
   - Collapsible Project File Tree (`GET/POST/PUT/DELETE /projects/{id}/files`).
   - Multi-tab **Monaco Editor** (`@monaco-editor/react`) + **Monaco DiffEditor** for inspecting employee edits before approval.
   - Interactive **xterm.js Terminal** (`@xterm/xterm`) connected to a policy-checked PTY WebSocket + test/build output streaming.
   - **Git & Checkpoints Panel** (branch, status, diff, commit, rollback).
   - **Live App / Browser Preview Pane** (managed dev-server runner + sandboxed iframe/webview + console error bridge).
   - **Multi-Employee Coding & AI Chat Panel** (live locks, active employee tool calls, thinking stages, diff approval queue).

### Priority 4 — Distributed AI Model Infrastructure Hardening
1. **Wire Local Providers & Discovery into `ModelRouter`:** Register discovered Ollama / llama.cpp / MLX / ONNX models from `local_providers.py` & `model_discovery.py` into `OnlineModelRegistry`/`ModelRouter` as first-class free candidates.
2. **Cross-Provider Employee Routing:** Update `EmployeeModelService` so employees can target Gemini, NVIDIA NIM, Hugging Face, Groq, OpenRouter, Custom OpenAI-compatible endpoints, and Local models with cross-provider fallback chains.
3. **Smart Rate-Limit & Quota Engine:** Parse `Retry-After`, add exponential backoff with jitter, track per-provider/per-model RPM/RPD counters with automatic cooldown expiry (replacing permanent `quota_exhausted=1` lockouts), and add `supports_tool_calling` capability metadata.
4. **Custom OpenAI-Compatible Provider UI/API & Encrypted Multi-User Key Vault.**

### Priority 5 — Real-Event Living World Synchronization
1. **Remove Simulated Activity:** Delete/disable `get_simulated_activity()` in `company_routes.py` & `living_world_bridge.py` and replace with DB-backed, `user_scope`-filtered `WorkActivity` state.
2. **Fix Bridge ↔ Frontend Contract:** Align `LivingWorldVisualBridge` payload with `WorkActivityVisual.tsx` (`employee_id`, `task_type`, `timestamp`, structured `build_status`/`test_status`/`deploy_status`, modified files, active tool name).
3. **Wire All Event Producers & Granular 3D States:** Emit `WorkActivity` + `EventBus` events on every employee tool call, file edit, terminal run, test, build, and review; map all real work states (`coding`, `researching`, `debugging`, `reviewing`, `testing`, `collaborating`, `meeting`, `waiting`, `offline`) into `HQHumanWorkforce3D.tsx` and allow clicking any 3D employee to jump directly to their active Studio file/diff/terminal stream.

### Priority 6 — Hosted Web Production Readiness & Sandboxing
1. **Container/MicroVM Execution Sandbox:** Implement pluggable `SandboxBackend` (`LocalProcessSandbox` for desktop; `Docker/ContainerSandbox` with `--network=none`, CPU/RAM cgroups, and ephemeral workspace mounts for hosted web).
2. **Database & Storage Abstraction:** Add PostgreSQL support alongside SQLite WAL and per-tenant encrypted secret storage for hosted multi-user deployment.
