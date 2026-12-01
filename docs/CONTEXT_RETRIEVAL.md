# NEURON — Task-Aware Context Retrieval (Phase 4)

1. **Project Scoping**: Resolves active project from explicit `project_id` or task mention; prevents cross-project leakage.
2. **Files & Symbols**: Combines SQLite `files_fts` (`FTS5`) with `code_symbols` (`LIKE` matching on `name` and `qualified_name`) and `file_imports` for dependencies.
3. **Memories, Decisions & Issues**: Queries `HybridRetrievalEngine`, `decisions`, `issue_records` (separating `verified` solutions from `unverified` issues), and open `memory_conflicts`.
4. **Budget Packing**: Ranks constraints/decisions/verified solutions first, followed by top-scored files, symbols, open issues, memories, and dependencies within `context_budget`.
