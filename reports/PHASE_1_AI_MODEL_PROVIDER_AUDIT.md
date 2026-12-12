# NEURON TITAN X — PHASE 1 AI MODEL PROVIDER AUDIT

**Audit Date:** 2026-12-11  
**Git Commit:** 32a9b51  
**Branch:** titan-x  

---

## Executive Summary

The NEURON TITAN X AI infrastructure supports **6 providers with 100+ free-tier models**, including the target **Nemotron 3 Ultra 550B** via both OpenRouter and NVIDIA NIM. The routing architecture is sophisticated with capability-based scoring, fallback chains, and quota tracking. However, **critical gaps exist**: local providers (Ollama, llama.cpp, MLX, ONNX) are not wired into the router, all 120 employees are hardcoded to OpenRouter, and rate-limit handling uses permanent lockouts without `Retry-After` parsing.

---

## 1. Provider Inventory (Database Verified)

| Provider ID | Name | Type | Base URL | Status | Models | API Key Env |
|-------------|------|------|----------|--------|--------|-------------|
| prov-gemini | gemini | gemini | https://generativelanguage.googleapis.com/v1beta | configured | 2 | GEMINI_API_KEY |
| prov-groq | groq | openai_compatible | https://api.groq.com/openai/v1 | unconfigured | 2 | GROQ_API_KEY |
| prov-openrouter | openrouter | openrouter | https://openrouter.ai/api/v1 | healthy | 32+ | OPENROUTER_API_KEY |
| prov-cloudflare | cloudflare | cloudflare | https://api.cloudflare.com/client/v4 | configured | 2 | CLOUDFLARE_API_TOKEN |
| prov-nvidia | nvidia | openai_compatible | https://integrate.api.nvidia.com/v1 | configured | 35+ (dynamic) | NVIDIA_API_KEY |
| prov-huggingface | huggingface | huggingface | https://router.huggingface.co/v1 | unavailable | 80+ | HF_TOKEN |

---

## 2. Model Catalog (Free Tier Only)

### Google Gemini (2 models)
| Model ID | Display Name | Context | Tier | Code | Planning |
|----------|--------------|---------|------|------|----------|
| gemini-2.5-flash | Gemini 2.5 Flash | 1,048,576 | fast | ✅ | ✅ |
| gemini-2.5-pro | Gemini 2.5 Pro | 1,048,576 | reasoning | ✅ | ✅ |

**Note:** Both are free tier on Gemini API. No tool-calling schema adapter implemented.

### Groq (2 models — API key not configured)
| Model ID | Display Name | Context | Tier | Code | Planning |
|----------|--------------|---------|------|------|----------|
| llama-3.3-70b-versatile | Llama 3.3 70B Versatile | 131,072 | reasoning | ✅ | ✅ |
| llama-3.1-8b-instant | Llama 3.1 8B Instant | 131,072 | fast | ✅ | ✅ |

### OpenRouter (32+ verified free models — HEALTHY)
| Model ID | Display Name | Context | Tier | Code | Planning | Structured | Thinking |
|----------|--------------|---------|------|------|----------|------------|----------|
| nvidia/nemotron-3-ultra-550b-a55b:free | Nemotron 3 Ultra 550B | 1,000,000 | reasoning | ✅ | ✅ | ✅ | ✅ |
| nvidia/nemotron-3.5-lightning:free | Nemotron 3.5 Lightning | 1,000,000 | fast | ✅ | ✅ | ✅ | ❌ |
| nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free | Nemotron 3 Nano Omni 30B | 256,000 | reasoning | ✅ | ✅ | ✅ | ✅ |
| recursive/flint-v1.1:free | Recursive Flint 1.1 | 262,144 | reasoning | ✅ | ✅ | ✅ | ❌ |
| qwen/qwen-2.5-coder-32b-instruct:free | Qwen 2.5 Coder 32B | 32,768 | reasoning | ✅ | ✅ | ❌ | ❌ |
| meta-llama/llama-3.3-70b-instruct:free | Llama 3.3 70B | 65,536 | standard | ✅ | ✅ | ❌ | ❌ |
| openrouter/free | Free Auto-Router | 32,768 | standard | ✅ | ❌ | ❌ | ❌ |
| google/gemma-4-26b-a4b-it:free | Gemma 4 26B | 262,144 | reasoning | ✅ | ✅ | ✅ | ❌ |
| google/gemma-4-31b-it:free | Gemma 4 31B | 262,144 | reasoning | ✅ | ❌ | ✅ | ❌ |
| liquid/lfm-3-1.7b:free | LiquidAI LFM3-1.7B | 262,144 | standard | ✅ | ❌ | ✅ | ❌ |
| z-ai/glm-5.4 | GLM 5.4 | 1,048,576 | standard | ✅ | ✅ | ✅ | ❌ |
| ... and 20+ more free models | | | | | | | |

