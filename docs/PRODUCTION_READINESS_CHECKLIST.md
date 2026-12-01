# NEURON — Production Readiness Checklist

**Audit Date:** 2026-12-01

| Category | Check | Status | Notes |
|---|---|---|---|
| **Code & Tests** | Backend regression suite (`pytest`) | **PASS** | `66 passed, 1 deselected in 20.15s` |
| **Code & Tests** | Frontend TypeScript + Vite production build | **PASS** | `tsc && vite build` exited `0` in `4.10s` |
| **Database** | `data/neuron.db` `PRAGMA integrity_check` | **PASS** | `[('ok',)]`, WAL mode, `91` tables, `v13` |
| **Database** | Migration idempotency & atomic rollback | **PASS** | Verified on temp SQLite DB |
| **Database** | Automated on-disk backups present (`data/backups/`) | **WARN** | Directory is empty (`[]`) |
| **Security** | Zero leaked secrets in codebase & `dist/` | **PASS** | `159` files scanned, `0` findings |
| **Security** | Loopback-only host binding (`127.0.0.1`) | **PASS** | `0.0.0.0` rejected with `ValidationError` |
| **Security** | Dangerous command & path blocking (`ExecutionEngine`) | **PASS** | `rm -rf`, `sudo`, `curl`, `--force`, `/etc/passwd` blocked |
| **Security** | HTTP security headers & strict CORS | **PASS** | `nosniff`, `DENY`, `no-referrer`, evil origin rejected |
| **E2E Workflow** | Memory create -> restart -> get -> delete | **PASS** | Verified on temp DB |
| **E2E Workflow** | Index -> scan -> plan -> patch -> git -> pytest -> debug -> release -> rollback | **PASS** | Verified on temp FastAPI Git repo (stubbed router) |
| **AI Providers** | Free-only routing & offline `unavailable` fallback | **PASS** | No paid fallback; clean `unavailable` state |
| **AI Providers** | Live OpenRouter chat inference (`POST /chat/completions`) | **FAIL** | Keychain credential returned `HTTP 401 Unauthorized` |
| **Performance** | M1 RSS memory & API latency | **PASS** | Web `~88.8 MB`, App `~117.2 MB`, `/health` `41.33 ms` |
| **macOS App** | ARM64 `NEURON.app` & `.dmg` packaging + launch | **PASS** | Native `arm64`, `/health` ready in `1s` |
| **macOS App** | Clean shutdown with zero orphan `neuron-backend` | **FAIL** | Forked PyInstaller child stays on port `8765` |
| **Web UI** | Interactive Chrome UI verification across all pages | **BLOCKED** | Chrome remote debugging (`DevToolsActivePort`) off |
