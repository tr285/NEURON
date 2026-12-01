-- NEURON Phase 4: Cognitive Intelligence Engine
-- Version: 004
-- Adds context_packages, intelligence_cache, and intelligence_metrics.

CREATE TABLE IF NOT EXISTS context_packages (
    id TEXT PRIMARY KEY,
    project_id TEXT,
    task TEXT NOT NULL,
    intent_category TEXT NOT NULL,
    package_json TEXT NOT NULL,
    estimated_token_count INTEGER NOT NULL DEFAULT 0 CHECK (estimated_token_count >= 0),
    context_budget INTEGER NOT NULL DEFAULT 4000 CHECK (context_budget > 0),
    full_project_tokens INTEGER NOT NULL DEFAULT 0 CHECK (full_project_tokens >= 0),
    freshness_status TEXT NOT NULL DEFAULT 'fresh' CHECK (freshness_status IN ('fresh', 'stale')),
    source_fingerprint TEXT NOT NULL DEFAULT '',
    retrieval_latency_ms REAL NOT NULL DEFAULT 0.0,
    preparation_latency_ms REAL NOT NULL DEFAULT 0.0,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_context_packages_project ON context_packages(project_id);
CREATE INDEX IF NOT EXISTS idx_context_packages_created ON context_packages(created_at);

CREATE TABLE IF NOT EXISTS intelligence_cache (
    cache_key TEXT PRIMARY KEY,
    project_id TEXT,
    cache_type TEXT NOT NULL,
    source_fingerprint TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    hit_count INTEGER NOT NULL DEFAULT 0,
    is_valid INTEGER NOT NULL DEFAULT 1 CHECK (is_valid IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_intelligence_cache_project ON intelligence_cache(project_id);
CREATE INDEX IF NOT EXISTS idx_intelligence_cache_valid ON intelligence_cache(is_valid);

CREATE TABLE IF NOT EXISTS intelligence_metrics (
    id TEXT PRIMARY KEY,
    project_id TEXT,
    package_id TEXT,
    retrieved_doc_count INTEGER NOT NULL DEFAULT 0,
    relevant_file_count INTEGER NOT NULL DEFAULT 0,
    selected_context_bytes INTEGER NOT NULL DEFAULT 0,
    estimated_tokens INTEGER NOT NULL DEFAULT 0,
    full_project_tokens INTEGER NOT NULL DEFAULT 0,
    retrieval_latency_ms REAL NOT NULL DEFAULT 0.0,
    preparation_latency_ms REAL NOT NULL DEFAULT 0.0,
    cache_hit INTEGER NOT NULL DEFAULT 0 CHECK (cache_hit IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_intelligence_metrics_created ON intelligence_metrics(created_at);
