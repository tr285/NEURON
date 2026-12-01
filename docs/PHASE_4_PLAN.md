# NEURON — Phase 4 Implementation Plan: Cognitive Intelligence Engine

## 1. Objectives
Build an offline-first, deterministic cognitive context preparation and technical reporting engine for macOS (M1, 8 GB RAM) and Google Antigravity.

## 2. Database Migration (`004_phase4_cognitive_engine.sql`)
- `context_packages`: persisted task context packages with token estimates, budget, full-project baseline comparison, and freshness status.
- `intelligence_cache`: fingerprint-validated cache for project summaries and context packages with explicit invalidation.
- `intelligence_metrics`: recorded retrieval latency, preparation latency, document counts, and cache hits/misses.
- Reuse `reports` table from `001_initial_schema.sql` for technical report persistence.

## 3. Core Modules
- `backend/cognitive/providers.py`: Provider-independent `LLMProvider` abstraction with `OfflineDeterministicProvider` default and explicit user-consent gate for any external provider.
- `backend/cognitive/intent.py`: Deterministic task intent classifier (12 categories) and entity/technology/constraint extractor.
- `backend/cognitive/selection.py`: Deduplication, relevance ranking, token estimation (`len(text) // 4`), and explainable context budget enforcement.
- `backend/cognitive/engine.py`: `CognitiveIntelligenceEngine` orchestrating `prepare_task_context()` and exposing Antigravity-ready service methods.
- `backend/reports/generator.py`: Grounded technical report generator (10 report types) with Markdown, HTML, and pure-Python PDF export.

## 4. API & Desktop UI
- Endpoints under `/api/v1/intelligence/*` and `/api/v1/reports*`.
- Functional **Task Intelligence** panel, **Reports** workspace (create, view, export MD/HTML/PDF), and live cognitive metrics in **Overview** & **Brain**.
