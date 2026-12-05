# NEURON Public Product Launch — Implementation Plan

1. **Phase 0 (Complete):** Baseline audit, security threat model, and progress tracking.
2. **Phase 1 & 2 (Auth + Super Admin):**
   - Migration `014_public_auth_and_isolation.sql`: `users`, `user_sessions`, `auth_tokens` (verification/reset single-use hashed tokens), `login_attempts`, `admin_audit_log`, `owner_bootstrap_state`.
   - `backend/auth/service.py` & `backend/api/auth_routes.py`: scrypt password hashing (`hashlib.scrypt` + per-user random salt), timing-safe verification, rotating refresh tokens, CSRF token validation, sliding-window rate limiting + lockout, single-use expiring verification/reset tokens, race-safe `BEGIN IMMEDIATE` Super Admin bootstrap with one-time setup token.
3. **Phase 3 (User Data Isolation):**
   - Per-user isolated SQLite profile DBs (`data/profiles/<user_id>/neuron.db`) + Keychain namespacing (`user_<id>.<provider>`) + backend authorization guard preventing IDOR/cross-user access. Legacy single-user `data/neuron.db` preserved untouched.
4. **Phase 4 (Public Website & Account UI):**
   - Add `apps/web/` (or integrated public portal routes in `apps/desktop` + standalone `apps/web/` Vite site) with all 12 required pages + SEO metadata + Apple Silicon macOS download details (no fabricated stats/testimonials, no unverified Windows/Linux installers).
5. **Phase 5, 6, 7 (CI/CD, Signing Docs, Tauri Updater):**
   - `.github/workflows/release.yml` (PR/main/tag CI + macOS ARM64 build + checksums + release).
   - `apps/desktop/src-tauri/` updater config + `backend/updater/service.py` signature/manifest verification + UI update panel + signing/notarization entitlement & credential docs.
6. **Phase 8, 9, 10 (Security, Tests, Release Docs):**
   - Comprehensive tests for Auth, Admin, Cross-User Isolation, Updater, and Deployment workflow validation + full regression + Release Readiness Report.
