# NEURON TITAN X — NVIDIA NIM Direct MCP Setup

## Overview
NEURON exposes direct NVIDIA NIM inference (`https://integrate.api.nvidia.com/v1`) as explicit MCP tools for Google Antigravity over local STDIO transport, while also registering `nvidia` in NEURON's `OnlineModelRegistry` (`allow_paid=False`).

> **Note**: NVIDIA NIM MCP exposes explicit tools (`nvidia_*`) and does **not** replace Antigravity's built-in LLM.

## 1. Credential Setup (Never Commit Secrets)
Store your NVIDIA API key securely using either:
- **macOS Keychain (Recommended)**:
  ```bash
  .venv/bin/python -c "from backend.security.keychain import MacOSKeychainStore; MacOSKeychainStore().set_secret('nvidia', 'api_key', input('NVIDIA API Key: ').strip())"
  ```
- **Environment Variable**:
  ```bash
  export NVIDIA_API_KEY="nvapi-..."
  ```

## 2. Antigravity MCP Configuration
`~/.gemini/config/mcp_config.json` includes both `"neuron"` and `"nvidia-nim"` entries pointing to `/Users/tukaramgore/Projects/NEURON/.venv/bin/python` with `cwd: "/Users/tukaramgore/Projects/NEURON"` and no hardcoded credentials.

Validate installation:
```bash
bash scripts/install_nvidia_mcp.sh
```

## 3. Exposed MCP Tools
1. `nvidia_list_models` — Dynamic discovery via `GET /models`
2. `nvidia_chat` — Chat completion via `POST /chat/completions`
3. `nvidia_code_review` — Code review using discovered coding models
4. `nvidia_generate_code` — Code proposal (requires user approval before writing)
5. `nvidia_debug_code` — Error trace diagnosis and fix proposal
6. `nvidia_explain_repository` — Architecture explanation from repository context
7. `nvidia_health_check` — Connectivity, auth, and model discovery health
8. `nvidia_compare_models` — Side-by-side comparison across discovered NVIDIA models

## 4. Startup & Shutdown Scripts
- Start STDIO MCP server: `bash scripts/start_nvidia_mcp.sh`
- Stop STDIO MCP server: `bash scripts/stop_nvidia_mcp.sh`
