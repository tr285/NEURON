# NEURON Phase 10 — Architecture (`PHASE_10_ARCHITECTURE.md`)

## 1. Design Principles
- **Zero Local LLM Inference**: All AI generation uses lightweight async HTTP calls (`httpx`) to online inference APIs. Target footprint fits MacBook Air M1 (8 GB RAM).
- **Free-Tier First, Never Silently Paid**: Providers track `is_free_tier` per model; `ModelRouter` never routes to a paid model unless explicitly permitted, and returns a clear unavailable message if no free provider is ready.
- **Preserve Existing NEURON**: All Phase 1–9 modules, DB tables, and tests remain intact. Phase 10 extends `backend/` via a dedicated `backend/coding/` package, `backend/cognitive/` extensions, migration `011_phase10_autonomous_coding.sql`, new `/api/v1/coding/*` & `/api/v1/models/*` routes, and a new `coding` workspace in `apps/desktop`.
- **Controlled Autonomous Editing**: Default mode requires user approval before applying patches or running Level-3 commands, with Git checkpoints and rollback.

## 2. Component Architecture

### 2.1 Online Model Registry (`backend/cognitive/online_registry.py`)
- `ProviderAdapter` protocol + concrete adapters using `httpx.AsyncClient` (with timeouts, no raw secrets in logs):
  1. `GeminiAdapter` (Google Gemini REST / OpenAI-compatible endpoint)
  2. `GroqAdapter` (Groq OpenAI-compatible API)
  3. `OpenRouterAdapter` (OpenRouter API, filtering free models `:free` / zero-cost)
  4. `CloudflareWorkersAIAdapter` (Cloudflare Workers AI OpenAI-compatible / REST API)
  5. `OpenAICompatibleAdapter` (Generic configurable endpoint)
- Tracks per-provider & per-model: capabilities (`code`, `planning`, `reasoning`, `streaming`), context window, `is_free_tier`, health status, rate-limit/cooldown state, quota exhaustion, and rolling latency.
- Persists provider configs (non-secret metadata) in SQLite; stores API keys in **macOS Keychain** (`security` CLI wrapper with in-memory/test fallback when Keychain is unavailable in CI).

### 2.2 Intelligent Model Router (`backend/cognitive/router.py`)
- Classifies task complexity (`simple` vs `complex`) and selects the best available, healthy, non-rate-limited, free-tier model within context budget.
- Supports user-pinned provider/model, per-provider enable/disable toggles, automatic fallback on 429/5xx/timeout/context-overflow, and async streaming.
- Never silently routes to a paid model.

### 2.3 Repository Intelligence Engine (`backend/coding/repo_intelligence.py`)
- Builds on `ProjectManager`, `IndexingPipeline`, `KnowledgeGraphEngine`, `ExclusionEngine`, and `SecretDetector`.
- Extracts: language & framework detection, dependencies (`pyproject.toml`, `package.json`), import relationships, Python AST / Tree-sitter symbols, FastAPI/Express API endpoints, SQLite/SQL schema tables, and config files.
- Enforces strict exclusion of `.env*`, secrets, keys, `node_modules`, `.git`, build artifacts, and binaries.
- Scrubs/blocks any matched secret patterns before constructing bounded context packages.

### 2.4 File Patch, Git, Execution & Verification Engines (`backend/coding/`)
- `patch_engine.py` (`FilePatchEngine`): Create, modify, rename, delete (approval-gated), apply unified diffs with context validation and conflict detection, preserve encoding & line endings (`\r\n` vs `\n`), generate before/after diffs, and support full rollback snapshots.
- `git_engine.py` (`GitManagementEngine`): Detect repo state & dirty working tree, create `neuron/<task_id>` branches, create lightweight checkpoints, list changed files, generate commit messages, and roll back NEURON changes without force-pushing or rewriting user history.
- `execution_engine.py` (`ExecutionEngine`): Policy-validated command runner (allows tests, linters, typecheckers, builds; blocks destructive shell patterns like `rm -rf /`, `curl | sh`, `sudo`, etc.), enforces workspace confinement, timeouts, resource limits, credential redaction in logs, and records command history.
- `verification_engine.py` (`VerificationEngine`): Runs syntax checks (`py_compile`/AST, `tsc --noEmit`), static analysis, unit/integration tests, and produces structured `VerificationReport` separating `passed`, `failed`, `skipped`, and `unverified` items.

### 2.5 Autonomous Coding & Debugging Engines (`backend/coding/`)
- `coding_engine.py` (`AutonomousCodingEngine`):
  - Coordinates the 6 existing NEURON agents (`ORION` orchestrate, `ATLAS` repo analysis, `NOVA` code/patch generation, `ECHO` debugging, `SAGE` verification/memory, `AEGIS` security/policy review) over shared task state (`coding_tasks` in SQLite).
  - Workflow: `understand -> plan -> (approval gate in controlled mode) -> git checkpoint -> apply patches -> verify -> debug loop (bounded retries) -> final report`.
- `debugging_engine.py` (`AutonomousDebuggingEngine`):
  - Parses stack traces & test failures, locates affected files, checks for recurring identical failures to prevent infinite loops, generates bounded fix patches, and re-runs verification.

### 2.6 Security, API & Desktop UI
- `backend/security/keychain.py`: macOS Keychain (`security add-generic-password` / `find-generic-password` / `delete-generic-password`) with safe fallback store for non-macOS/test environments.
- `backend/api/coding_routes.py` (included in `v1_router`): Implements all `/api/v1/coding/*` and `/api/v1/models/*` endpoints.
- `apps/desktop/src/pages/AutonomousCodingPage.tsx`: Integrated into `Sidebar` and `App.tsx` with Coding Chat, Active Project, Repository Explorer, Task Planner, Agent Activity, Code Changes, Diff Viewer, Terminal Output, Test Results, Provider Settings, Model Selection, Usage/Quota Monitoring, and Execution History.
