# NEURON TITAN X — PHASE 1 TARGET ARCHITECTURE

**Audit Date:** 2026-12-11  
**Git Commit:** 32a9b51  
**Branch:** titan-x  

---

## Executive Summary

This document proposes the **target architecture** for NEURON TITAN X based on the Phase 1 audit findings. The architecture unifies three currently-disconnected subsystems (120-employee company, autonomous coding engine, 3D Living World) into a single **end-to-end engineering loop** with environment-agnostic deployment (desktop + hosted web).

**Principle:** Preserve and extend existing components; replace only where fundamentally insufficient.

---

## 1. High-Level Target Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                    NEURON TITAN X UNIFIED CLIENT (React + Vite)                     │
│  ┌─────────────────────┐  ┌─────────────────────┐  ┌─────────────────────────────┐  │
│  │  NEURON Studio IDE  │  │  Executive Command  │  │    Living World 3D HQ       │  │
│  │  - File Tree + CRUD │  │  - Objective Dispatch│  │  - 120 Real Employees     │  │
│  │  - Monaco + Diff    │  │  - 10-Phase Pipeline │  │  - Real Work States       │  │
│  │  - xterm.js PTY     │  │  - Approval Gates    │  │  - Click → Studio/Logs    │  │
│  │  - Live App Preview │  │  - Quota/Cost Monitor│  │  - Zero Simulated Data    │  │
│  └──────────┬───────────┘  └──────────┬───────────┘  └──────────────┬────────────┘  │
│             │                         │                               │             │
│             └──────────────┬────────────┴───────────────────────────┘             │
│                            ▼                                                    │
│              HTTPS + WSS (Bearer/Cookie JWT, per-user tenant scope)              │
│                            ▼                                                    │
└────────────────────────────┼────────────────────────────────────────────────────┘
                             │
         ┌───────────────────┼───────────────────┐
         ▼                   ▼                   ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│  DESKTOP MODE   │ │  HOSTED MODE    │ │  SHARED CORE    │
│  (Tauri Shell)  │ │  (Browser)      │ │  (Library)      │
├─────────────────┤ ├─────────────────┤ ├─────────────────┤
│ Loopback bind   │ │ 0.0.0.0 + TLS   │ │ FastAPI App     │
│ SQLite WAL      │ │ PostgreSQL      │ │ EventBus        │
│ Local Process   │ │ Container       │ │ ToolRegistry    │
│ Sandbox         │ │ Sandbox (Docker/│ │ FilePatchEngine │
│ MacOS Keychain  │ │  gVisor)        │ │ ExecutionEngine │
│ 127.0.0.1:8765  │ │ Vault (KMS)     │ │ GitManagement   │
└─────────────────┘ └─────────────────┘ └─────────────────┘
```

---

## 2. Component Disposition Matrix

| Current Component | Status | Action | Rationale |
|-------------------|--------|--------|-----------|
| **120 Employee Registry** (`company_employees`, `catalog.py`) | ✅ **Preserve** | Extend with fallback chains | Fully seeded, verified, complete |
| **Department/Floor Registry** | ✅ **Preserve** | No change | 12 depts, 11 floors correct |
| **Company Orchestrator** (sync) | ❌ **Replace** | Deprecate → Unified async workforce | Duplicate path, no tool calling |
| **ConcurrentWorkforceEngine** | ⚠️ **Repair** | Add tool-calling loop, enforce allowlist | Core async engine, needs execution |
| **UnifiedProjectBuilder** | ⚠️ **Repair** | Wire to real tools + approval gates | Generates prose, not code |
| **ToolRegistry** (18 tools) | ⚠️ **Extend** | Add 7 workspace tools + allowlist enforcement | Missing file/git/search tools |
| **FilePatchEngine** | ✅ **Preserve** | Integrate into employee loop | Works for coding engine |
| **ExecutionEngine/SandboxExecutor** | ⚠️ **Abstract** | `SandboxBackend` interface (Local/Container) | Hosted needs container isolation |
| **GitManagementEngine** | ✅ **Preserve** | Expose via Studio Git panel | Works for coding engine |
| **VerificationGate** | ⚠️ **Repair** | Run real commands, attach exit codes | Currently passes empty command list |
| **OnlineModelRegistry** | ⚠️ **Extend** | Register local providers, per-model rate limits | Local providers missing |
| **ModelRouter** | ⚠️ **Extend** | Add `supports_tool_calling`, `Retry-After`, cross-provider fallback | Critical for agents |
| **InferencePool** | ⚠️ **Extend** | Add `LocalModelAdapter` as Tier 0 | Local providers not wired |
| **EmployeeModelService** | ⚠️ **Repair** | Per-employee fallback chains, multi-provider | Hardcoded to OpenRouter |
| **Living World Bridge** | ❌ **Replace** | Remove simulation, align contract, stream events | Simulated data, contract mismatch |
| **HQHumanWorkforce3D** | ✅ **Preserve** | Extend visual states, fix data binding | Tiered rendering works well |
| **WorldCameraRig** | ✅ **Preserve** | No change | 28 modes, excellent UX |
| **Character Animation Pipeline** | ✅ **Preserve** | Map to new realistic models (Phase 3) | Retargeting works |
| **Desktop App (Tauri)** | ✅ **Preserve** | Add runtime mode config | Working, signed DMG pipeline |
| **Web App (SPA)** | ⚠️ **Repair** | Fix API base config, deploy to Cloudflare Pages | Hardcoded localhost |
| **Auth Service** | ⚠️ **Extend** | Multi-tenant, OAuth/OIDC, MFA | Desktop bypass only |
| **Database** | ⚠️ **Abstract** | `DatabaseRepository` (SQLite/Postgres) | Hosted needs Postgres |
| **Secrets/Keychain** | ❌ **Replace** | `KeyStore` abstraction (MacOS/Vault) | Plaintext JSON not prod-ready |

---

## 3. Detailed Target Architecture

### 3.1 Unified Client (React + Vite)

#### Runtime Configuration (NEW)
```typescript
// apps/shared/runtimeConfig.ts (NEW - shared by desktop + web)
export function getApiBase(): string {
  // Priority: Vite env → Tauri override → Window origin
  if (import.meta.env.VITE_API_BASE_URL) {
    return import.meta.env.VITE_API_BASE_URL;
  }
  if (typeof window !== 'undefined' && window.__TAURI__) {
    return 'http://127.0.0.1:8765/api/v1';
  }
  return window.location.origin; // Hosted: same-origin
}

