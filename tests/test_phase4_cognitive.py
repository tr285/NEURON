"""Comprehensive Phase 4 tests: Intent, Context Preparation, Budget, Caching, Providers & Reports."""

from __future__ import annotations

import io
from pathlib import Path

from fastapi.testclient import TestClient
from pypdf import PdfReader

from backend.cognitive.providers import ProviderRegistry, ProviderSummaryResult
from backend.cognitive.selection import estimate_tokens, select_and_compress_context
from backend.core.exceptions import SecurityBoundaryError


class _DummyExternalProvider:
    name = "external-test"
    is_external = True

    def is_configured(self) -> bool:
        return True

    def summarize(self, prompt: str, user_consent: bool = False) -> ProviderSummaryResult:
        return ProviderSummaryResult(
            text=prompt[:50],
            provider_name=self.name,
            is_ai_generated=True,
            verified=False,
        )


def test_provider_abstraction_blocks_external_without_consent() -> None:
    reg_offline = ProviderRegistry(offline_mode=True)
    reg_offline.register(_DummyExternalProvider())
    try:
        reg_offline.summarize("hello", provider_name="external-test", user_consent=True)
        assert False, "Expected SecurityBoundaryError in offline mode"
    except SecurityBoundaryError:
        pass

    reg_online = ProviderRegistry(offline_mode=False)
    reg_online.register(_DummyExternalProvider())
    try:
        reg_online.summarize("hello", provider_name="external-test", user_consent=False)
        assert False, "Expected SecurityBoundaryError without consent"
    except SecurityBoundaryError:
        pass

    res = reg_online.summarize("hello world", provider_name="external-test", user_consent=True)
    assert res.is_ai_generated is True
    assert res.verified is False


