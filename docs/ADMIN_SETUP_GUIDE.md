# NEURON Super Admin Setup Guide

## Claiming the Permanent Owner Account
1. Start the NEURON backend once. If no owner exists, `AuthService.ensure_owner_setup_token()` generates a cryptographically random one-time setup token and writes it with `0600` permissions to `data/owner_setup_token.txt` (unless `NEURON_OWNER_SETUP_TOKEN` is set).
2. Open NEURON Desktop -> **Account** -> **Claim Super Admin** (or `POST /api/v1/admin/bootstrap/owner`).
3. Submit the one-time setup token along with your owner email, username, and strong password (min 10 chars).
4. Once claimed, `owner_bootstrap_state.initialized` is permanently set to `1`, `owner_setup_token.txt` is deleted, and subsequent claim attempts return `409 Conflict`.

## Owner Protections
- The `owner` account cannot be suspended, demoted, or deleted by any `admin` or `user` (`403 Forbidden`).
- Only `owner` can promote/demote `admin` users.