export function getWsBase(): string {
  const http = getApiBase();
  return http.replace(/^http/, 'ws') + '/events/ws';
}
```

#### NEURON Studio IDE (Evolved from AutonomousCodingPage)
| Feature | Current | Target |
|---------|---------|--------|
| File Tree | Read-only FTS5 list | Hierarchical lazy-loaded (`GET /projects/{id}/tree`) |
| Editor | None | **Monaco Editor** (`@monaco-editor/react`) + DiffEditor |
| Terminal | Read-only logs | **xterm.js PTY** (`@xterm/xterm`) + WebSocket stream |
| Git | Badge only | **Git Panel**: status, diff, commit, branch, rollback |
| Preview | None | **Managed Dev Server** + sandboxed iframe + console bridge |
| AI Chat | Single textarea | **Multi-turn panel** with streaming + tool-call inspection |
| Multi-Agent | 6 static badges | **Live panel**: 120 employees, file locks, thinking stages |

#### Executive Command (Preserve + Extend)
- Keep 10-phase pipeline UI
- Add real-time cost/quota monitoring
- Link approval gates to Studio diffs

#### Living World 3D (Preserve + Repair Data Binding)
- Keep tiered rendering (rigged + instanced)
- Replace simulation with real `WorkActivity` events
- Map all 14+ work states to visual signatures
- Click employee → open Studio at their active file/terminal

---

### 3.2 Backend Services (FastAPI)

#### Runtime Mode Configuration (NEW)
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
        return [self.production_frontend_url]
    
    @property
    def require_auth(self) -> bool:
        return self.runtime_mode == "server" or self.environment == "production"
```

#### Database Abstraction (NEW)
```python
# backend/database/repository.py (NEW)
class DatabaseRepository(ABC):
    @abstractmethod
    async def execute(self, query: str, params: tuple) -> Any: ...
    @abstractmethod
    async def fetchall(self, query: str, params: tuple) -> list[dict]: ...
    @abstractmethod
    async def fetchone(self, query: str, params: tuple) -> dict | None: ...
    @abstractmethod
    def transaction(self) -> AsyncContextManager: ...

class SQLiteRepository(DatabaseRepository): ...  # Desktop (current)
class PostgresRepository(DatabaseRepository): ...  # Hosted (asyncpg + pool)
```

