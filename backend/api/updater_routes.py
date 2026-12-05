"""FastAPI routes for NEURON auto-updater status and Ed25519 manifest/artifact verification."""

from __future__ import annotations

import base64
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from backend.updater.service import UpdaterError, UpdaterService

router = APIRouter(prefix="/api/v1/updater", tags=["updater"])


class ManifestCheckRequest(BaseModel):
    manifest: dict[str, Any]
    channel: str = Field(default="stable")
    platform: str = Field(default="darwin")
    arch: str = Field(default="aarch64")
    public_key_b64: str | None = None


class VerifyArtifactRequest(BaseModel):
    payload_b64: str
    expected_sha256: str
    signature_b64: str
    public_key_b64: str | None = None


@router.get("/status")
def updater_status(request: Request) -> dict[str, Any]:
    svc: UpdaterService = request.app.state.updater_service
    return {
        "current_version": svc.current_version,
        "channel": svc.channel,
        "signature_verification_enabled": True,
        "public_key_configured": bool(svc.public_key_b64),
        "platform": "darwin-aarch64",
    }


@router.post("/evaluate")
def evaluate_update_manifest(payload: ManifestCheckRequest, request: Request) -> dict[str, Any]:
    base_svc: UpdaterService = request.app.state.updater_service
    svc = UpdaterService(
        current_version=base_svc.current_version,
        public_key_b64=payload.public_key_b64 if payload.public_key_b64 is not None else base_svc.public_key_b64,
        channel=payload.channel,
    )
    try:
        return svc.evaluate_manifest(
            payload.manifest,
            channel=payload.channel,
            platform=payload.platform,
            arch=payload.arch,
        )
    except UpdaterError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.post("/verify-artifact")
def verify_update_artifact(payload: VerifyArtifactRequest, request: Request) -> dict[str, Any]:
    svc: UpdaterService = request.app.state.updater_service
    try:
        raw = base64.b64decode(payload.payload_b64, validate=True)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid base64 payload.") from exc
    try:
        return svc.verify_downloaded_artifact(
            raw,
            expected_sha256=payload.expected_sha256,
            signature_b64=payload.signature_b64,
            public_key_b64=payload.public_key_b64,
        )
    except UpdaterError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
