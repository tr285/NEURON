# NEURON — AI Provider & Cost Validation (Phase 15.1)

**Audit Date:** 2026-12-01  
**Overall Status:** **FAIL (Invalid Stored Keychain Credential — Safe Unavailable Fallback Verified)**

## 1. Keychain & Header Diagnosis (Zero Secret Exposure)

Inspected `MacOSKeychainStore(use_system_keychain=True).get_secret("openrouter", "api_key")` safely without printing the value:
- `KEY_FOUND: True`
- `KEY_LEN: 11`
- `HAS_LEADING_TRAILING_WS: False`
- `HAS_NEWLINE: False`
- `STARTS_WITH_SK_OR: False`
- `GET https://openrouter.ai/api/v1/auth/key` → `401 {"error":{"message":"Missing Authentication header","code":401}}`

**Diagnosis:** `online_registry.py` constructs `Authorization: Bearer {api_key}` and hits `https://openrouter.ai/api/v1` properly, and Keychain retrieval returns the exact stored item without whitespace corruption. However, the stored Keychain credential itself is an invalid 11-character value (not an `sk-or-v1-...` OpenRouter key). Per security policy, the credential was not overwritten automatically.

## 2. Live Pytest Execution (`.venv/bin/pytest -q`)

- `test_openrouter_live_verification_if_configured`: **FAIL** (`1 failed, 68 passed in 24.49s`)
  - `GET https://openrouter.ai/api/v1/models` → `HTTP/1.1 200 OK`
  - `POST https://openrouter.ai/api/v1/chat/completions` → `HTTP/1.1 401 Unauthorized` across all 4 free fallback models (`baidu/ernie-5.5-flash-preview:free`, `google/gemma-4-26b-a4b-it:free`, `particle-ai/particle-1:free`, `nvidia/nemotron-3.5-super-vl:free`).
- **Free-Only & No Paid Fallback:** Verified — `ModelRouter` refused paid fallback and `AutonomousCodingEngine.start_task` cleanly returned `status: "unavailable"`.
- **Action Required:** Store a valid OpenRouter API key (`sk-or-v1-...`) via NEURON's Settings UI, then re-run `.venv/bin/pytest -q`.
