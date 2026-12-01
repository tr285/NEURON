# NEURON Phase 10 — OpenRouter Provider Integration

## Overview
OpenRouter is integrated as a first-class, free-tier-enforced online inference provider in `OnlineModelRegistry` (`backend/cognitive/online_registry.py`) and `ModelRouter` (`backend/cognitive/router.py`).

## Configuration
- **Provider Name**: `openrouter`
- **Provider Type**: `openrouter` (OpenAI-compatible REST API)
- **Base URL**: `https://openrouter.ai/api/v1`
- **Chat Endpoint**: `/chat/completions`
- **Model Discovery**: `GET /models`
- **Authentication**: Bearer token (`Authorization: Bearer <key>`)
- **Credential Storage**: macOS Keychain under service `ai.neuron.provider.openrouter`, account `api_key` (or `OPENROUTER_API_KEY` env fallback).

## Free-Only Policy & Capability Inspection
1. **Free-Only Default**: `allow_paid=False` is enforced by default. Only models with `openrouter/free`, `:free` suffix, or `pricing.prompt == "0"` and `pricing.completion == "0"` are marked `is_free_tier=True`.
2. **Paid Model Rejection**: Requesting a paid model ID while `allow_paid=False` is rejected with `ModelUnavailableError`—NEURON never silently falls back to a paid model or auto-purchases credits.
3. **Capability Inspection**: `openrouter/free` is treated as a generic free router (`supports_planning=False`), so `ModelRouter` inspects model capabilities (`supports_code`, `supports_planning`, `context_window`) and prefers specialized `:free` coding models for complex coding tasks.
4. **Telemetry & Privacy**: Model IDs, latency, token usage, and rate-limit/error states are recorded in SQLite `online_providers` without ever logging or persisting API keys.

## Testing
- **Mocked Integration Tests**: `tests/test_phase10_openrouter.py::test_openrouter_mocked_discovery_free_policy_and_streaming`
- **Live Keychain Verification**: `tests/test_phase10_openrouter.py::test_openrouter_live_verification_if_configured`
- **UI**: **Autonomous Coding → Providers & Quota** includes API key storage, enable/disable toggle, and **Test Connection**.
