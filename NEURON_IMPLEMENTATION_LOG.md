# NEURON — IMPLEMENTATION LOG

**Date:** 2026-03-12  
**Purpose:** Track all implementation work, decisions, and verification

---

## LOG FORMAT

Each entry follows:
```
## [YYYY-MM-DD] PHASE.X.TASK — Status
**Decision:** What was decided and why
**Implementation:** Key code changes, files modified
**Verification:** Tests run, results, benchmarks
**Issues:** Blockers, workarounds, technical debt
**Next Steps:** What comes next
```

---

## 2026-03-12 — INITIAL AUDIT COMPLETE

### AUDIT.001 — Repository Audit Complete
**Status:** ✅ Done

**Decision:** Conducted comprehensive audit of entire NEURON repository before any implementation work.

**Implementation:**
- Created `NEURON_MASTER_AUDIT.md` — full architecture review
- Created `NEURON_GAP_ANALYSIS.md` — vision vs. reality gaps
- Created `NEURON_FINAL_ROADMAP.md` — 14-week phased plan
- This `NEURON_IMPLEMENTATION_LOG.md` — tracking document

**Verification:**
- Ran full test suite: 84/89 passing (5 failures in autonomous coding)
- Built desktop app: ✅ NEURON.app (48.8 MB), DMG (43 MB)
- Built web app: ✅ dist/ (168 KB JS gzipped)
- Database: v16 migrations applied, 73 tables

**Issues Found:**
1. **Critical:** Scheduler CPU check broken (`psutil.cpu_percent(interval=None)` returns 0)
2. **Critical:** Test fixtures force `offline_mode=True` breaking Phases 10-13 tests
3. **Critical:** 3D world OOM at 120 agents (6-12GB GPU on M1 8GB)
4. **High:** No rate limiting, CSRF, WS auth
5. **High:** God Object `main.py` (365 lines, 50+ services)
6. **Medium:** ThreadPoolExecutor leak, unbounded `_cancelled_tasks` set
7. **Medium:** SQL f-string injection risk, magic string permissions


---

## PHASE 0: IMMEDIATE STABILIZATION (Week 1)

### P0.001 — Fix Scheduler CPU Check
**Status:** ⏳ Pending

**Decision:** Change `psutil.cpu_percent(interval=None)` to `interval=0.1` in `backend/autonomous/scheduler.py:167`

**Implementation:** 
- File: `backend/autonomous/scheduler.py`
- Line 167: `cpu_now = psutil.cpu_percent(interval=0.1)`

**Verification:** 
- Unit test: high CPU (simulated) → job deferred
- Integration test: maintenance runs normally under low CPU

**Issues:** None anticipated

**Next Steps:** P0.002

---

### P0.002 — Fix Test Fixtures (offline_mode)
**Status:** ⏳ Pending

**Decision:** Modify `tests/conftest.py` to set `offline_mode=False` for tests requiring online providers

**Implementation:**
- File: `tests/conftest.py`
- Change `client` fixture: `offline_mode=False`
- Or create separate fixture `online_client` with `offline_mode=False`

**Verification:**
- All 89 tests pass
- Specifically: `test_end_to_end_api_and_coding_workflow`, `test_phase12_fullstack_feature_migration_debug_and_review`, `test_phase13_autonomous_project_engineering_end_to_end`

**Issues:** Must ensure offline_mode tests still pass (create separate fixture if needed)

**Next Steps:** P0.003

---

### P0.003 — Add pytest to Test Environment
**Status:** ⏳ Pending

**Decision:** Ensure pytest is available in test environment for `test_execution_engine_security_and_tests`

**Implementation:**
- Check `.venv` has pytest installed
- If not, add to `pyproject.toml` dev dependencies (already present)
- Verify test runs in CI

**Verification:**
- `test_execution_engine_security_and_tests` passes

**Issues:** Test runs `python3 -m pytest -q` in subprocess — needs pytest in PATH

**Next Steps:** P0.004

---

### P0.004 — Add API Rate Limiting
**Status:** ⏳ Pending

**Decision:** Integrate SlowAPI for rate limiting

**Implementation:**
- Add `slowapi` to `pyproject.toml`
- Create `backend/core/rate_limit.py` with limits:
  - `/auth/*`: 10 requests/minute
  - `/coding/*`: 5 requests/minute
  - `/intelligence/*`: 20 requests/minute
  - Default: 60 requests/minute
- Register middleware in `main.py`

**Verification:**
- Load test: exceed limits → 429 response
- Normal usage: no impact

---

## PHASE 1: ARCHITECTURAL REFACTORING (Weeks 2-3)

