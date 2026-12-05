# NEURON Privacy Policy

## Offline-First Principle
NEURON stores your workspace, memories, conversations, and files locally on your device in SQLite (`data/`) and per-user profile directories (`data/profiles/<user_id>/`).

## Credentials & Secrets
- Passwords are hashed locally using `scrypt` with a unique per-user random salt.
- API keys for optional cloud providers are stored in macOS Keychain (`ai.neuron.*`) and are never written to plain-text logs or source files.

## External Network Calls
- Zero telemetry or analytics are transmitted by default.
- External API calls occur **only** when you explicitly opt in to an online inference provider (such as OpenRouter) or check for signed software updates.
