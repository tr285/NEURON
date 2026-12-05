"""Ed25519 signature verification and version/channel matching for NEURON auto-updates."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
from dataclasses import dataclass
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

SEMVER_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?$")


class UpdaterError(RuntimeError):
    """Typed updater verification/validation error."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def parse_semver(version: str) -> tuple[int, int, int, str]:
    match = SEMVER_RE.match(version.strip())
    if not match:
        raise UpdaterError(f"Invalid semantic version: {version!r}", status_code=422)
    return int(match.group(1)), int(match.group(2)), int(match.group(3)), match.group(4) or ""


def is_newer_version(candidate: str, current: str) -> bool:
    c_maj, c_min, c_pat, c_pre = parse_semver(candidate)
    cur_maj, cur_min, cur_pat, cur_pre = parse_semver(current)
    if (c_maj, c_min, c_pat) != (cur_maj, cur_min, cur_pat):
        return (c_maj, c_min, c_pat) > (cur_maj, cur_min, cur_pat)
    # Stable release (no pre-release) is newer than pre-release of same tuple
    if cur_pre and not c_pre:
        return True
    return False


def verify_ed25519_signature(public_key_b64: str, payload: bytes, signature_b64: str) -> bool:
    if not public_key_b64 or not signature_b64:
        return False
    try:
        pub_bytes = base64.b64decode(public_key_b64, validate=True)
        sig_bytes = base64.b64decode(signature_b64, validate=True)
        pub = Ed25519PublicKey.from_public_bytes(pub_bytes)
        pub.verify(sig_bytes, payload)
        return True
    except (ValueError, InvalidSignature):
        return False


def canonical_manifest_bytes(manifest: dict[str, Any]) -> bytes:
    """Canonical JSON representation excluding the signature field itself."""
    signable = {k: v for k, v in manifest.items() if k != "signature"}
    return json.dumps(signable, sort_keys=True, separators=(",", ":")).encode("utf-8")


@dataclass
class UpdaterService:
    current_version: str
    public_key_b64: str | None = None
    channel: str = "stable"

    def evaluate_manifest(
        self,
        manifest: dict[str, Any],
        *,
        channel: str | None = None,
        platform: str = "darwin",
        arch: str = "aarch64",
    ) -> dict[str, Any]:
        target_channel = (channel or self.channel).strip().lower()
        if target_channel not in ("stable", "beta"):
            raise UpdaterError("Unsupported update channel. Must be 'stable' or 'beta'.", status_code=422)

        manifest_channel = str(manifest.get("channel", "stable")).strip().lower()
        if target_channel == "stable" and manifest_channel != "stable":
            return {"update_available": False, "reason": "Channel mismatch (stable ignores beta)."}

        if self.public_key_b64:
            sig = str(manifest.get("signature") or "")
            if not verify_ed25519_signature(self.public_key_b64, canonical_manifest_bytes(manifest), sig):
                raise UpdaterError("Update manifest signature verification failed.", status_code=403)

        latest_version = str(manifest.get("version") or "").strip()
        if not latest_version:
            raise UpdaterError("Update manifest missing version.", status_code=422)

        platforms = manifest.get("platforms") or {}
        platform_key = f"{platform}-{arch}"
        asset = platforms.get(platform_key)
        if not isinstance(asset, dict):
            return {"update_available": False, "reason": f"No release asset for {platform_key}."}

        newer = is_newer_version(latest_version, self.current_version)
        return {
            "update_available": newer,
            "current_version": self.current_version,
            "latest_version": latest_version,
            "channel": manifest_channel,
            "platform": platform_key,
            "asset": asset if newer else None,
            "signature_verified": bool(self.public_key_b64),
        }

    def verify_downloaded_artifact(
        self,
        artifact_bytes: bytes,
        *,
        expected_sha256: str,
        signature_b64: str,
        public_key_b64: str | None = None,
    ) -> dict[str, Any]:
        if not artifact_bytes:
            raise UpdaterError("Downloaded update artifact is empty.", status_code=400)
        actual_sha256 = hashlib.sha256(artifact_bytes).hexdigest()
        if not hmac.compare_digest(actual_sha256.lower(), expected_sha256.strip().lower()):
            raise UpdaterError("Downloaded artifact SHA-256 checksum mismatch.", status_code=400)

        key = public_key_b64 or self.public_key_b64
        if not key:
            raise UpdaterError("Updater public key is not configured.", status_code=400)
        if not verify_ed25519_signature(key, artifact_bytes, signature_b64):
            raise UpdaterError("Downloaded artifact Ed25519 signature verification failed.", status_code=403)

        return {"verified": True, "sha256": actual_sha256, "size_bytes": len(artifact_bytes)}
