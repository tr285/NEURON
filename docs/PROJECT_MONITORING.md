# NEURON — Project Monitoring (Phase 7)

`ProjectMonitorEngine` tracks per-project `monitoring_configs` (`active` | `paused`, `debounce_seconds`, `interval_seconds`, `last_git_branch`, `last_git_commit`).
- **Read-only**: Uses `FileScanner` (`os.scandir` + streaming SHA-256) and read-only `git rev-parse` / `git status --porcelain`.
- **Debouncing & Pause**: Respects `debounce_seconds` and `status='paused'` to prevent redundant CPU/battery usage on M1.
