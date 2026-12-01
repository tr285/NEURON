# NEURON — Knowledge Graph Engine (Phase 3)

## Storage Model
Backed by SQLite tables `knowledge_entities` and `knowledge_relationships` with `canonical_key` uniqueness, `source_evidence`, `confidence`, and `verification_status` (`verified`, `inferred`, `unverified`).

## Entity Types
`Project`, `Directory`, `File`, `Class`, `Function`, `Module`, `Dependency`, `Decision`, `Error`, `Solution`, `Memory`, `Report`.

## Relationship Types
`CONTAINS`, `IMPORTS`, `DEPENDS_ON`, `CALLS`, `REFERENCES`, `IMPLEMENTS`, `RELATED_TO`, `DECIDED_BY`, `AFFECTS`, `SOLVES`, `SUPERSEDES`, `BELONGS_TO`.

## Synchronization & Traversal
- `KnowledgeGraphEngine.sync_project_graph(project_id)` deterministically materializes nodes and edges from `projects`, `files`, `code_symbols`, `file_imports`, `decisions`, and `issue_records`.
- `get_node_relationships(node_id, max_depth=1..4)` performs bounded-depth BFS traversal.
- All edge creations and deletions emit `activity_events`.
