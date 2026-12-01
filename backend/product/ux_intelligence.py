"""Module 3: UX Intelligence Engine."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from backend.coding.repo_intelligence import RepositoryMap

IMG_NO_ALT_RE = re.compile(r"<img\b(?![^>]*\balt=)[^>]*>", re.IGNORECASE)
BUTTON_NO_TYPE_RE = re.compile(r"<button\b(?![^>]*\btype=)[^>]*>", re.IGNORECASE)


class UXIntelligenceEngine:
    """Inspects frontend/UI files for accessibility, responsiveness, and navigation signals."""

    def analyze_ux(self, repo_map: RepositoryMap) -> dict[str, Any]:
        root = Path(repo_map.root_path)
        inspected_files: list[str] = []
        findings: list[dict[str, str]] = []
        uninspected_notice = (
            "Static source inspection only; live browser rendering was not executed unless explicitly run."
        )

        ui_paths = [
            p
            for p in sorted(root.rglob("*"))
            if p.is_file()
            and p.suffix.lower() in (".tsx", ".jsx", ".html", ".css")
            and not any(part in p.as_posix() for part in ("node_modules", "dist", ".git"))
        ]

        responsive_tokens = 0
        for p in ui_paths[:80]:
            rel = p.relative_to(root).as_posix()
            inspected_files.append(rel)
            try:
                text = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue

            if IMG_NO_ALT_RE.search(text):
                findings.append(
                    {"file": rel, "category": "accessibility", "detail": "<img> element missing alt attribute."}
                )
            if BUTTON_NO_TYPE_RE.search(text):
                findings.append(
                    {"file": rel, "category": "accessibility", "detail": "<button> missing explicit type attribute."}
                )
            if any(tok in text for tok in ("md:", "lg:", "@media", "grid-cols-1")):
                responsive_tokens += 1

        if ui_paths and responsive_tokens == 0:
            findings.append(
                {
                    "file": inspected_files[0],
                    "category": "responsiveness",
                    "detail": "No responsive breakpoint classes or @media queries detected in inspected UI files.",
                }
            )

        return {
            "project_id": repo_map.project_id,
            "inspected_files_count": len(inspected_files),
            "inspected_files": inspected_files[:30],
            "findings": findings,
            "live_screens_tested": [],
            "limitation": uninspected_notice,
        }
