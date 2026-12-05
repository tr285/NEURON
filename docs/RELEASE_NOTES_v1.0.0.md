# NEURON v1.0.0 Public Launch Release Notes

## Highlights
- **Public Multi-User Authentication**: Registration, email verification, login, refresh token rotation, logout, password reset, and brute-force lockout (`backend/auth/service.py`, `backend/api/auth_routes.py`).
- **Permanent Super Admin Governance**: Cryptographic one-time `owner` bootstrap, user management, role assignment, stats, audit logs, and protected Desktop Admin Console (`apps/desktop/src/pages/AdminPage.tsx`).
- **Per-User Data Isolation**: Isolated SQLite profile databases, file sandboxes, conversations, automations, and Keychain namespaces (`backend/auth/isolation.py`).
- **Public Website (`apps/web`)**: 12-page Vite + React + Tailwind web application with account registration, login, password reset, and macOS Apple Silicon download portal.
- **CI/CD & Auto-Updater**: GitHub Actions release pipeline (`.github/workflows/ci-release.yml`) and Ed25519 + SHA-256 update verification (`backend/updater/service.py`).

## Known Limitations / External Blockers
- **macOS Code Signing & Notarization**: Build host has `0 valid identities found`; DMG/app bundles are currently unsigned until an Apple Developer ID certificate is provisioned.
- **GitHub Remote & Live Releases**: No `origin` git remote is configured on this machine yet.
- **Email Delivery**: SMTP server credentials are not configured; verification and password-reset flows return preview tokens locally.
