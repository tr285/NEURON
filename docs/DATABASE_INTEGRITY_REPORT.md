# NEURON — Database Integrity & Backup Report (Phase 15.1)

**Audit Date:** 2026-12-01  
**Production DB (Read-Only):** `/Users/tukaramgore/Projects/NEURON/data/neuron.db`  
**Overall Status:** **PASS**

## 1. Production Database Read-Only Inspection

- **Size:** `1,384,448 bytes` (`~1.3 MB`)
- **`PRAGMA integrity_check`:** `[('ok',)]`
- **`PRAGMA journal_mode`:** `('wal',)`
- **Tables:** `91` (`schema_migrations`: `13` applied, `001`–`013`)
- **`DatabaseManager.connect()`:** Enforces `PRAGMA foreign_keys = ON;`, `PRAGMA journal_mode = WAL;`, `PRAGMA busy_timeout = 5000;`.

## 2. WAL-Safe Online Backup & Restore (`database/backup.py`)

Implemented `DatabaseBackupManager` using `sqlite3.Connection.backup()` plus API endpoints in `backend/api/routes.py` (`GET /api/v1/database/backups`, `POST /api/v1/database/backups`, `POST /api/v1/database/restore`):
- Timestamped + schema-versioned filenames (`neuron_v{version}_{timestamp}.db`) with collision protection.
- Automatic `PRAGMA integrity_check` verification after backup and before restore.
- Retention pruning (`default_retention=10`) that never deletes the last valid backup.
- Pre-restore safety snapshot and post-restore migration check.

### Disposable DB Test Results (`.venv/bin/pytest -v tests/test_database_backup.py`)

- **Exit Code:** `0` (**2 passed in 0.20s**)
  - `test_sqlite_backup_and_restore_cycle`: **PASSED** (inserted record, created backup, inserted second record, restored backup, verified only original record remained, verified `check_integrity()`, verified retention keeps at least 1 valid backup).
  - `test_corrupt_backup_rejected_on_restore`: **PASSED** (corrupt `.db` rejected with `BackupError`).

## 3. Migration Idempotency & Rollback (Disposable DB)

- Fresh `apply_pending()` applied `[1..13]`; 2nd `apply_pending()` applied `[]` (idempotent).
- Broken `014_broken_migration.sql` raised `OperationalError` and rolled back atomically (`current_version` remained `13`).
