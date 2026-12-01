# NEURON — Memory Architecture (Phase 3)

## Memory Categories
1. **Project Memory (`project`)**: Synthesized deterministically from indexed files, symbols, imports, decisions, and issues.
2. **File Memory (`file`)**: References Phase 2 `files` records via `memory_sources` (`source_type='file'`, `file_content_hash`) without duplicating full file contents.
3. **Decision Memory (`decision`)**: Architecture Decision Records (`decisions`) with `reason`, `alternatives`, `affected_components`, `source_refs`, and `superseded_decision_id`.
4. **Error & Solution Memory (`error_solution`)**: `issue_records` with `verification_status` (`unverified` vs `verified`, enforced only when both solution and source evidence are provided).
5. **Development History (`history`)**: Backed by `activity_events` and `indexing_jobs`.
6. **User-Approved Memory (`user_approved`)**: Explicit notes/preferences saved by the user.

## Lifecycle & Consolidation
- Explicit lifecycle states: `active`, `outdated`, `superseded`, `archived`, `deleted`.
- `MemoryConsolidationEngine` (`backend/memory/consolidation.py`) detects hash-identical duplicates (`memory_conflicts`), marks file-backed memories `outdated` when source files are modified or deleted, and synthesizes updated project summaries while preserving historical records.
- `SecretDetector` screens all memory writes and rejects secret values with `SecurityBoundaryError` (`403`).
