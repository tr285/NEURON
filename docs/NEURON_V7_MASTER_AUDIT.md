# NEURON TITAN X — V7 Master Repository & Intelligence Audit

**Audit Date:** 2026-12-06  
**Repository:** `/Users/tukaramgore/Projects/NEURON`  
**Active Branch:** `titan-x` (HEAD `a8aa9fd`, synced with `origin/titan-x`)  
**Database Schema:** SQLite WAL, 16 applied migrations (`001_initial_schema.sql` through `016_titan_x_company.sql`)  
**Latest Verified Test Baseline:** Backend pytest `95 passed, 2 deselected` (0 failed); Frontend 3D world tests `4/4 passed`; Frontend `tsc && vite build` passed (`0` TS errors); macOS Tauri bundle `NEURON.app` (`49.11 MiB`).

---

## 1. Subsystem Classification Matrix

| Subsystem | Status | Key File Paths & Evidence |
|---|---|---|
| **FastAPI Backend & Lifecycle** | **IMPLEMENTED AND VERIFIED** | `backend/main.py`, `backend/api/{routes,company_routes,coding_routes,product_routes,auth_routes,updater_routes}.py` |
| **SQLite Database & 16 Migrations** | **IMPLEMENTED AND VERIFIED** | `database/connection.py`, `database/migrator.py`, `database/migrations/001..016*.sql` (WAL mode, integrity verified) |
| **120-Employee Registry & 12 Departments** | **IMPLEMENTED AND VERIFIED** | `backend/company/catalog.py`, `backend/company/registry.py`, `016_titan_x_company.sql` |
| **Autonomous Employee Execution (`AutonomousEmployeeWorker`)** | **PARTIALLY IMPLEMENTED** | `backend/company/autonomous_worker.py` — single-turn LLM call + read-only repo snippet + self-eval; **missing real tool-call loop, `tools_allowlist` enforcement, subtask planning, and independent verification** |
| **CEO Orchestrator (`CompanyOrchestrator`)** | **PARTIALLY IMPLEMENTED** | `backend/company/orchestrator.py` — supports `specialist` (1 dept) and `company` (fixed 9-dept sequential waterfall); **missing dynamic smallest-effective-team routing, parallel DAG execution, and resource locks** |
| **Self-Learning & Training Academy** | **IMPLEMENTED AND VERIFIED** | `backend/company/learning.py`, `backend/company/training.py` — 8-stage learning records, gated prompt proposals, Frontier Playbooks, HF ChatML SFT JSONL export |
| **Model Registry & Router (`OnlineModelRegistry`, `ModelRouter`)** | **IMPLEMENTED AND VERIFIED** | `backend/cognitive/online_registry.py`, `backend/cognitive/router.py` — supports `huggingface`, `openrouter`, `nvidia`, `gemini`, `groq`, `cloudflare`; enforces `allow_paid=False`, direct `0o600` local key storage (`data/provider_keys.json`) |
| **Local Offline Inference** | **PARTIALLY IMPLEMENTED** | `backend/cognitive/providers.py`, `backend/cognitive/engine.py` — deterministic fallback works offline; local Ollama/llama.cpp streaming & structured tool-calling need unified health/capability verification |
| **Memory Engine (`MemoryEngine`)** | **REQUIRES REFACTORING** | `backend/memory/service.py`, `backend/memory/consolidation.py` — FTS5 + secret screening work, **but lacks `user_scope` and `employee_id`/`memory_namespace` permission-aware isolation** |
| **Knowledge Graph (`KnowledgeGraphEngine`)** | **PARTIALLY IMPLEMENTED** | `backend/graph/service.py` — stores project/file/symbol entities; **not yet populated with organizational entities (`WORKS_IN`, `REPORTS_TO`, `ASSIGNED_TO`, `APPROVED_BY`)** |
| **Autonomous Coding Engine** | **IMPLEMENTED AND VERIFIED** | `backend/coding/{coding_engine,patch_engine,git_engine,execution_engine,verification_engine,debugging_engine}.py` — real patch/git/pytest loop; **not yet bridged into `CompanyOrchestrator` engineering tasks** |
| **Product & Project Intelligence** | **IMPLEMENTED BUT NOT VERIFIED (END-TO-END WITH COMPANY)** | `backend/product/*.py`, `backend/coding/project_orchestrator.py` — unit-tested standalone; disconnected from TITAN X 120-employee projects |
| **Auth, CSRF, Rate-Limit, WebSocket** | **IMPLEMENTED AND VERIFIED** | `backend/auth/service.py`, `backend/core/{csrf,rate_limit,ws_auth}.py` — scrypt auth, Owner bootstrap, loopback-safe CSRF & WS; **needs stricter RBAC enforcement on privileged `/company/training/*` and `/company/command` endpoints for non-local/multi-user sessions** |
| **Living World 3D Headquarters & Command Center** | **IMPLEMENTED AND VERIFIED** | `apps/desktop/src/components/world/{FuturisticHQ3D,hqGeometry,hqMaterials,hqLandscaping,hqOfficeFurnishing,hqTechLabs,NeuralCommandCenter3D,UnifiedVisitorController,CinematicTourOverlay}.tsx`, `LivingWorldPage.tsx` — unified 11-floor sculpted atrium HQ, 10-screen CanvasTexture Command Center, first-person Visitor Mode |
| **Duplicate Legacy Agent Systems** | **REQUIRES REFACTORING** | `backend/world/simulation.py` (6 world agents), `backend/collective/engine.py`, `backend/organization/service.py` overlap with `backend/company/` (120 TITAN X employees); `App.tsx` top bar still reads legacy `fetchWorldState()` |
| **Global Desktop UI/UX (23 Pages)** | **REQUIRES REFACTORING** | `apps/desktop/src/App.tsx`, `apps/desktop/src/pages/*.tsx` — inconsistent theme tokens (`obsidian-*` vs `#080B12`), duplicate org/company routes, no unified Neural Core trace viewer |