#### Sandbox Backend Abstraction (NEW)
```python
# backend/execution/sandbox_backend.py (NEW)
class SandboxBackend(ABC):
    @abstractmethod
    async def run(
        self, 
        cmd: list[str], 
        cwd: Path, 
        env: dict,
        limits: ResourceLimits,
        stdin: str | None = None
    ) -> ExecutionResult: ...

class LocalProcessSandbox(SandboxBackend): ...  # Desktop (current subprocess)
class ContainerSandbox(SandboxBackend): ...  # Hosted (Docker/gVisor/Firecracker)

class SandboxManager:
    def __init__(self, backend: SandboxBackend): ...
    async def execute_tool(self, tool: Tool, params: dict, context: ToolContext) -> ToolResult: ...
```

#### KeyStore Abstraction (NEW)
```python
# backend/security/keystore.py (NEW - replaces keychain.py)
class KeyStore(ABC):
    @abstractmethod
    async def get_secret(self, user_id: str, provider: str, key: str) -> str | None: ...
    @abstractmethod
    async def set_secret(self, user_id: str, provider: str, key: str, value: str) -> None: ...
    @abstractmethod
    async def delete_secret(self, user_id: str, provider: str, key: str) -> bool: ...
    @abstractmethod
    async def list_keys(self, user_id: str) -> list[str]: ...

class MacOSKeyStore(KeyStore): ...  # Desktop (current, with encryption)
class VaultKeyStore(KeyStore): ...  # Hosted (HashiCorp Vault / AWS Secrets Manager)
```

#### Unified Workforce Engine (REPAIR)
```python
# backend/company/workforce_engine.py — MAJOR REPAIR
class UnifiedWorkforceEngine:
    """Single async engine replacing both CompanyOrchestrator and ConcurrentWorkforceEngine"""
    
    def __init__(
        self,
        tool_registry: ToolRegistry,
        sandbox: SandboxManager,
        patch_engine: FilePatchEngine,
        git_engine: GitManagementEngine,
        verification_gate: VerificationGate,
        model_router: ModelRouter,
        inference_pool: InferencePool,
        event_bus: EventBus,
        living_world_bridge: LivingWorldBridge,
        permission_manager: AutonomousPermissionManager,
    ): ...
    
    async def execute_employee_task(
        self,
        employee: CompanyEmployee,
        task: CompanyTask,
        context: TaskContext
    ) -> TaskResult:
        """Iterative tool-calling loop with real execution"""
        # 1. Check employee.tools_allowlist_json
        # 2. Build system prompt with allowed tools
        # 3. Loop: ModelRouter.route_and_generate() → parse tool calls
        # 4. For each tool: permission check → sandbox execution → result
        # 5. VerificationGate runs real test/lint/build
        # 6. FilePatchEngine applies changes with checkpoint
        # 7. Emit WorkActivity events to LivingWorldBridge + EventBus
        # 8. Record in company_inference_log + project_file_changes
```

#### Living World Bridge (REPLACE)
```python
# backend/autonomous/living_world_bridge.py — COMPLETE REPLACE
class LivingWorldBridge:
    """Real-time bridge: NO SIMULATION, strict contract"""
    
    def __init__(self, event_bus: EventBus, db: DatabaseRepository): ...
    
    async def emit_work_activity(self, activity: WorkActivity) -> None:
        """Called by ALL executors: workforce, coding, sandbox, tools"""
        # Validate contract matches WorkActivityVisual.tsx
        # employee_id (UUID), task_type (enum), timestamp (ISO), 
        # build_status: {status, last_run}, test_status, deploy_status,
        # modified_files: [], active_tool: str, progress: float
        
        # Store in DB (user_scope filtered)
        # Broadcast via EventBus (WebSocket)
    
    def get_visual_state(self, user_scope: str) -> LivingWorldVisualState:
        """DB-backed, NO get_simulated_activity()"""
        # Query recent WorkActivity events
        # Aggregate per employee
        # Return typed contract
```

---

### 3.3 AI Inference Plane (EXTEND)

#### Model Capability Extensions
```python
# backend/cognitive/online_registry.py — ADD to ModelCapability
@dataclass
class ModelCapability:
    # ... existing fields ...
    supports_tool_calling: bool = False      # NEW
    max_output_tokens: int = 4096            # NEW
    cost_per_1m_input_usd: float = 0.0       # NEW
    cost_per_1m_output_usd: float = 0.0      # NEW
```