### P1.001 — Create ServiceContainer
**Status:** ⏳ Pending

**Decision:** Extract all 50+ services from `main.py` into a proper DI container

**Implementation:**
- New file: `backend/core/container.py`
- Class `ServiceContainer` with `register()`, `get()`, `get_async()`
- Services registered with interfaces (protocols)
- `main.py` creates container, registers services, stores in `app.state.container`

**Verification:**
- `main.py` < 100 lines
- Routes use `container.get(ServiceType)`
- All existing tests pass

**Issues:** Large refactor — do incrementally, one service at a time

**Next Steps:** P1.002

---

### P1.002 — Dependency Injection in Routes
**Status:** ⏳ Pending

**Decision:** Update all route modules to use container instead of `request.app.state.*`

**Implementation:**
- Create helper: `get_service(request, ServiceType)` 
- Update `_get_phase2_services`, `_get_phase3_services`, etc.
- Remove direct `request.app.state.*` access

**Verification:**
- All route tests pass
- No `request.app.state.*` in route files (except container)

### P1.003 — Scheduler ThreadPoolExecutor Shutdown
**Status:** ⏳ Pending

**Decision:** Add `shutdown()` method to `IntelligentScheduler` and call on app shutdown

**Implementation:**
- Add `shutdown()` method: `self._executor.shutdown(wait=True)`
- Register in FastAPI lifespan `finally` block
- Or use `atexit.register`

**Verification:**
- No thread leak on app restart (check with `psutil`)
- Graceful shutdown completes in < 5s

**Issues:** Must handle in-progress jobs (cancel or wait)

**Next Steps:** P1.004

---

### P1.004 — Clean `_cancelled_tasks` Set
**Status:** ⏳ Pending

**Decision:** Periodically clean completed/cancelled task IDs from `WorldSimulationEngine._cancelled_tasks`

**Implementation:**
- Add cleanup in `get_task()` or `list_tasks()`
- Remove IDs where task status is completed/cancelled/failed
- Or use `WeakSet` if tasks are objects

**Verification:**
- Set size stays bounded (< 1000) under load
- No memory growth over 24h

**Issues:** Minimal risk

**Next Steps:** P1.005

---

### P1.005 — Database Connection Pooling
**Status:** ⏳ Pending

**Decision:** Implement connection pooling for SQLite (use `aiosqlite` or sync pool)

**Implementation:**
- Option A: `aiosqlite` with connection pool (async)
- Option B: `sqlite3` connection pool with `queue.Queue` (sync)
- Recommend Option B for simplicity (current code is sync)
- Pool size: 5-10 connections

**Verification:**
- Concurrent requests handled without `sqlite3.OperationalError: database is locked`
- Benchmark: 10 concurrent requests < 100ms each

**Issues:** Must maintain WAL mode, FK enforcement per connection

**Next Steps:** P1.006

---

### P1.006 — Permission Action Registry
**Status:** ⏳ Pending

**Decision:** Replace magic string permission actions with enum/registry

**Implementation:**
- Create `backend/security/permissions.py`
- Enum `PermissionAction` with all actions
- Registry mapping action → level
- `AutonomousPermissionManager.check_and_audit()` takes enum

**Verification:**
- Typos caught at compile time
- Easy to add new actions
- All existing permission checks work

**Issues:** Must update all call sites (grep for `check_and_audit`)

**Next Steps:** Begin Phase 2

---

## PHASE 2: 3D WORLD GPU OPTIMIZATION (Weeks 3-5)

### P2.001 — Agent Model Instancing
**Status:** ⏳ Pending

**Decision:** Implement shared skeleton, materials, and AnimationMixer pool for all agents

### P2.003 — Web Workers for Animation/Pathfinding
**Status:** ⏳ Pending

**Decision:** Move A* pathfinding, bone updates, and animation LOD to Web Workers

**Implementation:**
- Create `world/workers/pathfinding.worker.ts` — A* on nav grid
- Create `world/workers/animation.worker.ts` — bone updates, morph targets
- Use `Comlink` for RPC between main thread and workers
- Main thread sends agent positions, receives transform matrices

**Verification:**
- Main thread < 5ms/frame
- Workers utilize other CPU cores
- No visual artifacts

**Issues:** Significant architecture change
- Must serialize/deserialize data efficiently
- SharedArrayBuffer for position data?

**Next Steps:** P2.004

---

### P2.004 — Agent LOD System
**Status:** ⏳ Pending

**Decision:** Implement Level of Detail for distant agents

