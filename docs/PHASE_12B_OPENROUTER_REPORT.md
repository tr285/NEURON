# NEURON Phase 12B — Secure OpenRouter Integration & Free-Model Inference Report

**Date:** 2026-12-02  
**Workspace:** `/Users/tukaramgore/Projects/NEURON`  
**Git Checkpoint:** `4537ad3` (`checkpoint: pre-phase-12b openrouter integration`)

## 1. Files Inspected
- `backend/cognitive/online_registry.py`
- `backend/cognitive/router.py`
- `backend/security/keychain.py`
- `backend/api/coding_routes.py`
- `backend/api/routes.py`
- `backend/main.py`
- `apps/desktop/src/pages/NeuralModelLabPage.tsx`
- `apps/desktop/src/pages/AntigravityPage.tsx`
- `apps/desktop/src/lib/api.ts`

## 2. Files Modified / Added
- `backend/cognitive/online_registry.py` — Added `allow_paid` enforcement and explicit `:free` / `openrouter/free` model ID validation in `OnlineProviderAdapter.generate` and `stream_generate`, plus key whitespace validation in `set_api_key`.
- `backend/cognitive/router.py` — Added `is_offline_mode()` reading `application_settings` (`offline_mode`) and blocking cloud routing when `offline_mode=True`.
- `backend/api/coding_routes.py` — Added `DELETE /api/v1/models/providers/{provider_name}/key`, `GET /api/v1/models/settings`, `PUT /api/v1/models/settings`, and `POST /api/v1/models/infer` (fixing `has_api_key` check).
- `apps/desktop/src/lib/api.ts` — Added `deleteProviderKey`, `fetchModelSettings`, `updateModelSettings`, `runFreeModelInference`, and aligned `has_api_key`.
- `apps/desktop/src/pages/NeuralModelLabPage.tsx` — Added OpenRouter Keychain credential entry (`type="password"`), Save/Remove/Test Connection, Online Opt-In (`offline_mode`) toggle, `:free` model selector, and free-model prompt test panel.
- `apps/desktop/src/pages/AntigravityPage.tsx` — Aligned `has_api_key` status badge.
- `tests/test_phase12b_openrouter_security.py` — Added 15-scenario security, Keychain, offline-first, and free-only routing test suite.

## 3. Root Causes Identified
1. `NeuralModelLabPage.tsx` only displayed the 2D CNN pipeline and had no OpenRouter / Keychain / online opt-in UI.
2. `ModelRouter` did not check `offline_mode` in `application_settings`.
3. `OnlineProviderAdapter` lacked an explicit `:free` model suffix check at the HTTP request boundary (`generate` / `stream_generate`), and `coding_routes.py` lacked `DELETE /models/providers/{name}/key`, `/models/settings`, and `/models/infer`.
4. Frontend `NeuralModelLabPage.tsx` / `AntigravityPage.tsx` / `api.ts` referenced `has_key` while `OnlineModelRegistry._row_to_dict` returns `has_api_key`.

## 4. Architecture & Execution Flow
`NeuralModelLabPage.tsx` (masked password input, zero browser storage) → `api.ts` → `coding_routes.py` (`/models/providers/openrouter/key`, `/models/settings`, `/models/infer`) → `OnlineModelRegistry` + `MacOSKeychainStore` (`ai.neuron.provider.openrouter`) → `ModelRouter` (`offline_mode` & `allow_paid=False` checks) → `OnlineProviderAdapter` (`:free` validation) → OpenRouter API → sanitized response to UI.

## 5. Keychain, Offline-Mode & Free-Only Evidence
- **macOS Keychain Round-Trip:** Verified on real macOS Keychain using disposable service `openrouter_audit_tmp` (`MACOS_KEYCHAIN_ROUNDTRIP: True DELETED: True AFTER_NONE: True`).
- **Paid Model Rejection:** `PUT /models/settings` with `openai/gpt-4o` returned `403`; `POST /models/infer` with `meta-llama/llama-free-trial` returned `403`; `OnlineProviderAdapter.generate` rejected non-`:free` models with `ProviderError(..., status_code=403)`.
- **Offline-First Persistence:** `offline_mode` defaults to `True`, blocks `/models/infer` (`403`), and persists opt-in/model selection in SQLite `application_settings` across app restarts.
- **Secret Leakage Prevention:** Raw API keys never appear in `/models/providers`, `/models/settings`, SQLite `online_providers`, or HTTP 401 error messages.

## 6. Verification Commands & Results
- `.venv/bin/pytest -v tests/test_phase12b_openrouter_security.py` → **`4 passed in 0.55s`**
- `.venv/bin/pytest -q -k "not test_openrouter_live_verification_if_configured"` → **`74 passed, 1 deselected`** (see latest run)
- `node --experimental-strip-types apps/desktop/src/components/world/characterIntelligence.test.mjs` → **`CHARACTER_INTELLIGENCE_TESTS_PASS: all assertions passed`**
- `cd apps/desktop && npm run build` → **`tsc && vite build` exited `0`**

## 7. Remaining Limitations
- Live OpenRouter inference using the user's real key was not run in this step because the existing Keychain item (`ai.neuron.provider.openrouter`) contains an invalid 11-character value returning `HTTP 401`. You can enter a valid OpenRouter key securely in **Neural Model Lab → Save Key**, toggle **Online Opt-In: ON**, and click **Test Connection** / **Run Free-Model Inference**.
- Free model availability, rate limits (HTTP 429), and `:free` tier policies are controlled by OpenRouter and may change over time.
