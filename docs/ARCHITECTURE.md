# NEURON — System Architecture (Phase 1)

**NEURON** (*Your Projects. Your Knowledge. One Intelligent Brain.*) is a local-first, offline-capable second brain built for macOS (Apple Silicon) and Google Antigravity.

## Design Principles

1. **Offline-First & Local-Only**: All persistence, indexing, and API communication happen locally on `127.0.0.1` (`localhost`). No external LLM APIs, cloud telemetry, or Docker containers are required.
2. **Resource-Conscious (M1 8 GB RAM)**:
   - Lightweight FastAPI + Uvicorn backend.
   - Single-file SQLite database with WAL mode (`PRAGMA journal_mode=WAL`) and `busy_timeout=5000`.
   - Native Tauri 2 desktop shell (WKWebView on macOS) instead of Electron, keeping memory overhead minimal.
   - On-demand resource telemetry via `psutil` without aggressive background polling.
3. **Security Boundaries**:
   - Loopback-only binding enforced at configuration validation (`127.0.0.1`, `localhost`, `::1`).
   - Strict CORS allowlist restricted to Vite dev (`http://localhost:1420`, `http://127.0.0.1:1420`) and Tauri origins (`tauri://localhost`).
   - Security headers middleware (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`).
   - Path boundary enforcement (`backend/security/boundaries.py`) blocking system directories (`/System`, `/Library`, `/usr`, `/bin`, `/sbin`, `/etc`, `/var`, `/private`) and path traversal.

## Module Layout

- `apps/desktop/`: Tauri 2 + React 18 + TypeScript + Tailwind CSS + Framer Motion desktop UI.
- `backend/`:
  - `api/`: FastAPI v1 routes (`/api/v1/health`, `/api/v1/system/resources`, `/api/v1/database/overview`, `/api/v1/overview`, `/api/v1/settings`) and Pydantic schemas.
  - `core/`: Settings (`pydantic-settings`), structured JSON logging, exception handlers, and `psutil` resource monitor.
  - `security/`: Loopback & path boundary enforcement and HTTP security headers.
  - `cognitive/`, `indexing/`, `memory/`, `search/`, `graph/`, `reports/`: Modular engines for AST/Tree-sitter parsing, incremental indexing, persistent memory & consolidation, hybrid FTS5 retrieval, SQLite knowledge graph, task-aware context preparation, and technical report generation.
- `database/`:
  - `connection.py`: SQLite connection & transaction context managers with WAL and foreign keys enabled.
  - `migrator.py`: Versioned SQL migration runner with SHA-256 checksum tamper detection.
  - `migrations/001_initial_schema.sql`: Initial 12-table + FTS5 schema.
- `integrations/antigravity/mcp/`: Provisioned for Phase 6 MCP server integration.
- `tests/`: Pytest suite covering API, database, migrations, config, and security boundaries.
