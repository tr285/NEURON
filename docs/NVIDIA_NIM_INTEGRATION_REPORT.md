# NEURON TITAN X — NVIDIA NIM Direct MCP Integration Report

Date: `2026-12-03`

## 1. Architecture & Deliverables
- **NVIDIA NIM Client (`backend/integrations/nvidia/client.py`)**:
  - Connects to `https://integrate.api.nvidia.com/v1`.
  - Resolves credentials from macOS Keychain (`provider='nvidia'`, `account='api_key'`) or `NVIDIA_API_KEY` env var, with `redact_secret()` scrubbing all logs and error messages.
  - Implements dynamic `GET /models`, `POST /chat/completions` (non-streaming and SSE streaming), `is_model_available()`, `health_check()`, retry with exponential backoff, timeouts, and error classification (`NvidiaAuthError`, `NvidiaRateLimitError`, `NvidiaNetworkError`, `NvidiaValidationError`).
- **Centralized Model Registry & NEURON Bridge (`backend/integrations/nvidia/registry.py`, `backend/cognitive/online_registry.py`)**:
  - Dynamically discovers and classifies NVIDIA models (`is_coding`, `is_reasoning`, `context_window`, filtering out non-chat utility models like `embed`/`rerank`/`gliner`/`riva-translate`).
  - Syncs discovered models into NEURON's `OnlineModelRegistry` (`prov-nvidia`, `allow_paid=False`), preserving `ModelRouter`'s free-only spending policy.
- **Local STDIO MCP Server (`backend/integrations/nvidia/mcp_server.py` & `backend/integrations/antigravity/server.py`)**:
  - Exposes all 8 tools via `mcp.server.mcpserver.MCPServer` over STDIO:
    1. `nvidia_list_models`
    2. `nvidia_chat`
    3. `nvidia_code_review`
    4. `nvidia_generate_code` (proposal-only; `requires_user_approval_to_write=True`)
    5. `nvidia_debug_code`
    6. `nvidia_explain_repository`
    7. `nvidia_health_check`
    8. `nvidia_compare_models`
  - Includes automatic model fallback on HTTP 400/404/422.
- **Antigravity Config, Scripts & Docs**:
  - `~/.gemini/config/mcp_config.json`: Added `"nvidia-nim"` entry alongside `"neuron"` with absolute `.venv/bin/python` path and no embedded secrets.
  - Scripts: `scripts/install_nvidia_mcp.sh`, `scripts/start_nvidia_mcp.sh`, `scripts/stop_nvidia_mcp.sh`.
  - Docs: `docs/NVIDIA_NIM_MCP_SETUP.md`.

## 2. Verification Results
- **Installation Validator (`bash scripts/install_nvidia_mcp.sh`)**:
  - `MCP SDK and httpx verified.`
  - `Antigravity mcp_config.json validated (neuron + nvidia-nim present).`
  - `NVIDIA credential configured: True` (stored in macOS Keychain; never committed).
- **NVIDIA NIM MCP Test Suite (`.venv/bin/pytest -v tests/test_nvidia_nim_mcp.py`)**:
  - `4 passed, 1 skipped` (mocked discovery, chat, streaming, auth/rate-limit/network errors, secret redaction, model fallback, 8-tool MCP discovery & invocation, and `OnlineModelRegistry` + `ModelRouter` `allow_paid=False` integration all passed; the 1 skipped test is the optional pytest live test because `tests/conftest.py` disables system Keychain during pytest runs).
- **Live NVIDIA NIM Verification (Keychain-backed, outside pytest sandbox)**:
  - `nvidia_health_check`: `healthy`, `31` models discovered from `https://integrate.api.nvidia.com/v1`.
  - `nvidia_chat`: `nvidia/llama-3.3-nemotron-super-49b-v1.5` returned `NEURON_NIM_LIVE_OK`.
  - `nvidia_code_review`: `qwen/qwen2.5-coder-32b-instruct` returned a 1,094-character code review.
- **Full Backend Regression (`.venv/bin/pytest -q -k "not test_openrouter_live_verification_if_configured and not test_nvidia_live_discovery_if_configured"`)**:
  - `47 failed, 45 passed, 2 deselected in 24.00s` — all 47 failures are pre-existing uncommitted working-tree middleware changes (`backend/core/csrf.py` returning HTTP 403 `CSRF token validation failed` and `backend/core/rate_limit.py` returning HTTP 429 `Rate limit exceeded` across `TestClient` endpoints), unrelated to NVIDIA NIM MCP.
