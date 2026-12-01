"""Versioned SQLite schema migration runner for NEURON."""

from __future__ import annotations

import hashlib
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from database.connection import DatabaseManager

MIGRATION_FILENAME_RE = re.compile(r"^(\d+)_([a-zA-Z0-9_]+)\.sql$")


@dataclass(frozen=True)
class MigrationFile:
    """Represents a single SQL migration script."""

    version: int
    name: str
    path: Path
    checksum: str
    sql: str


@dataclass(frozen=True)
class MigrationStatus:
    """Represents current database migration state."""

    current_version: int
    applied_versions: list[int]
    pending_versions: list[int]


class MigrationError(RuntimeError):
    """Raised when migration discovery, validation, or execution fails."""


class MigrationRunner:
    """Applies versioned SQL migrations atomically."""

    def __init__(self, db_manager: DatabaseManager, migrations_dir: Path) -> None:
        self.db_manager = db_manager
        self.migrations_dir = migrations_dir

    def _ensure_migrations_table(self) -> None:
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    checksum TEXT NOT NULL,
                    applied_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                );
                """
            )

    def discover_migrations(self) -> list[MigrationFile]:
        """Discover and validate migration files sorted by version."""
        if not self.migrations_dir.exists():
            raise MigrationError(f"Migrations directory does not exist: {self.migrations_dir}")

        migrations: list[MigrationFile] = []
        seen_versions: set[int] = set()

        for path in sorted(self.migrations_dir.iterdir()):
            if not path.is_file() or path.suffix != ".sql":
                continue
            match = MIGRATION_FILENAME_RE.match(path.name)
            if not match:
                raise MigrationError(
                    f"Invalid migration filename '{path.name}'. Expected NNN_description.sql"
                )
            version = int(match.group(1))
            if version in seen_versions:
                raise MigrationError(f"Duplicate migration version: {version}")
            seen_versions.add(version)

            sql = path.read_text(encoding="utf-8")
            checksum = hashlib.sha256(sql.encode("utf-8")).hexdigest()
            migrations.append(
                MigrationFile(
                    version=version,
                    name=match.group(2),
                    path=path,
                    checksum=checksum,
                    sql=sql,
                )
            )

        migrations.sort(key=lambda m: m.version)
        return migrations

    def get_applied_migrations(self) -> dict[int, str]:
        """Return mapping of applied version -> checksum."""
        self._ensure_migrations_table()
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT version, checksum FROM schema_migrations ORDER BY version ASC;"
            ).fetchall()
            return {int(row["version"]): str(row["checksum"]) for row in rows}

    def get_status(self) -> MigrationStatus:
        """Return current, applied, and pending migration versions."""
        discovered = self.discover_migrations()
        applied = self.get_applied_migrations()
        applied_versions = sorted(applied.keys())
        pending_versions = [m.version for m in discovered if m.version not in applied]
        current_version = applied_versions[-1] if applied_versions else 0
        return MigrationStatus(
            current_version=current_version,
            applied_versions=applied_versions,
            pending_versions=pending_versions,
        )

    def apply_pending(self) -> list[int]:
        """Apply all pending migrations in order. Returns newly applied versions."""
        discovered = self.discover_migrations()
        applied = self.get_applied_migrations()
        newly_applied: list[int] = []

        for migration in discovered:
            if migration.version in applied:
                if applied[migration.version] != migration.checksum:
                    raise MigrationError(
                        f"Checksum mismatch for already-applied migration {migration.version:03d}_{migration.name}"
                    )
                continue

            with self.db_manager.transaction() as conn:
                for statement in _split_sql_statements(migration.sql):
                    conn.execute(statement)
                conn.execute(
                    "INSERT INTO schema_migrations (version, name, checksum) VALUES (?, ?, ?);",
                    (migration.version, migration.name, migration.checksum),
                )
            newly_applied.append(migration.version)

        return newly_applied


def _split_sql_statements(sql: str) -> list[str]:
    """Split SQL script into executable statements, respecting sqlite3.complete_statement."""
    statements: list[str] = []
    buffer: list[str] = []
    for line in sql.splitlines(keepends=True):
        stripped = line.strip()
        if not buffer and (not stripped or stripped.startswith("--")):
            continue
        buffer.append(line)
        candidate = "".join(buffer)
        if sqlite3.complete_statement(candidate):
            cleaned = candidate.strip()
            if cleaned:
                statements.append(cleaned)
            buffer.clear()
    leftover = "".join(buffer).strip()
    if leftover:
        statements.append(leftover)
    return statements
