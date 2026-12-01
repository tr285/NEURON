# NEURON — Project Health Engine (Phase 7)

`ProjectHealthEngine` computes `project_health_snapshots` (`0–100`) using only local read-only evidence:
- Indexing & parser errors (`indexing_errors`)
- Unverified/unresolved issues (`issue_records`)
- Outdated memories (`memories.lifecycle_status = 'outdated'`)
- Open insights (`project_insights`)
- Local Git branch & dirty working tree count (`git status --porcelain`)
- Dependency count (`file_imports`)
