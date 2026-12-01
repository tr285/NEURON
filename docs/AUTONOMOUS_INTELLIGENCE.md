# NEURON — Autonomous Intelligence (Phase 7)

Phase 7 adds proactive, permission-controlled project awareness:
- **Monitoring (`backend/autonomous/monitor.py`)**: Incremental, debounced file & Git change detection.
- **Change Impact (`backend/autonomous/impact.py`)**: Classifies `verified_impact`, `direct_dependency`, `indirect_relationship`, and `possible_impact` from real SQLite imports, symbols, decisions, and graph links.
- **Proactive Insights (`backend/autonomous/insights.py`)**: Deduplicated, evidence-backed detection of stale summaries, outdated memories, missing docs, unresolved issues, and parse errors.
- **Project Health (`backend/autonomous/health.py`)**: Read-only Git status, dependency count, unresolved issues, and health score (`0–100`).
- **Intelligent Scheduler (`backend/autonomous/scheduler.py`)**: Single-worker (`max_workers=1`) bounded execution with CPU guard, cancellation, restart recovery, and proactive notifications.