**Key Finding:** Nemotron 3 Ultra 550B is available as `:free` on OpenRouter with full capabilities (code, planning, structured outputs, thinking).

### Cloudflare Workers AI (2 models)
| Model ID | Display Name | Context | Tier | Code | Planning |
|----------|--------------|---------|------|------|----------|
| @cf/qwen/qwen2.5-coder-32b-instruct | Qwen 2.5 Coder 32B | 32,768 | reasoning | ✅ | ✅ |
| @cf/meta/llama-3.1-8b-instruct-fast | Llama 3.1 8B Fast | 32,768 | fast | ✅ | ✅ |

### NVIDIA NIM (35+ models — dynamic discovery)
| Model ID | Display Name | Context | Tier | Code | Planning |
|----------|--------------|---------|------|------|----------|
| nvidia/nemotron-3-ultra-550b-a55b | Nemotron 3 Ultra 550B | 32,768 | fast | ✅ | ✅ |
| nvidia/nemotron-3.5-super-vl-120b-a12b | Nemotron 3.5 Super VL 120B | 32,768 | fast | ✅ | ✅ |
| nvidia/nemotron-3.5-lightning-30b-a3b | Nemotron 3.5 Lightning 30B | 32,768 | fast | ✅ | ✅ |
| nvidia/nemotron-3-nano-omni-30b-a3b-reasoning | Nemotron 3 Nano Omni 30B | 32,768 | fast | ✅ | ✅ |
| google/gemma-3-12b-it | Gemma 3 12B | 32,768 | fast | ✅ | ✅ |
| google/gemma-3-4b-it | Gemma 3 4B | 32,768 | fast | ✅ | ✅ |
| mistralai/mistral-large-4-1t-a52b | Mistral Large | 32,768 | fast | ✅ | ✅ |
| moonshotai/kimi-k3.1-pro | Kimi K3.1 Pro | 32,768 | fast | ✅ | ✅ |
| bigcode/starcoder2-15b | StarCoder2 15B | 32,768 | reasoning | ✅ | ✅ |
| ... and 25+ more models (all free tier on NIM) | | | | | |

**Note:** NVIDIA NIM discovers models dynamically via `/models` endpoint. Context window capped at 32K vs 1M on OpenRouter.

### Hugging Face Inference (80+ models — currently "unavailable")
| Model ID | Display Name | Context | Tier | Code | Planning | Structured |
|----------|--------------|---------|------|------|----------|------------|
| Qwen/Qwen2.5-Coder-32B-Instruct | Qwen 2.5 Coder 32B | 32,768 | reasoning | ✅ | ✅ | ✅ |
| deepseek-ai/DeepSeek-V3-0324 | DeepSeek V3 | 65,536 | reasoning | ✅ | ✅ | ✅ |
| deepseek-ai/DeepSeek-R1 | DeepSeek R1 | 65,536 | reasoning | ✅ | ✅ | ❌ |
| meta-llama/Llama-3.3-70B-Instruct | Llama 3.3 70B | 65,536 | reasoning | ✅ | ✅ | ✅ |
| Qwen/Qwen2.5-7B-Instruct | Qwen 2.5 7B | 32,768 | fast | ✅ | ✅ | ✅ |
| ... and 75+ more models | | | | | | |