**Implementation:**
- Distance thresholds: < 10m (full), 10-30m (reduced), > 30m (billboard)
- Full: skinned mesh + animations + morph targets
- Reduced: static pose + simplified geometry + no morph targets
- Billboard: single quad with agent texture
- Transition smoothly between LODs

**Verification:**
- 120 agents: memory scales sub-linearly
- FPS stable at 60 regardless of agent count
- Visual quality acceptable at distance

**Issues:** Requires multiple model variants per agent

**Next Steps:** P2.005

---

### P2.005 — NeuralCore3D Quality Memo Fix
**Status:** ⏳ Pending

**Decision:** Fix `layout` memo dependency on `quality` in `NeuralCore3D.tsx`

**Implementation:**
- `fallbackCount` derived from `quality` — memo recomputes on quality change
- Split memo: `baseLayout` (quality-independent) + `qualityAdjustment`
- Or use `useMemo` with custom equality function

**Verification:**
- Quality change doesn't recompute node positions

### P3.004 — Backend State → Animation Mapping
**Status:** ⏳ Pending

**Decision:** Ensure 1:1 mapping between backend `agent.state` and frontend animation

**Implementation:**
- Audit all backend states: `Idle`, `Working`, `Researching`, `Reviewing`, `Communicating`, `Collaborating`, `Waiting`, `Completed`, `Failed`
- Map each to animation state in `characterIntelligence.ts`
- Add validation: if backend state ≠ animation state → warning log
- Remove "typing while idle" bug

**Verification:**
- Automated test: backend state change → animation matches within 1 frame
- No mismatches in 1 hour simulation

**Issues:** Some states share animations (Working/Researching/Reviewing)

**Next Steps:** P3.005

---

### P3.005 — Environment Collision
**Status:** ⏳ Pending

**Decision:** Add collision detection with furniture/environment (not just agents)

**Implementation:**
- Create collision mesh for each district (desks, chairs, walls)
- Use `three-mesh-bvh` for fast collision queries
- Agent movement checks collision before step
- Slide along surfaces (not stop)

**Verification:**
- Agents never clip through desks/chairs
- Smooth sliding along walls
- No "stuck" agents

**Issues:** Collision meshes must match visual meshes exactly

**Next Steps:** P3.006

---

### P3.006 — Dynamic Obstacle Updates
**Status:** ⏳ Pending

**Decision:** Update A* pathfinding when agents become dynamic obstacles

**Implementation:**

### P4.003 — Local LLM Adapter (llama.cpp/Ollama)
**Status:** ⏳ Pending

**Decision:** Implement `OnlineProviderAdapter` for local inference

**Implementation:**
- New adapter: `LlamaCppAdapter` or `OllamaAdapter`
- Implement `generate()`, `stream_generate()`, `discover_models()`
- Register in `OnlineModelRegistry` as provider type "llama_cpp" or "ollama"
- Models discovered from local server
- `is_free_tier = True`, `allow_paid = False`

**Verification:**
- Local model discovered and listed
- Inference works in offline mode
- No external network calls

**Issues:** llama.cpp/Ollama must be installed on target machine

**Next Steps:** P4.004

---

### P4.004 — Structured Output Validation Schema
**Status:** ⏳ Pending

**Decision:** Add JSON schema validation for all provider responses

**Implementation:**
- Define schemas in `backend/coding/structured_output.py`
- Validate every provider response before parsing
- Clear error messages with path to invalid field
- Reject response if schema mismatch (trigger repair)

**Verification:**
- Invalid JSON → caught immediately
- Clear error: "field 'operations[0].file_path' required but missing"
- Repair triggered with specific error

