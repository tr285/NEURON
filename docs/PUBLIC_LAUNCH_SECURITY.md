# NEURON Public Product Launch — Threat Model & Security Controls

## 1. Threat Matrix & Mitigations

| Threat | Mitigation Design |
|---|---|
| **Broken Auth / Weak Passwords** | `hashlib.scrypt` (`N=16384, r=8, p=1`) with 16-byte `os.urandom` salt and `hmac.compare_digest`; opaque SHA-256 hashed session/refresh/reset/verification tokens in SQLite. |
| **Brute-Force / Credential Stuffing** | Sliding-window rate limit + exponential account lockout in `login_attempts` table. |
| **Owner Claim Race / Privilege Escalation** | `BEGIN IMMEDIATE` transaction on `owner_bootstrap_state` + one-time cryptographic setup token (`NEURON_OWNER_SETUP_TOKEN` or generated one-time file); zero hardcoded passwords; ordinary admins cannot demote/delete `owner`. |
| **IDOR / Cross-User Data Leakage** | Backend `ProfileManager` + dependency injection resolves `user_id` exclusively from verified session token; per-user isolated SQLite DB (`profiles/<user_id>/neuron.db`) + Keychain namespace; path traversal rejected. |
| **CSRF / XSS / Secret Exposure** | Double-submit / header CSRF token check on cookie-backed mutations; strict CSP; secrets never logged or returned in API responses. |
| **Unsigned / Malicious Auto-Updates** | Ed25519 signature verification (`pubkey` embedded, private key never committed); reject unsigned/mismatched architecture/tampered manifests. |
| **Local Backend Exposure** | `127.0.0.1`-only loopback binding enforced in `Settings`. |
