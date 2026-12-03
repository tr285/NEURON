-- Migration 016: NEURON Project TITAN X — 120-Employee Autonomous Virtual AI Company

CREATE TABLE IF NOT EXISTS company_floors (
    floor_number INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    department_id TEXT,
    description TEXT NOT NULL,
    accent_color TEXT NOT NULL,
    layout_json TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS company_departments (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    floor_number INTEGER NOT NULL,
    head_employee_id TEXT,
    description TEXT NOT NULL,
    accent_color TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS company_employees (
    id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    employee_code TEXT NOT NULL,
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    department_id TEXT NOT NULL,
    department_name TEXT NOT NULL,
    manager_id TEXT,
    floor_number INTEGER NOT NULL,
    workstation_id TEXT NOT NULL,
    personality TEXT NOT NULL,
    skills_json TEXT NOT NULL DEFAULT '[]',
    tools_allowlist_json TEXT NOT NULL DEFAULT '[]',
    system_prompt TEXT NOT NULL,
    memory_namespace TEXT NOT NULL,
    character_asset TEXT NOT NULL,
    appearance_json TEXT NOT NULL DEFAULT '{}',
    voice_profile_json TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'idle',
    current_task_id TEXT,
    performance_score REAL NOT NULL DEFAULT 1.0,
    tasks_completed INTEGER NOT NULL DEFAULT 0,
    tasks_failed INTEGER NOT NULL DEFAULT 0,
    is_paused INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (user_scope, employee_code)
);

CREATE INDEX IF NOT EXISTS idx_company_emp_scope_dept ON company_employees(user_scope, department_id);
CREATE INDEX IF NOT EXISTS idx_company_emp_floor ON company_employees(user_scope, floor_number);

CREATE TABLE IF NOT EXISTS company_projects (
    id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    title TEXT NOT NULL,
    objective TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    created_by TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    deliverable_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS company_tasks (
    id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    project_id TEXT NOT NULL,
    parent_task_id TEXT,
    assigned_employee_id TEXT NOT NULL,
    department_id TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    priority INTEGER NOT NULL DEFAULT 5,
    status TEXT NOT NULL DEFAULT 'queued',
    dependencies_json TEXT NOT NULL DEFAULT '[]',
    retry_count INTEGER NOT NULL DEFAULT 0,
    max_retries INTEGER NOT NULL DEFAULT 2,
    timeout_sec INTEGER NOT NULL DEFAULT 60,
    requires_approval INTEGER NOT NULL DEFAULT 0,
    approved_by TEXT,
    deliverable_text TEXT NOT NULL DEFAULT '',
    validation_passed INTEGER NOT NULL DEFAULT 0,
    error_message TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    completed_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_company_tasks_proj ON company_tasks(user_scope, project_id, status);

CREATE TABLE IF NOT EXISTS company_channels (
    id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    channel_type TEXT NOT NULL,
    name TEXT NOT NULL,
    department_id TEXT,
    project_id TEXT,
    token_budget INTEGER NOT NULL DEFAULT 8000,
    message_budget INTEGER NOT NULL DEFAULT 80,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS company_messages (
    id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    channel_id TEXT NOT NULL,
    sender_id TEXT NOT NULL,
    receiver_id TEXT,
    purpose TEXT NOT NULL,
    content TEXT NOT NULL,
    token_estimate INTEGER NOT NULL DEFAULT 0,
    task_id TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_company_msgs_chan ON company_messages(user_scope, channel_id, created_at);

CREATE TABLE IF NOT EXISTS company_learning_records (
    id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    scope TEXT NOT NULL,
    scope_id TEXT NOT NULL,
    source_type TEXT NOT NULL,
    trusted INTEGER NOT NULL DEFAULT 1,
    stage TEXT NOT NULL DEFAULT 'observed',
    title TEXT NOT NULL,
    lesson_content TEXT NOT NULL,
    provenance_json TEXT NOT NULL DEFAULT '{}',
    version INTEGER NOT NULL DEFAULT 1,
    approved_by TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS company_instruction_proposals (
    id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    employee_id TEXT NOT NULL,
    proposed_instruction TEXT NOT NULL,
    rationale TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    reviewed_by TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS company_audit_log (
    id TEXT PRIMARY KEY,
    user_scope TEXT NOT NULL DEFAULT 'default',
    actor_id TEXT NOT NULL,
    action TEXT NOT NULL,
    target_id TEXT,
    details_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
