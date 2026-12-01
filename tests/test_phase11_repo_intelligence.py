"""Phase 11 tests: Deep Scanner, Dependency Graph, Semantic Search, Architecture, Context, Impact & Persistent Memory."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient


def test_phase11_repository_intelligence_end_to_end(
    client: TestClient, tmp_path: Path
) -> None:
    repo = tmp_path / "polyglot_app"
    repo.mkdir()
    (repo / "pyproject.toml").write_text(
        '[project]\nname = "polyglot"\ndependencies = ["fastapi", "pytest"]\n',
        encoding="utf-8",
    )
    (repo / "package.json").write_text(
        '{"name": "ui", "dependencies": {"react": "^18.0.0"}, "devDependencies": {"vite": "^6.0.0"}}',
        encoding="utf-8",
    )
    (repo / "Dockerfile").write_text("FROM python:3.12-slim\n", encoding="utf-8")
    (repo / ".env").write_text("SECRET_TOKEN=sk-supersecret12345678901234567890\n", encoding="utf-8")

    (repo / "db.sql").write_text(
        "CREATE TABLE users (id TEXT PRIMARY KEY, email TEXT NOT NULL);\n",
        encoding="utf-8",
    )
    (repo / "models.py").write_text(
        "class User:\n    pass\n\ndef get_user(uid: str) -> dict:\n    return {'id': uid}\n",
        encoding="utf-8",
    )
    (repo / "main.py").write_text(
        "from fastapi import APIRouter\nfrom models import get_user\n\n"
        "router = APIRouter()\n\n"
        "@router.get('/users')\ndef list_users():\n    return [get_user('1')]\n",
        encoding="utf-8",
    )
    (repo / "worker.rs").write_text("use std::io;\npub fn run_worker() {}\n", encoding="utf-8")
    (repo / "helper.go").write_text('package main\nimport "fmt"\nfunc Ping() { fmt.Println("ok") }\n', encoding="utf-8")
    (repo / "secret_file.py").write_text(
        'OPENAI_KEY = "sk-testSecretKey12345678901234567890"\n',
        encoding="utf-8",
    )
    tests_dir = repo / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_models.py").write_text(
        "from models import get_user\ndef test_get_user():\n    assert get_user('1')['id'] == '1'\n",
        encoding="utf-8",
    )

    # 1. Register project & trigger Phase 11 indexing
    proj = client.post(
        "/api/v1/projects",
        json={"name": "PolyglotApp", "root_path": str(repo)},
    )
    assert proj.status_code == 201
    pid = proj.json()["id"]

    idx_resp = client.post("/api/v1/coding/projects/index", json={"project_id": pid})
    assert idx_resp.status_code == 200
    data = idx_resp.json()

    rmap = data["repository_map"]
    assert "python" in rmap["languages"]
    assert "rust" in rmap["languages"]
    assert "go" in rmap["languages"]
    assert any(c["name"] == "User" for c in rmap["classes"])
    assert any(f["name"] == "get_user" for f in rmap["functions"])
    assert any(ep["path"] == "/users" for ep in rmap["api_endpoints"])
    assert any(t["table"] == "users" for t in rmap["database_tables"])
    assert rmap["excluded_sensitive_count"] >= 1

    # 2. Dependency Graph
    graph_resp = client.get(f"/api/v1/coding/projects/{pid}/graph")
    assert graph_resp.status_code == 200
    g = graph_resp.json()["graph"]
    assert len(g["nodes"]) >= 3
    assert len(g["edges"]) >= 2

    # 3. Semantic Code Search
    search_resp = client.get(
        f"/api/v1/coding/projects/{pid}/search",
        params={"q": "get_user", "search_type": "symbol"},
    )
    assert search_resp.status_code == 200
    assert any(s["name"] == "get_user" for s in search_resp.json()["symbols"])

    # 4. Architecture Analyzer & PROJECT_ARCHITECTURE.md generation
    arch_resp = client.post(
        f"/api/v1/coding/projects/{pid}/architecture/generate",
        json={"write_to_repo": True},
    )
    assert arch_resp.status_code == 200
    arch = arch_resp.json()["architecture"]
    assert "FastAPI" in arch["backend_framework"]
    assert "React" in arch["frontend_framework"]
    assert "Dockerfile" in arch["deployment_config"]
    assert (repo / "PROJECT_ARCHITECTURE.md").exists()

    # 5. Cross-File Context Builder & Secret Exclusion
    ctx = client.app.state.repo_intelligence.build_dynamic_context(
        project_id=pid,
        query="list_users get_user secret_file",
        target_files=["main.py", "secret_file.py"],
        token_budget=4000,
    )
    inc = [f["relative_path"] for f in ctx["files"]]
    assert "main.py" in inc
    assert "secret_file.py" not in inc

    # 6. Change Impact Analysis
    imp_resp = client.post(
        f"/api/v1/coding/projects/{pid}/impact",
        json={"target_files": ["models.py"]},
    )
    assert imp_resp.status_code == 200
    imp = imp_resp.json()
    assert "main.py" in imp["indirectly_affected_files"]
    assert "tests/test_models.py" in imp["required_regression_tests"]

    # 7. Persistent Project Intelligence
    mem_resp = client.get(f"/api/v1/coding/projects/{pid}/memory")
    assert mem_resp.status_code == 200
    assert len(mem_resp.json()["memories"]) >= 1
