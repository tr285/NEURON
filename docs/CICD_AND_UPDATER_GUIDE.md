# NEURON CI/CD, Code Signing & Auto-Updater Guide

## GitHub Actions Workflow
Defined in `.github/workflows/ci-release.yml`:
1. **`backend-tests`**: Runs `.venv/bin/pytest` with `NEURON_DISABLE_KEYCHAIN=1`.
2. **`frontend-builds`**: Runs `npm run build` for both `apps/desktop` and `apps/web`.
3. **`macos-arm64-release`**: Builds the PyInstaller sidecar, builds the `aarch64-apple-darwin` Tauri DMG, generates `SHA256SUMS.txt`, and uploads artifacts on `v*` tags.

## macOS Signing & Notarization (When Developer ID Is Available)
Configure repository secrets:
- `APPLE_CERTIFICATE` (base64 `.p12`)
- `APPLE_CERTIFICATE_PASSWORD`
- `APPLE_SIGNING_IDENTITY`
- `APPLE_ID`, `APPLE_PASSWORD`, `APPLE_TEAM_ID`
Entitlements are defined in `apps/desktop/src-tauri/entitlements.plist`.

## Auto-Updater Verification
- `backend/updater/service.py` enforces `parse_semver`, channel filtering (`stable`/`beta`), platform/arch matching (`darwin-aarch64`), SHA-256 verification, and Ed25519 signature verification via `/api/v1/updater/evaluate` and `/api/v1/updater/verify-artifact`.
