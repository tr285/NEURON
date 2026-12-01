-- Phase 10: Cloud-Powered Autonomous Coding Engine

CREATE TABLE IF NOT EXISTS online_providers (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    provider_type TEXT NOT NULL,
    base_url TEXT NOT NULL,
    enabled INTEGER NOT NULL DEFAULT 1,
    allow_paid INTEGER NOT NULL DEFAULT 0,
    health_status TEXT NOT NULL DEFAULT 'unknown',
    avg_latency_ms REAL NOT NULL DEFAULT 0.0,
    requests_count INTEGER NOT NULL DEFAULT 0,
    error_count INTEGER NOT NULL DEFAULT 0,
    rate_limited_until TEXT,
    quota_exhausted INTEGER NOT NULL DEFAULT 0,
    last_checked_at TEXT,
    models_json TEXT NOT NULL DEFAULT '[]',
    config_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS coding_tasks (
    id TEXT PRIMARY KEY,
    project_id TEXT REFERENCES projects(id) ON DELETE SET NULL,
    prompt TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    mode TEXT NOT NULL DEFAULT 'controlled',
    complexity TEXT NOT NULL DEFAULT 'complex',
    selected_provider TEXT,
    selected_model TEXT,
    git_branch TEXT,
    git_checkpoint_sha TEXT,
    plan_json TEXT NOT NULL DEFAULT '{}',
    verification_json TEXT NOT NULL DEFAULT '{}',
    agent_states_json TEXT NOT NULL DEFAULT '{}',
    result_summary TEXT,
    error_message TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS coding_task_patches (
    id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL REFERENCES coding_tasks(id) ON DELETE CASCADE,
    file_path TEXT NOT NULL,
    action TEXT NOT NULL,
    new_path TEXT,
    unified_diff TEXT NOT NULL DEFAULT '',
    before_content TEXT,
    after_content TEXT,
    before_hash TEXT,
    after_hash TEXT,
    applied INTEGER NOT NULL DEFAULT 0,
    rolled_back INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS coding_task_logs (
    id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL REFERENCES coding_tasks(id) ON DELETE CASCADE,
    agent_id TEXT NOT NULL DEFAULT 'agent-orion',
    level TEXT NOT NULL DEFAULT 'INFO',
    message TEXT NOT NULL,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS coding_command_history (
    id TEXT PRIMARY KEY,
    task_id TEXT REFERENCES coding_tasks(id) ON DELETE SET NULL,
    project_id TEXT REFERENCES projects(id) ON DELETE SET NULL,
    command TEXT NOT NULL,
    working_dir TEXT NOT NULL,
    allowed INTEGER NOT NULL DEFAULT 1,
    policy_reason TEXT NOT NULL DEFAULT '',
    exit_code INTEGER,
    stdout TEXT NOT NULL DEFAULT '',
    stderr TEXT NOT NULL DEFAULT '',
    duration_ms REAL NOT NULL DEFAULT 0.0,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_coding_tasks_project ON coding_tasks(project_id);
CREATE INDEX IF NOT EXISTS idx_coding_tasks_status ON coding_tasks(status);
CREATE INDEX IF NOT EXISTS idx_coding_patches_task ON coding_task_patches(task_id);
CREATE INDEX IF NOT EXISTS idx_coding_logs_task ON coding_task_logs(task_id);
CREATE INDEX IF NOT EXISTS idx_coding_cmd_task ON coding_command_history(task_id);
