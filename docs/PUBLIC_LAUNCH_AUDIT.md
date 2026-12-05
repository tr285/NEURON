# NEURON Public Product Launch — Phase 0 Audit

**Audit Date:** 2026-12-02  
**Repository:** `/Users/tukaramgore/Projects/NEURON`  
**Git HEAD:** `4537ad3` (`master`, no remote `origin` configured)

## 1. Current Baseline Inventory

| Subsystem | Current State | Launch Gap |
|---|---|---|
| **Authentication & Users** | None (`backend/security/` has `autonomous.py`, `boundaries.py`, `keychain.py`, `secrets.py` only) | Need registration, login, logout, email verification, password reset, PBKDF2/scrypt/Argon2 hashing, session/refresh rotation, rate limiting, lockout, CSRF. |
| **Super Admin / Owner** | None | Need permanent `owner` role, race-safe first-run bootstrap with one-time setup token, admin user/audit/settings APIs, protected desktop Admin view. |
| **User Data Isolation** | Single-user SQLite (`v13`, 91 tables) | Need per-user profile DBs / strict backend `user_id` authorization & Keychain namespacing (`ai.neuron.user.<id>.provider.<name>`), preserving legacy single-user DB compatibility. |
| **Public Website** | None (`apps/desktop` is internal control center) | Need 12 public/account pages (Home, Features, Screenshots, Download, Docs, Security & Privacy, Release Notes, Support, Register, Login, Forgot Password, Account Dashboard). |
| **GitHub Actions CI/CD** | `.github/workflows/` does not exist | Need PR/main/tag CI/CD workflow building Python/frontend/Rust/PyInstaller/Tauri + SHA-256 checksums. |
| **macOS Signing & Notarization** | `0 valid identities found` (`Signature=adhoc`) | External Apple Developer ID & notarization credentials absent on this host; must document setup and mark local builds unsigned. |
| **Tauri Auto-Updater** | Not configured in `Cargo.toml` / `tauri.conf.json` | Need `tauri-plugin-updater` config, signed update metadata verification, UI notification/channel/rollback guidance. |
| **SQLite Schema Version** | `13` (`001`–`013`), WAL mode, `PRAGMA integrity_check = ok` | Add reversible migration `014_public_auth_and_isolation.sql`. |
