# PHASE 0.1 ROOT CAUSE REGISTER

## RC-1: Backend Process Hangs (Critical)

| Field | Value |
|-------|-------|
| Severity | Critical |
| Evidence | Backend accepts TCP on 8765 but never responds to HTTP. curl times out after 3s. Process sleeping with minimal CPU. |
| Root Cause | Background services in lifespan (`workforce_engine.start()`, `inference_pool.start()`) may block asyncio event loop |
| Changed Files | (pending) |
| Fix | Investigate event loop blocking, add startup isolation for background services |
| Test | Start backend, verify /api/v1/health responds within 2s, stress test with concurrent requests |
| Actual Result | (pending) |
| Remaining Risk | Backend may still hang under load |

## RC-2: WebSocket 403 Forbidden (Critical)

| Field | Value |
|-------|-------|
| Severity | Critical |
| Evidence | Backend log: hundreds of `"WebSocket /api/v1/events/ws?after_seq=0" 403 connection rejected` |
| Root Cause | WebSocket upgrade requests rejected by middleware before reaching `authenticate_websocket()` |
| Changed Files | (pending) |
| Fix | Fix CORS/middleware ordering for WebSocket upgrades, ensure local dev connections are allowed |
| Test | Connect WebSocket from Tauri webview, verify successful upgrade and message exchange |
| Actual Result | (pending) |
| Remaining Risk | Live event streaming may not work |

## RC-3: Frontend Silently Swallows API Errors (High)

| Field | Value |
|-------|-------|
| Severity | High |
| Evidence | `App.tsx`: `.catch(() => null)` for `fetchCompanyDashboard()`, `.catch(() => [])` for `fetchCompanyEmployees()` |
| Root Cause | Silent error handling hides backend unavailability; frontend displays zero data with no error indication |
| Changed Files | `apps/desktop/src/App.tsx`, `apps/desktop/src/pages/OverviewPage.tsx`, `apps/desktop/src/pages/SettingsPage.tsx` |
| Fix | Replace silent `.catch()` with error state that displays connection problem and retry button |
| Test | Start frontend with backend down, verify error message displayed; start backend, verify data loads |
| Actual Result | (pending) |
| Remaining Risk | Users may think application is empty when backend is down |

## RC-4: Backend Not Guaranteed to Start (High)

| Field | Value |
|-------|-------|
| Severity | High |
| Evidence | Tauri `lib.rs`: `let _ = spawn_backend_if_needed(&handle);` discards Result |
| Root Cause | Backend spawn errors ignored; frontend has no backend to connect to |
| Changed Files | `apps/desktop/src-tauri/src/lib.rs` |
| Fix | Handle spawn errors, display connection status, provide manual retry |
| Test | Launch app without backend running, verify error displayed and retry works |
| Actual Result | (pending) |
| Remaining Risk | App may launch with no backend |

## RC-5: WebSocket Authentication for Local Dev (Medium)

| Field | Value |
|-------|-------|
| Severity | Medium |
| Evidence | `WSAuthMiddleware` is `BaseHTTPMiddleware` — may not properly handle WebSocket upgrade scope |
| Root Cause | BaseHTTPMiddleware processes only HTTP scope; WebSocket upgrades may bypass or be mishandled |
| Changed Files | `backend/core/ws_auth.py`, `backend/main.py` |
| Fix | Move WebSocket auth to route handler level (already done via `authenticate_websocket()`), ensure middleware doesn't interfere |
| Test | WebSocket connection without token in dev mode, verify successful authentication |
| Actual Result | (pending) |
| Remaining Risk | WebSocket may not work in production |

## RC-6: Settings Page Empty Panels (Medium)

| Field | Value |
|-------|-------|
| Severity | Medium |
| Evidence | `SettingsPage.tsx` renders "No persisted settings found in SQLite." when `settings.length === 0` and not loading |
| Root Cause | `fetchSettings()` fails silently when backend unreachable; `application_settings` table may be empty |
| Changed Files | `apps/desktop/src/pages/SettingsPage.tsx` |
| Fix | Ensure settings table is seeded with defaults; show error when API fails, not empty state |
| Test | Verify `application_settings` table has records; test settings load/update via API |
| Actual Result | (pending) |
| Remaining Risk | Settings page appears empty even when backend works |