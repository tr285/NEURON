# NEURON — MCP Architecture (Phase 5)

- **SDK**: Official Python MCP SDK `mcp==2.3.0` (`mcp.server.mcpserver.MCPServer`).
- **Transport**: Local `stdio` (`python -m backend.integrations.antigravity.server`).
- **Logging**: Strictly `sys.stderr` via `configure_mcp_stderr_logging()` so `stdout` remains pure MCP JSON-RPC.
- **Adapter**: `NeuronServiceContainer` (`context_adapter.py`) reuses Phases 1–4 SQLite, indexing, memory, graph, retrieval, cognitive, and reporting services directly.
- **Desktop & REST Bridge**: `/api/v1/antigravity/(status|install|uninstall|test)` + `AntigravityPage.tsx` for live stdio handshake testing and config management.
