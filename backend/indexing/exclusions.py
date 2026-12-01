"""Configurable exclusion engine with .gitignore support for NEURON."""

from __future__ import annotations

import fnmatch
from dataclasses import dataclass, field
from pathlib import Path

import pathspec

DEFAULT_EXCLUDED_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        "node_modules",
        ".venv",
        "venv",
        "__pycache__",
        "dist",
        "build",
        ".next",
        "coverage",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".cache",
        "target",
        ".turbo",
        ".parcel-cache",
    }
)

DEFAULT_EXCLUDED_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".pyc",
        ".pyo",
        ".pyd",
        ".so",
        ".dylib",
        ".dll",
        ".exe",
        ".bin",
        ".class",
        ".jar",
        ".war",
        ".o",
        ".a",
        ".obj",
        ".wasm",
    }
)

DEFAULT_EXCLUDED_FILES: frozenset[str] = frozenset(
    {
        ".DS_Store",
        "Thumbs.db",
    }
)


@dataclass
class ExclusionConfig:
    """Configurable exclusion rules for project scanning."""

    excluded_dirs: set[str] = field(default_factory=lambda: set(DEFAULT_EXCLUDED_DIRS))
    excluded_extensions: set[str] = field(default_factory=lambda: set(DEFAULT_EXCLUDED_EXTENSIONS))
    excluded_files: set[str] = field(default_factory=lambda: set(DEFAULT_EXCLUDED_FILES))
    custom_globs: list[str] = field(default_factory=list)
    respect_gitignore: bool = True
    include_hidden_files: bool = True


class ExclusionEngine:
    """Evaluates directory and file exclusions including .gitignore rules."""

    def __init__(self, project_root: Path, config: ExclusionConfig | None = None) -> None:
        self.project_root = project_root.resolve()
        self.config = config or ExclusionConfig()
        self._gitignore_spec = self._load_gitignore()
        self._custom_spec = (
            pathspec.PathSpec.from_lines("gitignore", self.config.custom_globs)
            if self.config.custom_globs
            else None
        )

    def _load_gitignore(self) -> pathspec.PathSpec | None:
        if not self.config.respect_gitignore:
            return None
        gitignore_path = self.project_root / ".gitignore"
        if not gitignore_path.is_file():
            return None
        try:
            lines = gitignore_path.read_text(encoding="utf-8", errors="replace").splitlines()
            return pathspec.PathSpec.from_lines("gitignore", lines)
        except OSError:
            return None

    def is_dir_excluded(self, rel_path: str, name: str) -> tuple[bool, str | None]:
        """Return (excluded, reason) for a directory."""
        if name in self.config.excluded_dirs:
            return True, f"excluded_dir:{name}"
        if name.startswith(".") and name not in {".github", ".vscode"} and name in self.config.excluded_dirs:
            return True, f"excluded_dir:{name}"

        norm_rel = rel_path.rstrip("/") + "/"
        if self._gitignore_spec and (
            self._gitignore_spec.match_file(norm_rel) or self._gitignore_spec.match_file(rel_path)
        ):
            return True, "gitignore"
        if self._custom_spec and (
            self._custom_spec.match_file(norm_rel) or self._custom_spec.match_file(rel_path)
        ):
            return True, "custom_exclusion"
        return False, None

    def is_file_excluded(self, rel_path: str, path: Path) -> tuple[bool, str | None]:
        """Return (excluded, reason) for a file."""
        name = path.name
        ext = path.suffix.lower()

        if name in self.config.excluded_files:
            return True, f"excluded_file:{name}"

        if ext in self.config.excluded_extensions:
            return True, f"generated_binary:{ext}"

        if not self.config.include_hidden_files and name.startswith(".") and name != ".gitignore":
            return True, "hidden_file"

        if self._gitignore_spec and self._gitignore_spec.match_file(rel_path):
            return True, "gitignore"

        if self._custom_spec and self._custom_spec.match_file(rel_path):
            return True, "custom_exclusion"

        for pat in self.config.custom_globs:
            if fnmatch.fnmatch(name, pat):
                return True, "custom_exclusion"

        return False, None
