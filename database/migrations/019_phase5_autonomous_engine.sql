-- Migration 017: Phase 5 Extension A - Autonomous Technology Company Engine
-- Adds: employee_skills, company_teams, project_builder_workspaces, enhanced execution traces

-- Employee Skills Registry
CREATE TABLE IF NOT EXISTS employee_skills (
    id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    employee_id TEXT NOT NULL,
    skill_id TEXT NOT NULL,
    skill_category TEXT NOT NULL,  -- 'language', 'framework', 'tool', 'domain'
    proficiency INTEGER NOT NULL DEFAULT 1,  -- 1-5
    verified_at TEXT,
    verification_method TEXT,  -- 'test', 'peer_review', 'certification'
    evidence_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (user_scope, employee_id, skill_id)
);

CREATE INDEX IF NOT EXISTS idx_emp_skills_emp ON employee_skills(user_scope, employee_id);
CREATE INDEX IF NOT EXISTS idx_emp_skills_skill ON employee_skills(skill_id);

-- Team Formation for Cross-Department Collaboration
CREATE TABLE IF NOT EXISTS company_teams (
    id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    project_id TEXT NOT NULL,
    team_type TEXT NOT NULL,  -- 'software_product', 'ai_development', 'game_development', 'cloud_engineering', 'data_engineering', 'security_audit'
    name TEXT NOT NULL,
    lead_employee_id TEXT NOT NULL,
    member_ids_json TEXT NOT NULL DEFAULT '[]',
    shared_context_json TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'forming',  -- forming, active, completed, archived
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    completed_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_teams_project ON company_teams(user_scope, project_id);
CREATE INDEX IF NOT EXISTS idx_teams_status ON company_teams(status);

-- Project Builder Workspaces (Unified Project Builder phases)
CREATE TABLE IF NOT EXISTS project_builder_workspaces (
    id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    project_id TEXT NOT NULL,
    phase TEXT NOT NULL,  -- requirements, specs, architecture, wbs, development, testing, delivery
    artifacts_json TEXT NOT NULL DEFAULT '{}',
    verification_json TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'in_progress',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    completed_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_pbw_project ON project_builder_workspaces(user_scope, project_id);
CREATE INDEX IF NOT EXISTS idx_pbw_phase ON project_builder_workspaces(phase);

-- Enhanced Execution Traces (extend existing company_execution_traces)
-- Note: SQLite doesn't support ALTER TABLE ADD COLUMN easily, so we create a new table
-- and migrate data, or use a separate extended traces table

CREATE TABLE IF NOT EXISTS company_execution_traces_extended (
    execution_id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    project_id TEXT,
    task_id TEXT,
    employee_id TEXT,
    department_id TEXT,
    plan_json TEXT,              -- Structured plan from planning engine
    decisions_json TEXT,         -- Key decisions with rationale
    tool_calls_json TEXT,        -- All tool invocations with args/results
    artifacts_json TEXT,         -- Generated files, test results
    verification_json TEXT,      -- Verification steps & results
    rollback_point TEXT,         -- Git commit for rollback
    resource_usage_json TEXT,    -- CPU, memory, time per phase
    provider TEXT,
    model_id TEXT,
    iterations INTEGER DEFAULT 1,
    verification_status TEXT,
    verification_notes TEXT,
    latency_ms REAL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_exec_ext_proj ON company_execution_traces_extended(user_scope, project_id);
CREATE INDEX IF NOT EXISTS idx_exec_ext_task ON company_execution_traces_extended(task_id);
CREATE INDEX IF NOT EXISTS idx_exec_ext_emp ON company_execution_traces_extended(employee_id);

-- Skill Verification Jobs (async verification tracking)
CREATE TABLE IF NOT EXISTS skill_verification_jobs (
    id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    employee_id TEXT NOT NULL,
    skill_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',  -- pending, running, completed, failed
    verification_method TEXT,  -- 'test', 'benchmark', 'peer_review'
    test_command TEXT,
    result_json TEXT,
    started_at TEXT,
    completed_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_skill_jobs_emp ON skill_verification_jobs(employee_id, status);

-- Tool Execution Logs (for auditability)
CREATE TABLE IF NOT EXISTS tool_execution_logs (
    id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    execution_id TEXT NOT NULL,  -- Links to company_execution_traces
    tool_name TEXT NOT NULL,
    employee_id TEXT NOT NULL,
    parameters_json TEXT NOT NULL DEFAULT '{}',
    result_json TEXT,
    success INTEGER NOT NULL DEFAULT 0,
    duration_ms REAL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_tool_logs_exec ON tool_execution_logs(execution_id);
CREATE INDEX IF NOT EXISTS idx_tool_logs_emp ON tool_execution_logs(employee_id);
CREATE INDEX IF NOT EXISTS idx_tool_logs_tool ON tool_execution_logs(tool_name);

-- Sandbox Execution Records
CREATE TABLE IF NOT EXISTS sandbox_execution_records (
    id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    project_id TEXT,
    task_id TEXT,
    employee_id TEXT,
    command TEXT NOT NULL,
    working_dir TEXT,
    exit_code INTEGER,
    stdout TEXT,
    stderr TEXT,
    duration_ms REAL,
    resources_used_json TEXT,
    artifacts_json TEXT,
    timed_out INTEGER DEFAULT 0,
    oom_killed INTEGER DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_sandbox_proj ON sandbox_execution_records(user_scope, project_id);
CREATE INDEX IF NOT EXISTS idx_sandbox_task ON sandbox_execution_records(task_id);