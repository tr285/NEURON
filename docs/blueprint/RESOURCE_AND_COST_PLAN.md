# 12. Resource and Cost Plan (`RESOURCE_AND_COST_PLAN.md`)

## Purpose
Run 120+ registered AI employees, 3D Living World, voice scheduler, and autonomous coding workflows smoothly on a **MacBook Air M1 (8GB unified memory)** with strict **zero-cost (`allow_paid=False`)** defaults.

## Verified Existing Implementation
- `backend/company/orchestrator.py`: `max_concurrent_workers = 2` (`threading.Semaphore(2)`).
- `backend/lab/voice.py`: Priority queue (`ceo_user=1`, `meeting=2`, `alert=3`, `agent_conversation=4`), `max_queued=12`, mapped across 25 real macOS `say` voices (honestly documented as shared TTS voices with distinct rates/styles, not 120 cloned voices).
- `apps/desktop/src/pages/LivingWorldPage.tsx`: Active-floor 3D rendering (only 0–20 employees on the selected floor are mounted in Three.js at any time), distance LOD, `WorldPerfProbe` FPS/memory monitor.
- `backend/cognitive/online_registry.py`: `allow_paid = False` enforced on all providers (`gemini`, `groq`, `openrouter :free`, `cloudflare`, `nvidia`).

## Missing Capabilities
- CPU/Memory pressure throttling in `CompanyOrchestrator` (pausing background tasks when `ResourceMonitor` reports RAM > 85% or CPU > 85% on M1 8GB).
- Project-level token budget & free-tier rate-limit pacing across concurrent workers.
- Shared lazy-loaded local model pool (never loading >1 local GGUF/Ollama model at a time on 8GB RAM).

## Proposed Design
- **Compute Architecture**: 120 lightweight SQLite employee records + **max 2 concurrent workers** sharing 1 `ModelRouter` + 1 `NvidiaNIMClient` + at most 1 local model.
- **Resource Guard**: Before starting a worker task, check `ResourceMonitor.snapshot()`; if memory > 85%, queue task with backoff instead of spawning heavy subprocesses.
- **Zero-Cost Guarantee**: `allow_paid = False` by default across `ModelRouter`, `NvidiaModelRegistry`, and `CompanyOrchestrator`; optional remote scaling via standard HTTP/MCP without requiring cloud spend locally.

## Files Affected / DB / API / Dependencies / Security / Performance / Tests / Acceptance Criteria
- **Files**: `backend/company/orchestrator.py`, `backend/core/resource_monitor.py`, `backend/cognitive/router.py`.
- **Tests**: Verify concurrency never exceeds `max_concurrent_workers`, high-memory simulation pauses queuing cleanly, and `estimated_cost_usd == 0.0` under default policy.
