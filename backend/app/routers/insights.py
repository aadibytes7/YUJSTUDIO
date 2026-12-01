"""Instagram Insights sync and analytics endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import PlainTextResponse

from app.models.entities import InstagramAccount
from app.repositories.base import get_owned
from app.security.auth import AuthService

router = APIRouter(prefix="/api/v1/insights", tags=["insights"])


@router.post("/sync/account/{account_id}")
async def sync_account_insights(request: Request, account_id: str):
    ctx = request.app.state.auth.require_session(request, write=True, capability="sync_insights")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        acc = get_owned(db, InstagramAccount, account_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not acc:
            raise HTTPException(404, "Instagram account not found")
        AuthService.assert_brand_permission(db, ctx, acc.brand_id, "view")
    return await request.app.state.insights.sync_account_insights(
        user_id=ctx.user_id, account_id=account_id, workspace_id=ctx.workspace_id
    )


@router.post("/sync/media/{account_id}/{remote_media_id}")
async def sync_media_insights(request: Request, account_id: str, remote_media_id: str, content_id: str | None = None):
    ctx = request.app.state.auth.require_session(request, write=True, capability="sync_insights")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        acc = get_owned(db, InstagramAccount, account_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not acc:
            raise HTTPException(404, "Instagram account not found")
        AuthService.assert_brand_permission(db, ctx, acc.brand_id, "view")
    return await request.app.state.insights.sync_media_insights(
        user_id=ctx.user_id,
        account_id=account_id,
        remote_media_id=remote_media_id,
        content_id=content_id,
        workspace_id=ctx.workspace_id,
    )


@router.get("/overview")
async def insights_overview(
    request: Request,
    days: int = 30,
    brand_id: str | None = None,
    platform: str | None = None,
    account_id: str | None = None,
    campaign_id: str | None = None,
):
    ctx = request.app.state.auth.require_session(request, write=False)
    max_days = 90
    if ctx.workspace_id:
        usage = request.app.state.billing.get_workspace_usage(ctx.workspace_id)
        max_days = int(usage["limits"].get("analytics_history_days") or 30)
    eff_days = max(1, min(days, max_days))
    data = request.app.state.insights.get_overview(
        user_id=ctx.user_id,
        days=eff_days,
        workspace_id=ctx.workspace_id,
        allowed_brand_ids=ctx.allowed_brand_ids,
        brand_access_mode=ctx.brand_access_mode,
        brand_id=brand_id,
        platform=platform,
        account_id=account_id,
        campaign_id=campaign_id,
    )
    data["retention_days_limit"] = max_days
    return data


@router.get("/export.csv")
async def insights_export_csv(
    request: Request,
    days: int = 30,
    brand_id: str | None = None,
    platform: str | None = None,
    account_id: str | None = None,
    campaign_id: str | None = None,
):
    ctx = request.app.state.auth.require_session(request, write=False)
    csv_body = request.app.state.insights.export_csv(
        user_id=ctx.user_id,
        days=max(1, min(days, 90)),
        workspace_id=ctx.workspace_id,
        allowed_brand_ids=ctx.allowed_brand_ids,
        brand_access_mode=ctx.brand_access_mode,
        brand_id=brand_id,
        platform=platform,
        account_id=account_id,
        campaign_id=campaign_id,
    )
    return PlainTextResponse(
        csv_body,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="yuj-analytics-report.csv"'},
    )
