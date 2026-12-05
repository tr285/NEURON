# NEURON — FINAL IMPLEMENTATION ROADMAP

**Date:** 2026-03-12  
**Based on:** Master Audit Report & Gap Analysis  
**Target:** Production-ready NEURON v1.0.0

---

## ROADMAP PHILOSOPHY

1. **Fix critical bugs first** — Stabilize before building
2. **Preserve working systems** — No unnecessary rewrites
3. **Incremental delivery** — Each phase ships verifiable value
4. **Test-driven** — Every phase has automated verification
5. **Resource-constrained** — M1 8GB is the baseline

---

## PHASE 0: IMMEDIATE STABILIZATION (Week 1)

**Goal:** Fix all P0 critical bugs and restore passing test suite

| Task | Owner | Effort | Acceptance Criteria |
|------|-------|--------|---------------------|
| Fix scheduler CPU check (`interval=None` → `interval=0.1`) | Backend | 1 hr | `psutil.cpu_percent()` returns real CPU %; high-CPU deferral works |
| Fix test fixtures: `offline_mode=False` for Phases 10-13 tests | QA | 1 hr | All 89 tests pass |
| Add pytest to test environment | QA | 30 min | `test_execution_engine_security_and_tests` passes |
| Add API rate limiting (SlowAPI) | Backend | 4 hrs | `/auth/*` limited to 10/min; `/coding/*` limited to 5/min |
| Add CSRF middleware | Backend | 3 hrs | All state-changing endpoints require valid `X-CSRF-Token` |
| Add WebSocket authentication | Backend | 2 hrs | `/events/ws` rejects unauthenticated connections |
| Fix SQL f-string injection risk in `cognitive/engine.py:120-121` | Backend | 1 hr | Parameterized query, no f-string in SQL |

**Deliverable:** 89/89 tests passing, security headers + rate limiting + CSRF + WS auth active

---

## PHASE 1: ARCHITECTURAL REFACTORING (Weeks 2-3)

**Goal:** Extract service container, eliminate God Object, fix resource leaks

| Task | Owner | Effort | Acceptance Criteria |
|------|-------|--------|---------------------|
| Create `backend/core/container.py` ServiceContainer class | Backend | 3 days | All 50+ services registered with interfaces; `main.py` < 100 lines |
| Implement dependency injection in routes | Backend | 2 days | Routes use `container.get(ServiceType)` not `request.app.state.*` |
| Add `shutdown()` to `IntelligentScheduler` for ThreadPoolExecutor | Backend | 4 hrs | No thread leak on app restart; graceful shutdown |
| Clean `_cancelled_tasks` set periodically in `WorldSimulationEngine` | Backend | 4 hrs | Set size bounded; completed task IDs removed |
| Add database connection pooling (aiosqlite or sync pool) | Backend | 3 days | Concurrent requests handled without contention |
| Replace magic string permissions with enum/registry | Backend | 2 days | Typos caught at compile time; extensible |

**Deliverable:** `main.py` < 100 lines, service container with interfaces, no thread leaks, pooled DB connections

---

## PHASE 2: 3D WORLD GPU OPTIMIZATION (Weeks 3-5)

**Goal:** Enable 120 agents at 60 FPS on M1 8GB

| Task | Owner | Effort | Acceptance Criteria |
|------|-------|--------|---------------------|
| Implement agent model instancing (shared skeleton, materials, AnimationMixer) | 3D Engineer | 1 week | 120 agents < 500MB GPU; 60 FPS on M1 |
| Add frustum culling to `WorldDistricts3D` | 3D Engineer | 3 days | Off-screen districts not rendered; 20% FPS gain |
| Move animation/pathfinding to Web Workers | 3D Engineer | 1 week | Main thread < 5ms/frame; workers handle A*, bone updates |
| Add LOD system for distant agents (simplified geometry, reduced animation) | 3D Engineer | 3 days | Agents > 20m use low-poly; memory scales sub-linearly |
| Fix `NeuralCore3D` quality-dependent memo recomputation | 3D Engineer | 2 days | Quality change doesn't recompute positions |
| Implement shared `AnimationMixer` pool for agents | 3D Engineer | 3 days | Single mixer per animation clip; agents share actions |

