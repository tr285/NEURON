# NEURON TITAN X — V7 Target Architecture

## 1. Core Architectural Principle
Evolve the existing FastAPI + SQLite + React/Three.js + Tauri codebase incrementally — **zero destructive rewrites, zero database resets, 100% backward compatibility** with existing migrations (`001–016`) and tests (`95 passed`).

```mermaid
flowchart TD
    User["User Command / UI / Voice"] --> Orch["Neural Core: Intelligence Orchestrator"]
    Orch --> Router["Complexity & Team Router (Smallest Effective Team)"]
    Router --> Plan["DAG Task Planner & Decomposer"]
    Plan --> Exec["Bounded Employee Reasoning Loop (120 Specialists)"]
    Exec <--> Tools["Permissioned Tool Dispatcher (tools_allowlist + Approval Gates)"]
    Exec <--> Ctx["Context Engineering Engine (Ranked, Scoped, Token-Budgeted)"]
    Ctx <--> Mem["Scoped Memory Engine (user_scope + employee namespace)"]
    Ctx <--> KG["Unified Organizational Knowledge Graph"]
    Exec --> Verify["Independent Verification & Peer Review Gate"]
    Verify --> Learn["Controlled 8-Stage Self-Learning & Versioned Playbooks"]
    Verify --> Twin["Unified 3D Living World + Neural Command Center"]
```

---

## 2. Unified 120-Employee Intelligence Architecture (`backend/company/`)

### A. Bounded Agentic Execution Lifecycle (`backend/company/reasoning_loop.py`)
Every employee task runs inside a strict `ExecutionContext` with hard resource budgets (`max_iterations=3`, `max_tool_calls=6`, `max_context_tokens=4000`, `timeout_seconds=60`):
1. **PERCEIVE & UNDERSTAND**: Parse objective, success criteria, department role, and constraints.
2. **RETRIEVE CONTEXT**: Pull ranked memories (scoped to `user_scope` + `employee.memory_namespace` + `department`), validated lessons, knowledge graph neighbors, and upstream deliverables.
3. **PLAN & DECOMPOSE**: Generate structured subtasks (`id`, `objective`, `required_tools`, `verification_criteria`) for complex tasks.
4. **SELECT & EXECUTE TOOLS**: Dispatch ONLY tools explicitly listed in `employee.tools_allowlist` and authorized by `AutonomousPermissionManager` (`repo_search`, `read_file_excerpt`, `memory_query`, `graph_neighbors`, `security_scan`, `run_tests`, `coding_plan`). Wrap all tool outputs in explicit untrusted-data delimiters to defend against prompt injection.
5. **OBSERVE & SYNTHESIZE**: Produce concrete deliverable + traceable `execution_id` + decision summary (no raw private chain-of-thought exposed).
6. **INDEPENDENT VERIFICATION**: Route deliverable to an **independent Reviewer employee** (e.g., QA Lead for Engineering, Security Lead for Auth/Infra, CTO/COO for Executive) to verify requirements, evidence, and safety before marking `validation_passed = 1`.
7. **REFLECT & LEARN**: Record verified outcomes, measurable metrics (`verification_passed`, `rework_count`, `tool_calls`, `latency_ms`), and gated instruction proposals.

### B. Dynamic Orchestrator & Concurrency Control (`backend/company/orchestrator.py`)
- **Smallest-Effective-Team Routing**:
  - `simple` → 1 best-matched specialist + lightweight automated verification.
  - `medium` → 2–3 specialists (e.g. Engineering + QA, or Security + Engineering) with peer review.
  - `complex` → Multi-department DAG with parallel execution for independent tiers and per-resource locks (`threading.Lock` keyed by `project_id` / file path).
  - `high_risk` → Mandatory human approval gate (`waiting_approval`) before destructive/external actions.

### C. Scoped Memory & Organizational Knowledge Graph (Migration `017_v7_intelligence_and_scoping.sql`)
- Add `user_scope` and `memory_namespace` columns (with indexes, defaulting to `'default'` for zero data loss) to `memories`.
- Sync `company_departments`, `company_employees`, `company_projects`, and `company_tasks` into `KnowledgeGraphEngine` with typed edges (`WORKS_IN`, `REPORTS_TO`, `ASSIGNED_TO`, `DEPENDS_ON`, `APPROVED_BY`, `EXECUTED_BY`).
- Add `company_execution_traces` table storing traceable `execution_id`, tool calls, verification verdict, token usage, and latency per task.

### D. Unified Enterprise UI/UX Design System (`apps/desktop/src/`)
- Standardize all pages on the V7 Design Tokens (`#080B12` canvas, `#101722` primary surface, `#172230` secondary surface, `#F4F7FB` primary text, `#8A97A8` muted text, `#48DDF5` electric cyan, `#3987FF` neural blue, Space Grotesk + Inter).
- Unify top-bar `activeAgents` to read real TITAN X 120-employee status (eliminating legacy 6-agent mismatch).
- Add **Neural Core Execution Trace Inspector** so users can inspect every task's `execution_id`, plan, tool calls, independent verification verdict, and model/provider routing.