**Status:** Marked "unavailable" in DB (health check failing). HF_TOKEN may not be configured.

---

## 3. Nemotron 3 Ultra 550B Availability Analysis

### OpenRouter (RECOMMENDED PRIMARY)
- **Model ID:** `nvidia/nemotron-3-ultra-550b-a55b:free`
- **Context Window:** 1,000,000 tokens
- **Capabilities:** Code ✅, Planning ✅, Structured Outputs ✅, Thinking Heavy ✅
- **Tier:** reasoning
- **Cost:** Free (explicitly `:free` suffix)
- **Rate Limits:** OpenRouter global limits apply (~20 req/min free tier)
- **Latency:** ~5-10s for reasoning models (thinking heavy)

### NVIDIA NIM (SECONDARY)
- **Model ID:** `nvidia/nemotron-3-ultra-550b-a55b`
- **Context Window:** 32,768 tokens (significantly smaller)
- **Capabilities:** Code ✅, Planning ✅, Structured Outputs ❌, Thinking Heavy ❌
- **Tier:** fast (misclassified — should be reasoning)
- **Cost:** Free on NIM
- **Rate Limits:** NVIDIA API limits
- **Latency:** ~2-5s (no thinking mode)

### Hugging Face (TERNARY)
- **Model ID:** `nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-BF16`
- **Context Window:** 32,768 tokens
- **Capabilities:** Code ✅, Planning ✅, Structured Outputs ✅
- **Tier:** standard
- **Cost:** Free on HF Inference Providers
- **Status:** Currently "unavailable" in registry

---

## 4. Routing Architecture Audit

### ModelRouter (`backend/cognitive/router.py`)
**Strengths:**
- Complexity classification (simple/complex) with keyword signals
- Multi-criteria scoring: preferred → free-tier → thinking-heavy → structured → tier → latency → context
- Fallback chain with per-candidate error recording
- Offline mode respect
- Structured output requirement filtering

**Gaps:**
1. **No `supports_tool_calling` capability** — Critical for agent tool-use
2. **No `max_output_tokens` tracking** — Needed for long generations
3. **No cross-provider fallback for employees** — Employees locked to single provider
4. **No exponential backoff** — Single retry pass only
5. **No `Retry-After` header parsing** — Rate limits use fixed 60s cooldown

### OnlineModelRegistry (`backend/cognitive/online_registry.py`)
**Strengths:**
- Unified provider adapter pattern (Gemini, OpenAI-compatible, OpenRouter, Cloudflare, HF)
- Dynamic model discovery for NVIDIA, HF, OpenRouter
- Health tracking with latency averaging
- Quota/rate-limit tracking per provider
- API key management via macOS Keychain (dev) / env vars

**Gaps:**
1. **Local providers NOT registered** — Ollama, llama.cpp, MLX, ONNX adapters exist but not in registry
2. **Permanent `quota_exhausted=1` lockout** — No automatic reset, no `Retry-After` parsing
3. **Per-provider only rate tracking** — No per-model RPM/RPD
4. **NVIDIA models start empty** — Requires explicit health check to populate
5. **OpenRouter paid model filtering** — Hardcoded `:free` suffix check, no pricing API fallback

### InferencePool (`backend/cognitive/inference_pool.py`)
**Strengths:**
- Bounded concurrency (max 4 concurrent requests, 4 per model)
- Priority queue with timeout handling
- Full request/response logging to `company_inference_log`

**Gaps:**
1. **Local adapters imported but not instantiated** — `LocalModelAdapter` in imports only
2. **No model-aware queue prioritization** — FIFO only
3. **No request deduplication** — Identical prompts from multiple employees not cached

---

## 5. Employee Model Assignment Audit

