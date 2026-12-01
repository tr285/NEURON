# NEURON — Phase 5 Implementation Plan: Antigravity Intelligence Bridge

## 1. Objectives
Expose NEURON's Phase 1–4 intelligence services to Google Antigravity over the official Python Model Context Protocol (`mcp==2.3.0`, `MCPServer`, `stdio` transport) without duplicating core logic or compromising local security boundaries.

## 2. Module Structure (`backend/integrations/antigravity/`)
- `server.py`: `MCPServer` entrypoint (`python -m backend.integrations.antigravity.server`) over `stdio`, logging strictly to `stderr`.
- `tools.py`: All 17 MCP tools (`neuron_list_projects`, `neuron_get_project_overview`, `neuron_get_project_architecture`, `neuron_search_files`, `neuron_get_file_summary`, `neuron_get_related_files`, `neuron_get_code_symbols`, `neuron_search_memory`, `neuron_get_recent_decisions`, `neuron_get_known_issues`, `neuron_get_verified_solutions`, `neuron_get_knowledge_graph`, `neuron_prepare_task_context`, `neuron_get_context_package`, `neuron_generate_report`, `neuron_get_indexing_status`, `neuron_get_system_status`).
- `context_adapter.py`: Initializes existing NEURON services (`ProjectManager`, `IndexingPipeline`, `MemoryEngine`, `KnowledgeGraphEngine`, `HybridRetrievalEngine`, `CognitiveIntelligenceEngine`, `TechnicalReportGenerator`) with `stderr`-only logging.
- `permissions.py`: Enforces registered-project boundaries, path traversal checks, read-only defaults, and secret sanitization.
- `config.py`: Safe Antigravity MCP configuration installer/uninstaller with JSON validation and automatic backups for `~/.gemini/config/mcp_config.json` and `<workspace>/.agents/mcp_config.json`.
- `errors.py`: Structured MCP error types.

## 3. Desktop & API Integration
- Add `/api/v1/antigravity/*` endpoints for MCP config status, install, validate, uninstall, live stdio handshake test (`mcp.client.stdio`), and recent MCP tool call telemetry.
- Wire the **Antigravity** section in `apps/desktop/` to real MCP handshake verification and tool inspection.
