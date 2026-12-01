# NEURON — Phase 3 Implementation Plan: Persistent Memory & Knowledge Graph

## 1. Objectives
Transform NEURON from a Phase 2 file intelligence indexer into a persistent, offline-first cognitive memory and SQLite-backed knowledge graph system for macOS (M1, 8 GB RAM) and Google Antigravity.

## 2. Database Strategy (Migration `003_phase3_memory_and_graph.sql`)
- **Reuse existing tables**: `memories`, `memories_fts`, `decisions`, `knowledge_entities`, `knowledge_relationships`, `activity_events`, `projects`, `files`, `code_symbols`, `file_imports`.
- **Extend `memories`**: add `category`, `lifecycle_status` (`active`, `outdated`, `superseded`, `archived`, `deleted`), `content_hash`, `superseded_by`, `version`, `metadata_json`.
- **Extend `decisions`**: add `reason`, `alternatives_json`, `affected_components_json`, `source_refs_json`, `superseded_decision_id`.
- **Extend `knowledge_entities` & `knowledge_relationships`**: add `canonical_key`, `source_ref`, `source_evidence`, `confidence`, `verification_status`.
- **Add new tables**: `memory_sources`, `memory_versions`, `memory_links`, `memory_conflicts`, `issue_records`.

## 3. Core Backend Engines
1. **Memory Engine (`backend/memory/service.py`)**:
   - Supports all 6 memory categories (`project`, `file`, `decision`, `error_solution`, `history`, `user_approved`).
   - Enforces secret screening (`SecretDetector`) before persisting any memory content.
   - Enforces strict per-project isolation and provenance (`memory_sources`, `memory_versions`).
   - Logs all mutations/retrievals to `activity_events`.
2. **Knowledge Graph Engine (`backend/graph/service.py`)**:
   - Deterministic SQLite-backed graph supporting all 12 entity types and 12 relationship types with `source_evidence` and `verification_status`.
   - Syncs real nodes and edges from indexed `projects`, `files`, `code_symbols`, `file_imports`, `decisions`, `issue_records`, and `memories`.
   - Bounded-depth BFS traversal (`max_depth <= 4`), relationship updates, and deletions.
3. **Hybrid Retrieval Engine (`backend/search/retrieval.py`)**:
   - Combines SQLite `FTS5`, exact keyword matching, symbol matching, project-scoped filtering, graph relationship traversal, and recency ranking.
   - Exposes `search_memory()`, `get_project_memory()`, `get_related_memories()`, `get_related_files()`, `get_decisions()`, `get_known_errors()`, `get_verified_solutions()`, `get_knowledge_relationships()`, and `get_recent_project_history()`.
4. **Memory Consolidation Engine (`backend/memory/consolidation.py`)**:
   - Hash-based duplicate detection, outdated memory detection (when referenced `files.content_hash` changes or files are deleted), conflict flagging, and automatic project memory synthesis from real indexed data.

## 4. API & Desktop UI
- REST endpoints under `/api/v1/memory`, `/api/v1/graph`, `/api/v1/projects/{id}/(memory|decisions|issues|history|consolidate)`, `/api/v1/search/memory`, and `/api/v1/activity`.
- Functional **Memory Explorer**, **Knowledge Graph Explorer** (interactive SVG pan/zoom/filter/inspect), and **Brain** (live activity feed + consolidation trigger) in `apps/desktop/`.
