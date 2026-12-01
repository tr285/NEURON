# NEURON — Database Schema (v001)

NEURON uses SQLite 3 with:
- `PRAGMA journal_mode = WAL;`
- `PRAGMA foreign_keys = ON;`
- `PRAGMA synchronous = NORMAL;`
- `PRAGMA busy_timeout = 5000;`
- FTS5 (`unicode61` tokenizer) for local full-text search.

## Migration Tracking

Migrations are stored in `database/migrations/` and tracked in `schema_migrations` with `version`, `filename`, `checksum` (SHA-256), and `applied_at`. Tampering with an already-applied migration raises a `MigrationError`.

## Core Tables (`001_initial_schema.sql`)

| Table | Purpose | Key Relationships |
|---|---|---|
| `projects` | Approved local repositories & project roots | Parent to `files`, `code_symbols`, `memories`, `decisions`, `knowledge_entities`, `indexing_jobs`, `activity_events`, `reports` |
| `files` | Indexed file paths, language, SHA-256 content hash, size, mtime | `project_id -> projects.id` (`ON DELETE CASCADE`) |
| `file_metadata` | Extensible key-value metadata per file | `file_id -> files.id` (`ON DELETE CASCADE`) |
| `code_symbols` | Extracted functions, classes, methods, types with line ranges | `file_id -> files.id`, `project_id -> projects.id` |
| `memories` | Persistent developer notes, insights, preferences | `project_id -> projects.id` (`ON DELETE SET NULL`) |
| `memories_fts` | FTS5 virtual table indexing `title` and `content` | Synced with `memories` |
| `decisions` | Architecture Decision Records (ADRs) | `project_id -> projects.id` (`ON DELETE SET NULL`) |
| `knowledge_entities` | Nodes in the local knowledge graph | `project_id -> projects.id` (`ON DELETE CASCADE`) |
| `knowledge_relationships` | Directed weighted edges between entities | `source_entity_id`, `target_entity_id -> knowledge_entities.id` |
| `indexing_jobs` | Scan & indexing job lifecycle tracking | `project_id -> projects.id` |
| `activity_events` | Audit trail of system & user actions | `project_id -> projects.id` |
| `reports` | Generated diagnostic & security reports | `project_id -> projects.id` |
| `application_settings` | Persisted runtime configuration (`key`, `value`, `value_type`) | Standalone |
| `file_imports` | Extracted module imports (Phase 2) | `file_id -> files.id`, `project_id -> projects.id` |
| `indexing_errors` | Scanner & parser diagnostics (Phase 2) | `project_id -> projects.id`, `job_id -> indexing_jobs.id` |
| `memory_sources` | Provenance links to files, symbols, decisions, issues (Phase 3) | `memory_id -> memories.id` |
| `memory_versions` | Immutable revision history for memories (Phase 3) | `memory_id -> memories.id` |
| `memory_links` | Explicit links between related memories (Phase 3) | `source_memory_id`, `target_memory_id -> memories.id` |
| `memory_conflicts` | Detected duplicates, contradictions, and outdated records (Phase 3) | `project_id -> projects.id` |
| `issue_records` | Error & verified solution records (Phase 3) | `project_id -> projects.id` |
| `context_packages` | Task-aware context packages with token & freshness metadata (Phase 4) | `project_id -> projects.id` |
| `intelligence_cache` | Fingerprint-validated context & summary cache (Phase 4) | `project_id -> projects.id` |
| `intelligence_metrics` | Retrieval latency, token reduction, and cache telemetry (Phase 4) | `project_id -> projects.id` |
