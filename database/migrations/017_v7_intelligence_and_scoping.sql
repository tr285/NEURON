-- Migration 017: NEURON TITAN X V7 — Memory Scoping, Employee Isolation & Execution Traces

-- 1. Add per-user and per-employee namespace scoping to persistent memories
ALTER TABLE memories ADD COLUMN user_scope TEXT NOT NULL DEFAULT 'default';
ALTER TABLE memories ADD COLUMN memory_namespace TEXT NOT NULL DEFAULT 'global';

CREATE INDEX IF NOT EXISTS idx_memories_user_namespace
    ON memories(user_scope, memory_namespace, lifecycle_status);
CREATE INDEX IF NOT EXISTS idx_memories_user_project
    ON memories(user_scope, project_id, lifecycle_status);

-- 2. Measurable employee execution & quality metrics (non-arbitrary, additive)
ALTER TABLE company_employees ADD COLUMN verifications_passed INTEGER NOT NULL DEFAULT 0;
ALTER TABLE company_employees ADD COLUMN rework_count INTEGER NOT NULL DEFAULT 0;
ALTER TABLE company_employees ADD COLUMN avg_execution_ms REAL NOT NULL DEFAULT 0.0;
ALTER TABLE company_employees ADD COLUMN escalation_count INTEGER NOT NULL DEFAULT 0;

-- 3. Traceable execution audit & verification table for every autonomous task run
CREATE TABLE IF NOT EXISTS company_execution_traces (
    execution_id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    project_id TEXT,
    task_id TEXT,
    employee_id TEXT NOT NULL,
    department_id TEXT NOT NULL,
    provider TEXT NOT NULL DEFAULT 'local-grounded',
    model_id TEXT NOT NULL DEFAULT 'neuron-deterministic-fallback',
    iterations INTEGER NOT NULL DEFAULT 1,
    tool_calls_json TEXT NOT NULL DEFAULT '[]',
    verification_status TEXT NOT NULL DEFAULT 'unverified',
    verification_notes TEXT NOT NULL DEFAULT '',
    latency_ms REAL NOT NULL DEFAULT 0.0,
    prompt_tokens INTEGER NOT NULL DEFAULT 0,
    completion_tokens INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_exec_traces_scope_task
    ON company_execution_traces(user_scope, task_id);
CREATE INDEX IF NOT EXISTS idx_exec_traces_scope_emp
    ON company_execution_traces(user_scope, employee_id, created_at DESC);
