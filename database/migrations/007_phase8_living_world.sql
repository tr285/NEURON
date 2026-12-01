-- NEURON Phase 8: Living Neural World & Multi-Agent Simulation
-- Version: 007

CREATE TABLE IF NOT EXISTS world_locations (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    district_type TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    pos_x REAL NOT NULL DEFAULT 0.0,
    pos_y REAL NOT NULL DEFAULT 0.0,
    pos_z REAL NOT NULL DEFAULT 0.0,
    accent_color TEXT NOT NULL DEFAULT '#22d3ee'
);

CREATE TABLE IF NOT EXISTS world_agents (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    role TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    avatar_color TEXT NOT NULL DEFAULT '#22d3ee',
    home_location_id TEXT NOT NULL,
    current_location_id TEXT NOT NULL,
    current_task_id TEXT,
    objective TEXT NOT NULL DEFAULT '',
    state TEXT NOT NULL DEFAULT 'Idle' CHECK (state IN (
        'Idle', 'Thinking', 'Researching', 'Working', 'Communicating',
        'Collaborating', 'Reviewing', 'Waiting', 'Completed', 'Failed'
    )),
    status_message TEXT NOT NULL DEFAULT 'Standing by',
    project_id TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (home_location_id) REFERENCES world_locations(id),
    FOREIGN KEY (current_location_id) REFERENCES world_locations(id),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS world_tasks (
    id TEXT PRIMARY KEY,
    project_id TEXT,
    objective TEXT NOT NULL,
    assigned_by TEXT NOT NULL DEFAULT 'user',
    status TEXT NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'running', 'completed', 'failed', 'cancelled')),
    progress INTEGER NOT NULL DEFAULT 0 CHECK (progress >= 0 AND progress <= 100),
    result_summary TEXT NOT NULL DEFAULT '',
    evidence_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    completed_at TEXT,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_world_tasks_status ON world_tasks(status);

CREATE TABLE IF NOT EXISTS world_conversations (
    id TEXT PRIMARY KEY,
    task_id TEXT,
    project_id TEXT,
    title TEXT NOT NULL,
    conversation_type TEXT NOT NULL DEFAULT 'task' CHECK (conversation_type IN ('direct', 'group', 'meeting', 'task')),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (task_id) REFERENCES world_tasks(id) ON DELETE CASCADE,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS world_messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL,
    task_id TEXT,
    sender_id TEXT NOT NULL,
    receiver_id TEXT,
    message_content TEXT NOT NULL,
    message_type TEXT NOT NULL DEFAULT 'coordination',
    delivery_status TEXT NOT NULL DEFAULT 'delivered',
    processing_status TEXT NOT NULL DEFAULT 'processed',
    evidence_refs_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (conversation_id) REFERENCES world_conversations(id) ON DELETE CASCADE,
    FOREIGN KEY (task_id) REFERENCES world_tasks(id) ON DELETE CASCADE,
    FOREIGN KEY (sender_id) REFERENCES world_agents(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_world_messages_conv ON world_messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_world_messages_task ON world_messages(task_id);

CREATE TABLE IF NOT EXISTS world_events (
    id TEXT PRIMARY KEY,
    event_type TEXT NOT NULL,
    agent_id TEXT,
    task_id TEXT,
    project_id TEXT,
    region TEXT NOT NULL DEFAULT 'neural_core',
    summary TEXT NOT NULL,
    payload_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE INDEX IF NOT EXISTS idx_world_events_created ON world_events(created_at);

CREATE TABLE IF NOT EXISTS world_agent_relationships (
    id TEXT PRIMARY KEY,
    source_agent_id TEXT NOT NULL,
    target_agent_id TEXT NOT NULL,
    relationship_type TEXT NOT NULL,
    strength REAL NOT NULL DEFAULT 1.0,
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (source_agent_id, target_agent_id, relationship_type),
    FOREIGN KEY (source_agent_id) REFERENCES world_agents(id) ON DELETE CASCADE,
    FOREIGN KEY (target_agent_id) REFERENCES world_agents(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS world_simulation_settings (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    is_paused INTEGER NOT NULL DEFAULT 0 CHECK (is_paused IN (0, 1)),
    simulation_speed REAL NOT NULL DEFAULT 1.0,
    quality_preset TEXT NOT NULL DEFAULT 'balanced' CHECK (quality_preset IN ('low', 'balanced', 'high')),
    effects_enabled INTEGER NOT NULL DEFAULT 1 CHECK (effects_enabled IN (0, 1)),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

INSERT OR IGNORE INTO world_simulation_settings (id, is_paused, simulation_speed, quality_preset, effects_enabled)
VALUES (1, 0, 1.0, 'balanced', 1);