**Issues:** Must match provider capabilities (some don't support structured output)

**Next Steps:** P4.005

---

### P4.005 — ExecutionEngine Security Hardening
**Status:** ⏳ Pending

**Decision:** Harden `ExecutionEngine` with command allowlist and sandbox

---

## PHASE 5: PRODUCT INTELLIGENCE ACTIVATION (Weeks 9-11)

### P5.001 — Phase 14 Engine Integration Tests
**Status:** ⏳ Pending

**Decision:** Write integration tests for all 9 Phase 14 engines

**Implementation:**
- Test files: `tests/test_phase14_*.py`
- Each engine: understanding, recommendations, evolution, discovery, metrics, UX, experiments, arch_evolution, product_metrics
- Use real database, mock external APIs
- Verify output structure and quality

**Verification:**
- All 9 engines have passing integration tests
- Coverage > 80% per engine

**Issues:** Some engines may need mock data setup

**Next Steps:** P5.002

---

### P5.002 — ProductEvolutionEngine → CompanyOrchestrator
**Status:** ⏳ Pending

**Decision:** Connect product recommendations to company task creation

**Implementation:**
- `ProductEvolutionEngine.run_cycle()` creates `company_tasks` for approved recommendations
- Tasks assigned to appropriate departments
- Priority based on impact score
- Approval gate for resource-intensive recommendations

**Verification:**
- Recommendation → company task created
- Task appears in CompanyOrchestrator dashboard
- Approval flow works

**Issues:** Must define recommendation → task mapping

**Next Steps:** P5.003

---

### P5.003 — Financial Approval Gate
**Status:** ⏳ Pending

**Decision:** Require super admin approval for cost-generating actions

**Implementation:**
- New permission level: `LEVEL_3_FINANCIAL` (or reuse L3)
- Actions: cloud API calls, paid model usage, external service calls
- Super admin dashboard: pending financial approvals
- Audit log: all financial decisions tracked

**Verification:**

---

## PHASE 6: SECURITY HARDENING (Weeks 11-12)

### P6.001 — Audit Log Hash Chaining
**Status:** ⏳ Pending

**Decision:** Implement tamper-evident audit log using hash chaining

**Implementation:**
- Each audit row: `hash = SHA256(prev_hash + current_row_data)`
- Store `prev_hash` in row
- Verify function: recompute chain, detect gaps
- Genesis hash stored in config

**Verification:**
- Modify row → verification fails
- Delete row → gap detected
- Insert row → hash mismatch

**Issues:** Must handle initial genesis hash securely

**Next Steps:** P6.002

---

### P6.002 — JWT Secret Rotation
**Status:** ⏳ Pending

**Decision:** Implement JWT secret rotation with key IDs and JWKS endpoint

**Implementation:**
- Store secrets with `kid` (key ID) and expiry
- Rotate: generate new secret, add to DB, update JWKS
- Tokens include `kid` header
- Verification: fetch key from JWKS by `kid`
- Grace period: old secret valid for 24h after rotation

**Verification:**
- Token with old `kid` → still valid during grace period
- Token with new `kid` → valid immediately
- Expired secret → rejected

**Issues:** Must update all token issuance points

**Next Steps:** P6.003

---

### P6.003 — CSP Headers
**Status:** ⏳ Pending

**Decision:** Add Content-Security-Policy headers to all responses

**Implementation:**
- Update `SecurityHeadersMiddleware` in `backend/security/boundaries.py`
- Policy: `default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' ws:; frame-ancestors 'none';`
- Report-only mode first, then enforce


---

## PHASE 7: PERFORMANCE & POLISH (Weeks 12-13)

### P7.001 — Frontend Code Splitting
**Status:** ⏳ Pending

**Decision:** Configure Vite manualChunks for optimal bundle splitting

**Implementation:**
- `vite.config.ts`: `manualChunks` separating vendor, three.js, pages
- Chunks: `vendor`, `three-core`, `three-r3f`, `page-world`, `page-coding`, etc.
- Lazy load all page components (already using `lazyWithRetry`)

**Verification:**
- No chunk > 500KB gzipped
- Initial load < 200KB
- Page transitions fast

**Issues:** Already using lazy loading — verify chunk sizes

**Next Steps:** P7.002

---

### P7.002 — Performance Benchmarks
**Status:** ⏳ Pending

**Decision:** Add automated performance benchmarks to CI

**Implementation:**
- Backend: `tests/benchmarks/` with `pytest-benchmark`
  - Context prep latency
  - Memory consolidation throughput
  - Indexing speed
- Frontend: `tests/benchmarks/` with Playwright
  - FPS in LivingWorldPage (120 agents)
  - Memory usage over 5 min
  - Page load times
- CI: run benchmarks, compare to baseline, fail on > 10% regression

**Verification:**
- Benchmarks run in CI
- Baseline established
- Regression detection works

**Issues:** Benchmarks need stable environment

**Next Steps:** P7.003

---

### P7.003 — Visual Regression Tests
**Status:** ⏳ Pending

**Decision:** Implement visual regression testing for 3D rendering

**Implementation:**
- Use Playwright + pixelmatch or Chromatic

---

## PHASE 8: FINAL REGRESSION & RELEASE (Week 14)

### P8.001 — Full Test Suite + Benchmarks
**Status:** ⏳ Pending

**Decision:** Run complete verification before release

**Implementation:**
- `pytest -v --tb=short` — all 89+ tests pass
- `pytest tests/benchmarks/` — no regressions
- `npm run build` — desktop + web build success
- `npm run tauri build` — signed DMG created

**Verification:**
- 100% test pass rate
- Benchmarks within 10% of baseline
- Build artifacts valid

**Issues:** Allow time for flaky test investigation

**Next Steps:** P8.002

---

### P8.002 — Security Audit
**Status:** ⏳ Pending

**Decision:** Internal security review + external if budget allows

**Implementation:**
- Internal: run penetration tests, review audit logs, check dependencies (`pip-audit`, `npm audit`)
- External: engage security firm (if budget)
- Fix all critical/high findings before release

**Verification:**
- No critical/high vulnerabilities
- All dependencies up to date
- Dependency licenses compatible

**Issues:** External audit costs money

**Next Steps:** P8.003

---

### P8.003 — Load Testing
**Status:** ⏳ Pending

**Decision:** Load test with realistic production scenario

**Implementation:**
- Tool: Locust or k6
- Scenario: 10 concurrent users, 100 agents active
- Operations: context prep, coding tasks, world navigation, memory search
- Duration: 30 minutes
- Metrics: p99 latency < 500ms, error rate < 0.1%, no OOM

**Verification:**
- All metrics within targets
- No memory leaks over 30 min
- Graceful degradation under load

**Issues:** Need staging environment

**Next Steps:** P8.004

---

### P8.004 — Documentation Review
**Status:** ⏳ Pending

**Decision:** Verify all 50+ docs match implementation

**Implementation:**
- Checklist: each doc reviewed for accuracy
- Update: version numbers, API examples, architecture diagrams
- Generate: API reference from OpenAPI spec
- Publish: to docs site / GitHub wiki

**Verification:**
- All docs current
- No stale references
- API examples work

**Issues:** 50+ docs — divide among team

**Next Steps:** P8.005

---

### P8.005 — Signed DMG + Notarization
**Status:** ⏳ Pending

**Decision:** Create Apple-notarized DMG for distribution

**Implementation:**
- Apple Developer account required
- `tauri build` with `--sign` and `--notarize`
- Codesign: `Developer ID Application`
- Notarize: `xcrun notarytool submit`
- Staple: `xcrun stapler staple`
- Verify: `spctl -a -v NEURON.app`

**Verification:**
- Gatekeeper accepts on clean macOS
- No "unidentified developer" warning
- Checksums published

**Issues:** Requires Apple Developer Program ($99/year)

**Next Steps:** P8.006

---

### P8.006 — v1.0.0 Release
**Status:** ⏳ Pending

**Decision:** Tag and publish v1.0.0

**Implementation:**
- Git tag: `git tag -a v1.0.0 -m "NEURON v1.0.0 — First Production Release"`
- GitHub Release: artifacts, checksums, release notes
- Announce: blog post, social media, community
- Update: Homebrew tap, Scoop bucket (if applicable)

**Verification:**
- Release published
- Installable from DMG
- Checksums match

**Issues:** Coordinate timing for maximum impact

**Next Steps:** POST-RELEASE: Monitoring, bug fixes, v1.1 planning

---

*End of Implementation Log*
- Test scenes: empty world, 11 agents, 120 agents, each district
- Baseline screenshots stored in repo
- CI: render, compare, fail on > 0.1% pixel difference

**Verification:**
- Visual regressions caught
- No false positives from anti-aliasing

**Issues:** 3D rendering non-deterministic (floating point)

**Next Steps:** P7.004

---

### P7.004 — OpenTelemetry Tracing
**Status:** ⏳ Pending

**Decision:** Add distributed tracing with OpenTelemetry

**Implementation:**
- Backend: `opentelemetry-instrument` FastAPI
- Exporters: OTLP to Jaeger/Zipkin (dev), Console (test)
- Spans: HTTP requests, DB queries, external API calls, agent orchestration
- Frontend: Web Tracing (fetch, WebSocket)

**Verification:**
- Full request trace visible
- Latency breakdown by component
- Error propagation tracked

**Issues:** Adds overhead — sample in production

**Next Steps:** P7.005

---

### P7.005 — Loading/Empty/Error States
**Status:** ⏳ Pending

**Decision:** Ensure all 18 pages have proper loading, empty, and error states

**Implementation:**
- Audit each page: Overview, Coding, Product, Organization, Company, Director, Mac Twin, World, Brain, Projects, Explorer, Memory, Graph, Intelligence, CNN Lab, Reports, Antigravity, Activity, Account, Admin, Settings
- Add: `Suspense` fallback, empty state component, error boundary, retry button
- Consistent design system

**Verification:**
- No white screens
- Clear messaging for each state
- Retry works

**Issues:** Many pages — systematic audit needed

**Next Steps:** P7.006

---

### P7.006 — Production Runbook
**Status:** ⏳ Pending

**Decision:** Create comprehensive operations runbook

**Implementation:**
- Document: `docs/OPERATIONS_RUNBOOK.md`
- Sections: Deploy, Rollback, Scale, Monitor, Debug, Backup/Restore, Security Incident
- Runbooks for each service
- On-call escalation contacts

**Verification:**
- New team member can deploy using runbook
- Rollback tested and documented

**Issues:** Living document — must be maintained

**Next Steps:** Begin Phase 8
**Verification:**
- CSP header present in all responses
- No CSP violations in browser console
- Desktop app (Tauri) works with policy

**Issues:** Tauri may need `tauri:` scheme in connect-src

**Next Steps:** P6.004

---

### P6.004 — Request Size Limits
**Status:** ⏳ Pending

**Decision:** Add request body size limits

**Implementation:**
- FastAPI: `app = FastAPI(..., max_request_size=10_000_000)` (10MB)
- Per-route overrides for upload endpoints
- Return 413 Payload Too Large

**Verification:**
- 11MB request → 413
- 5MB request → 200

**Issues:** Minimal

**Next Steps:** P6.005

---

### P6.005 — Per-User Resource Quotas
**Status:** ⏳ Pending

**Decision:** Implement per-user quotas for CPU, memory, API calls

**Implementation:**
- Quota config in `application_settings` or user profile
- Track: API calls/minute, concurrent coding tasks, memory allocation
- Middleware checks quota before expensive operations
- Return 429 with quota details

**Verification:**
- User exceeds quota → 429
- Quota resets per window
- Admin can adjust per user

**Issues:** Requires user context in all middleware

**Next Steps:** P6.006

---

### P6.006 — Penetration Test Suite
**Status:** ⏳ Pending

**Decision:** Add automated penetration tests for OWASP Top 10

**Implementation:**
- Test file: `tests/test_security_pentest.py`
- Tests: SQLi, XSS, CSRF, auth bypass, path traversal, IDOR, SSRF, XXE, insecure deserialization, broken auth
- Run in CI pipeline
- Fail build on any critical finding

**Verification:**
- All OWASP Top 10 tests pass
- CI fails on regression

**Issues:** Must be careful not to create actual vulnerabilities

**Next Steps:** Begin Phase 7
- Cost action without approval → blocked
- Super admin approves → action proceeds
- Audit log shows decision

**Issues:** Must define "cost-generating" precisely

**Next Steps:** P5.004

---

### P5.004 — A/B Experiment Framework
**Status:** ⏳ Pending

**Decision:** Implement controlled experiment framework in `ExperimentationEngine`

**Implementation:**
- `create_experiment(name, variant_a, variant_b, metric, traffic_split)`
- Random assignment with sticky sessions
- Metric collection: conversion, latency, error rate
- Statistical significance: p-value, confidence interval
- Auto-conclude when significant

**Verification:**
- Experiment created, variants served correctly
- Metrics collected per variant
- Significance detected correctly

**Issues:** Requires persistent assignment (cookie/user ID)

**Next Steps:** P5.005

---

### P5.005 — UXIntelligenceEngine Error Patterns
**Status:** ⏳ Pending

**Decision:** Implement error pattern analysis from user behavior

**Implementation:**
- Collect: error events, user actions before error, recovery actions
- Cluster: similar error sequences
- Identify: recurring UX issues (confusing UI, missing feedback, slow paths)
- Report: top 10 UX issues with evidence

**Verification:**
- Simulated user errors → clustered correctly
- Top issues match known problems
- Actionable recommendations

**Issues:** Needs sufficient event data

**Next Steps:** Begin Phase 6

**Implementation:**
- Allowlist: `pytest`, `python -m pytest`, `npm test`, `cargo test`, `go test`
- Deny: `rm`, `curl`, `wget`, `ssh`, `sudo`, any shell metacharacters
- Sandbox: run in temporary directory, no network, limited CPU/memory
- Timeout: 5 min default, configurable

**Verification:**
- Malicious command → rejected with SecurityBoundaryError
- Valid test command → executes successfully
- Resource limits enforced

**Issues:** Must balance security vs. flexibility for build commands

**Next Steps:** P4.006

---

### P4.006 — TestGenerationEngine Real AST Analysis
**Status:** ⏳ Pending

**Decision:** Implement meaningful test generation using AST analysis

**Implementation:**
- Parse target file with Tree-sitter
- Identify untested public functions/classes
- Generate test cases: happy path, edge cases, error cases
- Use existing test patterns in project
- Write to `tests/test_generated_*.py`

**Verification:**
- Generates valid pytest tests
- Covers previously untested functions
- Tests pass when run

**Issues:** Quality of generated tests varies

**Next Steps:** P4.007

---

### P4.007 — RegressionEngine Baseline Comparison
**Status:** ⏳ Pending

**Decision:** Implement regression detection with baseline comparison

**Implementation:**
- `record_baseline()`: run test suite, store timings + pass/fail per test
- `check_regression()`: run test suite, compare to baseline
- Threshold: > 20% slower OR new failures = regression
- Report: which tests regressed, by how much

**Verification:**
- Baseline recorded successfully
- Artificial regression (sleep in test) → detected
- No false positives

**Issues:** Flaky tests cause false positives — need stable baseline

**Next Steps:** P4.008

---

### P4.008 — BuildManager Integration
**Status:** ⏳ Pending

**Decision:** Integrate BuildManager with common build systems

**Implementation:**
- Detect build system: `package.json` → npm, `Cargo.toml` → cargo, `pyproject.toml` → pip/build
- Run appropriate build command
- Capture output, parse errors
- Return structured result: success, artifacts, errors

**Verification:**
- TypeScript project → `npm run build` works
- Rust project → `cargo build` works
- Python project → `python -m build` works

**Issues:** Monorepos with multiple build systems

**Next Steps:** Begin Phase 5
- Nav grid updated when agent stops > 2s (becomes obstacle)
- Agent movement triggers grid invalidation radius
- Pathfinding re-runs when path blocked
- Cache paths, invalidate on obstacle change

**Verification:**
- Agents route around stationary agents
- No deadlocks in corridors
- Pathfinding < 5ms per request

**Issues:** Must balance update frequency vs. performance

**Next Steps:** P3.007

---

### P3.007 — Micro-Expressions
**Status:** ⏳ Pending

**Decision:** Add saccades, pupil dilation, micro-expressions

**Implementation:**
- Saccades: random eye movements every 2-4s (amplitude 2-5°)
- Pupil dilation: based on cognitive load (working = slightly dilated)
- Micro-expressions: brief (100-500ms) emotional leakage
- Blend with current expression using weight

**Verification:**
- Eyes feel alive, not robotic
- No uncanny valley
- Performance impact < 1ms/frame

**Issues:** Subtle — hard to test automatically

**Next Steps:** Begin Phase 4

---

## PHASE 4: AUTONOMOUS CODING ENGINE HARDENING (Weeks 7-9)

### P4.001 — ModelRouter Circuit Breaker
**Status:** ⏳ Pending

**Decision:** Add circuit breaker pattern to `ModelRouter` provider selection

**Implementation:**
- Track failure count per provider (sliding window: 10 requests)
- Threshold: 3 failures → provider marked "unhealthy" for 60s
- Skip unhealthy providers in `select_candidates()`
- Reset on success

**Verification:**
- Simulate provider failure → skipped after 3 failures
- Recovery after 60s → provider used again
- No cascade failures

**Issues:** Must persist state across restarts (DB)

**Next Steps:** P4.002

---

### P4.002 — Structured Output Repair Circuit Breaker
**Status:** ⏳ Pending

**Decision:** Limit structured output repair attempts, fail fast on persistent failure

**Implementation:**
- Max 2 repair attempts (already implemented)
- Add: if same error signature repeats → fail immediately
- Track error signatures in task metadata
- Log repair failure for debugging

**Verification:**
- Bad model output → fails after 2 attempts (not infinite)
- Error signature tracking works

**Issues:** Current code has max 2 but no circuit breaker

**Next Steps:** P4.003
- No stutter when changing quality preset

**Issues:** Simple fix

**Next Steps:** P2.006

---

### P2.006 — Shared AnimationMixer Pool
**Status:** ⏳ Pending

**Decision:** Implement pool of AnimationMixers shared across agents

**Implementation:**
- `AnimationMixerPool` class managing mixers by clip
- Agents borrow mixer for clip duration, return to pool
- Reduces mixer count from 120 to ~10 (one per clip type)

**Verification:**
- Mixer count reduced from 120 to ~10
- No animation conflicts
- Memory reduced

**Issues:** Must handle concurrent clip playback (layering)

**Next Steps:** Begin Phase 3

---

## PHASE 3: CHARACTER BEHAVIOR COMPLETION (Weeks 5-7)

### P3.001 — IK for Typing
**Status:** ⏳ Pending

**Decision:** Implement inverse kinematics for hand/finger typing animation

**Implementation:**
- Use `three-ik` or custom CCD IK solver
- Target: keyboard position (known from workstation layout)
- Fingers animate per keystroke event from backend
- Sync with actual typing (keydown events)

**Verification:**
- Hands reach correct keys on keyboard
- Finger animation matches typing rhythm
- No clipping through keyboard

**Issues:** Requires keyboard layout mapping

**Next Steps:** P3.002

---

### P3.002 — IK for Object Interaction
**Status:** ⏳ Pending

**Decision:** Implement IK for grasping, pointing at monitors/props

**Implementation:**
- Targets: monitor screen center, mouse, props (coffee cup, documents)
- Hand IK reaches target, fingers curl for grasp
- Head/eye tracking follows hand
- Triggered by backend `state` = `interact` or `WORKING_MOUSE`

**Verification:**
- Hand reaches exact monitor position
- Natural grasp/release animation
- Eye contact with target

**Issues:** Multiple interaction targets per workstation

**Next Steps:** P3.003

---

### P3.003 — Lip-Sync for Voice
**Status:** ⏳ Pending

**Decision:** Implement viseme-based lip-sync for TTS output

**Implementation:**
- Use `whisper` or `rhubarb-lip-sync` to generate viseme timings
- Map visemes to morph targets (jawOpen, mouthFunnel, mouthSmile, etc.)
- Sync with TTS audio playback
- Fallback: procedural jaw movement based on audio amplitude

**Verification:**
- Mouth shapes match phonemes
- Sync within 50ms of audio
- Works for all 120 agents

**Issues:** TTS integration needed (currently no TTS in backend)

**Next Steps:** P3.004

**Implementation:**
- Create `AgentModelPool` class managing shared GLB resources
- Single `AnimationMixer` per animation clip (idle, walk, run, etc.)
- Agents reference pool entries by key
- Materials shared via `MaterialPool`
- Geometries shared via `GeometryPool`

**Verification:**
- 120 agents < 500MB GPU memory
- 60 FPS on M1 8GB
- Memory scales sub-linearly with agent count

**Issues:** Complex — requires deep Three.js/R3F knowledge
- Must handle different body profiles (masc/fem/andro)
- Must handle different clothing/accessories per agent

**Next Steps:** P2.002

---

### P2.002 — Frustum Culling for Districts
**Status:** ⏳ Pending

**Decision:** Add frustum culling to `WorldDistricts3D` using `useView` from `@react-three/drei`

**Implementation:**
- Wrap each district in `<FrustumCulling>` or use `useView` to check visibility
- Only render districts in camera frustum
- Add margin for smooth culling

**Verification:**
- 20% FPS gain when camera faces subset of districts
- No visual popping

**Issues:** Districts are static — easy win

**Next Steps:** P2.003

**Issues:** Many files to update — use sed/IDE refactor

**Next Steps:** P1.003

**Issues:** Must exclude health checks from limiting

**Next Steps:** P0.005

---

### P0.005 — Add CSRF Middleware
**Status:** ⏳ Pending

**Decision:** Implement CSRF validation for all state-changing endpoints

**Implementation:**
- Create `backend/core/csrf.py` middleware
- Validate `X-CSRF-Token` header against session token
- Apply to all POST/PUT/DELETE/PATCH routes
- Exempt GET, HEAD, OPTIONS

**Verification:**
- Request without token → 403
- Request with valid token → 200
- WebSocket exempt (uses auth token)

**Issues:** Desktop app uses cookie/session — need token in localStorage

**Next Steps:** P0.006

---

### P0.006 — Add WebSocket Authentication
**Status:** ⏳ Pending

**Decision:** Require JWT auth for `/events/ws` endpoint

**Implementation:**
- Modify `backend/api/routes.py:953-964`
- Extract token from query param or header
- Validate via `AuthService`
- Reject connection if invalid

**Verification:**
- Connect without token → rejected
- Connect with valid token → accepted
- Events flow to authenticated client only

**Issues:** Desktop app must send token on WS connect

**Next Steps:** P0.007

---

### P0.007 — Fix SQL f-string Injection Risk
**Status:** ⏳ Pending

**Decision:** Parameterize the query in `backend/cognitive/engine.py:120-121`

**Implementation:**
- Current: `placeholders = ",".join("?" for _ in target_fids)` then f-string
- Fix: Use parameterized query with tuple unpacking

**Verification:**
- SQL injection test: malicious `target_fids` → no execution
- Normal query: returns correct imports

**Issues:** Low risk (values are UUIDs from DB) but fix for defense in depth

**Next Steps:** Begin Phase 1
**Next Steps:** Begin Phase 0 — Immediate Stabilization