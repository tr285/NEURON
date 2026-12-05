# 16. Risks and Technical Limitations (`RISKS_AND_TECHNICAL_LIMITATIONS.md`)

## Purpose
Provide an honest engineering assessment of technical constraints, current repository debt, and hardware/model limitations so expectations remain grounded in reality.

## 1. Current Verified Codebase Debt
- **Uncommitted Middleware Regressions**: Uncommitted `backend/core/csrf.py` and `backend/core/rate_limit.py` changes currently cause 47 `TestClient` failures (403/429) in the full pytest suite and must be stabilized in Phase A before adding company features.
- **Static Task Stubs in `CompanyOrchestrator`**: 8 of 12 departments currently return formatted audit strings in `_run_single_task` rather than executing LLM/tool workflows.
- **Legacy Org Overlap**: `backend/organization/service.py` (11 members) and `backend/collective/engine.py` (6 lab agents) overlap conceptually with `backend/company/` (120 employees) and should remain isolated or gradually bridged without breaking existing routes.

## 2. Model & Intelligence Limitations
- **Free-Tier & Local Model Ceiling**: Under `allow_paid = False` and M1 8GB local constraints, free cloud models (NVIDIA NIM developer tier, OpenRouter `:free`, Groq, Gemini free tier) have rate limits (`429`) and occasional slow/empty reasoning responses (observed live on `mistral-large-4-1t-a52b`), while local models on 8GB RAM are limited to small quantized weights (~3B–7B). They will not match paid frontier Claude-class coding performance on every complex task without user-authorized API keys.
- **Voice Realism**: 120 employee voice profiles map across 25 real macOS `say` voices with distinct rates/styles—not 120 unique cloned human voices.

## 3. Hardware & 3D Asset Constraints (MacBook Air M1, 8GB RAM)
- **Concurrency Cap**: Running >2 heavy LLM/build workers or >1 local model simultaneously on 8GB unified memory risks OOM/swap thrashing; `Semaphore(2)` and `ResourceMonitor` throttling are mandatory.
- **3D Character Assets**: 120 employees share 7 rigged humanoid base GLBs (`readyplayer.me.glb`, `tukaram.glb`, `yash.glb`, `harshal.glb`, `Michelle.glb`, `vaishu.glb`, `shrushti.glb`) differentiated via 15 bone-level body profiles, clothing silhouettes, hairstyles, and PBR tints—not 120 bespoke photogrammetry meshes.
