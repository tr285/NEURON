# 11. Security and Governance (`SECURITY_AND_GOVERNANCE.md`)

## Purpose
Ensure every autonomous AI employee operates strictly within per-user isolation, RBAC, tool allowlists, secret redaction, sandboxed execution, and human approval gates.

## Verified Existing Implementation
- `backend/security/keychain.py`: `MacOSKeychainStore` storing API keys in macOS Keychain (`provider='nvidia'`, etc.) with `NEURON_USE_SYSTEM_KEYCHAIN` control.
- `backend/security/autonomous.py`: `AutonomousPermissionManager` (`LEVEL_1_READ_ONLY`, `LEVEL_2_SAFE_WRITE`, `LEVEL_3_APPROVAL_REQUIRED`).
- `backend/company/registry.py`: Per-user `user_scope` isolation across all 10 TITAN X tables; `company_audit_log` recording actions.
- `backend/integrations/nvidia/client.py`: `redact_secret()` scrubbing API keys and bearer tokens.
- **Verified Security/Middleware Debt**: Uncommitted `backend/core/csrf.py` and `backend/core/rate_limit.py` (SlowAPI) currently break 47 existing `TestClient` tests (HTTP 403/429) because test clients do not carry browser CSRF cookies and hit tight IP rate limits.

## Missing Capabilities
- Runtime enforcement of per-employee `tools_allowlist` inside `EmployeeWorkerRuntime` (currently `tools_allowlist` is stored in `company_employees` but not checked per tool call in `CompanyOrchestrator`).
- Explicit blocklist preventing employees from: spending money, publishing externally, sending external emails, deleting non-temp data, modifying production infra, or reading other `user_scope` rows.
- Clean test-harness/desktop-origin exemption or token flow for `csrf.py` and `rate_limit.py`.

## Proposed Design
- **Central Tool Guard (`EmployeeToolSandbox`)**: Every tool invocation checks `(employee.tools_allowlist, AutonomousPermissionManager, user_scope, workspace_boundary)`.
- **Hard Forbidden Autonomous Actions**: Spending, external publish/email, production mutation, and cross-user access require explicit Super Admin approval (`waiting_approval`).
- **Middleware Reconciliation**: Fix `csrf.py` (exempt safe local non-browser/test requests or provide `/api/v1/auth/csrf-token` cleanly) and `rate_limit.py` (configurable per-environment limits) without weakening browser CSRF protection.

## Files Affected / DB / API / Dependencies / Security / Performance / Tests / Acceptance Criteria
- **Files**: `backend/company/worker.py`, `backend/core/csrf.py`, `backend/core/rate_limit.py`, `backend/security/autonomous.py`.
- **Tests**: Verify disallowed tool call raises `SecurityBoundaryError`, cross-user `user_scope` access returns `404`, and all 93+ pytest tests pass.
