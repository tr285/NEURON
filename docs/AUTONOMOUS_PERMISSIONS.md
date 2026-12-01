# NEURON — Autonomous Action Permissions (Phase 7)

`AutonomousPermissionManager` (`backend/security/autonomous.py`) enforces 4 tiers and logs every check to `autonomous_action_audit`:
1. **Level 1 (Automatic Read-Only)**: File metadata, hashing, indexing, retrieval, health checks.
2. **Level 2 (Automatic Internal Maintenance)**: Summary refresh, graph sync, insight generation, cache invalidation.
3. **Level 3 (Explicit User Approval Required)**: Running project tests/builds, installing dependencies, executing scripts, modifying source files.
4. **Level 4 (Never Perform)**: Exfiltrating secrets, deleting project directories, executing arbitrary downloaded code, disabling security boundaries, accessing unauthorized projects.
