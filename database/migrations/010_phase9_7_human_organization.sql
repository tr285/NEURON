-- NEURON Phase 9.7: Human Leadership Team & Digital Organization
-- Version: 010

CREATE TABLE IF NOT EXISTS org_employees (
    id TEXT PRIMARY KEY,
    world_agent_id TEXT UNIQUE,
    name TEXT NOT NULL UNIQUE,
    employee_type TEXT NOT NULL CHECK (employee_type IN ('human', 'ai_agent')),
    role TEXT NOT NULL,
    department TEXT NOT NULL,
    reports_to_id TEXT,
    reference_image_path TEXT,
    character_asset_path TEXT NOT NULL,
    workstation_location_id TEXT NOT NULL,
    availability TEXT NOT NULL DEFAULT 'available' CHECK (availability IN (
        'available', 'busy', 'in_meeting', 'waiting_approval', 'offline'
    )),
    current_activity TEXT NOT NULL DEFAULT 'Standing by',
    appearance_spec_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (world_agent_id) REFERENCES world_agents(id) ON DELETE CASCADE,
    FOREIGN KEY (reports_to_id) REFERENCES org_employees(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_org_employees_type ON org_employees(employee_type);
CREATE INDEX IF NOT EXISTS idx_org_employees_dept ON org_employees(department);

CREATE TABLE IF NOT EXISTS org_activity_history (
    id TEXT PRIMARY KEY,
    employee_id TEXT NOT NULL,
    activity_type TEXT NOT NULL,
    summary TEXT NOT NULL,
    details_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (employee_id) REFERENCES org_employees(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_org_activity_emp ON org_activity_history(employee_id, created_at);

CREATE TABLE IF NOT EXISTS org_recruitment_candidates (
    id TEXT PRIMARY KEY,
    candidate_label TEXT NOT NULL,
    target_role TEXT NOT NULL,
    stage TEXT NOT NULL CHECK (stage IN ('screened', 'technical_review', 'interview_scheduled', 'feedback_pending', 'hold')),
    interview_at TEXT,
    feedback_summary TEXT NOT NULL DEFAULT '',
    is_simulated_test_data INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS org_meetings (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    meeting_type TEXT NOT NULL CHECK (meeting_type IN ('operations', 'executive', 'technical', 'recruitment')),
    called_by_id TEXT NOT NULL,
    location_id TEXT NOT NULL DEFAULT 'collaboration_center',
    status TEXT NOT NULL DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'active', 'completed')),
    agenda TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    started_at TEXT,
    ended_at TEXT,
    FOREIGN KEY (called_by_id) REFERENCES org_employees(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS org_meeting_participants (
    id TEXT PRIMARY KEY,
    meeting_id TEXT NOT NULL,
    employee_id TEXT NOT NULL,
    seat_index INTEGER NOT NULL DEFAULT 0,
    participant_state TEXT NOT NULL DEFAULT 'invited' CHECK (participant_state IN (
        'invited', 'seated', 'listening', 'speaking', 'presenting', 'departed'
    )),
    UNIQUE(meeting_id, employee_id),
    FOREIGN KEY (meeting_id) REFERENCES org_meetings(id) ON DELETE CASCADE,
    FOREIGN KEY (employee_id) REFERENCES org_employees(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS org_meeting_messages (
    id TEXT PRIMARY KEY,
    meeting_id TEXT NOT NULL,
    speaker_id TEXT NOT NULL,
    message_type TEXT NOT NULL DEFAULT 'discussion' CHECK (message_type IN (
        'agenda', 'presentation', 'discussion', 'question', 'decision', 'summary'
    )),
    content TEXT NOT NULL,
    evidence_refs_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (meeting_id) REFERENCES org_meetings(id) ON DELETE CASCADE,
    FOREIGN KEY (speaker_id) REFERENCES org_employees(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_org_meeting_msgs ON org_meeting_messages(meeting_id, created_at);

CREATE TABLE IF NOT EXISTS org_executive_reports (
    id TEXT PRIMARY KEY,
    report_type TEXT NOT NULL CHECK (report_type IN ('manager_status', 'executive_summary', 'hiring_report')),
    prepared_by_id TEXT NOT NULL,
    recipient_id TEXT NOT NULL,
    prompt_text TEXT NOT NULL DEFAULT '',
    report_text TEXT NOT NULL,
    metrics_json TEXT NOT NULL DEFAULT '{}',
    spoken_via_tts INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (prepared_by_id) REFERENCES org_employees(id) ON DELETE CASCADE,
    FOREIGN KEY (recipient_id) REFERENCES org_employees(id) ON DELETE CASCADE
);