### Current State (`backend/company/employee_model_service.py`)
- **ROLE_MODEL_MAP:** 12 roles → hardcoded OpenRouter models only
- **All 120 employees** default to OpenRouter `:free` models
- **`employee_model_assignments` table:** EMPTY (0 rows)
- **`company_inference_log` table:** EMPTY (0 rows)
- **No cross-provider fallback** — If OpenRouter fails, employee fails

### ROLE_MODEL_MAP (Current)
| Role Category | Provider | Model |
|---------------|----------|-------|
| executive | openrouter | nvidia/nemotron-3-ultra-550b-a55b:free |
| architect | openrouter | nvidia/nemotron-3-ultra-550b-a55b:free |
| senior_engineer | openrouter | nvidia/nemotron-3.5-lightning:free |
| engineer | openrouter | qwen/qwen-2.5-coder-32b-instruct:free |
| junior_engineer | openrouter | qwen/qwen-2.5-coder-32b-instruct:free |
| researcher | openrouter | nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free |
| analyst | openrouter | meta-llama/llama-3.3-70b-instruct:free |
| designer | openrouter | google/gemma-4-26b-a4b-it:free |
| qa_engineer | openrouter | qwen/qwen-2.5-coder-32b-instruct:free |
| security_engineer | openrouter | meta-llama/llama-3.3-70b-instruct:free |
| devops_engineer | openrouter | meta-llama/llama-3.3-70b-instruct:free |
| manager | openrouter | nvidia/nemotron-3.5-lightning:free |

---

## 6. Local Provider Audit (NOT WIRED)

### Implemented Adapters (`backend/cognitive/local_providers.py`)
| Adapter | Model Example | Health Check | Generate | Stream |
|---------|---------------|--------------|----------|--------|
| OllamaAdapter | llama3.2:3b | ✅ | ✅ | ✅ |
| LlamaCppAdapter | llama-3.2-3b-instruct | ✅ | ✅ | ❌ |
| MLXAdapter | mlx-community/Llama-3.2-3B-4bit | ✅ | ✅ | ❌ |
| ONNXAdapter | llama-3.2-3b.onnx | ✅ | ✅ | ❌ |

### Model Discovery (`backend/cognitive/model_discovery.py`)
- `discover_free_models()` — Searches Hugging Face Hub + local Ollama
- Evaluates: license, size, quantization, memory, context, capabilities, hardware compat
- Returns `LocalModelCapability` with `LocalModelSpec`

**Critical Gap:** None of these are registered in `OnlineModelRegistry` or accessible via `ModelRouter`. The `InferencePool` imports `LocalModelAdapter` but never instantiates it.

---

## 7. Development vs Production Model Usage

### Development (Current Desktop Mode)
- **Offline Mode:** `NEURON_OFFLINE_MODE=true` (default)
- **Provider Access:** Blocked by `SecurityBoundaryError` unless `user_consent=true`
- **Fallback:** `OfflineDeterministicProvider` (extractive summarization only)
- **API Keys:** Stored in `data/provider_keys.json` (chmod 600) via `MacOSKeychainStore`

### Production (Hosted Web Mode)
- **Offline Mode:** `NEURON_OFFLINE_MODE=false`
- **Auth Required:** JWT/session on all endpoints
- **Key Storage:** **Must replace** `MacOSKeychainStore` with per-user AES-GCM/KMS vault
- **Multi-Tenant:** Each user needs isolated provider configs and API keys
- **Rate Limits:** Per-user quota tracking required

### Recommendation: Separate Config Profiles
```python
# Desktop (local-first)
NEURON_ENVIRONMENT=development
NEURON_OFFLINE_MODE=true
NEURON_KEYCHAIN_BACKEND=macos

# Hosted (multi-tenant)
NEURON_ENVIRONMENT=production
NEURON_OFFLINE_MODE=false
NEURON_KEYCHAIN_BACKEND=vault_per_user
```

---

## 8. Free-First Inference Architecture Recommendation

