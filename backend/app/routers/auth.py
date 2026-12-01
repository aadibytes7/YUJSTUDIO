"""Authentication, session management, and runtime config endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, Response

from app.models.entities import AuditLog
from app.schemas.api import LoginIn, PasswordIn, RegisterIn
from app.security.auth import SESSION_COOKIE, SESSION_SECONDS

router = APIRouter(tags=["auth"])


def _set_session_cookie(response: Response, raw_token: str, secure: bool) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        raw_token,
        httponly=True,
        secure=secure,
        samesite="strict",
        max_age=SESSION_SECONDS,
        path="/",
    )


@router.get("/api/config")
async def frontend_config(request: Request):
    cfg = request.app.state.config
    mode = cfg.resolved_mode.value
    is_live = cfg.is_live
    return {
        "mode": "live" if is_live else "demo",
        "env_mode": mode,
        "social_configured": is_live,
        "renderer_configured": bool(cfg.renderer_base_url),
        "instagram_oauth_configured": bool(cfg.instagram_app_id and cfg.instagram_app_secret and cfg.instagram_redirect_uri),
        "platform_capabilities": cfg.platform_capabilities(),
        "stripe_configured": bool(cfg.stripe_secret_key),
        "storage_provider": "supabase" if (cfg.supabase_url and cfg.supabase_service_key) else "local",
    }


@router.get("/api/session")
async def current_session(request: Request):
    cfg = request.app.state.config
    if cfg.is_demo:
        return {"authenticated": False, "mode": "demo"}
    ctx = request.app.state.auth.get_session(request)
    if not ctx:
        return {"authenticated": False, "user": None, "csrf": None}
    return {
        "authenticated": True,
        "user": ctx.full_name,
        "user_id": ctx.user_id,
        "email": ctx.email,
        "role": ctx.workspace_role,
        "workspace_id": ctx.workspace_id,
        "brand_access_mode": ctx.brand_access_mode,
        "timezone": ctx.timezone,
        "csrf": ctx.csrf_token,
    }


def _audit_auth(request: Request, *, action: str, user_id: str | None = None, workspace_id: str | None = None, ip: str = "", meta: dict | None = None) -> None:
    try:
        with request.app.state.db.session(user_id, workspace_id=workspace_id, system_worker=user_id is None) as db:
            db.add(
                AuditLog(
                    user_id=user_id,
                    workspace_id=workspace_id,
                    actor_type="user" if user_id else "anonymous",
                    action=action,
                    resource_type="auth_session",
                    resource_id=user_id,
                    metadata_json=meta or {},
                    ip_address=ip[:64] if ip else None,
                )
            )
    except Exception:
        pass


@router.post("/api/login")
async def operator_login(request: Request, credentials: PasswordIn, response: Response):
    cfg = request.app.state.config
    if cfg.is_demo:
        raise HTTPException(503, "Demo mode has no live authentication")
    auth = request.app.state.auth
    auth.validate_origin(request)
    ip = auth.client_ip(request)
    auth.login_limiter.check(ip)

    try:
        user = auth.authenticate_operator_password(credentials.password)
    except HTTPException as exc:
        if exc.status_code == 401:
            auth.login_limiter.record_failure(ip)
            _audit_auth(request, action="auth_operator_login_failed", ip=ip)
        raise

    auth.login_limiter.clear(ip)
    ua = request.headers.get("user-agent", "")
    ctx = auth.create_session(user, ip_address=ip, user_agent=ua)
    _audit_auth(request, action="auth_operator_login_success", user_id=ctx.user_id, workspace_id=ctx.workspace_id, ip=ip)
    _set_session_cookie(response, ctx.raw_token, cfg.cookie_secure)
    return {
        "authenticated": True,
        "user": ctx.full_name,
        "user_id": ctx.user_id,
        "role": ctx.workspace_role,
        "workspace_id": ctx.workspace_id,
        "brand_access_mode": ctx.brand_access_mode,
        "timezone": ctx.timezone,
        "csrf": ctx.csrf_token,
    }


@router.post("/api/auth/register", status_code=201)
async def register_user(request: Request, payload: RegisterIn, response: Response):
    cfg = request.app.state.config
    if cfg.is_demo:
        raise HTTPException(503, "Demo mode has no live authentication")
    auth = request.app.state.auth
    auth.validate_origin(request)
    ip = auth.client_ip(request)
    auth.register_limiter.consume(ip)

    user = auth.register_user(
        email=payload.email,
        password=payload.password,
        full_name=payload.full_name,
        role="OWNER",
        tz_name=payload.timezone,
    )
    ctx = auth.create_session(user, ip_address=ip, user_agent=request.headers.get("user-agent", ""))
    _audit_auth(request, action="auth_user_registered", user_id=ctx.user_id, workspace_id=ctx.workspace_id, ip=ip, meta={"email": ctx.email})
    _set_session_cookie(response, ctx.raw_token, cfg.cookie_secure)
    return {
        "authenticated": True,
        "user_id": ctx.user_id,
        "email": ctx.email,
        "user": ctx.full_name,
        "role": ctx.workspace_role,
        "workspace_id": ctx.workspace_id,
        "brand_access_mode": ctx.brand_access_mode,
        "timezone": ctx.timezone,
        "csrf": ctx.csrf_token,
    }


@router.post("/api/auth/login")
async def email_login(request: Request, payload: LoginIn, response: Response):
    cfg = request.app.state.config
    if cfg.is_demo:
        raise HTTPException(503, "Demo mode has no live authentication")
    auth = request.app.state.auth
    auth.validate_origin(request)
    ip = auth.client_ip(request)
    email_key = payload.email.strip().lower()
    auth.login_limiter.check(ip)
    auth.email_limiter.check(email_key)

    try:
        user = auth.authenticate_email_password(payload.email, payload.password)
    except HTTPException as exc:
        if exc.status_code == 401:
            auth.login_limiter.record_failure(ip)
            auth.email_limiter.record_failure(email_key)
            _audit_auth(request, action="auth_login_failed", ip=ip, meta={"email": email_key})
        raise

    auth.login_limiter.clear(ip)
    auth.email_limiter.clear(email_key)
    ctx = auth.create_session(user, ip_address=ip, user_agent=request.headers.get("user-agent", ""))
    _audit_auth(request, action="auth_login_success", user_id=ctx.user_id, workspace_id=ctx.workspace_id, ip=ip)
    _set_session_cookie(response, ctx.raw_token, cfg.cookie_secure)
    return {
        "authenticated": True,
        "user_id": ctx.user_id,
        "email": ctx.email,
        "user": ctx.full_name,
        "role": ctx.workspace_role,
        "workspace_id": ctx.workspace_id,
        "brand_access_mode": ctx.brand_access_mode,
        "timezone": ctx.timezone,
        "csrf": ctx.csrf_token,
    }


@router.get("/api/auth/me")
async def auth_me(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    return {
        "user_id": ctx.user_id,
        "email": ctx.email,
        "full_name": ctx.full_name,
        "role": ctx.workspace_role,
        "workspace_id": ctx.workspace_id,
        "brand_access_mode": ctx.brand_access_mode,
        "timezone": ctx.timezone,
    }


@router.post("/api/logout")
async def logout(request: Request, response: Response):
    ctx = request.app.state.auth.require_session(request, write=True)
    request.app.state.auth.revoke_session(ctx.session_id)
    _audit_auth(request, action="auth_logout", user_id=ctx.user_id, workspace_id=ctx.workspace_id, ip=request.app.state.auth.client_ip(request))
    response.delete_cookie(
        SESSION_COOKIE,
        path="/",
        secure=request.app.state.config.cookie_secure,
        samesite="strict",
    )
    return {"authenticated": False}
