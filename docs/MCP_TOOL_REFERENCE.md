# NEURON — MCP Tool Reference (17 Tools)

## Project Intelligence
1. `neuron_list_projects()` — List registered projects with metadata & file counts.
2. `neuron_get_project_overview(project_id)` — Architecture summary, tech stack, indexing freshness.
3. `neuron_get_project_architecture(project_id)` — Languages, symbol count, top dependencies, decisions.

## File Intelligence
4. `neuron_search_files(query, project_id?, limit?)` — FTS5 file search.
5. `neuron_get_file_summary(file_id)` — File metadata, AST/Tree-sitter symbols, imports.
6. `neuron_get_related_files(project_id, symbol_or_module)` — Files defining/importing a symbol or module.
7. `neuron_get_code_symbols(query, project_id?, limit?)` — Search classes, methods, functions, interfaces.

## Memory Intelligence
8. `neuron_search_memory(query, project_id?, category?, limit?)` — Hybrid memory search.
9. `neuron_get_recent_decisions(project_id)` — Recorded ADRs.
10. `neuron_get_known_issues(project_id)` — Recorded errors & issues.
11. `neuron_get_verified_solutions(project_id)` — Only verified solutions with evidence.
12. `neuron_get_knowledge_graph(project_id?, entity_type?, limit?)` — Graph nodes and edges.

## Cognitive Intelligence & Health
13. `neuron_prepare_task_context(task_description, project_id?, context_budget?, include_decisions?, include_issues?, include_dependencies?)` — Task-aware, token-budgeted context package.
14. `neuron_get_context_package(package_id)` — Retrieve persisted context package.
15. `neuron_generate_report(project_id, report_type?)` — Generate grounded report in NEURON's reports store.
16. `neuron_get_indexing_status(project_id)` — Indexing status, latest job, error count.
17. `neuron_get_system_status()` — Backend, SQLite WAL/integrity, and resource health.
