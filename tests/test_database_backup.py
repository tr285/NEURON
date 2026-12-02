"""WAL-safe SQLite backup and restore tests on disposable databases."""

from __future__ import annotations

from pathlib import Path

import pytest

from backend.core.config import PROJECT_ROOT
from backend.memory.service import MemoryEngine
from database.backup import BackupError, DatabaseBackupManager
from database.connection import DatabaseManager
from database.migrator import MigrationRunner


def test_sqlite_backup_and_restore_cycle(tmp_path: Path) -> None:
    db_path = tmp_path / "disposable_neuron.db"
    backups_dir = tmp_path / "backups"
    migrations_dir = PROJECT_ROOT / "database" / "migrations"

    db = DatabaseManager(db_path)
    MigrationRunner(db, migrations_dir).apply_pending()

    mem = MemoryEngine(db)
    m1 = mem.create_memory(
        title="Original Backup Record",
        content="Must survive restore.",
        memory_type="fact",
    )

    bm = DatabaseBackupManager(db, backups_dir=backups_dir, default_retention=3)
    b1 = bm.create_backup(label="baseline")
    assert b1.integrity_ok is True
    assert b1.schema_version == 13
    assert Path(b1.path).exists()

    # Modify database after backup
    m2 = mem.create_memory(
        title="Post-Backup Record",
        content="Should disappear after restore.",
        memory_type="fact",
    )
    assert len(mem.list_memories()) == 2

    # Restore backup
    res = bm.restore_backup(b1.filename, migrations_dir=migrations_dir)
    assert res["integrity_ok"] is True
    assert res["restored_schema_version"] == 13
    assert res["pre_restore_backup"] is not None

    # Verify original record exists and post-backup record is gone
    restored_rows = mem.list_memories()
    assert [r["id"] for r in restored_rows] == [m1["id"]]
    assert db.check_integrity() is True

    # Verify retention never deletes the only valid backup
    bm.prune_backups(keep_latest=0)
    assert len([b for b in bm.list_backups() if b.integrity_ok]) >= 1


def test_corrupt_backup_rejected_on_restore(tmp_path: Path) -> None:
    db_path = tmp_path / "disposable.db"
    backups_dir = tmp_path / "backups"
    db = DatabaseManager(db_path)
    MigrationRunner(db, PROJECT_ROOT / "database" / "migrations").apply_pending()
    bm = DatabaseBackupManager(db, backups_dir=backups_dir)

    corrupt = backups_dir / "corrupt.db"
    corrupt.write_bytes(b"not a sqlite database")
    with pytest.raises(BackupError):
        bm.restore_backup(corrupt)
