# NEURON — Phase 6 Implementation Plan: Advanced Neural Dashboard & macOS Control Center

## 1. Objectives
Deliver the full macOS Apple Silicon desktop experience for NEURON: a 11-section dark control center, live WebSocket-driven Neural Brain visualization backed by real SQLite entities and events, Context Intelligence Analytics, a native Tauri 2 floating assistant window, and configurable global shortcut (`Option+Space`).

## 2. Backend Additions
- `database/migrations/005_phase6_dashboard_and_events.sql`: Seeds Phase 6 UI/window/shortcut/resource settings in `application_settings`.
- `backend/core/events.py`: `EventBus` with bounded ring buffer (`deque(maxlen=250)`), monotonic sequence numbers, unified event schema, and WebSocket replay/broadcast.
- `backend/api/routes.py`: `GET /api/v1/dashboard/summary`, `GET /api/v1/events/recent`, and `WS /api/v1/events/ws`.

## 3. Tauri 2 Native macOS Capabilities
- Multi-window `tauri.conf.json`: `"main"` (`1280x820`) + `"floating"` (`440x540`, `alwaysOnTop: true`, `visible: false`).
- `tauri-plugin-global-shortcut` (`Alt+Space` default) with dynamic re-registration and conflict detection.
- Native commands: `toggle_floating_window`, `set_floating_always_on_top`, `show_main_window`, `update_global_shortcut`.

## 4. Desktop UI (11 Sections + Floating Window)
- `Overview`, `Brain` (interactive 2D Neural Brain with live WebSocket state highlights), `Projects`, `Explorer`, `Memory`, `Knowledge Graph`, `Intelligence`, `Reports`, `Antigravity`, `Activity`, `Settings`, plus `FloatingWindow` (`?window=floating`).
