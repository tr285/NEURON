-- Migration 020: NEURON TITAN X — Employee Model Assignments & Inference Audit Log
-- Adds per-employee primary/fallback model configuration and a log of every
-- inference request (free-only policy enforcement & usage tracking).

-- 1. Per-employee model configuration (primary + fallback model).
--    Does NOT alter company_employees; the 120-employee registry is preserved.
CREATE TABLE IF NOT EXISTS employee_model_assignments (
    id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    employee_id TEXT NOT NULL,
    primary_model_id TEXT NOT NULL,
    primary_provider TEXT NOT NULL DEFAULT 'openrouter',
    fallback_model_id TEXT NOT NULL,
    fallback_provider TEXT NOT NULL DEFAULT 'openrouter',
    role_category TEXT NOT NULL DEFAULT 'general',
    task_permissions_json TEXT NOT NULL DEFAULT '[]',
    is_active INTEGER NOT NULL DEFAULT 1,
    usage_count INTEGER NOT NULL DEFAULT 0,
    last_used_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (user_scope, employee_id)
);

CREATE INDEX IF NOT EXISTS idx_emp_model_assign_scope ON employee_model_assignments(user_scope, employee_id);
CREATE INDEX IF NOT EXISTS idx_emp_model_assign_primary ON employee_model_assignments(primary_model_id);
CREATE INDEX IF NOT EXISTS idx_emp_model_assign_active ON employee_model_assignments(user_scope, is_active);

-- 2. Inference request log — records every model inference call for quota,
--    cost, latency, and free-only policy auditing. No API keys are stored here.
CREATE TABLE IF NOT EXISTS company_inference_log (
    id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    employee_id TEXT,
    task_id TEXT,
    provider_name TEXT NOT NULL,
    model_id TEXT NOT NULL,
    is_free_tier INTEGER NOT NULL DEFAULT 1,
    cost_usd REAL NOT NULL DEFAULT 0.0,
    prompt_tokens INTEGER NOT NULL DEFAULT 0,
    completion_tokens INTEGER NOT NULL DEFAULT 0,
    latency_ms REAL NOT NULL DEFAULT 0.0,
    status TEXT NOT NULL CHECK (status IN ('success','failed','rate_limited','fallback_local','blocked_quota')),
    error_message TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_inference_log_scope ON company_inference_log(user_scope, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_inference_log_emp ON company_inference_log(employee_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_inference_log_model ON company_inference_log(model_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_inference_log_status ON company_inference_log(status);
