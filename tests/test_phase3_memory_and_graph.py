"""Comprehensive Phase 3 tests: Memory, Knowledge Graph, Retrieval, Consolidation, Isolation & Benchmarks."""

from __future__ import annotations

import time
from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.config import PROJECT_ROOT
from backend.graph.service import KnowledgeGraphEngine
from backend.memory.consolidation import MemoryConsolidationEngine
from backend.memory.service import MemoryEngine
from backend.search.retrieval import HybridRetrievalEngine
from database.connection import DatabaseManager
from database.migrator import MigrationRunner


def test_memory_crud_provenance_history_and_secret_rejection(client: TestClient, tmp_path: Path) -> None:
    proj_dir = tmp_path / "mem_proj"
    proj_dir.mkdir()
    reg = client.post("/api/v1/projects", json={"root_path": str(proj_dir), "name": "MemProj"})
    assert reg.status_code == 201
    project_id = reg.json()["id"]

    # Secret rejection
    bad = client.post(
        "/api/v1/memory",
        json={
            "title": "Leak",
            "content": "OPENAI_KEY = sk-abcdefghijklmnopqrstuvwxyz123456",
            "project_id": project_id,
        },
    )
    assert bad.status_code == 403

    # Create with provenance
    created = client.post(
        "/api/v1/memory",
        json={
            "title": "Auth Architecture",
            "content": "JWT tokens are validated in middleware.",
            "project_id": project_id,
            "category": "user_approved",
            "sources": [{"source_type": "user", "evidence_excerpt": "Developer note"}],
        },
    )
    assert created.status_code == 201
    mem_id = created.json()["id"]
    assert len(created.json()["sources"]) == 1

    # Update & version history
    upd = client.put(
        f"/api/v1/memory/{mem_id}",
        json={"content": "JWT tokens are validated in auth_middleware.py.", "change_reason": "clarified"},
    )
    assert upd.status_code == 200
    assert upd.json()["version"] == 2

    hist = client.get(f"/api/v1/memory/{mem_id}/history").json()
    assert len(hist) == 2
    assert hist[0]["version"] == 2

    # Archive & Delete
    arch = client.put(f"/api/v1/memory/{mem_id}", json={"lifecycle_status": "archived"})
    assert arch.json()["lifecycle_status"] == "archived"

    deleted = client.delete(f"/api/v1/memory/{mem_id}")
    assert deleted.status_code == 204


def test_memory_persistence_across_restart(tmp_path: Path) -> None:
    db_path = tmp_path / "persist_mem.db"
    db1 = DatabaseManager(db_path)
    MigrationRunner(db1, PROJECT_ROOT / "database" / "migrations").apply_pending()
    m1 = MemoryEngine(db1)
    saved = m1.create_memory(title="Persistent Note", content="WAL mode enabled.")

    # Simulate restart with fresh DatabaseManager and MemoryEngine
    db2 = DatabaseManager(db_path)
    m2 = MemoryEngine(db2)
    loaded = m2.get_memory(saved["id"])
    assert loaded["title"] == "Persistent Note"
    assert loaded["content"] == "WAL mode enabled."


def test_project_isolation_and_cross_project_restriction(client: TestClient, tmp_path: Path) -> None:
    p1_dir = tmp_path / "proj_alpha"
    p2_dir = tmp_path / "proj_beta"
    p1_dir.mkdir()
    p2_dir.mkdir()
    p1 = client.post("/api/v1/projects", json={"root_path": str(p1_dir), "name": "Alpha"}).json()["id"]
    p2 = client.post("/api/v1/projects", json={"root_path": str(p2_dir), "name": "Beta"}).json()["id"]

    m1 = client.post(
        "/api/v1/memory",
        json={"title": "Alpha Secret Design", "content": "Alpha internal pipeline", "project_id": p1},
    ).json()

    # Cross-project direct access must be blocked
    cross = client.get(f"/api/v1/memory/{m1['id']}", params={"project_id": p2})
    assert cross.status_code == 403

    # Scoped search in Beta must not return Alpha's memory
    hits = client.get("/api/v1/search/memory", params={"q": "Alpha", "project_id": p2}).json()
    assert hits == []


