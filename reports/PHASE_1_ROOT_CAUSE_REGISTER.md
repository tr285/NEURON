# NEURON TITAN X — PHASE 1 ROOT CAUSE REGISTER

**Audit Date:** 2026-12-11  
**Git Commit:** 32a9b51  
**Branch:** titan-x  

---

## Severity Definitions

| Level | Definition | SLA |
|-------|------------|-----|
| **P0** | Critical security or data-loss risk | Immediate |
| **P1** | Critical functionality or system stability | Phase 2 start |
| **P2** | Major feature or architecture issue | Phase 2 |
| **P3** | Performance or usability issue | Phase 2-3 |
| **P4** | Enhancement | Phase 3+ |

---

## Root Cause Register

### RC-001: 120 Employees Cannot Execute Real Code/Tools
| Field | Value |
|-------|-------|
| **Severity** | P1 |
| **Affected Files** | `backend/company/autonomous_worker.py`, `backend/company/workforce_engine.py`, `backend/tools/registry.py`, `backend/execution/sandbox.py` |
| **Technical Evidence** | `AutonomousEmployeeWorker.execute_task()` only calls `search_files()` + `ModelRouter.route_and_generate()`; `ConcurrentWorkforceEngine._run_inference_task()` does single chat completion; `tools_allowlist_json` stored but never checked; `tool_execution_logs` table empty |
| **Root Cause** | Agent execution loops were designed for text generation only; `ToolRegistry`, `FilePatchEngine`, `ExecutionEngine`, `SandboxExecutor` exist but are not wired into employee task execution |
| **User Impact** | 120 AI employees produce only Markdown deliverables; cannot write code, run tests, use git, or operate tools |
| **Dependencies** | Tool allowlist enforcement, sandbox security, file boundary validation |
| **Recommended Repair** | 1. Add iterative tool-calling loop to `AutonomousEmployeeWorker`/`ConcurrentWorkforceEngine`<br>2. Register workspace tools (read/write/edit/delete/grep/git) in `backend/tools/engineering.py`<br>3. Enforce `tools_allowlist_json` at `ToolRegistry.execute()` boundary<br>4. Wire `VerificationGate` to run real test/lint/build commands |
| **Verification Method** | Employee assigned coding task → produces git diff → tests pass → file changes recorded in `project_file_changes` with `employee_id` attribution |

---

### RC-002: Dual Disconnected Orchestration Paths
| Field | Value |
|-------|-------|
| **Severity** | P1 |
| **Affected Files** | `backend/company/orchestrator.py`, `backend/company/workforce_engine.py`, `backend/autonomous/planning_engine.py`, `backend/autonomous/project_builder.py` |
| **Technical Evidence** | `CompanyOrchestrator` uses `threading.Semaphore` + sync `AutonomousEmployeeWorker`; `ConcurrentWorkforceEngine` uses `asyncio.Semaphore(12)` + direct `ModelRouter`; `UnifiedProjectBuilder` calls `CompanyOrchestrator.assign_employee_task()`; both produce only text |
| **Root Cause** | Parallel development of sync and async orchestration without unification; `PlanningEngine` stores `tool_registry` but never uses it |
| **User Impact** | Inconsistent behavior; duplicate maintenance; `UnifiedProjectBuilder` phases generate prose not code |
| **Dependencies** | RC-001 (tool execution), RC-007 (rate limits) |
| **Recommended Repair** | 1. Deprecate sync `CompanyOrchestrator` execution path<br>2. Route all objectives through `ConcurrentWorkforceEngine` (async, unified)<br>3. Give `PlanningEngine` real tool-calling capability<br>4. Update `UnifiedProjectBuilder` to use unified workforce |
| **Verification Method** | Single objective → decomposes to 120 employees → real tool calls → file patches → tests → approval gates |

---

