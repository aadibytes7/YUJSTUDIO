"""Instagram Insights sync and analytics endpoints."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from app.models.entities import CompetitorBenchmark, InstagramAccount
from app.repositories.base import get_owned, list_owned, resolve_owned_brand_id
from app.security.auth import AuthService
from app.services.native_publish import NativePublishError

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


class YouTubeReplyIn(BaseModel):
    text: str


class YouTubeSuggestReplyIn(BaseModel):
    comment_text: str
    video_title: str = ""


class YouTubeOutlierScanIn(BaseModel):
    handle: str
    brand_id: str | None = None
    account_id: str | None = None
    max_videos: int = 30


def _require_youtube_token(request: Request, account_id: str, *, write: bool = False, capability: str | None = None) -> tuple[object, str]:
    ctx = request.app.state.auth.require_session(request, write=write, capability=capability)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        acc = get_owned(db, InstagramAccount, account_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not acc or (acc.platform or "").lower() != "youtube":
            raise HTTPException(404, "YouTube account not found")
        AuthService.assert_brand_permission(db, ctx, acc.brand_id, "publish" if write else "view")
        token = request.app.state.social_oauth.get_decrypted_token(acc)
    return ctx, token


@router.get("/youtube/{account_id}/{video_id}/analytics")
async def youtube_video_analytics(
    request: Request,
    account_id: str,
    video_id: str,
    since: str | None = None,
    until: str | None = None,
):
    _, token = _require_youtube_token(request, account_id, write=False)
    since_date = since or (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%d")
    try:
        return await request.app.state.social_insights.get_youtube_video_analytics(token, video_id, since_date, until_date=until)
    except NativePublishError as exc:
        raise HTTPException(400, exc.message) from exc


@router.get("/youtube/{account_id}/{video_id}/comments")
async def youtube_video_comments(request: Request, account_id: str, video_id: str, max_results: int = 50):
    _, token = _require_youtube_token(request, account_id, write=False)
    try:
        return {"items": await request.app.state.social_insights.get_youtube_comments(token, video_id, max_results=max_results)}
    except NativePublishError as exc:
        raise HTTPException(400, exc.message) from exc


@router.post("/youtube/{account_id}/comments/{parent_id}/reply")
async def youtube_comment_reply(request: Request, account_id: str, parent_id: str, payload: YouTubeReplyIn):
    _, token = _require_youtube_token(request, account_id, write=True, capability="schedule_publish")
    try:
        return await request.app.state.social_insights.post_youtube_comment_reply(token, parent_id, payload.text)
    except NativePublishError as exc:
        raise HTTPException(400, exc.message) from exc


@router.post("/youtube/{account_id}/{video_id}/suggest-reply")
async def youtube_suggest_reply(request: Request, account_id: str, video_id: str, payload: YouTubeSuggestReplyIn):
    _require_youtube_token(request, account_id, write=False)
    comment = (payload.comment_text or "").strip()
    if not comment:
        raise HTTPException(400, "comment_text is required")
    schema = {
        "type": "object",
        "properties": {"suggested_reply": {"type": "string"}},
        "required": ["suggested_reply"],
    }
    res = await request.app.state.intelligence._call_gemini_structured(
        system_instruction="You are a concise, warm, helpful brand community manager replying to a YouTube comment. Keep replies under 220 characters.",
        user_prompt=f"Video: {payload.video_title or video_id}\nComment: {comment}\nDraft a helpful, friendly reply.",
        schema=schema,
    )
    suggested = (res or {}).get("suggested_reply") or "Thanks for watching and sharing your thoughts! Let us know if you'd like us to cover more on this topic."
    return {"video_id": video_id, "suggested_reply": suggested, "source": "gemini" if res else "template_fallback"}


@router.post("/youtube/competitor-outliers")
async def youtube_competitor_outliers(request: Request, payload: YouTubeOutlierScanIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    token: str | None = None
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        if payload.account_id:
            acc = get_owned(db, InstagramAccount, payload.account_id, ctx.user_id, workspace_id=ctx.workspace_id)
            if acc and (acc.platform or "").lower() == "youtube":
                token = request.app.state.social_oauth.get_decrypted_token(acc)
        elif not request.app.state.config.youtube_api_key:
            yt_accs = [
                a for a in list_owned(db, InstagramAccount, ctx.user_id, workspace_id=ctx.workspace_id)
                if (a.platform or "").lower() == "youtube" and a.status == "connected"
            ]
            if yt_accs:
                token = request.app.state.social_oauth.get_decrypted_token(yt_accs[0])
    try:
        result = await request.app.state.social_insights.get_youtube_channel_outliers(
            payload.handle, access_token=token, max_videos=payload.max_videos
        )
    except NativePublishError as exc:
        raise HTTPException(400, exc.message) from exc

    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        resolved_brand = resolve_owned_brand_id(db, ctx.user_id, payload.brand_id, workspace_id=ctx.workspace_id)
        db.add(
            CompetitorBenchmark(
                user_id=ctx.user_id,
                workspace_id=ctx.workspace_id,
                brand_id=resolved_brand,
                platform="youtube",
                competitor_name=result["channel"].get("title") or result["channel"]["handle"],
                source_type="youtube_outlier_scan",
                content_themes_json=result.get("hooks", []),
                metrics_json={"median_views": result.get("median_views", 0), "outliers_count": len(result.get("outliers", []))},
            )
        )
    return result
