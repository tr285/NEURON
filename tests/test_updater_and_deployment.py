"""Tests for NEURON Auto-Updater Ed25519 verification, channel/platform matching, and CI/CD artifacts."""

from __future__ import annotations

import base64
import hashlib
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from fastapi.testclient import TestClient

from backend.updater.service import canonical_manifest_bytes


def _generate_keypair() -> tuple[Ed25519PrivateKey, str]:
    priv = Ed25519PrivateKey.generate()
    pub_raw = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return priv, base64.b64encode(pub_raw).decode("ascii")


def test_updater_status_and_manifest_evaluation(client: TestClient) -> None:
    status = client.get("/api/v1/updater/status")
    assert status.status_code == 200
    assert status.json()["signature_verification_enabled"] is True
    assert status.json()["platform"] == "darwin-aarch64"

    priv, pub_b64 = _generate_keypair()
    manifest = {
        "version": "99.0.0",
        "channel": "stable",
        "platforms": {
            "darwin-aarch64": {
                "url": "https://example.invalid/NEURON_99.0.0_aarch64.dmg",
                "sha256": "abc123",
            }
        },
    }
    manifest["signature"] = base64.b64encode(priv.sign(canonical_manifest_bytes(manifest))).decode("ascii")

    # 1. Valid signed newer release
    res = client.post(
        "/api/v1/updater/evaluate",
        json={"manifest": manifest, "channel": "stable", "platform": "darwin", "arch": "aarch64", "public_key_b64": pub_b64},
    )
    assert res.status_code == 200, res.text
    assert res.json()["update_available"] is True
    assert res.json()["signature_verified"] is True

    # 2. Tampered manifest rejected
    tampered = dict(manifest)
    tampered["version"] = "100.0.0"
    bad = client.post(
        "/api/v1/updater/evaluate",
        json={"manifest": tampered, "channel": "stable", "platform": "darwin", "arch": "aarch64", "public_key_b64": pub_b64},
    )
    assert bad.status_code == 403

    # 3. Unsigned manifest rejected when public key configured
    unsigned = dict(manifest)
    unsigned.pop("signature")
    un = client.post(
        "/api/v1/updater/evaluate",
        json={"manifest": unsigned, "channel": "stable", "platform": "darwin", "arch": "aarch64", "public_key_b64": pub_b64},
    )
    assert un.status_code == 403

    # 4. Beta manifest ignored on stable channel
    beta_manifest = {
        "version": "99.1.0-beta.1",
        "channel": "beta",
        "platforms": {"darwin-aarch64": {"url": "https://example.invalid/beta.dmg"}},
    }
    beta_manifest["signature"] = base64.b64encode(priv.sign(canonical_manifest_bytes(beta_manifest))).decode("ascii")
    ignored = client.post(
        "/api/v1/updater/evaluate",
        json={"manifest": beta_manifest, "channel": "stable", "platform": "darwin", "arch": "aarch64", "public_key_b64": pub_b64},
    )
    assert ignored.status_code == 200
    assert ignored.json()["update_available"] is False


def test_updater_artifact_sha256_and_ed25519_verification(client: TestClient) -> None:
    priv, pub_b64 = _generate_keypair()
    payload = b"NEURON-ARM64-BINARY-PAYLOAD-V1"
    sha = hashlib.sha256(payload).hexdigest()
    sig = base64.b64encode(priv.sign(payload)).decode("ascii")
    payload_b64 = base64.b64encode(payload).decode("ascii")

    ok = client.post(
        "/api/v1/updater/verify-artifact",
        json={
            "payload_b64": payload_b64,
            "expected_sha256": sha,
            "signature_b64": sig,
            "public_key_b64": pub_b64,
        },
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["verified"] is True

    # Corrupted payload rejected
    bad_sha = client.post(
        "/api/v1/updater/verify-artifact",
        json={
            "payload_b64": base64.b64encode(b"TAMPERED").decode("ascii"),
            "expected_sha256": sha,
            "signature_b64": sig,
            "public_key_b64": pub_b64,
        },
    )
    assert bad_sha.status_code == 400

    # Wrong signature rejected
    wrong_sig = client.post(
        "/api/v1/updater/verify-artifact",
        json={
            "payload_b64": payload_b64,
            "expected_sha256": sha,
            "signature_b64": base64.b64encode(b"bad-sig").decode("ascii"),
            "public_key_b64": pub_b64,
        },
    )
    assert wrong_sig.status_code == 403


def test_ci_workflow_and_entitlements_exist() -> None:
    root = Path(__file__).resolve().parent.parent
    wf = root / ".github" / "workflows" / "ci-release.yml"
    ent = root / "apps" / "desktop" / "src-tauri" / "entitlements.plist"
    assert wf.is_file()
    assert "aarch64-apple-darwin" in wf.read_text(encoding="utf-8")
    assert ent.is_file()
    assert "com.apple.security.network.client" in ent.read_text(encoding="utf-8")
