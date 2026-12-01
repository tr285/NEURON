# NEURON — Dashboard Architecture (Phase 6)

- **Shell**: Tauri 2 (`main` + `floating` windows) + React 18 + TypeScript + Tailwind CSS + Framer Motion.
- **Navigation (11 Sections)**: `Overview`, `Brain`, `Projects`, `Explorer`, `Memory`, `Knowledge Graph`, `Intelligence`, `Reports`, `Antigravity`, `Activity`, `Settings`.
- **State & Telemetry**: Real-time backend summary (`/api/v1/dashboard/summary`), live WebSocket event stream (`/api/v1/events/ws`), and on-demand `psutil` resource monitoring.
- **Settings Persistence**: All UI, shortcut, and floating-window preferences persist in SQLite `application_settings` (`005_phase6_dashboard_and_events.sql`).
