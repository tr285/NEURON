"""Phase 14 integration tests: Product Intelligence, Discovery, UX, Metrics, Recommendations, Experiments & Evolution."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient


def test_phase14_product_intelligence_and_evolution_end_to_end(
    client: TestClient, tmp_path: Path
) -> None:
    app_dir = tmp_path / "sample_saas"
    app_dir.mkdir()
    (app_dir / "pyproject.toml").write_text('[project]\nname = "saas"\ndependencies = ["fastapi"]\n', encoding="utf-8")
    (app_dir / "api.py").write_text(
        "from fastapi import APIRouter\nrouter = APIRouter()\n\n"
        "@router.get('/items')\ndef list_items():\n    return []\n",
        encoding="utf-8",
    )
    (app_dir / "Page.tsx").write_text(
        "export function Page() { return <button>Save</button>; }\n",
        encoding="utf-8",
    )

    proj = client.post("/api/v1/projects", json={"name": "SampleSaaS", "root_path": str(app_dir)})
    assert proj.status_code == 201
    pid = proj.json()["id"]

    # 1. Analyze product (understanding, discovery, UX, arch evolution)
    an = client.post(f"/api/v1/product/{pid}/analyze")
    assert an.status_code == 200
    data = an.json()
    assert len(data["product_model"]["features"]) >= 2
    assert len(data["product_model"]["confirmed_facts"]) >= 1
    assert any(f["category"] == "accessibility" for f in data["ux_intelligence"]["findings"])
    assert data["ux_intelligence"]["live_screens_tested"] == []

    # 2. Metrics provenance & explicit unavailable reporting
    m0 = client.get(f"/api/v1/product/{pid}/metrics").json()
    assert m0["freshness"] == "unavailable"
    assert "activation" in m0["unavailable_metrics"]

    client.post(
        f"/api/v1/product/{pid}/metrics/sources",
        json={"name": "synthetic_analytics", "source_type": "csv"},
    )
    snap = client.post(
        f"/api/v1/product/{pid}/metrics/snapshots",
        json={
            "source_name": "synthetic_analytics",
            "time_range": "2026-11-01..2026-11-30",
            "freshness": "2026-12-01T00:00:00Z",
            "metrics": {"activation": 0.42, "retention": 0.65},
        },
    ).json()
    assert snap["metrics"]["activation"] == 0.42
    assert "conversion" in snap["unavailable_metrics"]

    # 3. Recommendations: prioritize, approve, promote to Phase 13 milestone & record outcome
    recs = client.get(f"/api/v1/product/{pid}/recommendations").json()
    assert len(recs) >= 1
    top_id = recs[0]["id"]

    # Promoting before acceptance must fail (403)
    bad_prom = client.post(f"/api/v1/product/recommendations/{top_id}/promote")
    assert bad_prom.status_code == 403

    acc = client.post(
        f"/api/v1/product/recommendations/{top_id}/action",
        json={"action": "accept"},
    )
    assert acc.status_code == 200
    assert acc.json()["status"] == "accepted"

    prom = client.post(f"/api/v1/product/recommendations/{top_id}/promote")
    assert prom.status_code == 200
    assert prom.json()["milestone"]["project_id"] == pid

    out = client.post(
        f"/api/v1/product/recommendations/{top_id}/outcome",
        json={"measured_outcome": "README added and onboarding verified."},
    )
    assert out.status_code == 200
    assert out.json()["recommendation"]["status"] == "completed"

    # 4. Experiments: approval gate & sample-size significance guard
    exp = client.post(
        f"/api/v1/product/{pid}/experiments",
        json={
            "name": "Onboarding CTA",
            "hypothesis": "Clearer CTA improves activation",
            "success_metric": "activation",
            "min_sample_size": 100,
        },
    ).json()
    assert client.post(
        f"/api/v1/product/experiments/{exp['id']}/approve",
        json={"user_approved": False},
    ).status_code == 403
    assert client.post(
        f"/api/v1/product/experiments/{exp['id']}/approve",
        json={"user_approved": True},
    ).status_code == 200

    # Small sample -> must NOT declare significance
    small = client.post(
        f"/api/v1/product/experiments/{exp['id']}/results",
        json={
            "baseline_conversions": 5,
            "baseline_total": 20,
            "variant_conversions": 15,
            "variant_total": 20,
        },
    ).json()
    assert small["statistically_significant"] is False

    # Sufficient sample -> statistically significant
    large = client.post(
        f"/api/v1/product/experiments/{exp['id']}/results",
        json={
            "baseline_conversions": 50,
            "baseline_total": 200,
            "variant_conversions": 90,
            "variant_total": 200,
        },
    ).json()
    assert large["statistically_significant"] is True
    assert large["p_value"] < 0.05

    # 5. Overview & audit log
    ov = client.get(f"/api/v1/product/{pid}/overview").json()
    assert len(ov["audit_log"]) >= 3