### Provider Priority Tiers (Proposed)
| Tier | Providers | Use Case |
|------|-----------|----------|
| **Tier 0 (Local)** | Ollama, llama.cpp, MLX, ONNX | Zero cost, zero latency, full privacy |
| **Tier 1 (Cloud Free)** | OpenRouter (:free), Gemini, NVIDIA NIM, Groq, Cloudflare | Best capability/cost |
| **Tier 2 (Cloud Free Alt)** | Hugging Face Inference | Fallback for specific models |
| **Tier 3 (Custom)** | User-registered OpenAI-compatible | User-provided endpoints |
| **Tier 4 (Paid - Opt-in)** | OpenRouter paid, Anthropic, OpenAI | Explicit user consent only |

### Routing Policy (Proposed)
1. **Check local providers first** (if model available locally)
2. **Route to Tier 1** based on capability match + latency
3. **Fallback to Tier 2** on rate limit / failure
4. **Never auto-fallback to Tier 4** — require explicit `allow_paid=true`
5. **Per-employee fallback chain** — Not global; each employee has provider priority list

### Employee Model Assignment (Proposed)
```python
# Per-employee config in employee_model_assignments
{
  "employee_id": "titan-emp-011",
  "primary_provider": "openrouter",
  "primary_model": "nvidia/nemotron-3-ultra-550b-a55b:free",
  "fallback_chain": [
    {"provider": "nvidia", "model": "nvidia/nemotron-3-ultra-550b-a55b"},
    {"provider": "gemini", "model": "gemini-2.5-pro"},
    {"provider": "local", "model": "llama-3.2-3b-instruct"}  # Local last resort
  ],
  "task_permissions": ["code_generation", "code_review", "architecture"],
  "rate_limit_tier": "reasoning"  # Higher limits for reasoning models
}
```

---

## 9. Security Audit

### API Key Storage
| Environment | Current | Required |
|-------------|---------|----------|
| Desktop (macOS) | `data/provider_keys.json` (chmod 600) | Acceptable for single-user |
| Hosted Web | **Not implemented** | Per-user encrypted vault (AES-GCM + KMS) |

### Network Security
- **Desktop:** `validate_localhost_only` forces `127.0.0.1` bind — ✅
- **Hosted:** No TLS termination config — ❌ Needs reverse proxy
- **SSRF Protection:** Custom provider registration lacks base URL validation — ❌

### Data Exposure
- **Provider Disclosure:** Stored in `config_json` — shown to user before consent — ✅
- **Key Leakage:** `get_api_key()` never returns key in API responses — ✅
- **Log Redaction:** `record_inference_log()` stores `cost_usd`, tokens, latency — no prompts — ✅

---

## 10. Test Coverage

| Test | Status | Coverage |
|------|--------|----------|
| test_phase10_openrouter.py | 1 pass, 1 skip | Mocked discovery, live verification skipped |
| test_nvidia_nim_mcp.py | 3 pass, 1 skip | Discovery, chat, streaming, MCP, registry |
| test_phase12b_openrouter_security.py | 4 pass | Offline mode, keychain, paid rejection, HTTP errors |
| test_huggingface_autonomous_employees.py | 3 pass | Provider registration, autonomous command, training |

**Missing Tests:**
- Cross-provider fallback chain
- Local provider integration
- Rate limit handling with `Retry-After`
- Employee model assignment persistence
- Multi-tenant key isolation

---

## 11. Conclusion

The AI provider infrastructure is **architecturally sound but incomplete**. The registry/adapter/router pattern is extensible and the free-tier model catalog is excellent (100+ models including Nemotron 3 Ultra). 

**Top 3 Priorities for Phase 2:**
1. **Wire local providers** into `OnlineModelRegistry` and `ModelRouter` (Tier 0 priority)
2. **Implement per-employee fallback chains** with cross-provider routing
3. **Fix rate-limit handling** — parse `Retry-After`, exponential backoff, per-model counters

**Nemotron 3 Ultra 550B** is available and recommended as the primary reasoning model for executive/architect roles via OpenRouter (1M context, free, full capabilities).