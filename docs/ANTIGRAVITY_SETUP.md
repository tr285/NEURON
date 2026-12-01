# NEURON — Antigravity Setup & Troubleshooting

## Workspace Installation (Default)
Installed at `~/Projects/NEURON/.agents/mcp_config.json`:
```json
{
  "mcpServers": {
    "neuron": {
      "command": "/Users/tukaramgore/Projects/NEURON/.venv/bin/python",
      "args": ["-m", "backend.integrations.antigravity.server"],
      "cwd": "/Users/tukaramgore/Projects/NEURON"
    }
  }
}
```

## Global Installation (Optional)
Use the **Antigravity** tab in NEURON Desktop or `POST /api/v1/antigravity/install` with `{"scope": "global"}` to merge into `~/.gemini/config/mcp_config.json` (automatic timestamped backup created).

## Removal
Click **Remove** in NEURON Desktop's Antigravity tab or `POST /api/v1/antigravity/uninstall` (preserves all other MCP servers).

## Troubleshooting
- Ensure `.venv/bin/python` exists and `mcp==2.3.0` is installed.
- Use **Test MCP Connection** in NEURON Desktop to run a live `stdio` handshake and verify all 17 tools.
