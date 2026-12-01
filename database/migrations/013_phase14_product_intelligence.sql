-- Phase 14: Autonomous Product Intelligence & Evolution Engine

CREATE TABLE IF NOT EXISTS product_models (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL UNIQUE REFERENCES projects(id) ON DELETE CASCADE,
    purpose TEXT NOT NULL DEFAULT '',
    users_json TEXT NOT NULL DEFAULT '[]',
    workflows_json TEXT NOT NULL DEFAULT '[]',
    features_json TEXT NOT NULL DEFAULT '[]',
    confirmed_facts_json TEXT NOT NULL DEFAULT '[]',
    inferred_details_json TEXT NOT NULL DEFAULT '[]',
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS product_metrics_sources (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    source_type TEXT NOT NULL,
    config_json TEXT NOT NULL DEFAULT '{}',
    last_synced_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS product_metrics_snapshots (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    source_name TEXT NOT NULL,
    time_range TEXT NOT NULL,
    freshness TEXT NOT NULL,
    metrics_json TEXT NOT NULL DEFAULT '{}',
    unavailable_metrics_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS product_recommendations (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    impact REAL NOT NULL DEFAULT 5.0,
    effort REAL NOT NULL DEFAULT 5.0,
    risk REAL NOT NULL DEFAULT 3.0,
    confidence REAL NOT NULL DEFAULT 0.7,
    priority_score REAL NOT NULL DEFAULT 0.0,
    dependencies_json TEXT NOT NULL DEFAULT '[]',
    evidence_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'pending',
    linked_milestone_id TEXT REFERENCES project_milestones(id) ON DELETE SET NULL,
    expected_outcome TEXT NOT NULL DEFAULT '',
    measured_outcome TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS product_experiments (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    hypothesis TEXT NOT NULL,
    success_metric TEXT NOT NULL,
    baseline_json TEXT NOT NULL DEFAULT '{}',
    variant_json TEXT NOT NULL DEFAULT '{}',
    min_sample_size INTEGER NOT NULL DEFAULT 100,
    statistically_significant INTEGER NOT NULL DEFAULT 0,
    p_value REAL,
    lift_percent REAL,
    status TEXT NOT NULL DEFAULT 'draft',
    approved INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS product_audit_log (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    action TEXT NOT NULL,
    actor TEXT NOT NULL DEFAULT 'user',
    details_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_prod_rec_project ON product_recommendations(project_id);
CREATE INDEX IF NOT EXISTS idx_prod_exp_project ON product_experiments(project_id);
CREATE INDEX IF NOT EXISTS idx_prod_audit_project ON product_audit_log(project_id);