#### Local Provider Registration (NEW)
```python
# backend/cognitive/online_registry.py — ADD to OnlineModelRegistry.__init__
async def register_local_providers(self) -> None:
    """Register discovered Ollama/llama.cpp/MLX/ONNX models as Tier 0"""
    from backend.cognitive.local_providers import (
        OllamaAdapter, LlamaCppAdapter, MLXAdapter, ONNXAdapter
    )
    from backend.cognitive.model_discovery import discover_free_models
    
    local_models = await discover_free_models(include_ollama=True)
    for model in local_models:
        # Register in DB with provider_name="local", tier="local"
        # Add to registry with adapter instance
```

#### Employee Fallback Chains (REPAIR)
```python
# backend/company/employee_model_service.py — REPAIR
@dataclass
class EmployeeModelAssignment:
    employee_id: str
    primary_provider: str
    primary_model: str
    fallback_chain: list[ModelFallback]  # NEW: ordered list
    rate_limit_tier: str  # NEW: reasoning/standard/fast/local
    task_permissions: list[str]
    
@dataclass
class ModelFallback:
    provider: str
    model: str
    trigger: Literal["rate_limit", "failure", "cost", "capability"]
```

#### Rate Limit Engine (REPAIR)
```python
# backend/cognitive/online_registry.py — REPAIR record_failure
def record_failure(self, provider_name: str, error: ProviderError) -> None:
    # Parse Retry-After header
    # Exponential backoff with jitter
    # Per-model counters (not just per-provider)
    # Auto-expiry of cooldown
    # Cross-provider fallback trigger
```

---

### 3.4 Deployment Architecture

#### Desktop (Current — Preserve)
| Component | Technology |
|-----------|------------|
| Shell | Tauri 2 (Rust) |
| Backend | PyInstaller sidecar (FastAPI + all deps) |
| Database | SQLite WAL (per-user `~/Library/Application Support/NEURON/neuron.db`) |
| Secrets | Encrypted `MacOSKeyStore` (AES-GCM + Keychain) |
| Network | Loopback only (`127.0.0.1:8765`) |
| Updates | Ed25519-signed manifest + SHA-256 DMG |

#### Hosted (NEW — Phase 2 Target)
| Component | Technology (Recommended) |
|-----------|-------------------------|
| API | Fly.io Machines (scale-to-zero) / Railway |
| Database | Fly Postgres / Railway Postgres (HA, read replicas) |
| WebSocket | Same service + Flycast / Redis pub/sub |
| Workers | Separate Machine/Service process groups |
| File Storage | Tigris (S3-compatible) / Cloudflare R2 |
| Secrets | HashiCorp Vault / Fly Secrets / AWS Secrets Manager |
| TLS | Automatic (Fly.dev / Railway.app) + Custom domain |
| Monitoring | Prometheus + Grafana Cloud / Datadog |
| Logging | Loki / Datadog / ELK |
| Email | Resend / SendGrid / SES |

#### Web App Deployment (Cloudflare Pages)
```toml
# wrangler.toml (NEW)
name = "neuron-web"
pages_build_output_dir = "apps/web/dist"
compatibility_date = "2024-01-01"

[vars]
VITE_API_BASE_URL = "https://api.neuron.example.com/api/v1"
```

---

## 4. Migration Strategy

### Phase 2A: Core Unification (Weeks 1-4)
1. **Runtime mode config** + unified API client
2. **UnifiedWorkforceEngine** with tool-calling loop
3. **7 workspace tools** + allowlist enforcement
4. **VerificationGate** runs real commands
5. **LivingWorldBridge** replacement (no simulation, correct contract)
6. **Event producers** wired in all executors

### Phase 2B: AI Infrastructure (Weeks 5-8)
1. **Local provider registration** in registry/router
2. **Employee fallback chains** + cross-provider routing
3. **Rate limit engine** with `Retry-After` + backoff
4. **Model capability extensions** (tool_calling, max_output_tokens)
5. **InferencePool** with LocalModelAdapter as Tier 0

### Phase 2C: Studio MVP (Weeks 9-12)
1. **Monaco Editor** + DiffEditor integration
2. **xterm.js PTY** WebSocket stream
3. **File Tree** with CRUD API
4. **Git Panel** + checkpoints
5. **Live Preview** (dev server + iframe)
6. **Multi-Agent Panel** (locks, thinking stages)

