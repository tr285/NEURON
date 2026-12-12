# NEURON TITAN X — PHASE 1 SECURITY AUDIT

**Audit Date:** 2026-12-11  
**Git Commit:** 32a9b51  
**Branch:** titan-x  

---

## Executive Summary

The NEURON TITAN X codebase implements **strong security foundations** for a local-first desktop application: loopback-only binding, per-user SQLite isolation, scrypt password hashing, JWT session rotation, CSRF protection, and Super Admin cryptographic bootstrap. However, **significant gaps exist for hosted multi-tenant deployment**: plaintext key storage, missing TLS configuration, no container sandboxing, and desktop dev bypasses that would be critical vulnerabilities in production.

---

## 1. Authentication & Authorization

### Public Authentication (`backend/auth/service.py`)
| Feature | Implementation | Status |
|---------|----------------|--------|
| **Password Hashing** | scrypt (N=32768, r=8, p=1) + per-user salt | ✅ Strong |
| **Access Tokens** | JWT (RS256), 15min expiry | ✅ Standard |
| **Refresh Tokens** | Opaque, 30-day expiry, rotation | ✅ Secure |
| **Email Verification** | Token-based, preview in dev | ✅ Implemented |
| **Password Reset** | Time-limited tokens, preview in dev | ✅ Implemented |
| **Login Lockout** | 5 failures → 15min lockout | ✅ Implemented |
| **Session Management** | `user_sessions` + `auth_tokens` tables | ✅ Implemented |

### Super Admin Bootstrap (`backend/auth/service.py`, `owner_bootstrap_state` table)
- **One-time cryptographic token** generated on first setup
- **Ed25519 signature verification** required for claim
- **Immutable after claim** — `owner_bootstrap_state.claimed_at` prevents re-bootstrap
- **Audit log entry** on bootstrap claim

### Per-User Isolation (`backend/auth/isolation.py`)
- **`UserProfileContext`** scopes all operations to `user_id`
- **Project registration** validates `root_path` ownership
- **File operations** confined to approved project roots
- **Database queries** automatically filter by `user_scope`

### Company API Authorization (`backend/api/company_routes.py`)
- **`_resolve_user_scope()`** extracts identity from Bearer token or cookie
- **Desktop bypass:** Allows unauthenticated access on `LOCAL_LOOPBACK_HOSTS` (127.0.0.1, ::1, localhost)
- **Production enforcement:** Requires valid token when `environment=production` or remote client

---

## 2. Network & Transport Security

### Loopback Enforcement (`backend/core/config.py`)
```python
@field_validator("host")
def validate_localhost_only(cls, v: str) -> str:
    if v not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError(f"Security boundary violation: host '{v}' is not a loopback address.")
    return v
```
- **Desktop mode:** Enforced — FastAPI binds only to loopback
- **Hosted mode:** **Not configurable** — Would need `runtime_mode="server"` to allow `0.0.0.0`

### CORS Configuration
```python
allowed_origins = [
    "http://localhost:1420",
    "http://127.0.0.1:1420",
    "tauri://localhost",
    "http://tauri.localhost",
    "https://tauri.localhost",
]
```
- **Desktop only** — No production origins configured
- **No wildcard** — Good

### WebSocket Authentication (`backend/core/ws_auth.py`)
- **Token validation** on connection (`authenticate_websocket`)
- **User/tenant scoping** for event isolation
- **EventBus** filters by `user_id` and `tenant_id`

### TLS/SSL
| Environment | Status | Gap |
|-------------|--------|-----|
| Desktop (dev) | Not used (localhost) | Acceptable |
| Hosted (prod) | **Not configured** | **Critical** — Needs reverse proxy (nginx/Caddy) + certs |

---

## 3. Data Protection & Isolation

### Database Isolation
| Layer | Mechanism |
|-------|-----------|
| **Per-user SQLite** | Each user gets isolated `neuron.db` in their app data directory |
| **Schema-level** | `user_scope` column on all company tables (`company_employees`, `company_projects`, etc.) |
| **Query-level** | `UserProfileContext` + `_resolve_user_scope()` enforce filtering |
| **File sandbox** | `validate_project_path()` prevents path traversal outside approved roots |

### Encryption at Rest
| Data | Current | Required for Hosted |
|------|---------|---------------------|
| **SQLite DB** | Plaintext (file perms only) | Per-user encrypted volume / SQLCipher |
| **API Keys** | `data/provider_keys.json` (chmod 600) | Per-user AES-GCM + KMS |
| **Password Hashes** | scrypt in `users` table | ✅ Already strong |
| **JWT Secrets** | RS256 keypair in `auth_service` | Rotate regularly, HSM in prod |

### Secrets Management (`backend/security/keychain.py`)
```python
class MacOSKeychainStore:
    # Stores in data/provider_keys.json with 0600 perms
    # Reads from env vars as fallback
```
- **Desktop:** Acceptable for single-user local app
- **Hosted:** **Critical gap** — No multi-tenant secret isolation, no encryption, no rotation

