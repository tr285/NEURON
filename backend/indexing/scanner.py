"""Read-only filesystem discovery engine for NEURON."""

from __future__ import annotations

import hashlib
import mimetypes
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from backend.core.exceptions import SecurityBoundaryError
from backend.indexing.exclusions import ExclusionConfig, ExclusionEngine
from backend.security.boundaries import validate_project_path
from backend.security.secrets import is_sensitive_filename

SUPPORTED_EXTENSIONS: dict[str, tuple[str, str]] = {
    ".py": ("python", "source"),
    ".pyi": ("python", "source"),
    ".java": ("java", "source"),
    ".rs": ("rust", "source"),
    ".go": ("go", "source"),
    ".js": ("javascript", "source"),
    ".mjs": ("javascript", "source"),
    ".cjs": ("javascript", "source"),
    ".ts": ("typescript", "source"),
    ".mts": ("typescript", "source"),
    ".jsx": ("jsx", "source"),
    ".tsx": ("tsx", "source"),
    ".html": ("html", "source"),
    ".htm": ("html", "source"),
    ".css": ("css", "source"),
    ".scss": ("scss", "source"),
    ".json": ("json", "config"),
    ".yaml": ("yaml", "config"),
    ".yml": ("yaml", "config"),
    ".toml": ("toml", "config"),
    ".md": ("markdown", "docs"),
    ".markdown": ("markdown", "docs"),
    ".txt": ("text", "docs"),
    ".pdf": ("pdf", "docs"),
    ".csv": ("csv", "data"),
    ".sql": ("sql", "source"),
    ".xml": ("xml", "config"),
    ".sh": ("shell", "script"),
    ".bash": ("shell", "script"),
    ".zsh": ("shell", "script"),
    ".log": ("log", "log"),
}

DEFAULT_MAX_TEXT_BYTES = 5 * 1024 * 1024  # 5 MB
DEFAULT_MAX_PDF_BYTES = 20 * 1024 * 1024  # 20 MB


@dataclass(frozen=True)
class DiscoveredFile:
    """Metadata for a discovered file inside an approved project root."""

    relative_path: str
    absolute_path: Path
    file_name: str
    extension: str
    language: str | None
    classification: str
    mime_type: str | None
    size_bytes: int
    last_modified_at: str
    content_hash: str
    encoding: str | None
    is_binary: bool
    is_sensitive_name: bool
    skipped_reason: str | None = None


@dataclass
class ScanErrorRecord:
    """Non-fatal error encountered during filesystem discovery."""

    file_path: str
    error_type: str
    message: str


@dataclass
class ScanSummary:
    """Result of scanning a project directory."""

    root_path: Path
    discovered_files: list[DiscoveredFile] = field(default_factory=list)
    excluded_count: int = 0
    errors: list[ScanErrorRecord] = field(default_factory=list)
    cancelled: bool = False


def compute_sha256_streaming(path: Path, chunk_size: int = 65536) -> str:
    """Compute SHA-256 hex digest using bounded memory."""
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            hasher.update(chunk)
    return hasher.hexdigest()


def detect_binary_and_encoding(path: Path) -> tuple[bool, str | None]:
    """Inspect a small prefix of a file to detect binary data and text encoding."""
    if path.suffix.lower() == ".pdf":
        return True, None

    with path.open("rb") as handle:
        sample = handle.read(8192)

    if not sample:
        return False, "utf-8"

    if b"\x00" in sample:
        return True, None

    for enc in ("utf-8-sig", "utf-8"):
        try:
            sample.decode(enc)
            return False, enc
        except UnicodeDecodeError:
            continue

    # Check if mostly printable ASCII/Latin-1 or binary noise
    non_text = sum(1 for b in sample if b < 9 or (13 < b < 32))
    if non_text / len(sample) > 0.15:
        return True, None

    return False, "latin-1"


