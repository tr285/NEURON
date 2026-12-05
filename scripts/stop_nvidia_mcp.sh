#!/usr/bin/env bash
set -euo pipefail

pkill -f "backend.integrations.nvidia.mcp_server" || true
echo "NVIDIA NIM MCP server processes stopped."
