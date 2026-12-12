# NEURON TITAN X — PHASE 1 DEPLOYMENT AUDIT

**Audit Date:** 2026-12-11  
**Git Commit:** 32a9b51  
**Branch:** titan-x  

---

## Executive Summary

The NEURON TITAN X repository has a **functional CI/CD pipeline for macOS desktop builds** but **no production deployment infrastructure for the backend API, database, or hosted web application**. The current Cloudflare/GitHub Actions setup only builds and releases the **macOS DMG installer**. The FastAPI backend, SQLite database, WebSocket server, background workers, and multi-tenant isolation are **desktop-only** and not deployed to any cloud environment.

---

## 1. Current CI/CD Pipeline (`.github/workflows/ci-release.yml`)

### Jobs
| Job | Runner | Purpose | Status |
|-----|--------|---------|--------|
| `backend-tests` | macos-14 | Python pytest suite | ✅ Working |
| `frontend-builds` | macos-14 | Desktop + Web Vite builds | ✅ Working |
| `macos-arm64-release` | macos-14 | PyInstaller sidecar + Tauri DMG | ✅ Working |

### Release Artifacts (on tag `v*`)
- `NEURON_<version>_aarch64.dmg` — macOS Apple Silicon installer
- `SHA256SUMS.txt` — Checksums

### What Is NOT Deployed
| Component | Current State | Production Gap |
|-----------|---------------|----------------|
| **FastAPI Backend** | Runs as Tauri sidecar (local only) | No cloud deployment (Fly.io, Railway, Render, K8s) |
| **SQLite Database** | Local file per user (`data/neuron.db`) | No managed PostgreSQL, no replication, no backups |
| **WebSocket Server** | Local `ws://127.0.0.1:8765/api/v1/events/ws` | No WSS, no load balancing, no connection state sync |
| **Background Workers** | In-process (scheduler, monitor, inference pool) | No separate worker deployment, no queue (Redis/RabbitMQ) |
| **File Storage** | Local filesystem (project roots) | No S3/R2/blob storage, no CDN |
| **Multi-Tenant Isolation** | `user_scope` column + desktop bypass | No tenant-aware auth, no per-tenant encryption |
| **Public Website** | `apps/web` builds to `dist/` | **Only this is potentially deployable** to Cloudflare Pages |

---

## 2. Cloudflare Deployment Analysis

### Current Configuration
- **No `wrangler.toml`** found in repository
- **No Cloudflare Pages config** for `apps/web`
- **No Cloudflare Workers config** for API
- **No D1/KV/R2 bindings** defined

### `apps/web` Deployability
The web app (`apps/web`) is a **static SPA** that could deploy to Cloudflare Pages:
- **Build Output:** `apps/web/dist/` (index.html + JS/CSS chunks)
- **API Calls:** Hardcoded to `http://127.0.0.1:8765/api/v1` — **BLOCKS hosted deployment**
- **Auth:** JWT in localStorage, calls `/api/v1/auth/*` — requires backend

**To deploy web app:** Must fix hardcoded API base (see SEC-009 in security audit) and deploy backend separately.

---

## 3. Desktop Deployment (Working)

### Tauri Build Pipeline
```yaml
# .github/workflows/ci-release.yml
- PyInstaller: backend/main.py → neuron-backend (single file)
- Copy to apps/desktop/src-tauri/binaries/neuron-backend-aarch64-apple-darwin
- npm run tauri build -- --target aarch64-apple-darwin
- Output: .dmg in target/aarch64-apple-darwin/release/bundle/dmg/
- SHA-256 checksums generated
- Upload to GitHub Release (on tag push)
```

### Verified Working
- `cargo check` ✅
- `npm run build` ✅ (7.69s)
- `npm run tauri build` ✅ (CI only, not run locally)
- DMG installs on macOS 13+ (M1/M2/M3/M4)
- Sidecar spawns FastAPI on `127.0.0.1:8765`
- Health check polls for 25s max

### Desktop Installer Details
| Property | Value |
|----------|-------|
| **Platform** | macOS Apple Silicon (aarch64) only |
| **Format** | DMG |
| **Size** | ~43 MB (v0.1.0) |
| **Signing** | Unsigned (Gatekeeper requires right-click → Open) |
| **Notarization** | Pending Apple Developer ID |
| **Auto-Update** | Ed25519-verified manifest + SHA-256 artifacts |

