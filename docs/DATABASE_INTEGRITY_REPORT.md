# NEURON — Database Integrity & Migration Report

**Audit Date:** 2026-12-01  
**Production DB Inspected (Read-Only):** `/Users/tukaramgore/Projects/NEURON/data/neuron.db`  
**Overall Status:** **PASS**

## 1. Production Database Read-Only Inspection

Opened via SQLite URI `file:data/neuron.db?mode=ro` (zero writes performed):

- **File Exists:** `True`
- **File Size:** `1,384,448 bytes` (`~1.3 MB`)
- **`PRAGMA integrity_check`:** `[('ok',)]`
- **`PRAGMA journal_mode`:** `('wal',)`
- **`PRAGMA foreign_keys` (raw sqlite3 connection default):** `(0,)` *(Note: `DatabaseManager` manages connection pragmas; raw `sqlite3.connect` defaults to `0`.)*
- **Total Tables:** `91`
- **Applied Migrations (`schema_migrations`):** `13` (`001_initial_schema` through `013_phase14_product_intelligence`, latest applied `2026-12-01T07:16:46.197Z`)
- **Non-Empty Production Tables Observed:**
  - `world_events`: `154` rows
  - `world_messages`: `62` rows
  - `autonomous_action_audit`: `23` rows
  - `agent_capabilities`: `21` rows
  - `digital_twin_entities`: `18` rows
  - `digital_twin_relationships`: `17` rows
  - `world_locations`: `15` rows
  - `application_settings`: `14` rows
  - `schema_migrations`: `13` rows
  - `org_employees`: `11` rows, `world_agents`: `11` rows, `world_conversations`: `11` rows
  - `intelligence_metrics`: `10` rows, `activity_events`: `9` rows, `world_tasks`: `9` rows
  - `context_packages`: `8` rows, `intelligence_cache`: `8` rows, `org_meeting_messages`: `7` rows
  - `agent_plan_tasks`: `6` rows, `org_meeting_participants`: `6` rows
  - `agent_voice_events`: `5` rows, `world_agent_relationships`: `5` rows
  - `online_providers`: `4` rows, `agent_shared_findings`: `4` rows, `org_recruitment_candidates`: `3` rows
  - `agent_conflicts`: `2` rows, `agent_memory_entries`: `2` rows, `computer_action_audit`: `2` rows
- **Backups Directory (`data/backups/`):** `[]` (empty — no automated backup snapshots present on disk).

## 2. Disposable Temp DB Migration & Rollback Tests

Executed against a fresh `tempfile.TemporaryDirectory()` SQLite database using `DatabaseManager` and `MigrationRunner`:

1. **Fresh Migration (`apply_pending()`):** Applied `[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]`, `current_version = 13`, `pending = []`.
2. **Idempotency Check (2nd `apply_pending()`):** Applied `[]`, `current_version = 13`, `pending = []`.
3. **Interrupted / Failing Migration Rollback:** Injected `014_broken_migration.sql` containing `CREATE TABLE _tmp_broken (id INTEGER);` followed by `INVALID SQL STATEMENT HERE;`.
   - Raised `OperationalError`.
   - Transaction rolled back atomically: `_tmp_broken` table did **not** exist (`ROLLBACK_VERIFIED: True`), and `current_version` remained `13`.