class FileScanner:
    """Recursive, read-only, boundary-enforced filesystem scanner."""

    def __init__(
        self,
        exclusion_config: ExclusionConfig | None = None,
        max_text_bytes: int = DEFAULT_MAX_TEXT_BYTES,
        max_pdf_bytes: int = DEFAULT_MAX_PDF_BYTES,
    ) -> None:
        self.exclusion_config = exclusion_config or ExclusionConfig()
        self.max_text_bytes = max_text_bytes
        self.max_pdf_bytes = max_pdf_bytes

    def scan(
        self,
        raw_root: str | Path,
        cancel_check: Callable[[], bool] | None = None,
        progress_callback: Callable[[int, str], None] | None = None,
    ) -> ScanSummary:
        """Scan an approved directory recursively without modifying files."""
        project_root = validate_project_path(raw_root)
        exclusions = ExclusionEngine(project_root, self.exclusion_config)
        summary = ScanSummary(root_path=project_root)
        stack: list[Path] = [project_root]

        while stack:
            if cancel_check and cancel_check():
                summary.cancelled = True
                break

            current_dir = stack.pop()
            try:
                entries = sorted(os.scandir(current_dir), key=lambda e: e.name)
            except PermissionError as exc:
                rel = str(current_dir.relative_to(project_root)) if current_dir != project_root else "."
                summary.errors.append(
                    ScanErrorRecord(
                        file_path=rel,
                        error_type="permission_error",
                        message=f"Permission denied reading directory: {exc}",
                    )
                )
                continue
            except OSError as exc:
                rel = str(current_dir.relative_to(project_root)) if current_dir != project_root else "."
                summary.errors.append(
                    ScanErrorRecord(
                        file_path=rel,
                        error_type="os_error",
                        message=f"Unable to read directory: {exc}",
                    )
                )
                continue

            for entry in entries:
                if cancel_check and cancel_check():
                    summary.cancelled = True
                    break

                entry_path = Path(entry.path)
                try:
                    rel_path = str(entry_path.relative_to(project_root))
                except ValueError:
                    continue

                # Validate symlinks strictly: never follow symlinks outside approved root
                if entry.is_symlink():
                    try:
                        resolved_target = entry_path.resolve(strict=True)
                        if not resolved_target.is_relative_to(project_root):
                            summary.errors.append(
                                ScanErrorRecord(
                                    file_path=rel_path,
                                    error_type="unsafe_symlink",
                                    message="Symlink points outside approved project root; skipped.",
                                )
                            )
                            continue
                    except (OSError, RuntimeError):
                        summary.errors.append(
                            ScanErrorRecord(
                                file_path=rel_path,
                                error_type="broken_symlink",
                                message="Broken or cyclic symlink; skipped.",
                            )
                        )
                        continue

                try:
                    is_dir = entry.is_dir(follow_symlinks=False)
                    is_file = entry.is_file(follow_symlinks=False)
                except OSError as exc:
                    summary.errors.append(
                        ScanErrorRecord(
                            file_path=rel_path,
                            error_type="os_error",
                            message=str(exc),
                        )
                    )
                    continue

                if is_dir:
                    excluded, _ = exclusions.is_dir_excluded(rel_path, entry.name)
                    if excluded:
                        summary.excluded_count += 1
                        continue
                    stack.append(entry_path)
                    continue

                if not is_file:
                    continue

                excluded, _ = exclusions.is_file_excluded(rel_path, entry_path)
                if excluded:
                    summary.excluded_count += 1
                    continue

                ext = entry_path.suffix.lower()
                sensitive_name = is_sensitive_filename(entry_path)
                if ext not in SUPPORTED_EXTENSIONS and not sensitive_name:
                    # Skip unsupported extensions quietly unless it's a known sensitive file
                    continue

                try:
                    stat = entry.stat(follow_symlinks=False)
                except (PermissionError, OSError) as exc:
                    summary.errors.append(
                        ScanErrorRecord(
                            file_path=rel_path,
                            error_type="permission_error",
                            message=f"Cannot stat file: {exc}",
                        )
                    )
                    continue

                size_bytes = stat.st_size
                mtime_iso = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat()
                mime_type, _ = mimetypes.guess_type(entry.name)
                lang, classification = SUPPORTED_EXTENSIONS.get(
                    ext, (None, "secret_excluded" if sensitive_name else "unknown")
                )
                if sensitive_name:
                    classification = "secret_excluded"

                max_limit = self.max_pdf_bytes if ext == ".pdf" else self.max_text_bytes
                if size_bytes > max_limit:
                    summary.discovered_files.append(
                        DiscoveredFile(
                            relative_path=rel_path,
                            absolute_path=entry_path,
                            file_name=entry.name,
                            extension=ext,
                            language=lang,
                            classification=classification,
                            mime_type=mime_type,
                            size_bytes=size_bytes,
                            last_modified_at=mtime_iso,
                            content_hash=f"size:{size_bytes}:mtime:{int(stat.st_mtime)}",
                            encoding=None,
                            is_binary=(ext == ".pdf"),
                            is_sensitive_name=sensitive_name,
                            skipped_reason=f"exceeds_max_size:{max_limit}",
                        )
                    )
                    continue

                try:
                    is_bin, encoding = detect_binary_and_encoding(entry_path)
                    if is_bin and ext != ".pdf":
                        summary.discovered_files.append(
                            DiscoveredFile(
                                relative_path=rel_path,
                                absolute_path=entry_path,
                                file_name=entry.name,
                                extension=ext,
                                language=lang,
                                classification="binary",
                                mime_type=mime_type,
                                size_bytes=size_bytes,
                                last_modified_at=mtime_iso,
                                content_hash="",
                                encoding=None,
                                is_binary=True,
                                is_sensitive_name=sensitive_name,
                                skipped_reason="binary_content_detected",
                            )
                        )
                        continue

                    content_hash = compute_sha256_streaming(entry_path)
                except PermissionError as exc:
                    summary.errors.append(
                        ScanErrorRecord(
                            file_path=rel_path,
                            error_type="permission_error",
                            message=f"Permission denied reading file: {exc}",
                        )
                    )
                    continue
                except OSError as exc:
                    summary.errors.append(
                        ScanErrorRecord(
                            file_path=rel_path,
                            error_type="os_error",
                            message=f"Error reading file: {exc}",
                        )
                    )
                    continue

                summary.discovered_files.append(
                    DiscoveredFile(
                        relative_path=rel_path,
                        absolute_path=entry_path,
                        file_name=entry.name,
                        extension=ext,
                        language=lang,
                        classification=classification,
                        mime_type=mime_type,
                        size_bytes=size_bytes,
                        last_modified_at=mtime_iso,
                        content_hash=content_hash,
                        encoding=encoding,
                        is_binary=is_bin,
                        is_sensitive_name=sensitive_name,
                    )
                )

                if progress_callback:
                    progress_callback(len(summary.discovered_files), rel_path)

        return summary
