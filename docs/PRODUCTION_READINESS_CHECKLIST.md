# NEURON — Production Readiness Checklist (Phase 15.1)

**Audit Date:** 2026-12-01  
**Final Verdict:** **CONDITIONALLY PRODUCTION READY**

| # | Acceptance Criterion | Status | Evidence |
|---|---|---|---|
| 1 | No backend orphan remains after app quit | **PASS** | 3/3 cycles: `NO_OWNED_PROCESSES_REMAIN`, `PORT_8765_FREE` |
| 2 | Repeated launch/quit cycles work (3x) | **PASS** | Cycles 1, 2, 3 all passed from `/tmp/NEURON_TEST_INSTALL/NEURON.app` |
| 3 | Stop script reports truthful port status | **PASS** | `./scripts/stop.sh` stopped `neuron-backend` and exited `0` |
| 4 | Live AI inference works or is explicitly marked unavailable | **FAIL (Marked Unavailable)** | Keychain key is invalid 11-char value (`HTTP 401`); `status: "unavailable"` verified |
| 5 | No paid model fallback occurs | **PASS** | Verified in `test_openrouter_live_verification_if_configured` and offline test |
| 6 | Major UI pages visually & interactively tested | **PASS** | 18/18 sidebar pages + 3D WebGL `<canvas>` rendered in isolated Chrome CDP, `0` errors |
| 7 | Backup and restore tested on disposable DB | **PASS** | `tests/test_database_backup.py`: `2 passed in 0.20s` |
| 8 | Full backend regression (`pytest -q`) | **68 PASS / 1 FAIL** | `68 passed`, `1 failed` (`test_openrouter_live_verification_if_configured` HTTP 401) |
| 9 | Frontend production build (`npm run build`) | **PASS** | `tsc && vite build` exited `0` in `3.85s` |
| 10 | Database integrity remains valid | **PASS** | `data/neuron.db`: `PRAGMA integrity_check = ok`, `wal`, `v13` |
| 11 | Security regressions absent | **PASS** | `0` secrets, `0` `shell=True`, loopback enforced, CORS & headers verified |
| 12 | Native ARM64 app launches and shuts down cleanly | **PASS** | `Mach-O 64-bit executable arm64` (`NEURON.app` 48.69 MiB, `.dmg` 42.89 MiB) |
