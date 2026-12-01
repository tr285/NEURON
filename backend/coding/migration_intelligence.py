"""Phase 12 Database Migration Intelligence Engine."""

from __future__ import annotations

import re
import sqlite3
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from backend.coding.repo_intelligence import RepositoryMap

DESTRUCTIVE_SQL_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("drop_table", re.compile(r"\bDROP\s+TABLE\b", re.IGNORECASE)),
    ("drop_column", re.compile(r"\bDROP\s+COLUMN\b", re.IGNORECASE)),
    ("truncate_table", re.compile(r"\bTRUNCATE\s+TABLE\b", re.IGNORECASE)),
    ("delete_without_where", re.compile(r"\bDELETE\s+FROM\s+[A-Za-z0-9_]+\s*;", re.IGNORECASE)),
)
CREATE_TABLE_NAME_RE = re.compile(
    r"""CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([A-Za-z0-9_]+)""",
    re.IGNORECASE,
)


@dataclass
class MigrationAnalysis:
    """Validation, compatibility, and rollback plan for SQL migrations."""

    sql_files_checked: list[str] = field(default_factory=list)
    existing_tables: list[str] = field(default_factory=list)
    planned_tables: list[str] = field(default_factory=list)
    destructive_operations: list[dict[str, str]] = field(default_factory=list)
    requires_explicit_approval: bool = False
    syntax_valid: bool = True
    syntax_errors: list[str] = field(default_factory=list)
    rollback_statements: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class DatabaseMigrationIntelligence:
    """Inspects schemas, validates SQL migrations, and plans safe rollbacks."""

    def analyze_sql_changes(
        self,
        *,
        repo_map: RepositoryMap,
        proposed_sql: list[tuple[str, str]] | None = None,
    ) -> MigrationAnalysis:
        existing = sorted({t["table"] for t in repo_map.database_tables})
        analysis = MigrationAnalysis(existing_tables=existing)

        root = Path(repo_map.root_path)
        sql_items: list[tuple[str, str]] = list(proposed_sql or [])

        # Also inspect existing .sql files if no proposed SQL passed
        if not sql_items:
            for p in sorted(root.rglob("*.sql")):
                rel = p.relative_to(root).as_posix()
                if ".git" in rel or "node_modules" in rel:
                    continue
                try:
                    sql_items.append((rel, p.read_text(encoding="utf-8", errors="replace")))
                except OSError:
                    continue

        for rel, sql_text in sql_items:
            analysis.sql_files_checked.append(rel)
            for label, pat in DESTRUCTIVE_SQL_PATTERNS:
                if pat.search(sql_text):
                    analysis.destructive_operations.append({"file": rel, "operation": label})
                    analysis.requires_explicit_approval = True

            for match in CREATE_TABLE_NAME_RE.finditer(sql_text):
                tname = match.group(1)
                analysis.planned_tables.append(tname)
                analysis.rollback_statements.append(f"DROP TABLE IF EXISTS {tname};")

            # Validate SQLite syntax in-memory without touching production DB
            try:
                mem_conn = sqlite3.connect(":memory:")
                mem_conn.executescript(sql_text)
                mem_conn.close()
            except sqlite3.Error as exc:
                # Ignore "no such table" for incremental ALTER/INDEX scripts referencing existing tables
                if "no such table" not in str(exc).lower():
                    analysis.syntax_valid = False
                    analysis.syntax_errors.append(f"{rel}: {exc}")

        return analysis