def test_intent_classification_and_budget_enforcement(client: TestClient) -> None:
    r = client.post(
        "/api/v1/intelligence/classify",
        json={"task": "Fix the authentication bug in my FastAPI application"},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["category"] == "bug_fixing"
    assert "fastapi" in data["technologies"]
    assert "authentication" in data["target_components"]

    # Budget enforcement & duplicate removal
    files = [
        {"id": "1", "relative_path": "auth.py", "language": "python", "summary": "Auth logic", "score": 3.0},
        {"id": "1", "relative_path": "auth.py", "language": "python", "summary": "Auth logic", "score": 3.0},
        {"id": "2", "relative_path": "huge.py", "language": "python", "summary": "X" * 2000, "score": 1.0},
    ]
    sel = select_and_compress_context(
        project_summary="Demo",
        files=files,
        symbols=[],
        memories=[],
        decisions=[],
        issues=[],
        dependencies=["fastapi"],
        context_budget=200,
    )
    assert len(sel.relevant_files) == 1
    assert any("duplicate:file:auth.py" in r for r in sel.excluded_reasons)
    assert any("budget_exceeded:file:huge.py" in r for r in sel.excluded_reasons)
    assert sel.estimated_token_count <= 200
    assert estimate_tokens("abcd" * 10) == 10


def test_task_context_preparation_caching_invalidation_and_isolation(
    client: TestClient, tmp_path: Path
) -> None:
    p1 = tmp_path / "auth_service"
    p2 = tmp_path / "billing_service"
    p1.mkdir()
    p2.mkdir()
    (p1 / "auth.py").write_text(
        'def verify_jwt_token(token: str) -> bool:\n    """Verify JWT."""\n    return bool(token)\n',
        encoding="utf-8",
    )
    (p1 / "routes.py").write_text("from auth import verify_jwt_token\n", encoding="utf-8")
    (p2 / "billing.py").write_text("def charge_card():\n    return True\n", encoding="utf-8")

    pid1 = client.post("/api/v1/projects", json={"root_path": str(p1), "name": "AuthService"}).json()["id"]
    pid2 = client.post("/api/v1/projects", json={"root_path": str(p2), "name": "BillingService"}).json()["id"]
    client.post(f"/api/v1/projects/{pid1}/index", json={"sync": True})
    client.post(f"/api/v1/projects/{pid2}/index", json={"sync": True})

    client.post(
        "/api/v1/decisions",
        json={
            "project_id": pid1,
            "title": "JWT HS256",
            "context": "Stateless auth",
            "decision": "Use HS256 JWT tokens",
        },
    )
    client.post(
        "/api/v1/issues",
        json={
            "project_id": pid1,
            "title": "Expired JWT 401",
            "description": "Clock skew caused 401",
            "solution": "Allow 30s leeway",
            "verified": True,
            "source_evidence": "auth.py:L1",
        },
    )

    # Prepare context (cache miss)
    res1 = client.post(
        "/api/v1/intelligence/context",
        json={
            "task": "Fix the authentication JWT bug in AuthService",
            "project_id": pid1,
            "context_budget": 4000,
        },
    )
    assert res1.status_code == 200
    pkg1 = res1.json()
    assert pkg1["cache_hit"] is False
    assert pkg1["freshness_status"] == "fresh"
    assert any(f["relative_path"] == "auth.py" for f in pkg1["relevant_files"])
    assert any(s["name"] == "verify_jwt_token" for s in pkg1["relevant_symbols"])
    assert len(pkg1["decisions"]) >= 1
    assert len(pkg1["verified_solutions"]) >= 1
    # Project isolation: billing.py must never appear
    assert not any(f["relative_path"] == "billing.py" for f in pkg1["relevant_files"])

    # Second identical call -> cache hit
    res2 = client.post(
        "/api/v1/intelligence/context",
        json={
            "task": "Fix the authentication JWT bug in AuthService",
            "project_id": pid1,
            "context_budget": 4000,
        },
    )
    assert res2.json()["cache_hit"] is True

    # Mutate memory -> fingerprint changes -> old package becomes stale & cache misses
    client.post(
        "/api/v1/memory",
        json={"project_id": pid1, "title": "New Auth Constraint", "content": "Rotate keys monthly"},
    )
    fetched = client.get(f"/api/v1/intelligence/context/{pkg1['package_id']}").json()
    assert fetched["freshness_status"] == "stale"

    # Explicit cache invalidation & metrics check
    inv = client.post("/api/v1/intelligence/cache/invalidate", json={"project_id": pid1})
    assert inv.status_code == 200
    metrics = client.get("/api/v1/intelligence/metrics").json()
    assert metrics["total_preparations"] >= 2
    assert metrics["cache_hits"] >= 1


def test_technical_report_generation_and_exports(client: TestClient, tmp_path: Path) -> None:
    p_dir = tmp_path / "rep_proj"
    p_dir.mkdir()
    (p_dir / "main.py").write_text("import json\ndef start():\n    return json.dumps({})\n", encoding="utf-8")
    pid = client.post("/api/v1/projects", json={"root_path": str(p_dir), "name": "RepProj"}).json()["id"]
    client.post(f"/api/v1/projects/{pid}/index", json={"sync": True})

    rep = client.post(
        "/api/v1/intelligence/reports",
        json={"project_id": pid, "report_type": "architecture_analysis", "format": "markdown"},
    )
    assert rep.status_code == 201
    rid = rep.json()["id"]
    assert "Verified Findings" in rep.json()["content"]
    assert "main.py" in rep.json()["content"]

    md_exp = client.get(f"/api/v1/reports/{rid}/export", params={"fmt": "markdown"})
    assert md_exp.status_code == 200
    assert "text/markdown" in md_exp.headers["content-type"]

    html_exp = client.get(f"/api/v1/reports/{rid}/export", params={"fmt": "html"})
    assert html_exp.status_code == 200
    assert "<!doctype html>" in html_exp.text.lower()

    pdf_exp = client.get(f"/api/v1/reports/{rid}/export", params={"fmt": "pdf"})
    assert pdf_exp.status_code == 200
    assert pdf_exp.headers["content-type"] == "application/pdf"
    reader = PdfReader(io.BytesIO(pdf_exp.content))
    assert len(reader.pages) >= 1
    assert "RepProj" in (reader.pages[0].extract_text() or "")
