"""Comprehensive Phase 2 tests: scanner, exclusions, secrets, parsers, incremental indexing, and APIs."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi.testclient import TestClient

from backend.cognitive.parsers import (
    parse_java,
    parse_js_ts,
    parse_markdown,
    parse_python,
    parse_structured_config,
)
from backend.indexing.scanner import FileScanner
from backend.security.secrets import SecretDetector


def test_secret_detector_never_exposes_raw_values() -> None:
    detector = SecretDetector()
    fake_aws = "AKIA" + "1234567890ABCDEF"
    fake_db = "postgres://admin:supersecretpass@localhost:5432/prod"
    res = detector.scan_text(f"AWS={fake_aws}\nDB={fake_db}\n")
    assert res.has_secret is True
    assert "aws_access_key" in res.categories
    assert "database_credential_uri" in res.categories
    assert fake_aws not in str(res)
    assert fake_db not in str(res)


def test_python_ast_parser_and_syntax_error() -> None:
    code = '''"""Module doc."""
import os
from pathlib import Path

@dataclass
class Greeter:
    """Greeter class."""
    def hello(self, name: str) -> str:
        """Say hi."""
        return f"hi {name}"
'''
    parsed = parse_python(code)
    assert parsed.parse_error is None
    assert any(s.name == "Greeter" and s.symbol_type == "class" for s in parsed.symbols)
    assert any(s.qualified_name == "Greeter.hello" and s.symbol_type == "method" for s in parsed.symbols)
    assert any(i.module_name == "pathlib" and "Path" in i.imported_names for i in parsed.imports)

    bad = parse_python("def broken(:\n  pass\n")
    assert bad.parse_error is not None
    assert "SyntaxError" in bad.parse_error


def test_treesitter_ts_js_java_and_structured_parsers() -> None:
    ts_code = """
import { useState } from "react";
export interface User { id: string; }
export type Role = "admin" | "user";
export class AuthService {
  login(user: User) { return true; }
}
export const helper = (x: number) => x + 1;
"""
    ts_res = parse_js_ts(ts_code, ".ts")
    assert ts_res.parse_error is None
    names = {s.name: s.symbol_type for s in ts_res.symbols}
    assert names["User"] == "interface"
    assert names["Role"] == "type"
    assert names["AuthService"] == "class"
    assert names["login"] == "method"
    assert names["helper"] == "function"
    assert any(i.module_name == "react" for i in ts_res.imports)

    java_code = """
