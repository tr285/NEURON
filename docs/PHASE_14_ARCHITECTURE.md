# NEURON Phase 14 — Architecture (`PHASE_14_ARCHITECTURE.md`)

## 1. Design Principles
- **Zero Invented Data**: Every product fact, UX finding, metric, and recommendation cites exact file/line or analytics source provenance. Unavailable metrics and uninspected UI screens are explicitly marked as unavailable/uninspected.
- **Approval-Gated Evolution**: Recommendations require explicit user approval before generating Phase 13 `ProjectOrchestrator` milestones or activating user-facing experiments; all decisions are recorded in `product_audit_log` and `autonomous_action_audit`.
- **Reuse First**: Built directly on `RepositoryIntelligenceEngine`, `ArchitectureAnalyzer`, `KnowledgeGraphEngine`, `MemoryEngine`, `ProjectOrchestrator`, and `AutonomousPermissionManager`.

## 2. Package & Data Model (`backend/product/` + Migration `013`)
- `product_models` (persistent product knowledge model per project)
- `product_metrics_sources` & `product_metrics_snapshots` (source, time range, freshness, metric values)
- `product_recommendations` (title, category, impact, effort, risk, confidence, score, evidence_json, status, linked_milestone_id)
- `product_experiments` (hypothesis, success_metric, baseline_json, variant_json, sample_size, statistically_significant, status, approved)
- `product_audit_log` (immutable history of recommendation & experiment approvals/edits/rejections)

## 3. Modules
1. `backend/product/understanding.py` — `ProductUnderstandingEngine`
2. `backend/product/discovery.py` — `FeatureDiscoveryEngine`
3. `backend/product/ux_intelligence.py` — `UXIntelligenceEngine`
4. `backend/product/arch_evolution.py` — `ArchitectureEvolutionEngine`
5. `backend/product/metrics.py` — `ProductMetricsEngine`
6. `backend/product/recommendations.py` — `IntelligentRecommendationEngine`
7. `backend/product/experiments.py` — `ExperimentationEngine`
8. `backend/product/evolution.py` — `ProductEvolutionEngine`
9. `backend/api/product_routes.py` — `/api/v1/product/{project_id}/*` endpoints
10. `apps/desktop/src/pages/ProductIntelligencePage.tsx` — Dedicated Product Intelligence workspace
