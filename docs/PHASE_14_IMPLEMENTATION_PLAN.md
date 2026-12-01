# NEURON Phase 14 — Implementation Plan (`PHASE_14_IMPLEMENTATION_PLAN.md`)

## Milestones
1. **Migration `013_phase14_product_intelligence.sql`**: Add `product_models`, `product_metrics_sources`, `product_metrics_snapshots`, `product_recommendations`, `product_experiments`, `product_audit_log`.
2. **Core Analysis Engines**:
   - `ProductUnderstandingEngine` (purpose, users, workflows, feature-to-code links, confirmed vs inferred).
   - `FeatureDiscoveryEngine` (incomplete, duplicate, disconnected features, broken workflows).
   - `UXIntelligenceEngine` (navigation, a11y, responsiveness, UI consistency from inspected files; explicit uninspected screen reporting).
   - `ArchitectureEvolutionEngine` (coupling, duplicated functions, large files, refactoring opportunities).
3. **Metrics, Recommendations, Experiments & Evolution**:
   - `ProductMetricsEngine` (source, time range, freshness, explicit unavailable metrics).
   - `IntelligentRecommendationEngine` (weighted ranking, evidence, accept/reject/defer/edit + audit log).
   - `ExperimentationEngine` (A/B comparison, two-proportion z-test / sample-size guard, approval gate).
   - `ProductEvolutionEngine` (roadmap, approved recommendation → Phase 13 `ProjectOrchestrator` milestone, verified outcome → `MemoryEngine`).
4. **API & Desktop Workspace**:
   - `backend/api/product_routes.py` wired into `backend/main.py`.
   - `apps/desktop/src/pages/ProductIntelligencePage.tsx` wired into `Sidebar.tsx` and `App.tsx`.
5. **Verification**:
   - `tests/test_phase14_product_intelligence.py` + `tests/test_database.py` update + full `pytest` regression + `npm run build` + `docs/PHASE_14_VERIFICATION.md`.