### RC-003: Living World Displays Simulated/Fake Activity
| Field | Value |
|-------|-------|
| **Severity** | P1 |
| **Affected Files** | `backend/api/company_routes.py:743` (`get_simulated_activity`), `backend/autonomous/living_world_bridge.py:317`, `apps/desktop/src/components/world/WorkActivityVisual.tsx` |
| **Technical Evidence** | `get_simulated_activity()` generates random employee names ("Aarav Sharma", "Elena Vance"), fake tools, random build status; bridge returns simulated data when uninitialized; frontend contract expects `employee_id` + structured status but bridge returns `employee_name` + strings |
| **Root Cause** | Living World visualization built before real event pipeline; simulation added as fallback but never removed; contract mismatch between bridge and overlay |
| **User Impact** | Executive dashboard shows fabricated work; cannot trust 3D visualization for operational decisions |
| **Dependencies** | RC-004 (event wiring), RC-005 (contract fix) |
| **Recommended Repair** | 1. Remove `get_simulated_activity()` entirely<br>2. Make `LivingWorldVisualBridge` require real events (fail fast if none)<br>3. Align bridge payload with `WorkActivityVisual` contract (`employee_id`, `task_type`, `timestamp`, structured `build_status`/`test_status`/`deploy_status`)<br>4. Wire all executors to emit `WorkActivity` events |
| **Verification Method** | Living World shows only real employee activity; clicking employee → jumps to their active Studio file/terminal |

---

### RC-004: Missing Event Producers for Real-Time Living World
| Field | Value |
|-------|-------|
| **Severity** | P2 |
| **Affected Files** | `backend/company/orchestrator.py`, `backend/company/workforce_engine.py`, `backend/coding/coding_engine.py`, `backend/execution/sandbox.py`, `backend/tools/*.py`, `backend/autonomous/living_world_bridge.py` |
| **Technical Evidence** | No `WorkActivity` events emitted on: task start/complete, file write/edit, tool call, terminal run, test execution, build, lint, approval request/grant; Living World polls `/company/living-world/activity` every 5s instead of streaming |
| **Root Cause** | Event-driven architecture designed but not implemented in execution paths; `EventBus` exists but producers not wired |
| **User Impact** | 5-second polling latency; granular states (coding, debugging, reviewing) not visualized; no click-through to Studio |
| **Dependencies** | RC-003 (remove simulation), RC-005 (contract) |
| **Recommended Repair** | 1. Define `WorkActivity` event schema with all real states<br>2. Add `emit_work_activity()` calls in all executors<br>3. Replace polling with WebSocket streaming (`employee_activity_updated` events)<br>4. Map all 14+ work states to 3D visualizations |
| **Verification Method** | Employee starts coding → 3D avatar shows "coding" posture within 100ms → click avatar → opens Studio at their file |

---

### RC-005: Living World Bridge ↔ Frontend Contract Mismatch
| Field | Value |
|-------|-------|
| **Severity** | P2 |
| **Affected Files** | `backend/autonomous/living_world_bridge.py`, `apps/desktop/src/components/world/WorkActivityVisual.tsx:14` |
| **Technical Evidence** | Bridge returns: `{employee_name, activity_type, description, progress, status, tools_used}` (strings); Overlay expects: `{employee_id, employee_name, task_type, description, timestamp}` + `build_status: {status, last_run}` (object) |
| **Root Cause** | Bridge and overlay developed independently; simulation masked contract mismatch |
| **User Impact** | Per-employee overlays cannot bind to real employees; build/test status not displayed |
| **Dependencies** | RC-003, RC-004 |
| **Recommended Repair** | 1. Align bridge output to overlay contract exactly<br>2. Add `employee_id` (not name) as primary key<br>3. Structure `build_status`/`test_status`/`deploy_status` as objects<br>4. Include `modified_files`, `active_tool`, `task_id` |
| **Verification Method** | Overlay displays correct employee name, real build status object, clickable link to task |

---

### RC-006: Hardcoded API Base URL Prevents Hosted Deployment
| Field | Value |
|-------|-------|
| **Severity** | P2 |
| **Affected Files** | `apps/desktop/src/lib/api.ts`, `apps/desktop/src/api/client.ts`, `apps/desktop/src/pages/AdminPage.tsx`, `apps/desktop/src/pages/AccountPage.tsx`, `apps/web/src/App.tsx` |
| **Technical Evidence** | `http://127.0.0.1:8765/api/v1` hardcoded in 5 files; `apps/web` calls same localhost URL; no runtime config abstraction |
| **Root Cause** | Desktop-first development; no environment-aware configuration layer |
| **User Impact** | Cannot deploy web app to Cloudflare Pages; cannot run backend on remote host |
| **Dependencies** | SEC-009 (security audit), runtime mode config |
| **Recommended Repair** | 1. Create `runtimeConfig.ts` with `getApiBase()` using `import.meta.env.VITE_API_BASE_URL` + Tauri detection<br>2. Replace all 5 hardcoded occurrences<br>3. Add `runtime_mode` to backend config (`desktop` vs `server`)<br>4. Configure CORS per mode |
| **Verification Method** | Web app deployed to Cloudflare Pages → calls production API → auth works → Living World connects via WSS |

