"""Grounded Technical Report Generator with Markdown, HTML, and PDF export."""

from __future__ import annotations

import html
import uuid
from datetime import datetime, timezone
from typing import Any, Literal

from backend.core.exceptions import ResourceNotFoundError
from backend.indexing.projects import ProjectManager
from database.connection import DatabaseManager

ReportType = Literal[
    "project_overview",
    "architecture_analysis",
    "codebase_analysis",
    "dependency_analysis",
    "technical_debt_analysis",
    "error_analysis",
    "security_observations",
    "development_progress",
    "change_summaries",
    "project_handover",
]


def _render_simple_pdf(title: str, lines: list[str]) -> bytes:
    """Generate a valid multi-page PDF 1.4 document using pure Python (zero bloat)."""
    def _esc(s: str) -> str:
        safe = s.encode("latin-1", errors="replace").decode("latin-1")
        return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    wrapped: list[str] = [title, "=" * min(70, len(title)), ""]
    for raw_line in lines:
        line = raw_line.rstrip()
        if not line:
            wrapped.append("")
            continue
        while len(line) > 88:
            wrapped.append(line[:88])
            line = "  " + line[88:]
        wrapped.append(line)

    pages: list[list[str]] = [wrapped[i : i + 48] for i in range(0, max(1, len(wrapped)), 48)]
    objects: list[bytes] = []

    # 1: Catalog, 2: Pages, 3: Font
    objects.append(b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n")
    page_ids = [4 + i * 2 for i in range(len(pages))]
    kids_str = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects.append(f"2 0 obj << /Type /Pages /Kids [{kids_str}] /Count {len(pages)} >> endobj\n".encode("ascii"))
    objects.append(b"3 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n")

    for idx, page_lines in enumerate(pages):
        page_obj_id = 4 + idx * 2
        content_obj_id = page_obj_id + 1
        stream_cmds = ["BT", "/F1 10 Tf", "48 750 Td", "14 TL"]
        for pl in page_lines:
            stream_cmds.append(f"({_esc(pl)}) Tj T*")
        stream_cmds.append("ET")
        stream_bytes = "\n".join(stream_cmds).encode("latin-1", errors="replace")

        objects.append(
            f"{page_obj_id} 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {content_obj_id} 0 R >> endobj\n".encode("ascii")
        )
        objects.append(
            f"{content_obj_id} 0 obj << /Length {len(stream_bytes)} >> stream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream endobj\n"
        )

    out = bytearray(b"%PDF-1.4\n")
    offsets: list[int] = [0]
    for obj in objects:
        offsets.append(len(out))
        out.extend(obj)

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(out)


class TechnicalReportGenerator:
    """Generates evidence-grounded technical reports from SQLite project records."""

    def __init__(self, db_manager: DatabaseManager, project_manager: ProjectManager) -> None:
        self.db_manager = db_manager
        self.project_manager = project_manager

    def generate_report(
        self,
        project_id: str,
        report_type: str = "project_overview",
        export_format: Literal["markdown", "html", "json"] = "markdown",
    ) -> dict[str, Any]:
        """Build a grounded technical report and persist it in SQLite."""
        proj = self.project_manager.get_project(project_id)

        with self.db_manager.connection() as conn:
            files = conn.execute(
                "SELECT relative_path, language, size_bytes, indexing_status, secret_detected, parse_error FROM files WHERE project_id = ? ORDER BY relative_path ASC LIMIT 100;",
                (project_id,),
            ).fetchall()
            deps = conn.execute(
                "SELECT module_name, COUNT(*) AS cnt FROM file_imports WHERE project_id = ? GROUP BY module_name ORDER BY cnt DESC LIMIT 20;",
                (project_id,),
            ).fetchall()
            errors = conn.execute(
                "SELECT file_path, error_type, message FROM indexing_errors WHERE project_id = ? LIMIT 30;",
                (project_id,),
            ).fetchall()
            decisions = conn.execute(
                "SELECT title, status, decision FROM decisions WHERE project_id = ? ORDER BY decided_at DESC LIMIT 15;",
                (project_id,),
            ).fetchall()
            issues = conn.execute(
                "SELECT title, verification_status, solution FROM issue_records WHERE project_id = ? ORDER BY created_at DESC LIMIT 15;",
                (project_id,),
            ).fetchall()
            events = conn.execute(
                "SELECT event_type, summary, created_at FROM activity_events WHERE project_id = ? ORDER BY created_at DESC LIMIT 15;",
                (project_id,),
            ).fetchall()

        now_iso = datetime.now(timezone.utc).isoformat()
        title = f"{proj['name']} — {report_type.replace('_', ' ').title()}"
        secret_files = [f["relative_path"] for f in files if f["secret_detected"]]
        parse_err_files = [f["relative_path"] for f in files if f["parse_error"]]

        verified_findings: list[str] = [
            f"Indexed files: {proj['file_count']} ({proj['total_size_bytes']} bytes), Symbols: {proj['symbol_count']}",
            f"Primary language: {proj['primary_language'] or 'not yet determined'}",
            f"Recorded indexing/parser errors: {len(errors)}",
            f"Sensitive/secret-excluded files detected: {len(secret_files)}",
        ]
        if decisions:
            verified_findings.append(f"Architecture decisions recorded: {len(decisions)}")
        if issues:
            verified = sum(1 for i in issues if i["verification_status"] == "verified")
            verified_findings.append(f"Issue records: {len(issues)} ({verified} verified solutions)")

        inferences: list[str] = []
        if len(parse_err_files) > 0:
            inferences.append(
                f"Inference: {len(parse_err_files)} file(s) failed parsing and may require syntax or encoding review."
            )
        if proj["file_count"] == 0:
            inferences.append("Inference: Project has not been indexed yet; codebase coverage is incomplete.")
        if not inferences:
            inferences.append("Inference: Indexed files parsed cleanly within configured Phase 2–4 scope.")

        recommendations: list[str] = []
        if secret_files:
            recommendations.append("Verify sensitive files remain excluded from version control (.gitignore).")
        if errors:
            recommendations.append("Inspect reported parser/indexing diagnostics in the Projects view.")
        if not decisions:
            recommendations.append("Record key Architecture Decision Records (ADRs) in Memory Explorer.")
        if not recommendations:
            recommendations.append("Re-run incremental indexing after major code changes to keep context fresh.")

        evidence_paths = [f["relative_path"] for f in files[:25]]
        dep_list = [f"{d['module_name']} ({d['cnt']} refs)" for d in deps]
        limitations = [
            "Analysis reflects only indexed files within NEURON's approved directory boundary.",
            "No unsupported security or bug-free guarantees are claimed beyond recorded parser/scanner observations.",
        ]

        md_lines = [
            f"# {title}",
            f"**Generated:** {now_iso}",
            "",
            "## Executive Summary",
            f"Grounded analysis of **{proj['name']}** (`{proj['root_path']}`) based on {proj['file_count']} indexed files and {proj['symbol_count']} extracted symbols.",
            "",
            "## Scope",
            f"- Report Type: `{report_type}`",
            f"- Last Indexed: `{proj['last_indexed_at'] or 'Never'}`",
            "",
            "## Verified Findings (Observations)",
            *[f"- {item}" for item in verified_findings],
            "",
            "## Inferences",
            *[f"- {item}" for item in inferences],
            "",
            "## Recommendations",
            *[f"- {item}" for item in recommendations],
            "",
            "## Relevant Dependencies",
            *([f"- `{d}`" for d in dep_list] or ["- None detected"]),
            "",
            "## Evidence & Source Paths",
            *([f"- `{p}`" for p in evidence_paths] or ["- No indexed files"]),
            "",
            "## Recent Activity",
            *([f"- [{ev['event_type']}] {ev['summary']}" for ev in events[:8]] or ["- No activity recorded"]),
            "",
            "## Known Limitations",
            *[f"- {lim}" for lim in limitations],
        ]
        md_content = "\n".join(md_lines)

        if export_format == "html":
            body_html = "<br/>".join(html.escape(line) for line in md_lines)
            stored_content = f"<!doctype html><html><body style='font-family:sans-serif;background:#09090b;color:#f4f4f5;padding:24px;'>{body_html}</body></html>"
        else:
            stored_content = md_content

        report_id = str(uuid.uuid4())
        with self.db_manager.transaction() as conn:
            conn.execute(
                """
                INSERT INTO reports (id, project_id, title, report_type, format, content)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (report_id, project_id, title, report_type, export_format, stored_content),
            )
            conn.execute(
                """
                INSERT INTO activity_events (id, project_id, event_type, actor, summary, payload_json)
                VALUES (?, ?, 'report_generated', 'report_generator', ?, ?);
                """,
                (str(uuid.uuid4()), project_id, f"Generated {report_type} report", f'{{"report_id":"{report_id}"}}'),
            )

        return self.get_report(report_id)

    def list_reports(self, project_id: str | None = None) -> list[dict[str, Any]]:
        with self.db_manager.connection() as conn:
            if project_id:
                rows = conn.execute(
                    "SELECT * FROM reports WHERE project_id = ? ORDER BY created_at DESC LIMIT 50;",
                    (project_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM reports ORDER BY created_at DESC LIMIT 50;"
                ).fetchall()
        return [dict(r) for r in rows]

    def get_report(self, report_id: str) -> dict[str, Any]:
        with self.db_manager.connection() as conn:
            row = conn.execute("SELECT * FROM reports WHERE id = ?;", (report_id,)).fetchone()
            if not row:
                raise ResourceNotFoundError(f"Report '{report_id}' not found.")
            return dict(row)

    def export_report(self, report_id: str, fmt: Literal["markdown", "html", "pdf"]) -> tuple[bytes, str, str]:
        """Export a persisted report as Markdown, HTML, or PDF bytes."""
        rep = self.get_report(report_id)
        title = rep["title"]
        content = rep["content"]
        if fmt == "markdown":
            return content.encode("utf-8"), "text/markdown; charset=utf-8", f"{report_id}.md"
        if fmt == "html":
            if content.lstrip().startswith("<!doctype html>"):
                html_str = content
            else:
                escaped = "<br/>\n".join(html.escape(l) for l in content.splitlines())
                html_str = f"<!doctype html><html><head><meta charset='utf-8'><title>{html.escape(title)}</title></head><body style='font-family:system-ui;background:#09090b;color:#f4f4f5;padding:32px;line-height:1.5;'>{escaped}</body></html>"
            return html_str.encode("utf-8"), "text/html; charset=utf-8", f"{report_id}.html"
        pdf_bytes = _render_simple_pdf(title, content.splitlines())
        return pdf_bytes, "application/pdf", f"{report_id}.pdf"