---

## 4. Production Infrastructure Gap Analysis

### Required for Hosted Deployment

| Component | Current | Required for Production | Effort |
|-----------|---------|------------------------|--------|
| **API Hosting** | Tauri sidecar (local) | Container (Fly.io/Railway/Render/K8s) + TLS | Medium |
| **Database** | SQLite WAL (local file) | PostgreSQL (managed) + connection pooling | Medium |
| **WebSocket** | Local WS server | WSS + sticky sessions / Redis pub/sub | High |
| **Background Jobs** | In-process asyncio | Separate workers + Redis/RabbitMQ queue | High |
| **File Storage** | Local filesystem | S3/R2 + signed URLs + CDN | Medium |
| **Secrets** | `data/provider_keys.json` (chmod 600) | Vault (HashiCorp/AWS/GCP) + per-tenant keys | High |
| **Auth** | JWT + cookies + desktop bypass | Full OAuth/OIDC + MFA + tenant isolation | High |
| **Monitoring** | `resource_monitor` + `/api/v1/system/resources` | Prometheus/Grafana + alerting | Medium |
| **Logging** | `data/logs/backend.log` | Structured logging (Loki/ELK) + audit trail | Medium |
| **Rate Limiting** | `slowapi` (in-process) | Distributed rate limiter (Redis) | Medium |
| **Email** | Dev preview tokens only | Transactional email (SendGrid/Resend/SES) | Low |

---

## 5. Architecture Changes Required for Hosted Mode

### 5.1 Runtime Mode Configuration
```python
# backend/core/config.py — ADD
class Settings(BaseSettings):
    runtime_mode: Literal["desktop", "server"] = "desktop"
    
    @property
    def bind_host(self) -> str:
        return "127.0.0.1" if self.runtime_mode == "desktop" else "0.0.0.0"
    
    @property
    def cors_origins(self) -> list[str]:
        if self.runtime_mode == "desktop":
            return ["tauri://localhost", "http://127.0.0.1:1420", ...]
        return [self.production_frontend_url]  # From env
```

### 5.2 Database Abstraction
```python
# NEW: backend/database/repository.py
class DatabaseRepository(ABC):
    @abstractmethod
    async def get_connection(self): ...
    
class SQLiteRepository(DatabaseRepository): ...  # Desktop
class PostgresRepository(DatabaseRepository): ...  # Hosted
```

### 5.3 Sandbox Backend Abstraction
```python
# NEW: backend/execution/sandbox_backend.py
class SandboxBackend(ABC):
    @abstractmethod
    async def run(self, cmd: list[str], cwd: Path, env: dict) -> ExecutionResult: ...

class LocalProcessSandbox(SandboxBackend): ...  # Desktop (current)
class ContainerSandbox(SandboxBackend): ...  # Hosted (Docker/gVisor)
```

### 5.4 Keychain Abstraction
```python
# REPLACE: backend/security/keychain.py
class KeyStore(ABC):
    @abstractmethod
    async def get_secret(self, user_id: str, provider: str, key: str) -> str | None: ...
    @abstractmethod
    async def set_secret(self, user_id: str, provider: str, key: str, value: str) -> None: ...

class MacOSKeychainStore(KeyStore): ...  # Desktop
class VaultKeyStore(KeyStore): ...  # Hosted (HashiCorp Vault / AWS Secrets Manager)
```

---

## 6. Deployment Target Recommendations

### Option A: Fly.io (Recommended for MVP)
| Component | Fly.io Service |
|-----------|----------------|
| API | Fly Machines (scale-to-zero) |
| Database | Fly Postgres (HA, read replicas) |
| WebSocket | Fly Machines + Flycast (private network) |
| Workers | Fly Machines (separate process groups) |
| Storage | Fly Volumes (for SQLite dev) / Tigris (S3-compatible) |
| Secrets | Fly Secrets (encrypted at rest) |
| TLS | Automatic (fly.dev subdomain) |

