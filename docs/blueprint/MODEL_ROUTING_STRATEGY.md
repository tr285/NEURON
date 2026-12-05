# 7. Model Routing Strategy (`MODEL_ROUTING_STRATEGY.md`)

## Purpose
Route each company task to the strongest authorized model matching its complexity, coding/reasoning requirements, context length, privacy, and offline/free-tier constraints—without ever silently invoking paid models.

## Verified Existing Implementation
- `backend/cognitive/online_registry.py`: `OnlineModelRegistry` supporting `gemini`, `groq`, `openrouter` (`:free`), `cloudflare`, and `nvidia` (`prov-nvidia`, `https://integrate.api.nvidia.com/v1`), with `allow_paid = False` enforced.
- `backend/cognitive/router.py`: `ModelRouter` with `classify_complexity()`, `select_candidates(..., allow_paid=False)`, `route_and_generate()`, `route_and_stream()`.
- `backend/integrations/nvidia/registry.py`: `NvidiaModelRegistry` discovering 31 live NVIDIA NIM models dynamically via `/models` (verified `nvidia/llama-3.3-nemotron-super-49b-v1.5`, `qwen/qwen2.5-coder-32b-instruct`) with fallback on HTTP 400/404/422/timeout.
- **Verified Gap**: `CompanyOrchestrator` does not yet call `ModelRouter`, and NEURON lacks per-task `inference_logs`, `token_budget` enforcement per company project, and latency/cost tracking on `company_tasks`.

## Missing Capabilities
- `CompanyModelPolicy`: Maps task complexity & department (`coding`, `reasoning`, `research`, `general`, `offline_fast`) to `ModelRouter` + `NvidiaModelRegistry` + local Ollama/llama.cpp fallback.
- `company_inference_logs` table tracking `task_id`, `employee_id`, `provider`, `model_id`, `prompt_tokens`, `completion_tokens`, `latency_ms`, `estimated_cost_usd` (`0.0` for free/local).
- Explicit honesty policy: local lightweight models are never claimed equal to frontier cloud models.

## Proposed Design
- **Routing Decision Tree**:
  1. If `offline_mode=True` or `privacy_level="local_only"`: route to local model (`ollama` / local GGUF) or deterministic local analyzer.
  2. If `task_type="coding"` & online enabled & `allow_paid=False`: prefer verified free coding models (`qwen/qwen2.5-coder-32b-instruct` via NVIDIA NIM or OpenRouter `:free` / Groq).
  3. If `task_type="reasoning"` / executive architecture: prefer strong free reasoning models (`nvidia/llama-3.3-nemotron-super-49b-v1.5`, `gemini-2.5-pro`, `llama-3.3-70b-versatile`).
  4. Enforce `max_retries = 2` and automatic fallback across healthy free providers; abort with `blocked` if all authorized models fail or token budget is exceeded.

## Files Affected / DB / API / Dependencies / Security / Performance / Tests / Acceptance Criteria
- **Files**: `backend/cognitive/router.py`, `backend/integrations/nvidia/registry.py`, `backend/company/worker.py`.
- **DB**: `company_inference_logs` table + `token_budget` on `company_projects`.
- **Tests**: Verify `allow_paid=False` never selects paid models, fallback works on 429/timeout, and inference logs record attribution.
