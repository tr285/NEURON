-- NEURON Phase 9.1: Living Digital Laboratory, Mac Digital Twin, Voice, & Computer Control
-- Version: 009

CREATE TABLE IF NOT EXISTS mac_sources (
    id TEXT PRIMARY KEY,
    source_type TEXT NOT NULL CHECK (source_type IN ('directory', 'project', 'application', 'service')),
    name TEXT NOT NULL,
    path_or_identifier TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'authorized' CHECK (status IN ('authorized', 'paused', 'revoked')),
    exclude_patterns_json TEXT NOT NULL DEFAULT '[]',
    last_scanned_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE INDEX IF NOT EXISTS idx_mac_sources_status ON mac_sources(status);

CREATE TABLE IF NOT EXISTS mac_activity_events (
    id TEXT PRIMARY KEY,
    source_id TEXT,
    event_type TEXT NOT NULL,
    summary TEXT NOT NULL,
    details_json TEXT NOT NULL DEFAULT '{}',
    permission_level INTEGER NOT NULL DEFAULT 1 CHECK (permission_level BETWEEN 1 AND 4),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (source_id) REFERENCES mac_sources(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_mac_activity_created ON mac_activity_events(created_at);

CREATE TABLE IF NOT EXISTS digital_twin_entities (
    id TEXT PRIMARY KEY,
    source_id TEXT,
    project_id TEXT,
    entity_type TEXT NOT NULL CHECK (
        entity_type IN (
            'project', 'directory', 'file', 'symbol', 'application',
            'process', 'service', 'agent', 'task', 'memory', 'decision', 'resource'
        )
    ),
    label TEXT NOT NULL,
    identifier TEXT NOT NULL,
    parent_entity_id TEXT,
    level INTEGER NOT NULL DEFAULT 2 CHECK (level BETWEEN 1 AND 4),
    metadata_json TEXT NOT NULL DEFAULT '{}',
    last_observed_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (source_id) REFERENCES mac_sources(id) ON DELETE SET NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_dt_entities_type_lvl ON digital_twin_entities(entity_type, level);
CREATE INDEX IF NOT EXISTS idx_dt_entities_proj ON digital_twin_entities(project_id);

CREATE TABLE IF NOT EXISTS digital_twin_relationships (
    id TEXT PRIMARY KEY,
    source_entity_id TEXT NOT NULL,
    target_entity_id TEXT NOT NULL,
    relationship_type TEXT NOT NULL,
    provenance TEXT NOT NULL DEFAULT 'system_observed',
    weight REAL NOT NULL DEFAULT 1.0,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (source_entity_id, target_entity_id, relationship_type),
    FOREIGN KEY (source_entity_id) REFERENCES digital_twin_entities(id) ON DELETE CASCADE,
    FOREIGN KEY (target_entity_id) REFERENCES digital_twin_entities(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_dt_rels_src ON digital_twin_relationships(source_entity_id);
CREATE INDEX IF NOT EXISTS idx_dt_rels_tgt ON digital_twin_relationships(target_entity_id);

CREATE TABLE IF NOT EXISTS workstation_sessions (
    agent_id TEXT PRIMARY KEY,
    current_task_id TEXT,
    current_objective_id TEXT,
    active_operation TEXT NOT NULL DEFAULT 'Standing by',
    inspected_target TEXT NOT NULL DEFAULT '',
    tool_invoked TEXT NOT NULL DEFAULT '',
    output_summary TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'Idle',
    error_message TEXT,
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (agent_id) REFERENCES world_agents(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS agent_voice_events (
    id TEXT PRIMARY KEY,
    agent_id TEXT NOT NULL,
    message_id TEXT,
    text_spoken TEXT NOT NULL,
    voice_name TEXT NOT NULL DEFAULT 'system',
    engine_used TEXT NOT NULL DEFAULT 'macos_say',
    status TEXT NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'spoken', 'muted', 'unavailable')),
    duration_ms REAL NOT NULL DEFAULT 0.0,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (agent_id) REFERENCES world_agents(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS mac_command_history (
    id TEXT PRIMARY KEY,
    raw_command TEXT NOT NULL,
    parsed_intent TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    target TEXT NOT NULL DEFAULT '',
    permission_level INTEGER NOT NULL DEFAULT 1 CHECK (permission_level BETWEEN 1 AND 4),
    requires_approval INTEGER NOT NULL DEFAULT 0 CHECK (requires_approval IN (0, 1)),
    approval_status TEXT NOT NULL DEFAULT 'not_required' CHECK (
        approval_status IN ('not_required', 'pending', 'approved', 'rejected')
    ),
    execution_status TEXT NOT NULL DEFAULT 'pending' CHECK (
        execution_status IN ('pending', 'executed', 'blocked', 'failed', 'cancelled')
    ),
    steps_json TEXT NOT NULL DEFAULT '[]',
    current_step_index INTEGER NOT NULL DEFAULT 0,
    result_json TEXT NOT NULL DEFAULT '{}',
    error_message TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    executed_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_mac_cmd_created ON mac_command_history(created_at);

CREATE TABLE IF NOT EXISTS computer_control_sessions (
    id TEXT PRIMARY KEY,
    enabled INTEGER NOT NULL DEFAULT 0 CHECK (enabled IN (0, 1)),
    accessibility_granted INTEGER NOT NULL DEFAULT 0 CHECK (accessibility_granted IN (0, 1)),
    active_task TEXT NOT NULL DEFAULT '',
    target_app TEXT NOT NULL DEFAULT '',
    last_verified_state TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS computer_action_audit (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    action_type TEXT NOT NULL,
    target_app TEXT NOT NULL DEFAULT '',
    target_control TEXT NOT NULL DEFAULT '',
    payload_json TEXT NOT NULL DEFAULT '{}',
    permission_level INTEGER NOT NULL DEFAULT 3 CHECK (permission_level BETWEEN 1 AND 4),
    approved INTEGER NOT NULL DEFAULT 0 CHECK (approved IN (0, 1)),
    status TEXT NOT NULL DEFAULT 'pending',
    verified_result TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (session_id) REFERENCES computer_control_sessions(id) ON DELETE CASCADE
);