---

### RC-007: Rate Limit Handling Uses Permanent Lockouts
| Field | Value |
|-------|-------|
| **Severity** | P2 |
| **Affected Files** | `backend/cognitive/online_registry.py:980` (`record_failure`), `backend/cognitive/router.py` |
| **Technical Evidence** | On 429 with "quota"/"exceeded"/"insufficient": sets `quota_exhausted=1` permanently; 60s fixed cooldown on `rate_limited`; no `Retry-After` header parsing; no exponential backoff; per-provider only (not per-model) |
| **Root Cause** | Simplistic rate-limit handling designed for low concurrency; not updated for 120 concurrent employees |
| **User Impact** | Single 429 permanently disables provider until manual reset; no graceful degradation across providers |
| **Dependencies** | RC-001 (concurrent employees), cross-provider routing |
| **Recommended Repair** | 1. Parse `Retry-After` header (seconds or HTTP-date)<br>2. Exponential backoff with jitter (base 2s, max 60s)<br>3. Per-model rate counters with automatic cooldown expiry<br>4. Cross-provider fallback on rate limit (not just failure)<br>5. Alert on sustained rate limits |
| **Verification Method** | Simulate 429 with `Retry-After: 30` → provider auto-recovers in 30s → employees route to next provider during cooldown |

---

### RC-008: Local AI Providers Not Wired into Router/Registry
| Field | Value |
|-------|-------|
| **Severity** | P2 |
| **Affected Files** | `backend/cognitive/local_providers.py`, `backend/cognitive/model_discovery.py`, `backend/cognitive/online_registry.py`, `backend/cognitive/router.py`, `backend/cognitive/inference_pool.py` |
| **Technical Evidence** | `OllamaAdapter`, `LlamaCppAdapter`, `MLXAdapter`, `ONNAdapter` implemented with health/generate; `discover_free_models()` finds local models; but `OnlineModelRegistry` only knows cloud providers; `ModelRouter` only queries `OnlineModelRegistry`; `InferencePool` imports `LocalModelAdapter` but never instantiates |
| **Root Cause** | Local provider support added after cloud registry; integration never completed |
| **User Impact** | Cannot use Ollama/llama.cpp/MLX/ONNX for free local inference; all employees forced to cloud APIs |
| **Dependencies** | RC-007 (rate limits), free-first architecture |
| **Recommended Repair** | 1. Register discovered local models in `OnlineModelRegistry` on startup<br>2. Add `LocalModelAdapter` to `InferencePool` as Tier 0 (highest priority)<br>3. Update `ModelRouter` scoring to prefer local (zero cost, zero latency)<br>4. Add `supports_tool_calling` capability to local models |
| **Verification Method** | Start Ollama with llama3.2:3b → employee routes to local model → zero API cost → works offline |

---

### RC-009: Employee Model Assignments Hardcoded to OpenRouter
| Field | Value |
|-------|-------|
| **Severity** | P2 |
| **Affected Files** | `backend/company/employee_model_service.py`, `database/migrations/020_titan_x_employee_models.sql` |
| **Technical Evidence** | `ROLE_MODEL_MAP` maps 12 roles → OpenRouter only; `employee_model_assignments` table empty (0 rows); `company_inference_log` empty; no fallback chain per employee |
| **Root Cause** | OpenRouter was first working free provider; assignment logic never generalized |
| **User Impact** | OpenRouter 429 affects all 120 employees simultaneously; no provider diversity; Nemotron 3 Ultra only via OpenRouter |
| **Dependencies** | RC-007, RC-008, cross-provider routing |
| **Recommended Repair** | 1. Populate `employee_model_assignments` with per-employee primary/fallback chains<br>2. Support multiple providers per role (OpenRouter → NVIDIA → Gemini → Local)<br>3. Add `rate_limit_tier` per employee for quota allocation<br>4. Implement `EmployeeModelService.get_assignment_with_fallback()` |
| **Verification Method** | OpenRouter rate limited → employees auto-failover to NVIDIA NIM / Gemini / Local → zero downtime |

