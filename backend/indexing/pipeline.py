"""Persistent incremental indexing pipeline for NEURON."""

from __future__ import annotations

import json
import threading
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.cognitive.parsers import parse_file
from backend.core.exceptions import NeuronError, ResourceNotFoundError
from backend.core.logging import get_logger
from backend.indexing.exclusions import ExclusionConfig
from backend.indexing.scanner import DiscoveredFile, FileScanner
from backend.security.secrets import SecretDetector
from database.connection import DatabaseManager

logger = get_logger("neuron.indexing.pipeline")


class IndexingPipeline:
    """Runs incremental discovery, secret screening, parsing, and SQLite/FTS5 updates."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db_manager = db_manager
        self._cancel_lock = threading.Lock()
        self._cancelled_jobs: set[str] = set()
        self._active_threads: dict[str, threading.Thread] = {}

    def cancel_job(self, job_id: str) -> None:
        """Request cancellation of a running indexing job."""
        with self._cancel_lock:
            self._cancelled_jobs.add(job_id)

    def _is_cancelled(self, job_id: str) -> bool:
        with self._cancel_lock:
            return job_id in self._cancelled_jobs

    def start_background_index(
        self,
        project_id: str,
        force_reindex: bool = False,
        exclusion_config: ExclusionConfig | None = None,
    ) -> dict[str, Any]:
        """Create a queued job and execute indexing in a lightweight daemon thread."""
        job_id = self._create_job(project_id)
        thread = threading.Thread(
            target=self._run_job_safe,
            args=(project_id, job_id, force_reindex, exclusion_config),
            daemon=True,
            name=f"neuron-index-{job_id[:8]}",
        )
        self._active_threads[job_id] = thread
        thread.start()
        return self.get_job(job_id)

    def run_index_sync(
        self,
        project_id: str,
        force_reindex: bool = False,
        exclusion_config: ExclusionConfig | None = None,
    ) -> dict[str, Any]:
        """Run the full incremental indexing pipeline synchronously."""
        job_id = self._create_job(project_id)
        self._execute_job(project_id, job_id, force_reindex=force_reindex, exclusion_config=exclusion_config)
        return self.get_job(job_id)

    def _create_job(self, project_id: str) -> str:
        with self.db_manager.transaction() as conn:
            project = conn.execute(
                "SELECT id, status FROM projects WHERE id = ?;",
                (project_id,),
            ).fetchone()
            if not project:
                raise ResourceNotFoundError(
                    f"Project '{project_id}' not found.",
                    details={"project_id": project_id},
                )
            if project["status"] == "paused":
                raise NeuronError(
                    "Project indexing is paused. Resume the project before indexing.",
                    code="PROJECT_PAUSED",
                    status_code=409,
                    details={"project_id": project_id},
                )

            job_id = str(uuid.uuid4())
            conn.execute(
                """
                INSERT INTO indexing_jobs (id, project_id, status)
                VALUES (?, ?, 'queued');
                """,
                (job_id, project_id),
            )
            return job_id

    def _run_job_safe(
        self,
        project_id: str,
        job_id: str,
        force_reindex: bool,
        exclusion_config: ExclusionConfig | None,
    ) -> None:
        try:
            self._execute_job(project_id, job_id, force_reindex=force_reindex, exclusion_config=exclusion_config)
        except Exception as exc:
            logger.exception("Indexing job failed", exc_info=exc)
            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    UPDATE indexing_jobs
                    SET status = 'failed',
                        error_message = ?,
                        completed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = ?;
                    """,
                    (str(exc), job_id),
                )
        finally:
            self._active_threads.pop(job_id, None)
            with self._cancel_lock:
                self._cancelled_jobs.discard(job_id)

    def _execute_job(
        self,
        project_id: str,
        job_id: str,
        force_reindex: bool,
        exclusion_config: ExclusionConfig | None,
    ) -> None:
        with self.db_manager.transaction() as conn:
            project = conn.execute(
                "SELECT id, name, root_path FROM projects WHERE id = ?;",
                (project_id,),
            ).fetchone()
            if not project:
                raise ResourceNotFoundError(f"Project '{project_id}' not found.")
            root_path = Path(project["root_path"])
            conn.execute(
                """
                UPDATE indexing_jobs
                SET status = 'running',
                    started_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (job_id,),
            )

        scanner = FileScanner(exclusion_config=exclusion_config)
        secret_detector = SecretDetector()
        scan = scanner.scan(root_path, cancel_check=lambda: self._is_cancelled(job_id))

        if scan.cancelled:
            with self.db_manager.transaction() as conn:
                conn.execute(
                    """
                    UPDATE indexing_jobs
                    SET status = 'cancelled',
                        completed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE id = ?;
                    """,
                    (job_id,),
                )
            return

        # Load existing file index for incremental change detection
        with self.db_manager.connection() as conn:
            existing_rows = conn.execute(
                "SELECT id, relative_path, content_hash, last_modified_at FROM files WHERE project_id = ?;",
                (project_id,),
            ).fetchall()

        existing_by_rel: dict[str, dict[str, Any]] = {
            r["relative_path"]: {
                "id": r["id"],
                "content_hash": r["content_hash"],
                "last_modified_at": r["last_modified_at"],
            }
            for r in existing_rows
        }

        discovered_by_rel: dict[str, DiscoveredFile] = {
            f.relative_path: f for f in scan.discovered_files
        }

        deleted_rels = [rel for rel in existing_by_rel if rel not in discovered_by_rel]
        # Build hash -> deleted relative_path map for rename detection
        deleted_hash_to_rel: dict[str, str] = {}
        for rel in deleted_rels:
            h = existing_by_rel[rel]["content_hash"]
            if h and h not in deleted_hash_to_rel:
                deleted_hash_to_rel[h] = rel

        new_count = 0
        modified_count = 0
        unchanged_count = 0
        renamed_count = 0
        error_count = len(scan.errors)
        processed_count = 0
        total_files = len(scan.discovered_files)
        lang_counter: Counter[str] = Counter()

        with self.db_manager.transaction() as conn:
            # Clear previous scan errors for this project before recording fresh ones
            conn.execute("DELETE FROM indexing_errors WHERE project_id = ?;", (project_id,))
            for err in scan.errors:
                conn.execute(
                    """
                    INSERT INTO indexing_errors (id, project_id, job_id, file_path, error_type, message)
                    VALUES (?, ?, ?, ?, ?, ?);
                    """,
                    (str(uuid.uuid4()), project_id, job_id, err.file_path, err.error_type, err.message),
                )

            conn.execute(
                "UPDATE indexing_jobs SET total_files = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE id = ?;",
                (total_files, job_id),
            )

            for item in scan.discovered_files:
                if self._is_cancelled(job_id):
                    conn.execute(
                        """
                        UPDATE indexing_jobs
                        SET status = 'cancelled',
                            processed_files = ?,
                            completed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                            updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                        WHERE id = ?;
                        """,
                        (processed_count, job_id),
                    )
                    return

                if item.language and item.classification == "source":
                    lang_counter[item.language] += 1

                existing = existing_by_rel.get(item.relative_path)
                is_unchanged = (
                    not force_reindex
                    and existing is not None
                    and existing["content_hash"] == item.content_hash
                    and existing["last_modified_at"] == item.last_modified_at
                )

                if is_unchanged:
                    unchanged_count += 1
                    processed_count += 1
                    continue

                if existing is not None:
                    file_id = existing["id"]
                    modified_count += 1
                elif item.content_hash and item.content_hash in deleted_hash_to_rel:
                    # Renamed file detected via matching SHA-256
                    old_rel = deleted_hash_to_rel.pop(item.content_hash)
                    deleted_rels.remove(old_rel)
                    file_id = existing_by_rel[old_rel]["id"]
                    renamed_count += 1
                else:
                    file_id = str(uuid.uuid4())
                    new_count += 1

                # Screen for secrets & parse content
                indexing_status = "indexed"
                secret_detected = 0
                parse_error: str | None = None
                summary_text = ""
                content_excerpt = ""
                symbols = []
                imports = []
                extra_meta: dict[str, str] = {}

                if item.skipped_reason:
                    indexing_status = "skipped"
                    summary_text = f"Skipped: {item.skipped_reason}"
                elif item.is_sensitive_name:
                    indexing_status = "secret_excluded"
                    secret_detected = 1
                    summary_text = "Sensitive file excluded from content indexing (.env / credential file)"
                    extra_meta["secret_categories"] = json.dumps(["sensitive_filename"])
                else:
                    # Screen text content before parsing or storing
                    if not item.is_binary:
                        try:
                            raw_text = item.absolute_path.read_text(
                                encoding=item.encoding or "utf-8", errors="replace"
                            )
                            sec = secret_detector.scan_text(raw_text)
                            if sec.has_secret:
                                indexing_status = "secret_excluded"
                                secret_detected = 1
                                summary_text = "Excluded from content indexing: secret pattern detected"
                                extra_meta["secret_categories"] = json.dumps(sec.categories)
                        except OSError as exc:
                            indexing_status = "error"
                            parse_error = f"Unable to read file: {exc}"
                            error_count += 1

                    if indexing_status == "indexed":
                        parsed = parse_file(item.absolute_path, item.extension, item.encoding)
                        symbols = parsed.symbols
                        imports = parsed.imports
                        extra_meta.update(parsed.metadata)
                        summary_text = parsed.summary
                        content_excerpt = parsed.content_excerpt
                        parse_error = parsed.parse_error
                        if parse_error:
                            indexing_status = "parse_error"
                            error_count += 1
                            conn.execute(
                                """
                                INSERT INTO indexing_errors (id, project_id, job_id, file_path, error_type, message)
                                VALUES (?, ?, ?, ?, 'parse_error', ?);
                                """,
                                (str(uuid.uuid4()), project_id, job_id, item.relative_path, parse_error),
                            )

                # Upsert files table
                conn.execute(
                    """
                    INSERT INTO files (
                        id, project_id, relative_path, absolute_path, extension, language,
                        content_hash, size_bytes, is_binary, last_modified_at, indexed_at,
                        mime_type, encoding, classification, indexing_status, secret_detected,
                        parse_error, summary
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'), ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        relative_path = excluded.relative_path,
                        absolute_path = excluded.absolute_path,
                        extension = excluded.extension,
                        language = excluded.language,
                        content_hash = excluded.content_hash,
                        size_bytes = excluded.size_bytes,
                        is_binary = excluded.is_binary,
                        last_modified_at = excluded.last_modified_at,
                        indexed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                        mime_type = excluded.mime_type,
                        encoding = excluded.encoding,
                        classification = excluded.classification,
                        indexing_status = excluded.indexing_status,
                        secret_detected = excluded.secret_detected,
                        parse_error = excluded.parse_error,
                        summary = excluded.summary,
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now');
                    """,
                    (
                        file_id,
                        project_id,
                        item.relative_path,
                        str(item.absolute_path),
                        item.extension,
                        item.language,
                        item.content_hash,
                        item.size_bytes,
                        1 if item.is_binary else 0,
                        item.last_modified_at,
                        item.mime_type,
                        item.encoding,
                        item.classification,
                        indexing_status,
                        secret_detected,
                        parse_error,
                        summary_text,
                    ),
                )

                # Refresh child metadata, symbols, imports, and FTS5
                conn.execute("DELETE FROM file_metadata WHERE file_id = ?;", (file_id,))
                for mk, mv in extra_meta.items():
                    conn.execute(
                        """
                        INSERT INTO file_metadata (id, file_id, meta_key, meta_value, value_type)
                        VALUES (?, ?, ?, ?, 'string');
                        """,
                        (str(uuid.uuid4()), file_id, mk, str(mv)),
                    )

                conn.execute("DELETE FROM code_symbols WHERE file_id = ?;", (file_id,))
                for sym in symbols:
                    conn.execute(
                        """
                        INSERT INTO code_symbols (
                            id, file_id, project_id, name, qualified_name,
                            symbol_type, signature, start_line, end_line, docstring
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                        """,
                        (
                            str(uuid.uuid4()),
                            file_id,
                            project_id,
                            sym.name,
                            sym.qualified_name,
                            sym.symbol_type,
                            sym.signature,
                            sym.start_line,
                            sym.end_line,
                            sym.docstring,
                        ),
                    )

                conn.execute("DELETE FROM file_imports WHERE file_id = ?;", (file_id,))
                for imp in imports:
                    conn.execute(
                        """
                        INSERT INTO file_imports (
                            id, file_id, project_id, module_name, imported_names_json,
                            line_number, is_relative
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?);
                        """,
                        (
                            str(uuid.uuid4()),
                            file_id,
                            project_id,
                            imp.module_name,
                            json.dumps(imp.imported_names),
                            imp.line_number,
                            1 if imp.is_relative else 0,
                        ),
                    )

                conn.execute("DELETE FROM files_fts WHERE file_id = ?;", (file_id,))
                if secret_detected == 0 and indexing_status in {"indexed", "parse_error"}:
                    symbols_text = " ".join(s.qualified_name for s in symbols)
                    conn.execute(
                        """
                        INSERT INTO files_fts (file_id, project_id, relative_path, symbols_text, content_excerpt)
                        VALUES (?, ?, ?, ?, ?);
                        """,
                        (file_id, project_id, item.relative_path, symbols_text, content_excerpt),
                    )

                processed_count += 1

            # Remove deleted files
            deleted_count = len(deleted_rels)
            for del_rel in deleted_rels:
                del_id = existing_by_rel[del_rel]["id"]
                conn.execute("DELETE FROM files_fts WHERE file_id = ?;", (del_id,))
                conn.execute("DELETE FROM files WHERE id = ?;", (del_id,))

            primary_lang = lang_counter.most_common(1)[0][0] if lang_counter else None
            now_iso = datetime.now(timezone.utc).isoformat()
            conn.execute(
                """
                UPDATE projects
                SET primary_language = COALESCE(?, primary_language),
                    last_indexed_at = ?,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (primary_lang, now_iso, project_id),
            )

            conn.execute(
                """
                UPDATE indexing_jobs
                SET status = 'completed',
                    total_files = ?,
                    processed_files = ?,
                    new_files = ?,
                    modified_files = ?,
                    unchanged_files = ?,
                    deleted_files = ?,
                    renamed_files = ?,
                    error_count = ?,
                    completed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?;
                """,
                (
                    total_files,
                    processed_count,
                    new_count,
                    modified_count,
                    unchanged_count,
                    deleted_count,
                    renamed_count,
                    error_count,
                    job_id,
                ),
            )

            conn.execute(
                """
                INSERT INTO activity_events (id, project_id, event_type, actor, summary, payload_json)
                VALUES (?, ?, 'indexing_completed', 'system', ?, ?);
                """,
                (
                    str(uuid.uuid4()),
                    project_id,
                    (
                        f"Indexed {total_files} files "
                        f"({new_count} new, {modified_count} modified, {unchanged_count} unchanged, "
                        f"{renamed_count} renamed, {deleted_count} deleted)"
                    ),
                    json.dumps(
                        {
                            "job_id": job_id,
                            "total_files": total_files,
                            "new_files": new_count,
                            "modified_files": modified_count,
                            "unchanged_files": unchanged_count,
                            "renamed_files": renamed_count,
                            "deleted_files": deleted_count,
                            "error_count": error_count,
                        }
                    ),
                ),
            )

    def get_job(self, job_id: str) -> dict[str, Any]:
        """Return status and counters for an indexing job."""
        with self.db_manager.connection() as conn:
            row = conn.execute("SELECT * FROM indexing_jobs WHERE id = ?;", (job_id,)).fetchone()
            if not row:
                raise ResourceNotFoundError(f"Indexing job '{job_id}' not found.")
            return dict(row)

    def list_project_jobs(self, project_id: str) -> list[dict[str, Any]]:
        """List recent indexing jobs for a project."""
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM indexing_jobs WHERE project_id = ? ORDER BY created_at DESC LIMIT 20;",
                (project_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def list_project_errors(self, project_id: str) -> list[dict[str, Any]]:
        """List indexing and parser errors for a project."""
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM indexing_errors WHERE project_id = ? ORDER BY created_at DESC LIMIT 100;",
                (project_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def list_project_files(self, project_id: str, limit: int = 200) -> list[dict[str, Any]]:
        """List indexed files for a project."""
        with self.db_manager.connection() as conn:
            rows = conn.execute(
                """
                SELECT id, project_id, relative_path, extension, language, size_bytes,
                       last_modified_at, indexed_at, mime_type, encoding, classification,
                       indexing_status, secret_detected, parse_error, summary
                FROM files
                WHERE project_id = ?
                ORDER BY relative_path ASC
                LIMIT ?;
                """,
                (project_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_file_details(self, file_id: str) -> dict[str, Any]:
        """Return file metadata, extracted symbols, and imports."""
        with self.db_manager.connection() as conn:
            f_row = conn.execute("SELECT * FROM files WHERE id = ?;", (file_id,)).fetchone()
            if not f_row:
                raise ResourceNotFoundError(f"File '{file_id}' not found.")
            symbols = [
                dict(r)
                for r in conn.execute(
                    "SELECT name, qualified_name, symbol_type, signature, start_line, end_line, docstring FROM code_symbols WHERE file_id = ? ORDER BY start_line ASC;",
                    (file_id,),
                ).fetchall()
            ]
            imports = [
                dict(r)
                for r in conn.execute(
                    "SELECT module_name, imported_names_json, line_number, is_relative FROM file_imports WHERE file_id = ? ORDER BY line_number ASC;",
                    (file_id,),
                ).fetchall()
            ]
            meta = {
                r["meta_key"]: r["meta_value"]
                for r in conn.execute(
                    "SELECT meta_key, meta_value FROM file_metadata WHERE file_id = ?;",
                    (file_id,),
                ).fetchall()
            }
            data = dict(f_row)
            data["symbols"] = symbols
            data["imports"] = imports
            data["metadata"] = meta
            return data

    def search_files(self, query: str, project_id: str | None = None, limit: int = 25) -> list[dict[str, Any]]:
        """Search indexed files and symbols using SQLite FTS5."""
        cleaned = query.strip()
        if not cleaned:
            return []
        # Quote tokens safely for FTS5 MATCH
        tokens = [f'"{tok.replace(chr(34), "")}"' for tok in cleaned.split() if tok]
        if not tokens:
            return []
        fts_query = " AND ".join(tokens)

        with self.db_manager.connection() as conn:
            if project_id:
                rows = conn.execute(
                    """
                    SELECT f.id, f.project_id, f.relative_path, f.language, f.summary, f.indexing_status
                    FROM files_fts fts
                    JOIN files f ON f.id = fts.file_id
                    WHERE files_fts MATCH ? AND fts.project_id = ?
                    ORDER BY rank
                    LIMIT ?;
                    """,
                    (fts_query, project_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT f.id, f.project_id, f.relative_path, f.language, f.summary, f.indexing_status
                    FROM files_fts fts
                    JOIN files f ON f.id = fts.file_id
                    WHERE files_fts MATCH ?
                    ORDER BY rank
                    LIMIT ?;
                    """,
                    (fts_query, limit),
                ).fetchall()
            return [dict(r) for r in rows]
