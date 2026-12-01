# NEURON — OpenRouter Live Test Report (`OPENROUTER_LIVE_TEST_REPORT.md`)

**Generated**: 2026-12-01T11:56:40+05:30  
**Credential Source**: macOS Keychain (`ai.neuron.provider.openrouter`, account `api_key`) — raw key never logged or exposed.  
**Free-Only Policy**: `allow_paid=False` enforced throughout; all live requests targeted free (`$0` / `:free`) models only.

---

## Consolidated Task Summary

### 1. `task-239` (`.venv/bin/pytest -q -s tests/test_phase10_openrouter.py`)
- **Final Status**: Finished with exit code `1` (`1 passed, 1 failed in 56.32s`).
- **Mocked Test Results (`test_openrouter_mocked_discovery_free_policy_and_streaming`)**: **PASSED** (`GET /models` 200 OK, `POST /chat/completions` 200 OK, free-only enforcement, paid-model rejection, capability routing, SSE streaming).
- **Actual OpenRouter API Connection Status**: **Connected** (`GET https://openrouter.ai/api/v1/models` → `HTTP/1.1 200 OK`).
- **Selected Model ID**: `nvidia/nemotron-3-ultra-550b-a55b:free` (note: `ModelRouter.select_candidates` re-sorted ahead of `preferred_model="baidu/ernie-5.5-flash-preview:free"` prior to the `pref_rank` fix).
- **Actual Inference Result**: `POST https://openrouter.ai/api/v1/chat/completions` → `HTTP/1.1 200 OK`.
- **Code Generation Result**: **Failed** (`status='failed'`, `error_message='Model output was not valid structured patch JSON: No valid JSON object found in model output.'`). The 550B reasoning model returned non-JSON text/reasoning instead of structured patch JSON.
- **HTTP Errors / Quota Limits**: None on `task-239` (`200 OK`).

---

### 2. `task-244` (`.venv/bin/pytest -q -s tests/test_phase10_openrouter.py` after `pref_rank` fix)
- **Final Status**: Finished with exit code `1` (`1 passed, 1 failed in 59.35s`).
- **Mocked Test Results (`test_openrouter_mocked_discovery_free_policy_and_streaming`)**: **PASSED**.
- **Actual OpenRouter API Connection Status**: **Connected** (`GET https://openrouter.ai/api/v1/models` → `HTTP/1.1 200 OK`).
- **Selected Model ID**:
  1. Initial selection: `baidu/ernie-5.5-flash-preview:free` (honored `preferred_model`).
  2. Automatic fallback: `nvidia/nemotron-3-ultra-550b-a55b:free`.
- **Actual Inference Result**:
  - First `POST /chat/completions` (`baidu/ernie-5.5-flash-preview:free`) → `HTTP/1.1 429 Too Many Requests`.
  - Fallback `POST /chat/completions` (`nvidia/nemotron-3-ultra-550b-a55b:free`) → `HTTP/1.1 200 OK`.
- **Code Generation Result**: **Failed** (`status='failed'`, `error_message='Model output was not valid structured patch JSON: No valid JSON object found in model output.'`).
- **HTTP Errors / Quota Limits**: `HTTP/1.1 429 Too Many Requests` on `baidu/ernie-5.5-flash-preview:free`, handled cleanly by `ModelRouter` fallback without touching paid models.

---

### 3. `task-255` (`.venv/bin/pytest -q -s tests/test_phase10_openrouter.py` after `openrouter/free` JSON-retry fix)
- **Final Status**: **Canceled** by system (`Tool execution was canceled` when new user prompt arrived mid-run).
- **Mocked Test Results (`test_openrouter_mocked_discovery_free_policy_and_streaming`)**: **PASSED** (`.` printed before live test began).
- **Actual OpenRouter API Connection Status**: **Connected** (`GET https://openrouter.ai/api/v1/models` → `HTTP/1.1 200 OK`).
- **Selected Model ID**: `baidu/ernie-5.5-flash-preview:free` (first `POST`), followed by fallback retry (`openrouter/free` on second `POST`).
- **Actual Inference Result**:
  - `POST /chat/completions` #1 → `HTTP/1.1 200 OK`
  - `POST /chat/completions` #2 → `HTTP/1.1 200 OK`
- **Code Generation Result**: **Incomplete / Not Observed** (task was canceled before `approve_and_execute` / final assertion output was printed).
- **HTTP Errors / Quota Limits**: None observed in `task-255.log`.

---

## Additional Observed Live Reference (`task-234` — Standalone Live `ModelRouter` Coding Request)
- **Status**: Completed with exit code `0`.
- **Discovery**: `{'provider': 'openrouter', 'healthy': True, 'latency_ms': 3362.49, 'discovered_models': 33}` (11 free text/coding models with `pricing={'prompt': '0', 'completion': '0'}`).
- **Selected Model ID**: `openrouter` / `baidu/ernie-5.5-flash-preview:free`.
- **Inference & Cost**: `HTTP/1.1 200 OK`, `latency_ms: 5949.84`, `usage: {'prompt_tokens': 69, 'completion_tokens': 972, 'total_tokens': 1041, 'cost': 0}`.
- **Generated Python Code**: Valid `safe_divide(a: float, b: float) -> float` with `TypeError` (including `bool` check) and `ValueError` on division by zero.