### Phase 3: Hosted Deployment (Weeks 13-16)
1. **DatabaseRepository** abstraction (PostgreSQL)
2. **SandboxBackend** abstraction (ContainerSandbox)
3. **KeyStore** abstraction (VaultKeyStore)
4. **Fly.io/Railway** deployment configs
4. **Cloudflare Pages** for web app
5. **Multi-tenant auth** (OAuth/OIDC, MFA)
6. **Monitoring/Logging** stack

---

## 5. Preserved Components (No Changes Needed)

| Component | Reason |
|-----------|--------|
| `company_employees` / `catalog.py` / `registry.py` | 120 employees, 12 depts, 11 floors — complete & verified |
| `company_departments` / `company_floors` | Correct hierarchy |
| `FilePatchEngine` | Works, integrates with GitManagementEngine |
| `GitManagementEngine` | Works, checkpoint/rollback functional |
| `HQHumanWorkforce3D` tiered rendering | M1-optimized, proven architecture |
| `WorldCameraRig` 28 modes | Excellent UX, no changes needed |
| `characterAnimator` + `animationRetarget` | Procedural animation pipeline works |
| `bodyProfiles` + `characterCatalog120` | 120 unique profiles, map to new models later |
| `Tauri` desktop shell + sidecar pipeline | Working, signed DMG CI/CD |
| `scrypt` + JWT auth | Strong, standard |
| `Ed25519` updater verification | Supply-chain secure |

---

## 6. Replaced Components (Fundamentally Insufficient)

| Component | Replacement | Why Insufficient |
|-----------|-------------|------------------|
| `CompanyOrchestrator` (sync) | `UnifiedWorkforceEngine` (async) | No tool calling, threading model |
| `LivingWorldBridge` (simulation) | Real event-driven bridge | Fabricates data, contract mismatch |
| `MacOSKeychainStore` (plaintext) | `KeyStore` abstraction (Vault) | Not encrypted, not multi-tenant |
| `SandboxExecutor` (host process) | `SandboxBackend` (Container) | No network isolation, not multi-tenant |
| `OnlineModelRegistry` (cloud-only) | Extended with local providers | Misses Tier 0 free local inference |
| `ModelRouter` (no tool_calling) | Extended with tool_calling + fallback | Agents can't use tools reliably |
| `EmployeeModelService` (OpenRouter-only) | Multi-provider fallback chains | Single point of failure |
| Hardcoded API URLs | `runtimeConfig.ts` + `runtime_mode` | Blocks hosted deployment |

---

## 7. New Components Required

| Component | Purpose | Phase |
|-----------|---------|-------|
| `runtimeConfig.ts` / `runtime_mode` | Environment-agnostic API/WS config | 2A |
| `DatabaseRepository` (SQLite/Postgres) | DB abstraction for hosted | 3 |
| `SandboxBackend` (Local/Container) | Execution isolation abstraction | 3 |
| `KeyStore` (MacOS/Vault) | Secrets abstraction for hosted | 3 |
| `UnifiedWorkforceEngine` | Single async employee executor | 2A |
| `LivingWorldBridge` (real events) | Real-time 3D data pipeline | 2A |
| `LocalModelAdapter` + registration | Tier 0 free inference | 2B |
| `EmployeeModelAssignment` fallback chains | Cross-provider resilience | 2B |
| `WorkActivity` event schema | 14+ granular states | 2A |
| `Monaco` + `xterm.js` Studio | NEURON Studio IDE | 2C |
| `wrangler.toml` + Cloudflare Pages | Web app deployment | 3 |

---

## 8. Conclusion

The target architecture **unifies NEURON's three powerful but disconnected subsystems** into a single coherent platform that works identically on **local-first desktop** and **hosted multi-tenant web**. 

**Key architectural decisions:**
1. **Single async workforce engine** replaces dual orchestration paths
2. **Real tool-calling loop** for all 120 employees (not just 6 legacy agents)
3. **Tiered inference plane**: Local (Tier 0) → Cloud Free (Tier 1) → Cloud Paid (Tier 4, opt-in)
4. **Environment-agnostic core** with pluggable backends (DB, Sandbox, Secrets)
5. **Living World as real-time operational dashboard** — zero simulation, click-through to Studio

This architecture preserves the substantial existing investment (120 employees, coding engine, 3D world) while fixing the fundamental disconnects identified in the Phase 1 audit.