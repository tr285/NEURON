# NEURON — Cognitive Architecture (Phase 4)

## Pipeline
`User Task -> Intent Classification -> Project Identification -> Relevant File/Symbol/Memory/Decision/Issue Retrieval -> Deduplication -> Token Estimation -> Budget Enforcement -> Context Package Generation -> Fingerprint Caching`

## Core Modules
- `backend/cognitive/intent.py`: Deterministic 12-category intent classifier and target/technology/constraint extractor.
- `backend/cognitive/selection.py`: Deduplication, priority packing, deterministic token estimation (`(len(text) + 3) // 4`), and explainable inclusion/exclusion reasons.
- `backend/cognitive/providers.py`: Provider-independent `LLMProvider` abstraction defaulting to `OfflineDeterministicProvider`; external providers are blocked in `offline_mode` or without explicit `user_consent=True`.
- `backend/cognitive/engine.py`: `CognitiveIntelligenceEngine` exposing Antigravity-ready service methods, fingerprint-validated `intelligence_cache`, and `intelligence_metrics`.