package com.neuron;
import java.util.List;
public class Engine {
    public void run() {}
}
"""
    java_res = parse_java(java_code)
    assert java_res.parse_error is None
    assert any(s.name == "Engine" and s.symbol_type == "class" for s in java_res.symbols)
    assert any(s.qualified_name == "Engine.run" and s.symbol_type == "method" for s in java_res.symbols)

    malformed_json = parse_structured_config('{"a": 1, }', ".json")
    assert malformed_json.parse_error is not None
    assert "JSONDecodeError" in malformed_json.parse_error

    md_res = parse_markdown("# Title\n\nSee [docs](https://example.com).\n\n```python\nprint(1)\n```\n")
    assert md_res.parse_error is None
    assert md_res.metadata["heading_count"] == "1"
    assert md_res.metadata["link_count"] == "1"


def test_scanner_exclusions_gitignore_and_unsafe_symlink(tmp_path: Path) -> None:
    outside_file = tmp_path / "outside_secret.txt"
    outside_file.write_text("top secret outside", encoding="utf-8")

    proj = tmp_path / "sample_proj"
    proj.mkdir()
    (proj / ".gitignore").write_text("ignored_dir/\n*.log\n", encoding="utf-8")
    (proj / "ignored_dir").mkdir()
    (proj / "ignored_dir" / "skip.py").write_text("x = 1\n", encoding="utf-8")
    (proj / "node_modules").mkdir()
    (proj / "node_modules" / "pkg.js").write_text("console.log(1);\n", encoding="utf-8")
    (proj / "app.log").write_text("log line\n", encoding="utf-8")
    (proj / "main.py").write_text("def main():\n    return 42\n", encoding="utf-8")
    (proj / "bad_link.py").symlink_to(outside_file)
    (proj / "binary.txt").write_bytes(b"\x00\x01\x02\x03binarydata")

    scanner = FileScanner()
    scan = scanner.scan(proj)
    rels = {f.relative_path: f for f in scan.discovered_files}

    assert "main.py" in rels
    assert "ignored_dir/skip.py" not in rels
    assert "node_modules/pkg.js" not in rels
    assert "app.log" not in rels
    assert "bad_link.py" not in rels
    assert any(e.error_type == "unsafe_symlink" for e in scan.errors)
    assert rels["binary.txt"].skipped_reason == "binary_content_detected"


def test_full_incremental_indexing_and_api_workflow(client: TestClient, tmp_path: Path) -> None:
    proj = tmp_path / "neuron_demo_repo"
    proj.mkdir()
    (proj / "auth.py").write_text(
        'def authenticate(user: str) -> bool:\n    """Authenticate user."""\n    return bool(user)\n',
        encoding="utf-8",
    )
    (proj / "keep.py").write_text("VALUE = 123\n", encoding="utf-8")
    (proj / "remove_me.py").write_text("OLD = True\n", encoding="utf-8")
    secret_val = "sk-" + "abcdefghijklmnopqrstuvwxyz123456"
    (proj / ".env").write_text(f"OPENAI_API_KEY={secret_val}\n", encoding="utf-8")
    (proj / "config_with_secret.py").write_text(f'API_KEY = "{secret_val}"\n', encoding="utf-8")

    # 1. Register project via API
    reg = client.post("/api/v1/projects", json={"root_path": str(proj), "name": "Demo Repo"})
    assert reg.status_code == 201, reg.text
    project_id = reg.json()["id"]

    # 2. First sync index
    job1 = client.post(
        f"/api/v1/projects/{project_id}/index",
        json={"force_reindex": False, "sync": True},
    )
    assert job1.status_code == 200
    j1 = job1.json()
    assert j1["status"] == "completed"
    assert j1["new_files"] == 5
    assert j1["unchanged_files"] == 0

    # 3. Verify secrets are never searchable or stored in FTS
    search_secret = client.get("/api/v1/search/files", params={"q": secret_val})
    assert search_secret.status_code == 200
    assert search_secret.json() == []

    # 4. Verify legitimate symbol search works via FTS5
    search_auth = client.get("/api/v1/search/files", params={"q": "authenticate", "project_id": project_id})
    assert search_auth.status_code == 200
    hits = search_auth.json()
    assert len(hits) == 1
    assert hits[0]["relative_path"] == "auth.py"

    # 5. Verify file details endpoint returns AST symbols
    files_res = client.get(f"/api/v1/projects/{project_id}/files")
    assert files_res.status_code == 200
    auth_file = next(f for f in files_res.json() if f["relative_path"] == "auth.py")
    details = client.get(f"/api/v1/files/{auth_file['id']}").json()
    assert any(s["name"] == "authenticate" for s in details["symbols"])

    # 6. Second index without changes -> all unchanged
    job2 = client.post(
        f"/api/v1/projects/{project_id}/index",
        json={"force_reindex": False, "sync": True},
    ).json()
    assert job2["unchanged_files"] == 5
    assert job2["new_files"] == 0
    assert job2["modified_files"] == 0

    # 7. Modify 1, rename 1, delete 1, add 1 -> incremental detection
    (proj / "auth.py").write_text(
        'def authenticate(user: str) -> bool:\n    return len(user) > 2\n',
        encoding="utf-8",
    )
    os.rename(proj / "keep.py", proj / "kept_renamed.py")
    (proj / "remove_me.py").unlink()
    (proj / "brand_new.ts").write_text("export function ping(): number { return 1; }\n", encoding="utf-8")

    job3 = client.post(
        f"/api/v1/projects/{project_id}/index",
        json={"force_reindex": False, "sync": True},
    ).json()
    assert job3["new_files"] == 1
    assert job3["modified_files"] == 1
    assert job3["renamed_files"] == 1
    assert job3["deleted_files"] == 1

    # 8. Pause prevents indexing, resume allows it
    pause_res = client.post(f"/api/v1/projects/{project_id}/pause")
    assert pause_res.status_code == 200
    assert pause_res.json()["status"] == "paused"

    blocked_index = client.post(
        f"/api/v1/projects/{project_id}/index",
        json={"sync": True},
    )
    assert blocked_index.status_code == 409

    resume_res = client.post(f"/api/v1/projects/{project_id}/resume")
    assert resume_res.status_code == 200
    assert resume_res.json()["status"] == "active"

    # 9. Removing project removes index records without deleting disk files
    del_res = client.delete(f"/api/v1/projects/{project_id}")
    assert del_res.status_code == 204
    assert (proj / "auth.py").exists()
