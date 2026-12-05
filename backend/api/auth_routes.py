"""FastAPI routes for Public Authentication, Super Admin, and Per-User Isolated Profiles."""

from __future__ import annotations

import hmac
import json
from typing import Any

from fastapi import APIRouter, Cookie, Header, HTTPException, Request, Response
from pydantic import BaseModel, Field

from backend.auth.isolation import UserProfileContext
from backend.auth.service import AdminService, AuthError, AuthService

router = APIRouter(prefix="/api/v1", tags=["auth"])

SESSION_COOKIE_NAME = "neuron_session"


def _extract_token(authorization: str | None, cookie_tok: str | None) -> tuple[str, bool]:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip(), False
    if cookie_tok:
        return cookie_tok.strip(), True
    raise HTTPException(status_code=401, detail="Authentication required.")


def _require_user(
    request: Request,
    authorization: str | None = None,
    cookie_tok: str | None = None,
    x_csrf_token: str | None = None,
    require_csrf_on_cookie: bool = False,
) -> dict[str, Any]:
    token, from_cookie = _extract_token(authorization, cookie_tok)
    auth: AuthService = request.app.state.auth_service
    try:
        user = auth.authenticate_token(token)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    if from_cookie and require_csrf_on_cookie:
        if not x_csrf_token or not hmac.compare_digest(x_csrf_token, user["csrf_token"]):
            raise HTTPException(status_code=403, detail="CSRF token mismatch.")
    return user


def _require_admin(
    request: Request,
    authorization: str | None = None,
    cookie_tok: str | None = None,
    x_csrf_token: str | None = None,
    require_csrf_on_cookie: bool = False,
) -> dict[str, Any]:
    user = _require_user(request, authorization, cookie_tok, x_csrf_token, require_csrf_on_cookie)
    if user["role"] not in ("owner", "admin"):
        raise HTTPException(status_code=403, detail="Administrator privileges required.")
    return user


def _get_profile(request: Request, user: dict[str, Any]) -> UserProfileContext:
    cache: dict[str, UserProfileContext] = request.app.state.user_profiles
    uid = user["id"]
    if uid not in cache:
        cache[uid] = UserProfileContext(user, request.app.state.settings.migrations_dir)
    return cache[uid]


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=254)
    username: str = Field(..., min_length=3, max_length=32)
    password: str = Field(..., min_length=10, max_length=256)


class LoginRequest(BaseModel):
    email: str
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class VerifyEmailRequest(BaseModel):
    token: str


class PasswordResetReq(BaseModel):
    email: str


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(..., min_length=10, max_length=256)


class OwnerBootstrapRequest(BaseModel):
    setup_token: str = Field(..., min_length=8)
    email: str
    username: str
    password: str = Field(..., min_length=10, max_length=256)


class RoleAssignRequest(BaseModel):
    role: str


class DeleteUserRequest(BaseModel):
    confirm: bool = False


class ProfileMemoryRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1, max_length=10000)


class ProfileFileRequest(BaseModel):
    path: str = Field(..., min_length=1, max_length=255)
    content: str


class ProfileConversationRequest(BaseModel):
    role: str = Field(default="user")
    content: str = Field(..., min_length=1, max_length=10000)


class ProfileAutomationRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    command: str = Field(..., min_length=1, max_length=500)


class ProfileKeyRequest(BaseModel):
    api_key: str = Field(..., min_length=4)


# --- Public Authentication Endpoints ---


@router.post("/auth/register", status_code=201)
def register_account(payload: RegisterRequest, request: Request) -> dict[str, Any]:
    auth: AuthService = request.app.state.auth_service
    try:
        return auth.register_user(email=payload.email, username=payload.username, password=payload.password)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.post("/auth/verify-email")
def verify_email(payload: VerifyEmailRequest, request: Request) -> dict[str, Any]:
    try:
        return request.app.state.auth_service.verify_email(payload.token)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.post("/auth/login")
def login_account(payload: LoginRequest, request: Request, response: Response) -> dict[str, Any]:
    ip = request.client.host if request.client else "127.0.0.1"
    try:
        res = request.app.state.auth_service.login(email=payload.email, password=payload.password, ip_address=ip)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=res["access_token"],
        httponly=True,
        samesite="lax",
        secure=False,  # loopback http://127.0.0.1 in desktop/dev; reverse proxy sets Secure in TLS prod
        max_age=res["expires_in"],
    )
    return res


