# NEURON — AI Provider & Cost Validation

**Audit Date:** 2026-12-01  
**Overall Status:** **PARTIAL / LIVE INFERENCE FAIL (HTTP 401)**

## 1. Live OpenRouter Verification (`test_openrouter_live_verification_if_configured`)

- **Command:** `.venv/bin/pytest -s -v tests/test_phase10_openrouter.py -k test_openrouter_live_verification_if_configured`
- **Exit Code:** `1` (**FAIL**)
- **Credential Source:** macOS Keychain (`MacOSKeychainStore(use_system_keychain=True)`, service `ai.neuron.provider.openrouter`). Credential was present and never printed.

### Observed HTTP Behavior

| Check | Result |
|---|---|
| `GET https://openrouter.ai/api/v1/models` (free model discovery) | **PASS** (`HTTP/1.1 200 OK`) |
| `POST https://openrouter.ai/api/v1/chat/completions` (`openrouter/baidu/ernie-5.5-flash-preview:free`) | **FAIL** (`HTTP/1.1 401 Unauthorized`) |
| Fallback `openrouter/google/gemma-4-26b-a4b-it:free` | **FAIL** (`HTTP/1.1 401 Unauthorized`) |
| Fallback `openrouter/particle-ai/particle-1:free` | **FAIL** (`HTTP/1.1 401 Unauthorized`) |
| Fallback `openrouter/nvidia/nemotron-3.5-super-vl:free` | **FAIL** (`HTTP/1.1 401 Unauthorized`) |

## 2. Free-Only Routing & Graceful Failure Guarantees

- **Paid Model Prevention:** Even after all 4 free models returned `HTTP 401`, `ModelRouter` did **not** fall back to paid models.
- **Graceful Degradation:** `AutonomousCodingEngine.start_task` caught `ModelUnavailableError` and returned `status: "unavailable"` with the exact aggregated error message (`Authentication failed (HTTP 401)`), leaving `agent-orion: active`, `agent-atlas: done`, `agent-aegis: done`, `agent-nova: idle`.
- **Offline Mode (`OFFLINE_TASK_STATUS`):** Verified with all providers disabled (`use_system_keychain=False`): `start_task` returned `status: "unavailable"` (`"Online inference is temporarily unavailable: no free, enabled, and healthy providers..."`).
- **Mocked Provider Suite:** Covered within the `66 passed` pytest regression suite (`test_phase10_openrouter.py` mocked HTTP tests passed).
