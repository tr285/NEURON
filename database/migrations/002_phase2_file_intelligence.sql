-- NEURON Phase 2 File Intelligence Schema
-- Version: 002
-- Adds file classification, parser diagnostics, imports, indexing errors, and FTS5 file search.

ALTER TABLE files ADD COLUMN mime_type TEXT;
ALTER TABLE files ADD COLUMN encoding TEXT;
ALTER TABLE files ADD COLUMN classification TEXT NOT NULL DEFAULT 'source';
ALTER TABLE files ADD COLUMN indexing_status TEXT NOT NULL DEFAULT 'indexed';
ALTER TABLE files ADD COLUMN secret_detected INTEGER NOT NULL DEFAULT 0 CHECK (secret_detected IN (0, 1));
ALTER TABLE files ADD COLUMN parse_error TEXT;
ALTER TABLE files ADD COLUMN summary TEXT NOT NULL DEFAULT '';

ALTER TABLE indexing_jobs ADD COLUMN new_files INTEGER NOT NULL DEFAULT 0 CHECK (new_files >= 0);
ALTER TABLE indexing_jobs ADD COLUMN modified_files INTEGER NOT NULL DEFAULT 0 CHECK (modified_files >= 0);
ALTER TABLE indexing_jobs ADD COLUMN unchanged_files INTEGER NOT NULL DEFAULT 0 CHECK (unchanged_files >= 0);
ALTER TABLE indexing_jobs ADD COLUMN deleted_files INTEGER NOT NULL DEFAULT 0 CHECK (deleted_files >= 0);
ALTER TABLE indexing_jobs ADD COLUMN renamed_files INTEGER NOT NULL DEFAULT 0 CHECK (renamed_files >= 0);
ALTER TABLE indexing_jobs ADD COLUMN error_count INTEGER NOT NULL DEFAULT 0 CHECK (error_count >= 0);

CREATE TABLE IF NOT EXISTS file_imports (
    id TEXT PRIMARY KEY,
    file_id TEXT NOT NULL,
    project_id TEXT NOT NULL,
    module_name TEXT NOT NULL,
    imported_names_json TEXT NOT NULL DEFAULT '[]',
    line_number INTEGER NOT NULL DEFAULT 1 CHECK (line_number >= 1),
    is_relative INTEGER NOT NULL DEFAULT 0 CHECK (is_relative IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (file_id) REFERENCES files(id) ON DELETE CASCADE,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_file_imports_file_id ON file_imports(file_id);
CREATE INDEX IF NOT EXISTS idx_file_imports_project_id ON file_imports(project_id);
CREATE INDEX IF NOT EXISTS idx_file_imports_module ON file_imports(module_name);

CREATE TABLE IF NOT EXISTS indexing_errors (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    job_id TEXT,
    file_path TEXT NOT NULL,
    error_type TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    FOREIGN KEY (job_id) REFERENCES indexing_jobs(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_indexing_errors_project_id ON indexing_errors(project_id);
CREATE INDEX IF NOT EXISTS idx_indexing_errors_job_id ON indexing_errors(job_id);

CREATE VIRTUAL TABLE IF NOT EXISTS files_fts USING fts5(
    file_id UNINDEXED,
    project_id UNINDEXED,
    relative_path,
    symbols_text,
    content_excerpt,
    tokenize = 'unicode61'
);
