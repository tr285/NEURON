#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="$ROOT_DIR/.venv/bin/python"
MCP_CFG="$HOME/.gemini/config/mcp_config.json"

if [ ! -x "$PY" ]; then
  echo "ERROR: Python venv not found at $PY" >&2
  exit 1
fi

"$PY" -c "import mcp.server.mcpserver, httpx; print('MCP SDK and httpx verified.')"
"$PY" -c "
import json, pathlib
cfg_path = pathlib.Path('$MCP_CFG')
if not cfg_path.exists():
    raise SystemExit('Missing Antigravity mcp_config.json at ' + str(cfg_path))
data = json.loads(cfg_path.read_text())
servers = data.get('mcpServers', {})
for key in ('neuron', 'nvidia-nim'):
    if key not in servers:
        raise SystemExit(f'Missing {key} entry in {cfg_path}')
print('Antigravity mcp_config.json validated (neuron + nvidia-nim present).')
"
"$PY" -c "
from backend.security.keychain import MacOSKeychainStore
import os
kc = MacOSKeychainStore()
has_key = bool(kc.get_secret('nvidia', 'api_key') or os.getenv('NVIDIA_API_KEY'))
print('NVIDIA credential configured:', has_key)
"
