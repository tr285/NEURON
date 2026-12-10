# PHASE 0.1 RUNTIME DIAGNOSTIC REPORT

## Executive Summary

The NEURON TITAN X desktop application builds successfully (TypeScript + Vite + Tauri all pass), but at runtime the frontend displays backend timeouts, zero employees, zero departments, and zero projects. **The backend itself is fully functional** — all 27 API endpoints return correct data when called directly against a running instance. The root causes are backend hanging, WebSocket 403 rejections, and frontend silently swallowing API errors.

## Database State (Verified)

| Table | Count | Status |
|-------|-------|--------|
| company_employees | 120 | Present |
| company_departments | 12 | Present |
| company_floors | 11 | Present |
| company_projects | 8 | Present |
| code_symbols | >0 | Present |
| activity_events | >0 | Present |

Database path: `/Users/tukaramgore/Library/Application Support/com.tukaramgore.neuron/neuron.db`
Schema version: 20 | Integrity: OK | Journal mode: WAL

## API Endpoint Verification (Direct Backend Calls)

All 27 primary endpoints return HTTP 200 with correct data: /health, /overview, /dashboard/summary, /settings, /company/dashboard, /company/floors, /company/departments, /company/employees, /company/projects, /projects, /org/overview, /graph, /memory, /activity, /models/providers, /models/available, /models/settings, /ai/providers/status, /ai/usage, /events/recent, /notifications, /world/state, /lab/workstations, /antigravity/status, /database/overview, /system/resources.

## Root Causes Identified

### RC-1: Backend Process Hangs (Critical)

**Evidence:** Backend process PID 26118 accepted TCP connections on port 8765 but never responded to HTTP requests (curl timed out after 3s). Process was in state "S" (sleeping) with minimal CPU, indicating event loop deadlock.

**Root Cause:** Backend lifespan starts multiple background services concurrently (`workforce_engine.start()`, `inference_pool.start()`, `scheduler.recover_stale_jobs()`). One or more may block the asyncio event loop, preventing HTTP request handling.

**Affected Files:** `backend/main.py`, `backend/company/workforce_engine.py`, `backend/cognitive/inference_pool.py`

**Fix Required:** Investigate event loop blocking, add startup timeouts, ensure background services don't block main event loop.

### RC-2: WebSocket 403 Forbidden (Critical)

**Evidence:** Backend log shows hundreds of `"WebSocket /api/v1/events/ws?after_seq=0" 403 connection rejected (403 Forbidden)`. Frontend `ReliableWebSocket` keeps retrying with exponential backoff.

**Root Cause:** WebSocket connections rejected before reaching `authenticate_websocket()` route handler. 403 suggests middleware (likely CORSMiddleware) is rejecting the upgrade request due to Origin header mismatch or middleware chain ordering.

**Affected Files:** `backend/core/ws_auth.py`, `backend/main.py`, `apps/desktop/src/lib/wsReliability.ts`, `apps/desktop/src/App.tsx`

**Fix Required:** Ensure WebSocket connections from Tauri desktop app are properly authenticated and not blocked by CORS/middleware.

### RC-3: Frontend Silently Swallows API Errors (High)

**Evidence:** `App.tsx` uses `.catch(() => null)` for `fetchCompanyDashboard()` and `.catch(() => [])` for `fetchCompanyEmployees()`. `OverviewPage.tsx` uses `.catch(() => {})` for all data loading.

**Root Cause:** When backend is unreachable, `.catch()` returns null/empty arrays, causing frontend to display zero employees/departments/projects with no indication of the backend problem.

**Affected Files:** `apps/desktop/src/App.tsx`, `apps/desktop/src/pages/OverviewPage.tsx`, `apps/desktop/src/pages/SettingsPage.tsx`

**Fix Required:** Replace silent `.catch()` with proper error handling that displays connection status and retry.

### RC-4: Backend Not Guaranteed to Start (High)

**Evidence:** Tauri `lib.rs` `spawn_backend_if_needed()` ignores spawn errors: `let _ = spawn_backend_if_needed(&handle);`. If backend binary is missing or port is in use, startup fails silently.

**Root Cause:** Caller discards `Result<bool, String>` from `spawn_backend_if_needed()`. Frontend has no backend to connect to.

**Affected Files:** `apps/desktop/src-tauri/src/lib.rs`

**Fix Required:** Handle backend spawn errors, display connection status, provide retry mechanism.

## Recommended Fixes (Priority Order)

1. Fix backend hang — investigate event loop blocking in lifespan startup
2. Fix WebSocket 403 — fix middleware/auth for WebSocket connections
3. Improve frontend error handling — replace silent `.catch()` with proper error display
4. Handle backend spawn errors — don't ignore spawn result
5. Add backend health check retry — frontend should retry connection with backoff