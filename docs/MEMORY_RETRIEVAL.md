# NEURON — Hybrid Memory Retrieval (Phase 3)

`HybridRetrievalEngine` (`backend/search/retrieval.py`) operates 100% offline without an LLM or external vector database.

## Ranking Signals
1. **SQLite FTS5 (`memories_fts`)**: BM25 full-text match across `title` and `content`.
2. **Exact Keyword Fallback**: Case-insensitive substring matching for partial tokens.
3. **Importance & Pinning**: Boosts `is_pinned` and `importance` (`0.0`–`1.0`).
4. **Recency Decay**: `1 / (1 + age_hours / 24.0)`.
5. **Project Isolation**: When `project_id` is supplied, results are strictly filtered to that project.

## Retrieval Functions
- `search_memory()`, `get_project_memory()`, `get_related_memories()`, `get_related_files()`, `get_decisions()`, `get_known_errors()`, `get_verified_solutions()`, `get_knowledge_relationships()`, `get_recent_project_history()`.
