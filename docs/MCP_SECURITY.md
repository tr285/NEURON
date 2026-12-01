# NEURON — MCP Security Model (Phase 5)

- **Read-Only Default**: 16 of 17 tools are strictly read-only; `neuron_generate_report` writes only to NEURON's SQLite `reports` table.
- **Project Authorization**: `MCPPermissionGuard.ensure_project_authorized()` blocks unregistered project IDs (`UNAUTHORIZED_PROJECT`) and path traversal (`..`, null bytes -> `INVALID_PROJECT_ID`).
- **Secret Redaction**: `MCPPermissionGuard.sanitize_payload()` scans all returned text with `SecretDetector` and redacts any accidental secret pattern.
- **Local-Only**: Stdio transport, zero external network calls, zero arbitrary shell execution, zero source-code modification.
