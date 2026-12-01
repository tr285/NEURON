# NEURON Phase 14 — Repository Audit (`PHASE_14_AUDIT.md`)

## 1. Existing Architecture & Reusable Assets
- **Memory & Graph**: `MemoryEngine` (`backend/memory/service.py`) and `KnowledgeGraphEngine` (`backend/graph/service.py`) provide SQLite FTS5 persistence, `SecretDetector` screening, and `upsert_node`/`upsert_edge` graph storage.
- **Repository & Architecture Intelligence**: `RepositoryIntelligenceEngine` (`backend/coding/repo_intelligence.py`) and `ArchitectureAnalyzer` (`backend/coding/architecture_analyzer.py`) extract files, classes, functions, API endpoints, DB tables, frameworks, and entry points across Python, JS/TS, Java, Rust, Go, HTML, CSS, SQL, JSON, and YAML.
- **Project Orchestrator (Phase 13)**: `ProjectOrchestrator` (`backend/coding/project_orchestrator.py`) manages persistent `project_milestones` with dependency tracking and agent assignment (`ORION`, `ATLAS`, `NOVA`, `ECHO`, `SAGE`, `AEGIS`).
- **Security & Audit**: `AutonomousPermissionManager` (`backend/security/autonomous.py`) enforces 4-tier permissions and writes immutable `autonomous_action_audit` rows.
- **Migrations**: `001` through `012_phase13_project_engineering.sql` (`database/migrations/`).

## 2. Gaps for Phase 14
1. No `ProductUnderstandingEngine` to model product purpose, user roles, workflows, and feature-to-code traceability (separating confirmed facts from inferred details).
2. No `FeatureDiscoveryEngine` for detecting incomplete/duplicate/disconnected features or broken workflows.
3. No `UXIntelligenceEngine` for static UI/accessibility/responsiveness/navigation inspection (honestly reporting uninspected screens).
4. No `ArchitectureEvolutionEngine` for coupling, duplication, technical debt, and refactoring risk scoring.
5. No `ProductMetricsEngine` for configured analytics provenance (source, time range, freshness, explicit unavailable reporting).
6. No `IntelligentRecommendationEngine` for ranked recommendations with evidence, accept/reject/defer/edit actions, and audit history.
7. No `ExperimentationEngine` for hypothesis/A-B tracking with sample-size sufficiency checks and approval gates.
8. No `ProductEvolutionEngine` connecting approved recommendations directly into Phase 13 `ProjectOrchestrator` milestones and feeding verified outcomes back into `MemoryEngine`.
9. No **Product Intelligence** workspace in `apps/desktop`.
