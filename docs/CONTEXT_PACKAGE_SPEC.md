# NEURON — Context Package Specification (v1)

Every package returned by `POST /api/v1/intelligence/context` and persisted in `context_packages` includes:
- `package_id`, `project_id`, `task`, `intent` (`category`, `confidence`, `objective`, `technologies`, `target_components`, `constraints`)
- `project_summary`
- `relevant_files`, `relevant_symbols`, `relevant_memories`, `decisions`, `known_issues`, `verified_solutions`, `dependencies`
- `source_references` (actual `path` and `start_line`/`end_line` where available)
- `conflicts`, `missing_information`, `included_reasons`, `excluded_reasons`
- `estimated_token_count`, `context_budget`, `full_project_tokens`, `context_reduction_percent`
- `retrieval_latency_ms`, `preparation_latency_ms`, `freshness_status` (`fresh` | `stale`), `cache_hit`, `generated_at`
