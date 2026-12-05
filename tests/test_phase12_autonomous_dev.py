"""Phase 12 integration tests: FeaturePlanning, MigrationIntelligence, CodeQuality, Error Recovery & Multi-File Dev."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import httpx
from fastapi.testclient import TestClient


def test_phase12_fullstack_feature_migration_debug_and_review(
    online_client: TestClient, tmp_path: Path
) -> None:
    repo = tmp_path / "fullstack_app"
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=str(repo), check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "neuron@local"], cwd=str(repo), check=True)
    subprocess.run(["git", "config", "user.name", "NEURON"], cwd=str(repo), check=True)

    (repo / "pyproject.toml").write_text(
        '[project]\nname = "notes"\ndependencies = ["fastapi", "pytest"]\n',
        encoding="utf-8",
    )
    (repo / "package.json").write_text(
        '{"name": "notes-ui", "dependencies": {"react": "^18.0.0"}}',
        encoding="utf-8",
    )
    (repo / "schema.sql").write_text(
        "CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT NOT NULL);\n",
        encoding="utf-8",
    )
    (repo / "app.py").write_text(
        "def list_notes():\n    return []\n",
        encoding="utf-8",
    )
    (repo / "ui.tsx").write_text(
        "export function NotesView() { return null; }\n",
        encoding="utf-8",
    )
    tests_dir = repo / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_notes.py").write_text(
        "from app import list_notes\ndef test_list_notes():\n    assert list_notes() == []\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "add", "."], cwd=str(repo), check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=str(repo), check=True, capture_output=True)

    proj_resp = online_client.post(
        "/api/v1/projects",
        json={"name": "FullStackNotes", "root_path": str(repo)},
    )
    assert proj_resp.status_code == 201
    pid = proj_resp.json()["id"]

    # 1. Feature Planning & Migration Analysis endpoints
    plan_resp = online_client.post(
        f"/api/v1/coding/projects/{pid}/plan",
        json={"prompt": "Add tags table migration, API endpoint /tags, and React UI view"},
    )
    assert plan_resp.status_code == 200
    fplan = plan_resp.json()
    assert len(fplan["database_changes"]) >= 1
    assert len(fplan["api_changes"]) >= 1
    assert len(fplan["frontend_changes"]) >= 1

    mig_resp = online_client.get(f"/api/v1/coding/projects/{pid}/migrations/analyze")
    assert mig_resp.status_code == 200
    assert mig_resp.json()["syntax_valid"] is True
    assert "notes" in mig_resp.json()["existing_tables"]

    # 2. Mocked OpenRouter multi-file feature + 1-step autonomous debug recovery
    call_num = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal call_num
        call_num += 1
        if call_num == 1:
            # Initial NOVA generation: introduces a failing assertion in test_notes.py to test ECHO recovery
            return httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {
                                "content": json.dumps(
                                    {
                                        "task_summary": "Add tags migration, backend helper, and React UI",
                                        "files": ["002_tags.sql", "app.py", "ui.tsx", "tests/test_notes.py"],
                                        "operations": [
                                            {
                                                "file_path": "002_tags.sql",
                                                "operation_type": "create",
                                                "content": "CREATE TABLE tags (id INTEGER PRIMARY KEY, name TEXT NOT NULL);\n",
                                                "explanation": "Add tags table",
                                            },
                                            {
                                                "file_path": "app.py",
                                                "operation_type": "modify",
                                                "content": "def list_notes():\n    return []\n\ndef list_tags():\n    return ['work']\n",
                                                "explanation": "Add list_tags",
                                            },
                                            {
                                                "file_path": "ui.tsx",
                                                "operation_type": "modify",
                                                "content": "export function NotesView() { return 'tags'; }\n",
                                                "explanation": "Render tags",
                                            },
                                            {
                                                "file_path": "tests/test_notes.py",
                                                "operation_type": "modify",
                                                "content": (
                                                    "from app import list_notes, list_tags\n"
                                                    "def test_list_notes():\n    assert list_notes() == []\n"
                                                    "def test_list_tags():\n    assert list_tags() == ['wrong']\n"
                                                ),
                                                "explanation": "Test list_tags",
                                            },
                                        ],
                                    }
                                )
                            }
                        }
                    ]
                },
            )
        # ECHO debug fix: corrects test_notes.py assertion
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "patches": [
                                        {
                                            "file_path": "tests/test_notes.py",
                                            "action": "modify",
                                            "new_content": (
                                                "from app import list_notes, list_tags\n"
                                                "def test_list_notes():\n    assert list_notes() == []\n"
                                                "def test_list_tags():\n    assert list_tags() == ['work']\n"
                                            ),
                                        }
                                    ]
                                }
                            )
                        }
                    }
                ]
            },
        )

    reg = online_client.app.state.online_registry
    reg._http_client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    reg._adapters.clear()
    online_client.post("/api/v1/models/providers/openrouter/key", json={"api_key": "or_mock_key"})
    for p in reg.list_providers():
        if p["name"] != "openrouter":
            reg.set_provider_enabled(p["name"], False)

    task_resp = online_client.post(
        "/api/v1/coding/tasks",
        json={
            "project_id": pid,
            "prompt": "Add tags table migration, list_tags API helper, and UI view",
            "mode": "controlled",
            "preferred_provider": "openrouter",
            "test_command": "python3 -m pytest -q",
        },
    )
    assert task_resp.status_code == 201
    task = task_resp.json()
    assert task["status"] == "awaiting_approval"
    assert task["plan"]["migration_analysis"]["planned_tables"] == ["tags"]
    assert task["plan"]["migration_analysis"]["requires_explicit_approval"] is False

    # 3. Approve & execute -> ECHO recovers failing test -> SAGE + AEGIS approve
    done = online_client.post(
        f"/api/v1/coding/tasks/{task['id']}/approve",
        json={"user_approved": True},
    )
    assert done.status_code == 200
    done_data = done.json()
    assert done_data["status"] in ("completed", "completed_unverified")
    assert done_data["verification"]["code_review"]["approved"] is True
    assert len(done_data["verification"]["debug_history"]) == 1
    assert done_data["verification"]["debug_history"][0]["resolved"] is True

    review_resp = online_client.get(f"/api/v1/coding/tasks/{task['id']}/review")
    assert review_resp.status_code == 200
    assert review_resp.json()["code_review"]["approved"] is True

    # 4. Rollback restores clean state
    rb = online_client.post(f"/api/v1/coding/tasks/{task['id']}/rollback")
    assert rb.status_code == 200
    assert not (repo / "002_tags.sql").exists()