---

### RC-010: Tool Allowlist Not Enforced at Execution Boundary
| Field | Value |
|-------|-------|
| **Severity** | P2 |
| **Affected Files** | `backend/tools/registry.py`, `backend/security/autonomous.py`, `backend/company/autonomous_worker.py` |
| **Technical Evidence** | `company_employees.tools_allowlist_json` populated (e.g., `["repo_search", "ast_symbols"]`); `employee_model_assignments.task_permissions_json` exists; `ToolRegistry.execute()` does not check allowlist; `AutonomousPermissionManager` has levels but not wired to tool execution |
| **Root Cause** | Permission model designed but enforcement layer not implemented |
| **User Impact** | Employees can execute any registered tool regardless of assigned permissions |
| **Dependencies** | RC-001 (tool execution loop) |
| **Recommended Repair** | 1. Add `check_permission(employee_id, tool_name)` to `ToolRegistry.execute()`<br>2. Read `tools_allowlist_json` from employee record<br>3. Deny execution with `PermissionDeniedError` if not allowed<br>4. Audit log denied attempts |
| **Verification Method** | Employee without `file_write` in allowlist attempts `write_file` → denied → audit log entry |

---

### RC-011: Sandbox Execution Lacks Network Isolation
| Field | Value |
|-------|-------|
| **Severity** | P1 (Hosted) / P3 (Desktop) |
| **Affected Files** | `backend/execution/sandbox.py:28` (`ResourceLimits.enable_network`), `backend/execution/sandbox.py:83` (`_apply_resource_limits`) |
| **Technical Evidence** | `ResourceLimits.enable_network=False` declared but NOT enforced in `_apply_resource_limits()`; `preexec_fn` sets `RLIMIT_AS`, `RLIMIT_NPROC`, `RLIMIT_CPU` only; no network namespace isolation on macOS/Linux |
| **Root Cause** | Network isolation flag added but implementation incomplete; macOS `RLIMIT` doesn't control network |
| **User Impact** | Desktop: Low (single-user trusted). Hosted: **Critical** — container escape, data exfiltration |
| **Dependencies** | RC-012 (container sandbox for hosted) |
| **Recommended Repair** | 1. Desktop: Document limitation (single-user trusted)<br>2. Hosted: Implement `ContainerSandbox` with Docker `--network=none` / gVisor / Firecracker<br>3. Add sandbox backend abstraction (see Deployment Audit) |
| **Verification Method** | Hosted: Execute `curl http://metadata.google.internal` in sandbox → connection refused |

---

### RC-012: Plaintext API Key Storage (Desktop) / No Vault (Hosted)
| Field | Value |
|-------|-------|
| **Severity** | P3 (Desktop) / P0 (Hosted) |
| **Affected Files** | `backend/security/keychain.py`, `data/provider_keys.json` |
| **Technical Evidence** | `MacOSKeychainStore` writes JSON to `data/provider_keys.json` with chmod 600; no encryption; no per-user isolation; no rotation; no HSM/KMS integration |
| **Root Cause** | Designed for single-user desktop; never extended for multi-tenant |
| **User Impact** | Desktop: Acceptable (local file perms). Hosted: **Critical** — DB compromise = all provider keys |
| **Dependencies** | KeyStore abstraction (Deployment Audit) |
| **Recommended Repair** | 1. Desktop: Keep as-is (document limitation)<br>2. Hosted: Implement `VaultKeyStore` with per-user AES-GCM + KMS envelope encryption<br>3. Add key rotation (90-day) + revocation<br>4. Audit log all key access |
| **Verification Method** | Hosted: Compromise DB → keys still encrypted → require KMS to decrypt |

---