**Deliverable:** 120 agents render at 60 FPS on M1 8GB, < 2GB GPU memory

---

## PHASE 3: CHARACTER BEHAVIOR COMPLETION (Weeks 5-7)

**Goal:** Realistic animations connected to actual agent states

| Task | Owner | Effort | Acceptance Criteria |
|------|-------|--------|---------------------|
| Implement IK for typing (hand/finger sync with keypress events) | Char Engineer | 1 week | Typing animation matches actual keystrokes |
| Implement IK for object interaction (grasping, pointing at screens) | Char Engineer | 1 week | Hands reach correct positions on monitors/props |
| Add lip-sync for voice output (viseme mapping) | Char Engineer | 1 week | Mouth shapes match phonemes from TTS |
| Connect all backend agent states to animation state machine | Char Engineer | 3 days | `state` column → animation 1:1; no "typing while idle" |
| Add collision with furniture/environment (not just agents) | Char Engineer | 1 week | Agents don't walk through desks/chairs |
| Implement dynamic obstacle updates for A* (moving agents as obstacles) | Char Engineer | 3 days | Pathfinding recalculates when agents block corridors |
| Add saccades, pupil dilation, micro-expressions | Char Engineer | 3 days | Eyes feel alive; not robotic staring |

**Deliverable:** Characters behave realistically; animation state perfectly matches backend agent state

---

## PHASE 4: AUTONOMOUS CODING ENGINE HARDENING (Weeks 7-9)

**Goal:** Reliable, verifiable autonomous software engineering

| Task | Owner | Effort | Acceptance Criteria |
|------|-------|--------|---------------------|
| Add circuit breaker to ModelRouter (max 3 failures → skip provider) | Backend | 2 days | Cascade failures prevented; fallback works |
| Add circuit breaker to structured output repair (max 2 → fail fast) | Backend | 2 days | No infinite retry on bad model output |
| Implement local LLM support (llama.cpp/Ollama adapter) | Backend | 1 week | Offline mode can run real inference |
| Add structured output validation schema to all providers | Backend | 3 days | JSON schema enforcement; clear error messages |
| Harden `ExecutionEngine` security (allowlist commands, sandbox) | Backend | 3 days | Only approved commands run; no shell injection |
| Implement `TestGenerationEngine` with real AST analysis | Backend | 1 week | Generates meaningful tests for untested functions |
| Implement `RegressionEngine` with baseline comparison | Backend | 1 week | Detects performance/functionality regressions |
| Add `BuildManager` integration with common build systems | Backend | 3 days | Runs `npm build`, `cargo build`, `python -m build` |

**Deliverable:** Autonomous coding engine completes full workflow (plan → patch → test → verify → rollback) reliably

---

## PHASE 5: PRODUCT INTELLIGENCE ACTIVATION (Weeks 9-11)

**Goal:** Activate and verify Phase 14 engines

| Task | Owner | Effort | Acceptance Criteria |
|------|-------|--------|---------------------|
| Write integration tests for all 9 Phase 14 engines | QA | 1 week | All engines have passing tests |
| Connect `ProductEvolutionEngine` to `CompanyOrchestrator` | Backend | 3 days | Recommendations create company tasks automatically |
| Implement financial approval gate (budget limits) | Backend | 3 days | Super admin must approve cost-generating actions |
| Add A/B experiment framework to `ExperimentationEngine` | Backend | 1 week | Can run controlled experiments, measure results |
| Implement `UXIntelligenceEngine` error pattern analysis | Backend | 1 week | Detects UX issues from user behavior logs |

**Deliverable:** Phase 14 fully tested and integrated; product evolution loop operational

---

## PHASE 6: SECURITY HARDENING (Weeks 11-12)

**Goal:** Production-grade security posture

