# NEURON User Guide

## Creating an Account
1. Open **Account** in the NEURON Desktop sidebar or visit the **Register** page on the NEURON website.
2. Enter a valid email address, a 3–32 character username, and a password (minimum 10 characters).
3. Verify your email using the issued verification token, then sign in.

## Per-User Isolated Workspace
Every registered user receives:
- An isolated SQLite profile database (`data/profiles/<user_id>/neuron_profile.db`)
- An isolated file sandbox (`data/profiles/<user_id>/files/`) with path-traversal protection
- Isolated conversations, automations, and memories
- Namespaced macOS Keychain credentials (`ai.neuron.user.<user_id>.<provider>`)

## Optional Cloud AI Inference (OpenRouter)
- NEURON is offline-first by default.
- To enable optional free-tier OpenRouter models, open **Neural Model Lab**, enable Online Opt-In, and save your API key in macOS Keychain.
