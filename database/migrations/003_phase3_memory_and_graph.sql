-- NEURON Phase 3: Persistent Memory & Knowledge Graph
-- Version: 003
-- Extends memories, decisions, knowledge_entities, knowledge_relationships
-- and adds provenance, versioning, conflicts, links, and error/solution records.

ALTER TABLE memories ADD COLUMN category TEXT NOT NULL DEFAULT 'user_approved';
ALTER TABLE memories ADD COLUMN lifecycle_status TEXT NOT NULL DEFAULT 'active';
ALTER TABLE memories ADD COLUMN content_hash TEXT NOT NULL DEFAULT '';
ALTER TABLE memories ADD COLUMN superseded_by TEXT;
ALTER TABLE memories ADD COLUMN version INTEGER NOT NULL DEFAULT 1;
ALTER TABLE memories ADD COLUMN metadata_json TEXT NOT NULL DEFAULT '{}';

CREATE INDEX IF NOT EXISTS idx_memories_category ON memories(category);
CREATE INDEX IF NOT EXISTS idx_memories_lifecycle ON memories(lifecycle_status);
CREATE INDEX IF NOT EXISTS idx_memories_content_hash ON memories(content_hash);

ALTER TABLE decisions ADD COLUMN reason TEXT NOT NULL DEFAULT '';
ALTER TABLE decisions ADD COLUMN alternatives_json TEXT NOT NULL DEFAULT '[]';
ALTER TABLE decisions ADD COLUMN affected_components_json TEXT NOT NULL DEFAULT '[]';
ALTER TABLE decisions ADD COLUMN source_refs_json TEXT NOT NULL DEFAULT '[]';
ALTER TABLE decisions ADD COLUMN superseded_decision_id TEXT;

ALTER TABLE knowledge_entities ADD COLUMN canonical_key TEXT;
ALTER TABLE knowledge_entities ADD COLUMN source_ref TEXT NOT NULL DEFAULT '';
CREATE UNIQUE INDEX IF NOT EXISTS idx_knowledge_entities_canonical ON knowledge_entities(canonical_key) WHERE canonical_key IS NOT NULL;

ALTER TABLE knowledge_relationships ADD COLUMN source_evidence TEXT NOT NULL DEFAULT '';
ALTER TABLE knowledge_relationships ADD COLUMN confidence REAL NOT NULL DEFAULT 1.0;
ALTER TABLE knowledge_relationships ADD COLUMN verification_status TEXT NOT NULL DEFAULT 'verified';

CREATE TABLE IF NOT EXISTS memory_sources (
    id TEXT PRIMARY KEY,
    memory_id TEXT NOT NULL,
    source_type TEXT NOT NULL CHECK (source_type IN ('project', 'file', 'symbol', 'decision', 'issue', 'job', 'user')),
    source_id TEXT,
    source_path TEXT,
    line_number INTEGER,
    file_content_hash TEXT,
    evidence_excerpt TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (memory_id) REFERENCES memories(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_memory_sources_memory_id ON memory_sources(memory_id);
CREATE INDEX IF NOT EXISTS idx_memory_sources_source_id ON memory_sources(source_id);

CREATE TABLE IF NOT EXISTS memory_versions (
    id TEXT PRIMARY KEY,
    memory_id TEXT NOT NULL,
    version INTEGER NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    lifecycle_status TEXT NOT NULL,
    change_reason TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (memory_id) REFERENCES memories(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_memory_versions_memory_id ON memory_versions(memory_id);

CREATE TABLE IF NOT EXISTS memory_links (
    id TEXT PRIMARY KEY,
    source_memory_id TEXT NOT NULL,
    target_memory_id TEXT NOT NULL,
    link_type TEXT NOT NULL DEFAULT 'related_to',
    evidence TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (source_memory_id) REFERENCES memories(id) ON DELETE CASCADE,
    FOREIGN KEY (target_memory_id) REFERENCES memories(id) ON DELETE CASCADE,
    UNIQUE (source_memory_id, target_memory_id, link_type)
);

CREATE TABLE IF NOT EXISTS memory_conflicts (
    id TEXT PRIMARY KEY,
    project_id TEXT,
    memory_a_id TEXT NOT NULL,
    memory_b_id TEXT NOT NULL,
    conflict_type TEXT NOT NULL CHECK (conflict_type IN ('duplicate', 'contradiction', 'outdated')),
    description TEXT NOT NULL,
    resolution_status TEXT NOT NULL DEFAULT 'open' CHECK (resolution_status IN ('open', 'resolved', 'dismissed')),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    FOREIGN KEY (memory_a_id) REFERENCES memories(id) ON DELETE CASCADE,
    FOREIGN KEY (memory_b_id) REFERENCES memories(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_memory_conflicts_project ON memory_conflicts(project_id);
CREATE INDEX IF NOT EXISTS idx_memory_conflicts_status ON memory_conflicts(resolution_status);

CREATE TABLE IF NOT EXISTS issue_records (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'bug',
    description TEXT NOT NULL,
    related_files_json TEXT NOT NULL DEFAULT '[]',
    solution TEXT NOT NULL DEFAULT '',
    verification_status TEXT NOT NULL DEFAULT 'unverified' CHECK (verification_status IN ('unverified', 'verified')),
    resolved_at TEXT,
    source_evidence TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_issue_records_project_id ON issue_records(project_id);
CREATE INDEX IF NOT EXISTS idx_issue_records_verification ON issue_records(verification_status);