@router.post("/auth/refresh")
def refresh_account(payload: RefreshRequest, request: Request, response: Response) -> dict[str, Any]:
    try:
        res = request.app.state.auth_service.refresh_session(payload.refresh_token)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=res["access_token"],
        httponly=True,
        samesite="lax",
        max_age=res["expires_in"],
    )
    return res


@router.post("/auth/logout")
def logout_account(
    request: Request,
    response: Response,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    token, _ = _extract_token(authorization, neuron_session)
    request.app.state.auth_service.logout(token)
    response.delete_cookie(SESSION_COOKIE_NAME)
    return {"logged_out": True}


@router.post("/auth/password-reset/request")
def request_password_reset(payload: PasswordResetReq, request: Request) -> dict[str, Any]:
    return request.app.state.auth_service.request_password_reset(payload.email)


@router.post("/auth/password-reset/confirm")
def confirm_password_reset(payload: PasswordResetConfirm, request: Request) -> dict[str, Any]:
    try:
        return request.app.state.auth_service.confirm_password_reset(payload.token, payload.new_password)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/auth/me")
def get_current_user(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    user = _require_user(request, authorization, neuron_session)
    return {"user": user}


# --- Super Admin Bootstrap & Governance ---


@router.get("/admin/bootstrap/status")
def get_bootstrap_status(request: Request) -> dict[str, Any]:
    return request.app.state.auth_service.get_bootstrap_status()


@router.post("/admin/bootstrap/owner", status_code=201)
def bootstrap_owner(payload: OwnerBootstrapRequest, request: Request) -> dict[str, Any]:
    try:
        return request.app.state.auth_service.claim_owner_account(
            setup_token=payload.setup_token,
            email=payload.email,
            username=payload.username,
            password=payload.password,
        )
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/admin/users")
def admin_list_users(
    request: Request,
    q: str | None = None,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> list[dict[str, Any]]:
    _require_admin(request, authorization, neuron_session)
    return request.app.state.admin_service.list_users(query=q)


@router.post("/admin/users/{user_id}/suspend")
def admin_suspend_user(
    user_id: str,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
    x_csrf_token: str | None = Header(default=None),
) -> dict[str, Any]:
    actor = _require_admin(request, authorization, neuron_session, x_csrf_token, require_csrf_on_cookie=True)
    try:
        return request.app.state.admin_service.set_user_status(actor=actor, target_user_id=user_id, new_status="suspended")
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.post("/admin/users/{user_id}/restore")
def admin_restore_user(
    user_id: str,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
    x_csrf_token: str | None = Header(default=None),
) -> dict[str, Any]:
    actor = _require_admin(request, authorization, neuron_session, x_csrf_token, require_csrf_on_cookie=True)
    try:
        return request.app.state.admin_service.set_user_status(actor=actor, target_user_id=user_id, new_status="active")
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.put("/admin/users/{user_id}/role")
def admin_assign_role(
    user_id: str,
    payload: RoleAssignRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
    x_csrf_token: str | None = Header(default=None),
) -> dict[str, Any]:
    actor = _require_admin(request, authorization, neuron_session, x_csrf_token, require_csrf_on_cookie=True)
    try:
        return request.app.state.admin_service.assign_role(actor=actor, target_user_id=user_id, role=payload.role)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.delete("/admin/users/{user_id}")
def admin_delete_user(
    user_id: str,
    request: Request,
    confirm: bool = False,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
    x_csrf_token: str | None = Header(default=None),
) -> dict[str, Any]:
    actor = _require_admin(request, authorization, neuron_session, x_csrf_token, require_csrf_on_cookie=True)
    try:
        return request.app.state.admin_service.delete_user(actor=actor, target_user_id=user_id, confirm=confirm)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/admin/stats")
def admin_stats(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    _require_admin(request, authorization, neuron_session)
    stats = request.app.state.admin_service.get_stats()
    stats["app_version"] = request.app.state.settings.app_version
    return stats


@router.get("/admin/audit-logs")
def admin_audit_logs(
    request: Request,
    limit: int = 100,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> list[dict[str, Any]]:
    _require_admin(request, authorization, neuron_session)
    return request.app.state.admin_service.list_audit_logs(limit=limit)


# --- Per-User Isolated Profile Data Endpoints ---


@router.post("/profile/memories", status_code=201)
def create_profile_memory(
    payload: ProfileMemoryRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
    x_csrf_token: str | None = Header(default=None),
) -> dict[str, Any]:
    user = _require_user(request, authorization, neuron_session, x_csrf_token, require_csrf_on_cookie=True)
    prof = _get_profile(request, user)
    return prof.memory_engine.create_memory(title=payload.title, content=payload.content, memory_type="fact")


@router.get("/profile/memories")
def list_profile_memories(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> list[dict[str, Any]]:
    user = _require_user(request, authorization, neuron_session)
    prof = _get_profile(request, user)
    return prof.memory_engine.list_memories()


@router.post("/profile/files", status_code=201)
def write_profile_file(
    payload: ProfileFileRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
    x_csrf_token: str | None = Header(default=None),
) -> dict[str, Any]:
    user = _require_user(request, authorization, neuron_session, x_csrf_token, require_csrf_on_cookie=True)
    prof = _get_profile(request, user)
    try:
        return prof.write_file(payload.path, payload.content)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/profile/files")
def list_profile_files(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> list[str]:
    user = _require_user(request, authorization, neuron_session)
    prof = _get_profile(request, user)
    return prof.list_files()


@router.get("/profile/files/read")
def read_profile_file(
    path: str,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    user = _require_user(request, authorization, neuron_session)
    prof = _get_profile(request, user)
    try:
        return prof.read_file(path)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.post("/profile/conversations", status_code=201)
def add_profile_conversation(
    payload: ProfileConversationRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
    x_csrf_token: str | None = Header(default=None),
) -> dict[str, Any]:
    user = _require_user(request, authorization, neuron_session, x_csrf_token, require_csrf_on_cookie=True)
    prof = _get_profile(request, user)
    return prof.add_conversation_message(payload.role, payload.content)


@router.get("/profile/conversations")
def list_profile_conversations(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> list[dict[str, Any]]:
    user = _require_user(request, authorization, neuron_session)
    prof = _get_profile(request, user)
    return prof.list_conversations()


@router.post("/profile/automations", status_code=201)
def create_profile_automation(
    payload: ProfileAutomationRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
    x_csrf_token: str | None = Header(default=None),
) -> dict[str, Any]:
    user = _require_user(request, authorization, neuron_session, x_csrf_token, require_csrf_on_cookie=True)
    prof = _get_profile(request, user)
    return prof.create_automation(payload.name, payload.command)


@router.get("/profile/automations")
def list_profile_automations(
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> list[dict[str, Any]]:
    user = _require_user(request, authorization, neuron_session)
    prof = _get_profile(request, user)
    return prof.list_automations()


@router.get("/profile/automations/{auto_id}")
def get_profile_automation(
    auto_id: str,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    user = _require_user(request, authorization, neuron_session)
    prof = _get_profile(request, user)
    try:
        return prof.get_automation(auto_id)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.post("/profile/providers/{provider_name}/key")
def set_profile_provider_key(
    provider_name: str,
    payload: ProfileKeyRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
    x_csrf_token: str | None = Header(default=None),
) -> dict[str, Any]:
    user = _require_user(request, authorization, neuron_session, x_csrf_token, require_csrf_on_cookie=True)
    prof = _get_profile(request, user)
    prof.keychain.set_secret(provider_name, "api_key", payload.api_key.strip())
    return {"provider": provider_name, "has_api_key": True}


@router.get("/profile/providers/{provider_name}/status")
def get_profile_provider_status(
    provider_name: str,
    request: Request,
    authorization: str | None = Header(default=None),
    neuron_session: str | None = Cookie(default=None),
) -> dict[str, Any]:
    user = _require_user(request, authorization, neuron_session)
    prof = _get_profile(request, user)
    has_key = bool(prof.keychain.get_secret(provider_name, "api_key"))
    return {"provider": provider_name, "has_api_key": has_key}
