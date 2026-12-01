"""SQLite connection and transaction management for NEURON."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


class DatabaseManager:
    """Manages SQLite connections, WAL mode, foreign keys, and transactions."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def _configure_connection(self, conn: sqlite3.Connection) -> sqlite3.Connection:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        conn.execute("PRAGMA temp_store = MEMORY;")
        return conn

    def connect(self) -> sqlite3.Connection:
        """Create and configure a new SQLite connection."""
        conn = sqlite3.connect(
            str(self.db_path),
            timeout=10.0,
            isolation_level=None,
            check_same_thread=False,
        )
        return self._configure_connection(conn)

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        """Yield a configured SQLite connection and close it on exit."""
        conn = self.connect()
        try:
            yield conn
        finally:
            conn.close()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Execute operations inside an explicit SQLite transaction."""
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            try:
                yield conn
                conn.execute("COMMIT;")
            except Exception:
                conn.execute("ROLLBACK;")
                raise

    def get_database_size_bytes(self) -> int:
        """Return total size of the SQLite database + WAL + SHM files in bytes."""
        total = 0
        for suffix in ("", "-wal", "-shm"):
            target = Path(f"{self.db_path}{suffix}")
            if target.exists():
                total += target.stat().st_size
        return total

    def get_journal_mode(self) -> str:
        """Return the active SQLite journal mode (e.g., 'wal')."""
        with self.connection() as conn:
            row = conn.execute("PRAGMA journal_mode;").fetchone()
            return str(row[0]) if row else "unknown"

    def check_integrity(self) -> bool:
        """Run a quick SQLite integrity check."""
        with self.connection() as conn:
            row = conn.execute("PRAGMA quick_check;").fetchone()
            return bool(row and row[0] == "ok")

    def get_table_counts(self) -> dict[str, int]:
        """Return row counts for all user tables in the database."""
        with self.connection() as conn:
            tables = conn.execute(
                """
                SELECT name FROM sqlite_master
                WHERE type = 'table'
                  AND name NOT LIKE 'sqlite_%'
                  AND name NOT LIKE '%_fts%'
                  AND name != 'schema_migrations'
                ORDER BY name;
                """
            ).fetchall()
            counts: dict[str, int] = {}
            for row in tables:
                table_name = row["name"]
                count_row = conn.execute(f'SELECT COUNT(*) AS cnt FROM "{table_name}";').fetchone()
                counts[table_name] = int(count_row["cnt"]) if count_row else 0
            return counts