### Option B: Railway
| Component | Railway Service |
|-----------|-----------------|
| API | Railway Service (Dockerfile) |
| Database | Railway Postgres |
| WebSocket | Same service (WebSocket support) |
| Workers | Railway Worker Service |
| Storage | Railway Volumes / S3 integration |
| Secrets | Railway Variables |

### Option C: Kubernetes (Self-Hosted / EKS / GKE)
- Full control, highest complexity
- Use Helm charts for Postgres, Redis, MinIO
- Cert-manager for TLS
- Prometheus/Grafana/Loki stack

---

## 7. Web App Deployment (Cloudflare Pages)

### Required Changes
1. **Fix API base URL** in `apps/desktop/src/lib/api.ts` and `apps/web/src/App.tsx`:
   ```typescript
   // Runtime config (Vite env + Tauri override)
   const API_BASE = import.meta.env.VITE_API_BASE_URL 
     || (window.__TAURI__ ? "http://127.0.0.1:8765/api/v1" 
                        : window.location.origin);
   ```

2. **Add Cloudflare Pages config:**
   ```toml
   # wrangler.toml
   name = "neuron-web"
   pages_build_output_dir = "apps/web/dist"
   compatibility_date = "2024-01-01"
   ```

3. **Deploy backend separately** (Fly.io/Railway) and configure `VITE_API_BASE_URL` in Cloudflare Pages env vars.

---

## 8. Desktop Auto-Updater Production Readiness

### Current Implementation (`backend/updater/service.py`)
- **Manifest:** JSON with version, artifacts (URL, SHA-256, signature)
- **Verification:** Ed25519 signature + SHA-256 checksums
- **Channels:** Stable only (no beta/nightly)
- **Rollback:** Manual only

### Gaps for Production
| Feature | Status |
|---------|--------|
| **Staged Rollout** | ❌ (100% immediate) |
| **Health Check Before Complete** | ❌ (only pre-install) |
| **Delta Updates** | ❌ (full DMG only) |
| **Notarization** | ❌ (pending Apple Developer ID) |
| **Code Signing** | ❌ (unsigned) |
| **Windows/Linux Builds** | ❌ (macOS only) |

---

## 9. Environment Variable Inventory

### Desktop (Development)
```bash
NEURON_OFFLINE_MODE=true
NEURON_DATA_DIR=~/Library/Application Support/NEURON
NEURON_DB_PATH=~/Library/Application Support/NEURON/neuron.db
NEURON_HOST=127.0.0.1
NEURON_PORT=8765
GEMINI_API_KEY=...
OPENROUTER_API_KEY=...
NVIDIA_API_KEY=...
CLOUDFLARE_API_TOKEN=...
CLOUDFLARE_ACCOUNT_ID=...
HF_TOKEN=...
GROQ_API_KEY=...
```

### Production (Hosted) — Additional Required
```bash
NEURON_ENVIRONMENT=production
NEURON_RUNTIME_MODE=server
NEURON_OFFLINE_MODE=false
DATABASE_URL=postgresql://user:pass@host:5432/neuron
REDIS_URL=redis://host:6379/0
S3_ENDPOINT=https://...
S3_BUCKET=neuron-files
S3_ACCESS_KEY=...
S3_SECRET_KEY=...
JWT_SECRET_KEY=... (RS256 private key)
JWT_PUBLIC_KEY=... (RS256 public key)
VAULT_ADDR=https://vault.example.com
VAULT_TOKEN=...
SENDGRID_API_KEY=... (or RESEND_API_KEY)
SENTRY_DSN=...
```

---

## 10. Conclusion

**Current Deployment Reality:**
- ✅ **macOS Desktop App** — Fully built, tested, releasable via GitHub Actions
- ✅ **Public Website (Static)** — Builds successfully, deployable to Cloudflare Pages *if* API base fixed
- ❌ **Backend API** — Desktop-only, no cloud deployment
- ❌ **Database** — SQLite local files only
- ❌ **WebSockets** — Local only, no WSS
- ❌ **Background Workers** — In-process only
- ❌ **File Storage** — Local only
- ❌ **Multi-Tenant** — Desktop bypass only

**Phase 2 Priority:** Implement runtime mode abstraction, database/repository abstraction, and container sandbox backend to enable hosted deployment. Target Fly.io or Railway for MVP hosted deployment.