---

## 4. API Security

### Input Validation
- **Pydantic models** on all request bodies — ✅
- **Path traversal protection** in `validate_project_path()` — ✅
- **SQL injection** — Parameterized queries throughout — ✅
- **XSS** — API returns JSON, frontend uses React (auto-escapes) — ✅

### Rate Limiting (`backend/core/rate_limit.py`, `slowapi`)
- **Default:** 100 req/min per IP
- **Auth endpoints:** Stricter limits (login, register)
- **WebSocket:** Connection limits per user

### CSRF Protection (`backend/core/csrf.py`)
- **Double-submit cookie** pattern
- **SameSite=Lax** cookies
- **Exempt:** API endpoints with Bearer auth (stateless)

### Event Visibility (`backend/core/events.py`)
```python
class EventVisibility(Enum):
    PRIVATE = "private"      # Emitting user only
    USER = "user"           # Specific user_id
    TENANT = "tenant"       # All users in tenant
    GLOBAL = "global"       # All users (admin only)
```
- **Default:** PRIVATE — Events only visible to emitter
- **WebSocket:** Filtered by `user_id` + `tenant_id`

---

## 5. Autonomous Agent Security

### Permission System (`backend/security/autonomous.py`)
- **`AutonomousPermissionManager`** with 4 levels:
  - `READ_ONLY` — Memory/search only
  - `STANDARD` — File read, search, analysis
  - `ELEVATED` — File write, git, build, test
  - `ADMIN` — System config, user management, deploy
- **Per-agent `tools_allowlist_json`** in `company_employees` — **Stored but NOT enforced at execution boundary**

### Sandbox Execution (`backend/execution/sandbox.py`)
| Feature | Implementation | Gap |
|---------|----------------|-----|
| **Resource Limits** | `RLIMIT_AS`, `RLIMIT_NPROC`, `RLIMIT_CPU` via `preexec_fn` | macOS `RLIMIT_AS` unreliable; no network isolation |
| **Blocked Patterns** | `[;&|<>]`, `BLOCKED_PATTERNS` regex | Can be bypassed (subshells, env vars) |
| **Secret Redaction** | `redact_secrets()` on output | ✅ Implemented |
| **Working Dir** | Confined to project root | ✅ |
| **Network Isolation** | `enable_network=False` in `ResourceLimits` | **NOT ENFORCED** at OS level |

**Critical:** `SandboxExecutor` uses host `subprocess` — **no container/microVM isolation**. Suitable for single-user desktop; **unsafe for multi-tenant hosted**.

### Tool Allowlist Enforcement (Missing)
- `company_employees.tools_allowlist_json` exists (e.g., `["repo_search", "ast_symbols", "file_read"]`)
- `employee_model_assignments.task_permissions_json` exists
- **Neither is checked** before `ToolRegistry.execute()` or `SandboxExecutor.run()`

---

## 6. Updater Security (`backend/updater/service.py`)

### Ed25519 Verification
- **Manifest signed** with Ed25519 private key
- **Public key embedded** in binary
- **Verification required** before applying update
- **SHA-256 checksums** for all artifacts

### Update Process
1. Fetch manifest from configured URL
2. Verify Ed25519 signature
3. Verify artifact SHA-256
4. Download to staging
5. Atomic replace + restart

### Gap
- **No reproducible build verification** — Trusts CI artifact
- **No rollback on health check failure** — Only manual `restart_backend`

---

## 7. Desktop App Security (Tauri)

### Capabilities (`apps/desktop/src-tauri/tauri.conf.json` inferred)
- **Sidecar:** Backend binary bundled, spawned as child process
- **IPC:** Tauri commands for backend control, notifications, clipboard, folder picker
- **Global Shortcut:** Alt+Space → floating window
- **Menu:** Native macOS menu bar

### Hardening
| Feature | Status |
|---------|--------|
| **CSP** | Not explicitly configured (Vite default) |
| **Disable DevTools in prod** | Not configured |
| **Binary signing** | Unsigned (Apple Developer ID notarization pending) |
| **Entitlements** | Standard macOS sandbox (inferred) |

### Process Lifecycle
- **Graceful shutdown:** SIGTERM → 5s wait → SIGKILL process group
- **Parent PID tracking:** Backend exits if parent dies
- **Log isolation:** Backend logs to app data directory

---

## 8. Identified Vulnerabilities

### P0 — Critical (Hosted Deployment)
| ID | Vulnerability | Impact | Location |
|----|---------------|--------|----------|
| SEC-001 | Plaintext API key storage | Full provider access if DB compromised | `backend/security/keychain.py` |
| SEC-002 | No TLS termination config | MITM on hosted API | `backend/core/config.py`, deployment |
| SEC-003 | Host subprocess sandbox | Container escape in multi-tenant | `backend/execution/sandbox.py` |
| SEC-004 | Desktop auth bypass on localhost | Local privilege escalation | `backend/api/company_routes.py:_resolve_user_scope()` |