def test_decisions_issues_and_verification_rules(client: TestClient, tmp_path: Path) -> None:
    p_dir = tmp_path / "dec_proj"
    p_dir.mkdir()
    pid = client.post("/api/v1/projects", json={"root_path": str(p_dir), "name": "DecProj"}).json()["id"]

    d1 = client.post(
        "/api/v1/decisions",
        json={
            "project_id": pid,
            "title": "Use SQLite FTS5",
            "context": "Need lightweight search on 8GB M1",
            "decision": "Use SQLite FTS5 instead of vector DB",
            "reason": "Zero extra daemon overhead",
            "alternatives": ["ChromaDB", "Qdrant"],
        },
    ).json()

    d2 = client.post(
        "/api/v1/decisions",
        json={
            "project_id": pid,
            "title": "Use SQLite FTS5 + Graph",
            "context": "Need relationship traversal",
            "decision": "Combine FTS5 with SQLite graph tables",
            "superseded_decision_id": d1["id"],
        },
    ).json()
    assert d2["status"] == "accepted"
    decisions = client.get(f"/api/v1/projects/{pid}/decisions").json()
    statuses = {d["id"]: d["status"] for d in decisions}
    assert statuses[d1["id"]] == "superseded"

    # Unverified solution cannot be marked verified without evidence
    bad_issue = client.post(
        "/api/v1/issues",
        json={
            "project_id": pid,
            "title": "Crash on startup",
            "description": "Port conflict",
            "solution": "Change port",
            "verified": True,
            "source_evidence": "",
        },
    )
    assert bad_issue.status_code == 422

    good_issue = client.post(
        "/api/v1/issues",
        json={
            "project_id": pid,
            "title": "Crash on startup",
            "description": "Port conflict on 8765",
            "solution": "Bind 127.0.0.1:8765 cleanly",
            "verified": True,
            "source_evidence": "tests/test_api.py passed",
        },
    )
    assert good_issue.status_code == 201
    assert good_issue.json()["verification_status"] == "verified"


def test_consolidation_duplicates_and_outdated_file_sync(client: TestClient, tmp_path: Path) -> None:
    p_dir = tmp_path / "cons_proj"
    p_dir.mkdir()
    target_file = p_dir / "service.py"
    target_file.write_text("def run():\n    return 1\n", encoding="utf-8")

    pid = client.post("/api/v1/projects", json={"root_path": str(p_dir), "name": "ConsProj"}).json()["id"]
    client.post(f"/api/v1/projects/{pid}/index", json={"sync": True})
    files = client.get(f"/api/v1/projects/{pid}/files").json()
    f_record = files[0]

    # Create two identical memories (duplicate) + one linked to service.py
    client.post("/api/v1/memory", json={"project_id": pid, "title": "Dup", "content": "Same content"})
    client.post("/api/v1/memory", json={"project_id": pid, "title": "Dup", "content": "Same content"})
    file_mem = client.post(
        "/api/v1/memory",
        json={
            "project_id": pid,
            "title": "Service Behavior",
            "content": "run() returns 1",
            "category": "file",
            "sources": [
                {
                    "source_type": "file",
                    "source_id": f_record["id"],
                    "source_path": "service.py",
                    "file_content_hash": "outdated_hash_value",
                }
            ],
        },
    ).json()

    cons = client.post(f"/api/v1/projects/{pid}/consolidate").json()
    assert cons["duplicates_found"] >= 1
    assert cons["outdated_marked"] >= 1

    refreshed = client.get(f"/api/v1/memory/{file_mem['id']}").json()
    assert refreshed["lifecycle_status"] == "outdated"


def test_knowledge_graph_sync_traversal_and_benchmarks(client: TestClient, tmp_path: Path) -> None:
    p_dir = tmp_path / "graph_proj"
    p_dir.mkdir()
    (p_dir / "app.py").write_text("import os\ndef boot():\n    return os.getcwd()\n", encoding="utf-8")
    (p_dir / "helper.py").write_text("def assist():\n    return True\n", encoding="utf-8")

    pid = client.post("/api/v1/projects", json={"root_path": str(p_dir), "name": "GraphProj"}).json()["id"]
    client.post(f"/api/v1/projects/{pid}/index", json={"sync": True})

    sync_res = client.post(f"/api/v1/projects/{pid}/graph/sync")
    assert sync_res.status_code == 200
    assert sync_res.json()["nodes_synced"] >= 4
    assert sync_res.json()["edges_synced"] >= 3

    graph = client.get("/api/v1/graph", params={"project_id": pid}).json()
    assert len(graph["nodes"]) >= 4
    assert len(graph["edges"]) >= 3

    proj_node = next(n for n in graph["nodes"] if n["entity_type"] == "Project")
    t0 = time.perf_counter()
    rels = client.get(f"/api/v1/graph/nodes/{proj_node['id']}/relationships", params={"depth": 2}).json()
    traversal_ms = (time.perf_counter() - t0) * 1000
    assert len(rels["nodes"]) >= 3
    assert traversal_ms < 500

    # Delete edge check
    edge_id = graph["edges"][0]["id"]
    del_edge = client.delete(f"/api/v1/graph/edges/{edge_id}")
    assert del_edge.status_code == 204