| Task | Owner | Effort | Acceptance Criteria |
|------|-------|--------|---------------------|
| Add audit log hash chaining (Merkle tree or linked hashes) | Security | 3 days | Tamper-evident audit trail |
| Implement JWT secret rotation (key ID + JWKS endpoint) | Security | 3 days | Secrets rotatable without downtime |
| Add CSP headers to all responses | Security | 2 days | `Content-Security-Policy` prevents XSS |
| Add request size limits (10MB default) | Security | 1 day | Large payloads rejected |
| Implement per-user resource quotas (CPU, memory, API calls) | Security | 1 week | No single user can DoS the system |
| Add penetration test suite (OWASP Top 10) | Security | 1 week | Automated security regression tests |

**Deliverable:** Security audit passes; all OWASP Top 10 mitigated

---

## PHASE 7: PERFORMANCE & POLISH (Weeks 12-13)

**Goal:** Smooth UX, optimized bundles, production readiness

| Task | Owner | Effort | Acceptance Criteria |
|------|-------|--------|---------------------|
| Code-split frontend chunks (manualChunks in Vite) | Frontend | 2 days | No chunk > 500KB; lazy-loaded pages |
| Add performance benchmarks (FPS, memory, latency) | QA | 3 days | CI runs benchmarks; regression detection |
| Implement visual regression tests for 3D (Chromatic/Percy) | QA | 1 week | Character/world rendering tested |
| Add OpenTelemetry distributed tracing | Backend | 3 days | Full request traces; latency analysis |
| Polish loading/empty/error states for all 18 pages | Frontend | 3 days | No white screens; clear feedback |
| Create production runbook (deploy, rollback, monitor) | Ops | 2 days | Documented operations procedures |

**Deliverable:** Production-ready build; all metrics green; runbook complete

---

## PHASE 8: FINAL REGRESSION & RELEASE (Week 14)

**Goal:** v1.0.0 release candidate

| Task | Owner | Effort | Acceptance Criteria |
|------|-------|--------|---------------------|
| Full test suite run (89 tests + new benchmarks) | QA | 2 days | 100% pass; no regressions |
| Security audit (internal + external if budget) | Security | 3 days | No critical/high findings |
| Load test (10 concurrent users, 100 agents) | QA | 2 days | < 500ms p99 latency; no OOM |
| Documentation review (all 50+ docs current) | All | 2 days | Docs match implementation |
| Create signed DMG + notarization (Apple Developer) | Ops | 1 day | Gatekeeper passes on clean macOS |
| Tag v1.0.0, create GitHub release | All | 1 day | Release notes, artifacts, checksums |

**Deliverable:** NEURON v1.0.0 released

---

## RESOURCE ALLOCATION

| Role | Weeks 1-2 | Weeks 3-5 | Weeks 6-8 | Weeks 9-11 | Weeks 12-14 |
|------|-----------|-----------|-----------|------------|-------------|
| Backend Engineer | 1.0 | 0.5 | 1.0 | 1.0 | 0.5 |
| 3D Engineer | 0.0 | 1.0 | 1.0 | 0.0 | 0.0 |
| Character Engineer | 0.0 | 0.0 | 1.0 | 0.5 | 0.0 |
| Frontend Engineer | 0.5 | 0.0 | 0.0 | 0.5 | 1.0 |
| QA Engineer | 1.0 | 0.5 | 0.5 | 1.0 | 1.0 |
| Security Engineer | 1.0 | 0.0 | 0.0 | 0.0 | 1.0 |
| Ops/Release | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 |

**Total: ~14 weeks (3.5 months) to v1.0.0**

---

## SUCCESS CRITERIA FOR v1.0.0

| Criterion | Target |
|-----------|--------|
| Test suite | 100% passing (89+ tests) |
| 3D world | 120 agents @ 60 FPS on M1 8GB |
| Security | No critical/high vulnerabilities |
| Autonomous coding | Full workflow completes reliably |
| Product intelligence | All 9 engines tested and integrated |
| Desktop app | Starts < 3s; no memory leaks in 24h |
| Documentation | All 50+ docs current and accurate |
| Build artifacts | Signed DMG, notarized, checksums published |

---

*End of Final Roadmap*