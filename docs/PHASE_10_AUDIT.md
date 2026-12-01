# NEURON Phase 10 — Repository Audit (`PHASE_10_AUDIT.md`)

## 1. Executive Summary

NEURON is a local-first Second Brain and multi-agent intelligence platform for macOS and Google Antigravity, built with:
- **Backend**: Python 3.11+ FastAPI application (`backend/main.py`) running on loopback (`127.0.0.1:8765`), using SQLite with WAL mode and FTS5 (`database/`).
- **Desktop Frontend**: Tauri 2 + React 18 + TypeScript + TailwindCSS + Vite + Three.js (`apps/desktop/`).
- **Tests**: `pytest` suite in `tests/` (53 tests passing at baseline).

## 2. Existing Architecture & Modules Inspected

### 2.1 FastAPI Backend (`backend/`)
- `backend/main.py`: `create_app()` initializes `DatabaseManager`, `MigrationRunner`, `ResourceMonitor`, `ProjectManager`, `IndexingPipeline`, `MemoryEngine`, `KnowledgeGraphEngine`, `MemoryConsolidationEngine`, `HybridRetrievalEngine`, `CognitiveIntelligenceEngine`, `TechnicalReportGenerator`, `EventBus`, `AutonomousPermissionManager`, `ProjectMonitorEngine`, `IntelligentScheduler`, `WorldSimulationEngine`, `CollectiveIntelligenceEngine`, `MacDigitalTwinService`, `WorkstationService`, `VoiceService`, `OrganizationService`, `MacCommandCenter`, and `ComputerControlService`.
- `backend/api/routes.py` & `backend/api/schemas.py`: Versioned `/api/v1/...` REST endpoints with Pydantic v2 validation and `SecurityHeadersMiddleware`.
- `backend/core/config.py`: `Settings` (env prefix `NEURON_`), enforces loopback-only binding (`127.0.0.1`, `localhost`, `::1`), `offline_mode: bool = True` by default.

### 2.2 SQLite Database & Migrations (`database/`)
- `database/connection.py`: `DatabaseManager` with WAL mode, foreign keys, and transaction context manager.
- `database/migrator.py`: Versioned SQL migration runner (`NNN_description.sql`) with SHA-256 checksum tracking in `schema_migrations`.
- Existing migrations: `001_initial_schema.sql` through `010_phase9_7_human_organization.sql`. Next migration will be `011_phase10_autonomous_coding.sql`.

### 2.3 Indexing, Memory & Knowledge Graph
- `backend/indexing/scanner.py`: Read-only filesystem discovery with `SUPPORTED_EXTENSIONS` (`.py`, `.js`, `.ts`, `.tsx`, `.java`, `.html`, `.css`, `.sql`, `.json`, `.yaml`, `.md`, etc.), binary detection, SHA-256 streaming, and `is_sensitive_filename()` checks.
- `backend/indexing/exclusions.py`: Excludes `.git`, `node_modules`, build artifacts, and sensitive files.
- `backend/indexing/pipeline.py`: Tree-sitter (`tree-sitter`, `tree-sitter-javascript`, `tree-sitter-typescript`, `tree-sitter-java`) & Python AST symbol extraction, SQLite FTS5 indexing (`search_files`).
- `backend/memory/service.py` & `backend/graph/service.py`: Persistent memories, decisions, issues, and knowledge graph nodes/edges.

### 2.4 Cognitive & Model Integration (`backend/cognitive/`)
- `backend/cognitive/providers.py`: Currently has `ProviderRegistry` with only `OfflineDeterministicProvider` (`is_external = False`) and `offline_mode` / `user_consent` gating. No online cloud inference providers, no model discovery, no rate-limit/quota tracking, no latency tracking, and no task-complexity routing.
- `backend/cognitive/selection.py`: `estimate_tokens()`, `select_and_compress_context()` for token-budgeted context packing.

### 2.5 Multi-Agent Collective (`backend/collective/`)
- `backend/collective/capabilities.py`: Defines the 6 existing NEURON agents:
  - `agent-orion`: Coordinator (planning, delegation, coordination, final_synthesis)
  - `agent-atlas`: Researcher (file_research, documentation_search, knowledge_retrieval, evidence_collection)
  - `agent-nova`: Developer (code_analysis, dependency_inspection, architecture_analysis, technical_investigation)
  - `agent-echo`: Analyst (data_comparison, risk_analysis, report_preparation)
  - `agent-sage`: Memory Keeper (memory_retrieval, memory_consolidation, knowledge_graph_maintenance)
  - `agent-aegis`: Reviewer (evidence_verification, consistency_checks, quality_review)
- `backend/collective/engine.py`: Event-driven DAG orchestrator (`CollectiveIntelligenceEngine`) with shared `SharedWorkspaceService` and `ConflictAndReviewEngine`.

### 2.6 Security (`backend/security/`)
- `backend/security/secrets.py`: `SecretDetector` and `is_sensitive_filename()` covering `.env*`, `*.pem`, `*.key`, AWS/Google/OpenAI/GitHub/Stripe/Slack/JWT/DB URI patterns.
- `backend/security/autonomous.py`: `AutonomousPermissionManager` with 4-tier `PermissionLevel` (`1=READ_ONLY`, `2=INTERNAL_MAINTENANCE`, `3=APPROVAL_REQUIRED`, `4=FORBIDDEN`) and `autonomous_action_audit` table.
- `backend/security/boundaries.py`: `validate_project_path()` and `SecurityHeadersMiddleware`.
- **Gap**: No macOS Keychain integration yet for storing online provider API keys; no command execution policy engine for coding tasks.

### 2.7 Desktop App (`apps/desktop/`)
- React 18 + TailwindCSS + Lucide icons + Framer Motion + Three.js.
- `App.tsx`, `Sidebar.tsx`, `lib/types.ts`, `lib/api.ts` manage navigation across `NavSection` pages (`overview`, `world`, `brain`, `projects`, `explorer`, `memory`, `graph`, `intelligence`, `cnn`, `reports`, `antigravity`, `activity`, `settings`, etc.).
- **Gap**: No Autonomous Coding workspace page yet.

## 3. Baseline Verification
- `pytest -q`: **53 passed** (verified at audit start).
- `apps/desktop` build (`tsc && vite build`): verified in progress/clean.

## 4. Key Gaps Identified for Phase 10
1. **OnlineModelRegistry & ModelRouter**: No online free-tier cloud providers (Gemini, Groq, OpenRouter, Cloudflare Workers AI), no capability/quota/latency tracking, no complexity-based routing or fallback.
2. **RepositoryIntelligenceEngine**: Existing `IndexingPipeline` indexes files and symbols, but lacks framework detection, dependency/import graph analysis, API endpoint discovery, DB schema discovery, and dynamic context assembly with secret scrubbing.
3. **FilePatchEngine & GitManagementEngine**: No structured multi-file unified diff/patch application, conflict detection, rollback, or Git checkpoint/branch management.
4. **ExecutionEngine & VerificationEngine**: No policy-gated command runner (tests/lint/typecheck/build) or structured verification report generator.
5. **AutonomousCodingEngine & AutonomousDebuggingEngine**: No end-to-end plan -> patch -> execute -> debug -> verify loop coordinating ORION, ATLAS, NOVA, ECHO, SAGE, AEGIS.
6. **Keychain & Coding APIs & Desktop Workspace**: No macOS Keychain secret storage, no `/api/v1/coding/*` or `/api/v1/models/*` endpoints, and no Autonomous Coding UI in `apps/desktop`.
