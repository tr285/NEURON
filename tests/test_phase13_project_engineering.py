"""Phase 13 integration tests: Orchestrator, Build, TestGen, Regression, Perf, Security, Docs & Release."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient


def test_phase13_autonomous_project_engineering_end_to_end(
    online_client: TestClient, tmp_path: Path
) -> None:
    repo = tmp_path / "eng_repo"
    repo.mkdir()
    (repo / "pyproject.toml").write_text('[project]\nname = "eng"\ndependencies = ["pytest"]\n', encoding="utf-8")
    (repo / "math_ops.py").write_text(
        "def add(a: int, b: int) -> int:\n    return a + b\n\n"
        "def multiply(a: int, b: int) -> int:\n    return a * b\n",
        encoding="utf-8",
    )
    tests_dir = repo / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_math_ops.py").write_text(
        "from math_ops import add\ndef test_add():\n    assert add(2, 3) == 5\n",
        encoding="utf-8",
    )

    proj = online_client.post("/api/v1/projects", json={"name": "EngProject", "root_path": str(repo)})
    assert proj.status_code == 201
    pid = proj.json()["id"]

    # 1. ProjectOrchestrator: milestones, dependencies, blocked detection
    m1 = online_client.post(
        f"/api/v1/engineering/{pid}/milestones",
        json={"title": "Build Core", "assigned_agent": "agent-nova"},
    ).json()
    m2 = online_client.post(
        f"/api/v1/engineering/{pid}/milestones",
        json={"title": "Release Prep", "depends_on": [m1["id"]], "assigned_agent": "agent-sage"},
    ).json()
    online_client.put(f"/api/v1/engineering/milestones/{m1['id']}", json={"status": "failed"})
    prog = online_client.get(f"/api/v1/engineering/{pid}/progress").json()
    assert prog["blocked"] == 1

    # 2. BuildManager
    bld = online_client.post(
        f"/api/v1/engineering/{pid}/build",
        json={"user_approved": True},
    )
    assert bld.status_code == 200
    assert bld.json()["status"] == "passed"
    assert len(online_client.get(f"/api/v1/engineering/{pid}/builds").json()) == 1

    # 3. TestGenerationEngine: detects untested `multiply` & generates scaffold
    cov = online_client.get(f"/api/v1/engineering/{pid}/tests/coverage").json()
    assert cov["total_public_functions"] == 2
    assert cov["coverage_percent"] == 50.0
    assert any(f["name"] == "multiply" for f in cov["untested_functions"])

    gen = online_client.post(f"/api/v1/engineering/{pid}/tests/generate?write_file=true").json()
    assert gen["generated"] is True
    assert (repo / "tests" / "test_generated_coverage.py").exists()

    # 4. RegressionEngine: record baseline & verify no regression
    base = online_client.post(
        f"/api/v1/engineering/{pid}/regression/baseline",
        json={"command": "python3 -m pytest -q", "user_approved": True},
    ).json()
    assert base["passed_count"] == 2

    reg_chk = online_client.post(
        f"/api/v1/engineering/{pid}/regression/check",
        json={"command": "python3 -m pytest -q", "user_approved": True},
    ).json()
    assert reg_chk["regression_detected"] is False

    # 5. PerformanceAnalyzer & SecurityIntelligenceEngine
    perf = online_client.get(f"/api/v1/engineering/{pid}/performance").json()
    assert perf["project_id"] == pid

    sec = online_client.get(f"/api/v1/engineering/{pid}/security").json()
    assert sec["secure"] is True

    # 6. DocumentationEngine
    docs = online_client.post(f"/api/v1/engineering/{pid}/docs/generate").json()
    assert "README.md" in docs["written"]
    assert "PROJECT_ARCHITECTURE.md" in docs["written"]
    assert (repo / "README.md").exists()

    # 7. ReleaseManager: prepare & explicit approval gate
    rel = online_client.post(
        f"/api/v1/engineering/{pid}/release/prepare",
        json={
            "version": "1.0.0-rc1",
            "build_passed": True,
            "tests_passed": True,
            "security_passed": True,
            "docs_present": True,
        },
    )
    assert rel.status_code == 201
    rid = rel.json()["id"]
    assert rel.json()["status"] == "ready_for_approval"
    assert rel.json()["approved"] is False

    app_rel = online_client.post(
        f"/api/v1/engineering/release/{rid}/approve",
        json={"user_approved": True},
    )
    assert app_rel.status_code == 200
    assert app_rel.json()["approved"] is True
