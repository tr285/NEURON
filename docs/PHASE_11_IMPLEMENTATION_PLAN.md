# NEURON Phase 11 — Audit & Implementation Plan

## 1. Audit of Existing Infrastructure
- **Scanner (`backend/indexing/scanner.py`)**: Supports Python, JS, TS, Java, HTML, CSS, SQL, JSON, YAML, TOML, Markdown. Missing `.rs` (Rust) and `.go` (Go).
- **Knowledge Graph (`backend/graph/service.py`)**: `KnowledgeGraphEngine` supports `upsert_node()` and `upsert_edge()` with `File`, `Class`, `Function`, `Module`, `Dependency`, `CONTAINS`, `IMPORTS`, `DEPENDS_ON`, `CALLS`, `IMPLEMENTS`.
- **Memory (`backend/memory/service.py`)**: `MemoryEngine` provides SQLite + FTS5 persistent memories, decisions, and error/solution issues with `SecretDetector` screening.
- **Impact (`backend/autonomous/impact.py`)**: `ChangeImpactEngine` inspects `file_imports`, `decisions`, and `memory_sources` for single-file changes.
- **Phase 10 Repo Intelligence (`backend/coding/repo_intelligence.py`)**: Basic file scan, Python AST imports, FastAPI/Express endpoints, SQL tables, and token-budgeted context.

## 2. Phase 11 Implementation Plan

### Module 1: Deep Repository Scanner (`backend/indexing/scanner.py`, `backend/coding/repo_intelligence.py`)
- Add `.rs` (Rust) and `.go` (Go) to `SUPPORTED_EXTENSIONS`.
- Extract classes, functions, methods, imports, exports, API routes, database models, dependencies (`pyproject.toml`, `package.json`, `Cargo.toml`, `go.mod`, `requirements.txt`), configuration files, and entry points using Python AST, Tree-sitter (where installed), and language-specific parsers.

### Module 2: Dependency Intelligence (`backend/coding/repo_intelligence.py` + `KnowledgeGraphEngine`)
- Build and persist a project graph of file relationships, module dependencies, function calls, class inheritance, API dependencies, database relationships, and external packages into `KnowledgeGraphEngine` (`knowledge_entities` & `knowledge_relationships`).

### Module 3: Semantic Code Search (`backend/coding/repo_intelligence.py`)
- Lightweight, zero-local-embedding search combining SQLite FTS5 (`indexing_pipeline.search_files`), `code_symbols`, `memories`, and `KnowledgeGraphEngine` for natural-language, symbol, function, dependency, error, and architecture queries.

### Module 4: Architecture Analyzer (`backend/coding/architecture_analyzer.py`)
- Automatically detect frontend framework, backend framework, database, API architecture, authentication design, state management, testing framework, build system, and deployment configuration (Docker/CI/Tauri).
- Generate `PROJECT_ARCHITECTURE.md` on demand without fabricating unverified details.

### Module 5 & 6: Cross-File Context Builder & Change Impact Analysis (`backend/coding/repo_intelligence.py`, `backend/coding/impact_analyzer.py`)
- Trace dependencies & graph neighbors before coding to build compact, secret-screened cross-file context packages.
- Compute directly affected files, indirectly affected files, dependent modules, potential breaking changes, and required regression tests before risky modifications.

### Module 7: Persistent Project Intelligence (`backend/coding/project_intelligence.py`)
- Persist architecture summaries, technology decisions, key functions, API contracts, DB relationships, previous successful modifications, known issues, and failed attempts via `MemoryEngine` + `KnowledgeGraphEngine`.

### Module 8: API & Desktop Dashboard (`backend/api/coding_routes.py`, `apps/desktop/src/pages/AutonomousCodingPage.tsx`)
- Expose `/api/v1/coding/projects/{project_id}/search`, `/architecture`, `/impact`, `/graph`, `/memory` endpoints.
- Upgrade `AutonomousCodingPage.tsx` with Semantic Search, Dependency Graph summary, Architecture Visualization + `PROJECT_ARCHITECTURE.md` generator, Impact Analysis, Project Memory, and Indexing Status.

### Module 9: Verification (`tests/test_phase11_repo_intelligence.py` & full regression)
- Test all 10 Phase 11 capabilities + run all existing Phase 1–10.6 regression tests.
- Produce `docs/PHASE_11_VERIFICATION.md`.