### RC-013: Visual State Mapping Covers Only 5 of 14+ Work States
| Field | Value |
|-------|-------|
| **Severity** | P3 |
| **Affected Files** | `apps/desktop/src/components/world/HQHumanWorkforce3D.tsx:54`, `apps/desktop/src/lib/employeeStatus.ts` |
| **Technical Evidence** | `STATUS_COLORS` maps: working, meeting, waiting_approval, paused, idle; Missing: coding, researching, debugging, reviewing, testing, collaborating, waiting_for_tasks, offline |
| **Root Cause** | Visual states designed for basic simulation; not updated for real execution states |
| **User Impact** | Cannot distinguish coding vs researching vs debugging in 3D view |
| **Dependencies** | RC-004 (event producers) |
| **Recommended Repair** | 1. Extend `STATUS_COLORS` and `activityMode` enum with all 14+ states<br>2. Add distinct visual signatures (posture, particles, UI badges, color)<br>3. Map each state to procedural animation in `characterAnimator.ts` |
| **Verification Method** | Employee debugging → 3D avatar shows "debugging" posture (leaning over terminal) with bug icon |

---

### RC-014: Acceptance Tests Have Broken Imports
| Field | Value |
|-------|-------|
| **Severity** | P3 |
| **Affected Files** | `tests/acceptance/test_f_multi_agent.py`, `tests/acceptance/test_g_project_builder.py`, `tests/acceptance/test_h_e2e.py` |
| **Technical Evidence** | `ModuleNotFoundError: company.team_orchestrator`, `company.project_builder`, `CompanyRegistry` from `company.registry` |
| **Root Cause** | Module refactored from `company.*` to `backend.company.*`; acceptance tests not updated |
| **User Impact** | 3/8 acceptance tests unrunnable; CI cannot run full acceptance suite |
| **Dependencies** | None |
| **Recommended Repair** | 1. Update import paths to `backend.company.*`<br>2. Or archive if obsolete (check if `UnifiedProjectBuilder` replaced `ProjectBuilder`) |
| **Verification Method** | `pytest tests/acceptance/ -v` → all 8 tests collect and run |

---

### RC-015: Three Test Assertions Expect Schema v17 (Actual v20)
| Field | Value |
|-------|-------|
| **Severity** | P4 |
| **Affected Files** | `tests/test_database_backup.py:34`, `tests/test_phase10_autonomous_coding.py:129`, `tests/test_v7_phase1_security_and_migration.py:29` |
| **Technical Evidence** | Tests assert `schema_version == 17` or Groq health `== 'degraded'`; actual schema v20, Groq configured |
| **Root Cause** | Schema advanced from v17→v20; Groq API key added to test env; test assertions not updated |
| **User Impact** | 3 tests fail (false negatives); CI shows failures |
| **Dependencies** | None |
| **Recommended Repair** | Update assertions to match current state (v20, Groq configured) |
| **Verification Method** | `pytest tests/ -v` → 0 failures (2 skipped for live API) |

---

## Summary by Severity

| Severity | Count | Issues |
|----------|-------|--------|
| P0 | 0 | — |
| P1 | 3 | RC-001, RC-002, RC-011 (hosted) |
| P2 | 6 | RC-003, RC-004, RC-005, RC-006, RC-007, RC-008, RC-009, RC-010 |
| P3 | 3 | RC-011 (desktop), RC-012 (desktop), RC-013, RC-014 |
| P4 | 1 | RC-015 |

**Total:** 15 root causes identified with supporting evidence.

---

## Phase 2 Priority Order

1. **RC-001** + **RC-002** — Unify employee execution with real tool calling (unblocks everything)
2. **RC-003** + **RC-005** — Remove simulation, fix Living World data contract
3. **RC-004** — Wire real event producers for granular 3D states
4. **RC-006** — Fix hardcoded API base (enables hosted web)
5. **RC-007** + **RC-008** + **RC-009** — Free-first inference with cross-provider fallback + local providers
6. **RC-010** — Enforce tool allowlist at execution boundary
7. **RC-011** + **RC-012** — Container sandbox + vault for hosted (Phase 3)
8. **RC-013** — Complete visual state mapping
9. **RC-014** — Fix acceptance tests
10. **RC-015** — Update test assertions