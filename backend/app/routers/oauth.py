"""Instagram API with Instagram Login OAuth onboarding endpoints."""
from __future__ import annotations

from urllib.parse import urlencode

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import JSONResponse, RedirectResponse

from app.repositories.base import resolve_owned_brand_id
from app.schemas.api import OAuthStartIn
from app.security.auth import OAUTH_BINDING_COOKIE, AuthService

router = APIRouter(prefix="/api/v1/instagram/oauth", tags=["instagram-oauth"])


@router.post("/start")
async def start_instagram_oauth(request: Request, response: Response, payload: OAuthStartIn | None = None):
    ctx = request.app.state.auth.require_session(request, write=True, capability="connect_account")
    body = payload or OAuthStartIn()
    request.app.state.billing.check_quota(ctx.workspace_id, metric="social_accounts", increment=1)
    if body.brand_id:
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            b_id = resolve_owned_brand_id(db, ctx.user_id, body.brand_id, workspace_id=ctx.workspace_id)
            AuthService.assert_brand_permission(db, ctx, b_id, "edit")
    result = request.app.state.oauth.start_oauth(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        brand_id=body.brand_id,
        include_comments_scope=body.include_comments_scope,
    )
    binding_nonce = result.pop("binding_nonce", "")
    if binding_nonce:
        response.set_cookie(
            OAUTH_BINDING_COOKIE,
            binding_nonce,
            httponly=True,
            secure=request.app.state.config.cookie_secure,
            samesite="lax",
            max_age=600,
            path="/api/v1/instagram/oauth/callback",
        )
    return result


@router.get("/callback")
async def instagram_oauth_callback(
    request: Request,
    response: Response,
    code: str = "",
    state: str = "",
    error: str = "",
    error_reason: str = "",
    error_description: str = "",
    format: str = "",
):
    if request.app.state.config.is_demo:
        raise HTTPException(503, "Demo mode has no live OAuth endpoints")

    ctx = request.app.state.auth.get_session(request)
    binding_nonce = request.cookies.get(OAUTH_BINDING_COOKIE, "")
    wants_json = format == "json" or "application/json" in request.headers.get("accept", "")

    if not ctx and not binding_nonce:
        raise HTTPException(401, "Authentication required")

    if error:
        msg = error_description or error_reason or error
        if wants_json:
            raise HTTPException(400, f"Instagram authorization cancelled or denied: {msg}")
        qs = urlencode({"ig_error": msg})
        resp = RedirectResponse(url=f"/?{qs}#settings", status_code=302)
        resp.delete_cookie(OAUTH_BINDING_COOKIE, path="/api/v1/instagram/oauth/callback")
        return resp

    result = await request.app.state.oauth.handle_callback(
        user_id=ctx.user_id if ctx else None,
        binding_nonce=binding_nonce or None,
        code=code,
        state=state,
    )
    response.delete_cookie(OAUTH_BINDING_COOKIE, path="/api/v1/instagram/oauth/callback")
    if wants_json:
        return JSONResponse(result)

    qs = urlencode(
        {
            "ig_status": result["status"],
            "ig_username": result["username"],
            "ig_account_type": result["account_type"],
        }
    )
    resp = RedirectResponse(url=f"/?{qs}#settings", status_code=302)
    resp.delete_cookie(OAUTH_BINDING_COOKIE, path="/api/v1/instagram/oauth/callback")
    return resp
