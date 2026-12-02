"""WAL-safe SQLite online backup, verification, retention, and restore for NEURON."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from database.connection import DatabaseManager
from database.migrator import MigrationRunner


class BackupError(RuntimeError):
    """Raised when database backup, verification, or restore fails."""


@dataclass(frozen=True)
class BackupInfo:
    """Metadata describing a verified SQLite backup snapshot."""

    filename: str
    path: str
    created_at: str
    schema_version: int
    size_bytes: int
    integrity_ok: bool
    label: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class DatabaseBackupManager:
    """Manages WAL-safe SQLite online backups, retention, and verified restores."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        backups_dir: Path | None = None,
        *,
        default_retention: int = 10,
    ) -> None:
        self.db_manager = db_manager
        self.backups_dir = backups_dir or (db_manager.db_path.parent / "backups")
        self.backups_dir.mkdir(parents=True, exist_ok=True)
        self.default_retention = max(1, default_retention)

    @staticmethod
    def _read_schema_version(conn: sqlite3.Connection) -> int:
        row = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_migrations'"
        ).fetchone()
        if not row:
            return 0
        ver_row = conn.execute("SELECT COALESCE(MAX(version), 0) FROM schema_migrations").fetchone()
        return int(ver_row[0]) if ver_row else 0

    @staticmethod
    def verify_sqlite_file(path: Path) -> tuple[bool, int]:
        """Verify SQLite file integrity and return (integrity_ok, schema_version)."""
        if not path.is_file():
            return False, 0
        try:
            conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=5.0)
            try:
                res = conn.execute("PRAGMA integrity_check;").fetchone()
                ok = bool(res and res[0] == "ok")
                version = DatabaseBackupManager._read_schema_version(conn) if ok else 0
                return ok, version
            finally:
                conn.close()
        except sqlite3.Error:
            return False, 0

    def _next_backup_path(self, schema_version: int, label: str | None = None) -> Path:
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        safe_label = ""
        if label:
            cleaned = "".join(ch for ch in label if ch.isalnum() or ch in ("-", "_"))[:24]
            if cleaned:
                safe_label = f"_{cleaned}"
        base = f"neuron_v{schema_version:03d}_{ts}{safe_label}"
        candidate = self.backups_dir / f"{base}.db"
        counter = 1
        while candidate.exists():
            candidate = self.backups_dir / f"{base}_{counter}.db"
            counter += 1
        return candidate

    def create_backup(
        self,
        *,
        label: str | None = None,
        retention: int | None = None,
    ) -> BackupInfo:
        """Create a WAL-safe online backup, verify its integrity, and prune old backups."""
        with self.db_manager.connection() as src_conn:
            schema_version = self._read_schema_version(src_conn)
            target_path = self._next_backup_path(schema_version, label=label)
            tmp_path = target_path.with_suffix(".db.tmp")
            if tmp_path.exists():
                tmp_path.unlink()

            dst_conn = sqlite3.connect(str(tmp_path), timeout=10.0)
            try:
                src_conn.backup(dst_conn)
                dst_conn.commit()
            finally:
                dst_conn.close()

        ok, verified_version = self.verify_sqlite_file(tmp_path)
        if not ok:
            tmp_path.unlink(missing_ok=True)
            raise BackupError(f"Backup integrity verification failed for {target_path.name}")

        tmp_path.replace(target_path)
        created_at = datetime.now(timezone.utc).isoformat()
        info = BackupInfo(
            filename=target_path.name,
            path=str(target_path),
            created_at=created_at,
            schema_version=verified_version,
            size_bytes=target_path.stat().st_size,
            integrity_ok=True,
            label=label,
        )
        meta_path = target_path.with_suffix(".meta.json")
        meta_path.write_text(json.dumps(info.to_dict(), indent=2), encoding="utf-8")

        keep = max(1, retention if retention is not None else self.default_retention)
        self.prune_backups(keep_latest=keep)
        return info

    def list_backups(self) -> list[BackupInfo]:
        """List all backups in backups_dir sorted newest-first."""
        items: list[BackupInfo] = []
        for path in sorted(self.backups_dir.glob("*.db"), key=lambda p: p.stat().st_mtime, reverse=True):
            meta_path = path.with_suffix(".meta.json")
            meta: dict[str, Any] = {}
            if meta_path.is_file():
                try:
                    meta = json.loads(meta_path.read_text(encoding="utf-8"))
                except Exception:
                    meta = {}
            ok, version = self.verify_sqlite_file(path)
            created_at = str(
                meta.get("created_at")
                or datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat()
            )
            items.append(
                BackupInfo(
                    filename=path.name,
                    path=str(path),
                    created_at=created_at,
                    schema_version=version,
                    size_bytes=path.stat().st_size,
                    integrity_ok=ok,
                    label=meta.get("label"),
                )
            )
        return items

    def prune_backups(self, keep_latest: int = 10) -> list[str]:
        """Prune old backups while never deleting the last valid backup."""
        keep = max(1, keep_latest)
        backups = self.list_backups()
        valid = [b for b in backups if b.integrity_ok]
        deleted: list[str] = []

        if len(valid) <= keep:
            return deleted

        to_remove = valid[keep:]
        # Double-check we never delete the only valid backup
        if len(valid) - len(to_remove) < 1:
            return deleted

        for b in to_remove:
            p = Path(b.path)
            p.unlink(missing_ok=True)
            p.with_suffix(".meta.json").unlink(missing_ok=True)
            deleted.append(b.filename)
        return deleted

    def restore_backup(
        self,
        backup_filename_or_path: str | Path,
        *,
        migrations_dir: Path | None = None,
    ) -> dict[str, Any]:
        """Verify and atomically restore a backup into db_manager.db_path."""
        candidate = Path(backup_filename_or_path)
        if not candidate.is_absolute():
            candidate = self.backups_dir / candidate.name

        if not candidate.is_file():
            raise BackupError(f"Backup file not found: {candidate}")

        ok, backup_version = self.verify_sqlite_file(candidate)
        if not ok:
            raise BackupError(f"Backup failed integrity check and cannot be restored: {candidate.name}")

        if migrations_dir is not None and migrations_dir.exists():
            runner = MigrationRunner(self.db_manager, migrations_dir)
            known = runner.discover_migrations()
            max_known = max((m.version for m in known), default=0)
            if backup_version > max_known:
                raise BackupError(
                    f"Backup schema version {backup_version} is newer than supported version {max_known}."
                )

        # Create a pre-restore safety snapshot if current DB exists and is valid
        pre_restore_backup: str | None = None
        if self.db_manager.db_path.exists():
            cur_ok, _ = self.verify_sqlite_file(self.db_manager.db_path)
            if cur_ok:
                snap = self.create_backup(label="pre_restore")
                pre_restore_backup = snap.filename

        src_conn = sqlite3.connect(f"file:{candidate}?mode=ro", uri=True, timeout=10.0)
        try:
            with self.db_manager.connection() as dst_conn:
                src_conn.backup(dst_conn)
                dst_conn.commit()
        finally:
            src_conn.close()

        post_ok, restored_version = self.verify_sqlite_file(self.db_manager.db_path)
        if not post_ok:
            raise BackupError("Restored database failed integrity check.")

        applied_after: list[int] = []
        if migrations_dir is not None and migrations_dir.exists():
            applied_after = MigrationRunner(self.db_manager, migrations_dir).apply_pending()

        return {
            "restored_from": candidate.name,
            "pre_restore_backup": pre_restore_backup,
            "restored_schema_version": restored_version,
            "applied_migrations_after_restore": applied_after,
            "integrity_ok": post_ok,
        }
