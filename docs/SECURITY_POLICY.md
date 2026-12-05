# NEURON Security Policy

## Authentication & Session Security
- Password hashing: `scrypt` (`N=16384, r=8, p=1`) with constant-time verification (`hmac.compare_digest`).
- Session management: Opaque high-entropy access and refresh tokens hashed with SHA-256 at rest; refresh rotates both tokens and revokes the previous session.
- Brute-force protection: Account lockout (`429`) after 5 failed login attempts within 5 minutes.
- CSRF protection: `X-CSRF-Token` validation on cookie-authenticated state-changing requests.

## Authorization & Super Admin Invariants
- Roles: `owner` (permanent Super Admin), `admin`, and `user`.
- No `admin` or `user` can suspend, demote, or delete the `owner` account (`403 Forbidden`).

## Update Verification
- Update manifests and downloaded binaries require SHA-256 checksum matching and Ed25519 signature verification (`backend/updater/service.py`).