---

## 2. Deep-Dive: 120 AI Employee Intelligence Deficiencies

Inspecting `backend/company/catalog.py`, `backend/company/autonomous_worker.py`, and `backend/company/orchestrator.py` reveals what is **real** vs **shallow/cosmetic**:

1. **Tool Allowlists Are Declarative Only**:
   - `catalog.py:403` assigns department-specific `tools_allowlist` arrays (e.g., `["repo_search", "patch_engine", "pytest"]`), and `autonomous_worker.py` injects them into prompt text — **but there is no real Tool Registry / Dispatcher enforcing `tools_allowlist_json` or letting employees invoke role-specific tools**.
2. **Single-Turn Execution Instead of Bounded Agentic Lifecycle**:
   - `AutonomousEmployeeWorker.execute_task` performs 1 LLM call. It does not execute `PERCEIVE → PLAN → DECOMPOSE → SELECT TOOLS → EXECUTE → OBSERVE → VERIFY → REFLECT` with explicit iteration, tool-call, token, and time budgets.
3. **No Independent Verification / Peer Review**:
   - Tasks are marked `validation_passed = 1` if `deliverable.strip()` is non-empty (`orchestrator.py:372`). The employee's own self-eval JSON is trusted without an independent Reviewer / QA pass.
4. **Hardcoded Team Selection & Sequential Execution**:
   - `company` mode always runs all 9 hardcoded steps in `DEPARTMENT_WORKFLOW` sequentially; `specialist` mode runs 1 keyword-matched department. There is no intelligent complexity router selecting the **smallest effective team** or running independent subtasks in parallel with resource locks.
5. **Unwired Employee Memory Namespaces**:
   - Each employee has `memory_namespace = f"ns/{dept_id}/{emp_code.lower()}"`, stored in `company_employees`, but `MemoryEngine` does not filter or scope reads/writes by `memory_namespace` or `user_scope`.
6. **Limited Measurable Performance Metrics**:
   - `company_employees` tracks only `tasks_completed` and `tasks_failed`. It does not yet persist `verification_pass_rate`, `rework_count`, `avg_latency_ms`, `tool_reliability`, or `escalation_count`.

---

## 3. Security, Reliability & Architecture Risks

1. **Cross-User Memory Leakage Risk**: `memories` table (`003_phase3_memory_and_graph.sql`) lacks a `user_scope` column; in multi-user deployments, `MemoryEngine.list_memories()` could return another user's records.
2. **Unauthenticated Default Scope on Company Routes**: `backend/api/company_routes.py:_resolve_user_scope` falls back to `"default"` when no token is provided. Safe for single-user local desktop, but must be gated behind authentication when `environment == "production"` or non-loopback.
3. **No Concurrency Lock on Shared File/Task Mutations**: Parallelizing `CompanyOrchestrator` without per-resource locks (`project_id` / file path locks) risks conflicting edits when bridged to `AutonomousCodingEngine`.
4. **Prompt Injection Surface**: Retrieved workspace files and external messages are concatenated directly into system/user prompts in `autonomous_worker.py` without explicit untrusted-content delimiters and tool-argument validation.
5. **Fragmented State Between Legacy World & TITAN X**: `App.tsx` displays `activeAgents` from `world_agents` (6 agents) while `CompanyPage` and `LivingWorldPage` display `company_employees` (120 agents).

---

## 4. Antigravity Runtime & Model Constraints

- **Primary Development Model**: Operating within current Antigravity model context and execution limits; all audits, plans, and implementations will use targeted file inspection, small verified batches, and checkpoint documentation.
- **NEURON Runtime Policy**: Strict `allow_paid=False` free-only enforcement across `huggingface`, `openrouter`, `nvidia`, `gemini`, `groq`, and `cloudflare`, with direct owner-only (`0o600`) local key storage (`data/provider_keys.json`) and graceful offline degradation.
