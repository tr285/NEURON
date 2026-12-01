-- NEURON Phase 9: Autonomous Multi-Agent Intelligence & Collective Reasoning
-- Version: 008

CREATE TABLE IF NOT EXISTS agent_capabilities (
    id TEXT PRIMARY KEY,
    agent_id TEXT NOT NULL,
    capability TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    max_permission_level INTEGER NOT NULL DEFAULT 2 CHECK (max_permission_level BETWEEN 1 AND 4),
    proficiency REAL NOT NULL DEFAULT 1.0 CHECK (proficiency >= 0.0 AND proficiency <= 1.0),
    UNIQUE (agent_id, capability),
    FOREIGN KEY (agent_id) REFERENCES world_agents(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_agent_capabilities_agent ON agent_capabilities(agent_id);
CREATE INDEX IF NOT EXISTS idx_agent_capabilities_cap ON agent_capabilities(capability);

CREATE TABLE IF NOT EXISTS agent_objectives (
    id TEXT PRIMARY KEY,
    project_id TEXT,
    objective_text TEXT NOT NULL,
    execution_mode TEXT NOT NULL DEFAULT 'supervised' CHECK (
        execution_mode IN ('supervised', 'collaborative', 'autonomous_readonly')
    ),
    priority TEXT NOT NULL DEFAULT 'normal' CHECK (priority IN ('low', 'normal', 'high', 'critical')),
    permission_level INTEGER NOT NULL DEFAULT 2 CHECK (permission_level BETWEEN 1 AND 4),
    selected_agents_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'pending' CHECK (
        status IN (
            'pending', 'planning', 'running', 'paused',
            'awaiting_approval', 'under_review', 'completed', 'failed', 'cancelled'
        )
    ),
    progress INTEGER NOT NULL DEFAULT 0 CHECK (progress >= 0 AND progress <= 100),
    final_report_json TEXT NOT NULL DEFAULT '{}',
    metrics_json TEXT NOT NULL DEFAULT '{}',
    created_by TEXT NOT NULL DEFAULT 'human_director',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    started_at TEXT,
    completed_at TEXT,
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_agent_objectives_status ON agent_objectives(status);
CREATE INDEX IF NOT EXISTS idx_agent_objectives_project ON agent_objectives(project_id);

CREATE TABLE IF NOT EXISTS agent_execution_plans (
    id TEXT PRIMARY KEY,
    objective_id TEXT NOT NULL,
    project_id TEXT,
    plan_summary TEXT NOT NULL,
    created_by_agent_id TEXT NOT NULL DEFAULT 'agent-orion',
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'completed', 'cancelled', 'superseded')),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (objective_id) REFERENCES agent_objectives(id) ON DELETE CASCADE,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE SET NULL,
    FOREIGN KEY (created_by_agent_id) REFERENCES world_agents(id)
);
CREATE INDEX IF NOT EXISTS idx_agent_plans_obj ON agent_execution_plans(objective_id);

CREATE TABLE IF NOT EXISTS agent_plan_tasks (
    id TEXT PRIMARY KEY,
    plan_id TEXT NOT NULL,
    objective_id TEXT NOT NULL,
    project_id TEXT,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    assigned_agent_id TEXT NOT NULL,
    required_capability TEXT NOT NULL DEFAULT '',
    priority INTEGER NOT NULL DEFAULT 2 CHECK (priority BETWEEN 1 AND 5),
    status TEXT NOT NULL DEFAULT 'Pending' CHECK (
        status IN (
            'Pending', 'Planned', 'Assigned', 'Running', 'Waiting', 'Blocked',
            'Awaiting Approval', 'Under Review', 'Completed', 'Failed', 'Cancelled'
        )
    ),
    dependencies_json TEXT NOT NULL DEFAULT '[]',
    expected_result TEXT NOT NULL DEFAULT '',
    required_permission_level INTEGER NOT NULL DEFAULT 1 CHECK (required_permission_level BETWEEN 1 AND 4),
    evidence_requirements_json TEXT NOT NULL DEFAULT '[]',
    actual_result_json TEXT NOT NULL DEFAULT '{}',
    error_details TEXT,
    retry_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    started_at TEXT,
    completed_at TEXT,
    FOREIGN KEY (plan_id) REFERENCES agent_execution_plans(id) ON DELETE CASCADE,
    FOREIGN KEY (objective_id) REFERENCES agent_objectives(id) ON DELETE CASCADE,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE SET NULL,
    FOREIGN KEY (assigned_agent_id) REFERENCES world_agents(id)
);
CREATE INDEX IF NOT EXISTS idx_plan_tasks_obj ON agent_plan_tasks(objective_id);
CREATE INDEX IF NOT EXISTS idx_plan_tasks_status ON agent_plan_tasks(status);

CREATE TABLE IF NOT EXISTS agent_shared_findings (
    id TEXT PRIMARY KEY,
    objective_id TEXT NOT NULL,
    task_id TEXT,
    project_id TEXT,
    agent_id TEXT NOT NULL,
    finding_type TEXT NOT NULL CHECK (
        finding_type IN (
            'research', 'source_ref', 'file_summary', 'code_observation',
            'architecture', 'decision', 'risk', 'question', 'intermediate', 'deliverable'
        )
    ),
    verification_status TEXT NOT NULL DEFAULT 'unverified' CHECK (
        verification_status IN ('verified', 'unverified', 'inference', 'recommendation', 'open_question')
    ),
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    evidence_refs_json TEXT NOT NULL DEFAULT '[]',
    confidence REAL NOT NULL DEFAULT 0.5 CHECK (confidence >= 0.0 AND confidence <= 1.0),
    is_disputed INTEGER NOT NULL DEFAULT 0 CHECK (is_disputed IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (objective_id) REFERENCES agent_objectives(id) ON DELETE CASCADE,
    FOREIGN KEY (task_id) REFERENCES agent_plan_tasks(id) ON DELETE SET NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE SET NULL,
    FOREIGN KEY (agent_id) REFERENCES world_agents(id)
);
CREATE INDEX IF NOT EXISTS idx_shared_findings_obj ON agent_shared_findings(objective_id);
CREATE INDEX IF NOT EXISTS idx_shared_findings_proj ON agent_shared_findings(project_id);

CREATE TABLE IF NOT EXISTS agent_conflicts (
    id TEXT PRIMARY KEY,
    objective_id TEXT NOT NULL,
    project_id TEXT,
    claim_a_finding_id TEXT NOT NULL,
    claim_b_finding_id TEXT,
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'under_review', 'resolved', 'unresolved')),
    resolution_summary TEXT NOT NULL DEFAULT '',
    resolved_by_agent_id TEXT,
    evidence_comparison_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    resolved_at TEXT,
    FOREIGN KEY (objective_id) REFERENCES agent_objectives(id) ON DELETE CASCADE,
    FOREIGN KEY (claim_a_finding_id) REFERENCES agent_shared_findings(id) ON DELETE CASCADE,
    FOREIGN KEY (claim_b_finding_id) REFERENCES agent_shared_findings(id) ON DELETE SET NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_agent_conflicts_obj ON agent_conflicts(objective_id);

CREATE TABLE IF NOT EXISTS agent_review_records (
    id TEXT PRIMARY KEY,
    objective_id TEXT NOT NULL,
    task_id TEXT,
    project_id TEXT,
    reviewer_agent_id TEXT NOT NULL DEFAULT 'agent-aegis',
    decision TEXT NOT NULL CHECK (decision IN ('approved', 'revision_requested', 'rejected')),
    comments TEXT NOT NULL,
    unsupported_claims_json TEXT NOT NULL DEFAULT '[]',
    verified_evidence_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (objective_id) REFERENCES agent_objectives(id) ON DELETE CASCADE,
    FOREIGN KEY (task_id) REFERENCES agent_plan_tasks(id) ON DELETE SET NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE SET NULL,
    FOREIGN KEY (reviewer_agent_id) REFERENCES world_agents(id)
);
CREATE INDEX IF NOT EXISTS idx_agent_reviews_obj ON agent_review_records(objective_id);

CREATE TABLE IF NOT EXISTS agent_memory_entries (
    id TEXT PRIMARY KEY,
    agent_id TEXT NOT NULL,
    project_id TEXT,
    memory_scope TEXT NOT NULL DEFAULT 'individual' CHECK (memory_scope IN ('individual', 'shared_candidate')),
    memory_type TEXT NOT NULL CHECK (
        memory_type IN ('task_outcome', 'finding', 'mistake', 'feedback', 'interaction', 'lesson', 'preference', 'question')
    ),
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    provenance_json TEXT NOT NULL DEFAULT '{}',
    importance REAL NOT NULL DEFAULT 0.5 CHECK (importance >= 0.0 AND importance <= 1.0),
    confidence REAL NOT NULL DEFAULT 0.6 CHECK (confidence >= 0.0 AND confidence <= 1.0),
    promoted_memory_id TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (agent_id, project_id, content_hash),
    FOREIGN KEY (agent_id) REFERENCES world_agents(id) ON DELETE CASCADE,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_agent_memory_agent_proj ON agent_memory_entries(agent_id, project_id);

CREATE TABLE IF NOT EXISTS agent_approval_requests (
    id TEXT PRIMARY KEY,
    objective_id TEXT NOT NULL,
    task_id TEXT NOT NULL,
    project_id TEXT,
    agent_id TEXT NOT NULL,
    action_name TEXT NOT NULL,
    permission_level INTEGER NOT NULL DEFAULT 3 CHECK (permission_level BETWEEN 1 AND 4),
    risk_explanation TEXT NOT NULL,
    payload_json TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    decided_by TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    decided_at TEXT,
    FOREIGN KEY (objective_id) REFERENCES agent_objectives(id) ON DELETE CASCADE,
    FOREIGN KEY (task_id) REFERENCES agent_plan_tasks(id) ON DELETE CASCADE,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE SET NULL,
    FOREIGN KEY (agent_id) REFERENCES world_agents(id)
);
CREATE INDEX IF NOT EXISTS idx_approval_requests_obj ON agent_approval_requests(objective_id, status);