### P1 — High
| ID | Vulnerability | Impact | Location |
|----|---------------|--------|----------|
| SEC-005 | Tool allowlist not enforced | Agents exceed permissions | `backend/security/autonomous.py`, `backend/tools/registry.py` |
| SEC-006 | No network isolation in sandbox | Data exfiltration | `backend/execution/sandbox.py` |
| SEC-007 | Permanent quota lockout | DoS via rate limit | `backend/cognitive/online_registry.py:record_failure()` |
| SEC-008 | Simulated activity in Living World | False operational picture | `backend/api/company_routes.py:get_simulated_activity()` |

### P2 — Medium
| ID | Vulnerability | Impact | Location |
|----|---------------|--------|----------|
| SEC-009 | Hardcoded API base URL | Prevents hosted deployment | `apps/desktop/src/lib/api.ts`, `AdminPage.tsx`, `AccountPage.tsx` |
| SEC-010 | No CSP headers | XSS risk if JSON injection | `backend/main.py` (inferred) |
| SEC-011 | Unsigned DMG | Gatekeeper warnings, trust issues | CI/CD pipeline |
| SEC-012 | Key rotation not implemented | Long-lived key compromise | `backend/security/keychain.py` |

### P3 — Low
| ID | Vulnerability | Impact | Location |
|----|---------------|--------|----------|
| SEC-013 | Large JS chunks (500kB+) | Load performance | Vite build output |
| SEC-014 | DevTools enabled in prod build | Information leakage | Tauri config |
| SEC-015 | No request size limits | DoS via large payloads | FastAPI default |

---

## 9. Compliance & Audit Readiness

### Audit Logging (`backend/autonomous/audit_logger.py`)
- **Structured events** with `event_id`, `timestamp`, `employee_id`, `department_id`, `project_id`
- **Severity levels:** INFO, WARNING, ERROR, CRITICAL
- **Event types:** TASK_STARTED, TASK_COMPLETED, TOOL_EXECUTED, FILE_MODIFIED, APPROVAL_REQUESTED, SECURITY_ALERT, etc.
- **Correlation IDs** for request tracing
- **Export:** JSON/CSV with filters

### Data Retention
- **No automated retention policy** — Tables grow unbounded
- **Backup/restore** preserves full history
- **GDPR/CCPA:** No deletion endpoints for user data (except `hard_delete` on memories)

---

## 10. Security Test Coverage

| Test | Status | Coverage |
|------|--------|----------|
| test_v7_phase1_security_and_migration.py | 4 pass, 1 fail | Migration integrity, cross-user isolation, prompt injection, prod auth |
| test_public_auth_admin_isolation.py | 4 pass | Registration, lockout, Super Admin bootstrap, per-user isolation |
| test_eventbus_security.py | 2 pass | Private/user event visibility |
| test_phase12b_openrouter_security.py | 4 pass | Offline mode, keychain CRUD, paid rejection, HTTP errors |

**Missing Security Tests:**
- Sandbox escape attempts
- Path traversal variations
- JWT token replay/forgery
- CSRF token bypass
- WebSocket auth bypass
- Multi-tenant data leakage

---

## 11. Remediation Roadmap

### Phase 2 (Pre-Hosted)
1. **SEC-001:** Replace `MacOSKeychainStore` with encrypted vault abstraction
2. **SEC-005:** Enforce `tools_allowlist_json` at `ToolRegistry.execute()` boundary
3. **SEC-007:** Implement `Retry-After` parsing, exponential backoff, per-model rate counters
4. **SEC-008:** Remove `get_simulated_activity()`, wire real `WorkActivity` events
5. **SEC-009:** Centralize API base URL config (`runtimeConfig.ts` + Tauri env)

### Phase 3 (Hosted MVP)
1. **SEC-002:** Add TLS termination (nginx/Caddy) + cert automation
2. **SEC-003:** Implement `ContainerSandbox` backend (Docker/gVisor) for hosted
3. **SEC-004:** Remove localhost bypass; require auth in all non-desktop modes
4. **SEC-006:** Add network namespace isolation to sandbox
5. **SEC-011:** Apple Developer ID signing + notarization

### Phase 4 (Hardening)
1. **SEC-010:** CSP headers + `frame-ancestors 'none'`
2. **SEC-012:** Automatic key rotation (90-day) + revocation
3. **SEC-013:** Vite manual chunk splitting
4. **SEC-014:** Disable DevTools in production Tauri build
5. **SEC-015:** Request body size limits (10MB default)

---

## 12. Conclusion

**For local-first desktop use:** NEURON TITAN X has **strong security posture** — loopback binding, per-user isolation, cryptographic bootstrap, scrypt hashing, and Ed25519 updater verification provide solid protection.

**For hosted multi-tenant deployment:** **Critical gaps** in secret storage, sandbox isolation, TLS, and auth enforcement must be addressed before any public exposure. The architecture supports the necessary abstractions (vault interface, sandbox backend, runtime mode config) but implementations are desktop-only.