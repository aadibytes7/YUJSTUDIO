"""Campaigns, operational overview, and brand-aware AI caption/hashtag suggestion endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.models.entities import Campaign, ContentItem, InstagramAccount, MediaAsset, PublishJob
from app.repositories.base import get_owned, list_owned, resolve_owned_brand_id
from app.schemas.api import CampaignCreateIn, CampaignTransitionIn, CaptionSuggestIn
from app.security.auth import AuthService

router = APIRouter(prefix="/api/v1", tags=["campaigns"])


def serialize_campaign(c: Campaign) -> dict:
    return {
        "id": c.id,
        "brand_id": c.brand_id,
        "name": c.name,
        "objective": c.objective,
        "status": c.status,
        "state": c.status,
        "brands": c.brands_json or [],
        "channels": c.channels_json or ["instagram"],
        "version": c.version,
        "created_at": c.created_at.isoformat() if c.created_at else None,
        "updated_at": c.updated_at.isoformat() if c.updated_at else None,
    }


@router.get("/campaigns")
async def list_campaigns(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        rows = list_owned(
            db,
            Campaign,
            ctx.user_id,
            workspace_id=ctx.workspace_id,
            allowed_brand_ids=ctx.allowed_brand_ids,
            brand_access_mode=ctx.brand_access_mode,
        )
        return [serialize_campaign(c) for c in rows]


@router.post("/campaigns", status_code=201)
async def create_campaign(request: Request, payload: CampaignCreateIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        owned_brand_id = resolve_owned_brand_id(db, ctx.user_id, payload.brand_id, workspace_id=ctx.workspace_id)
        if owned_brand_id:
            AuthService.assert_brand_permission(db, ctx, owned_brand_id, "edit")
        camp = Campaign(
            user_id=ctx.user_id,
            workspace_id=ctx.workspace_id,
            brand_id=owned_brand_id,
            name=payload.name.strip(),
            objective=payload.objective,
            status="draft",
            brands_json=payload.brands or ([owned_brand_id] if owned_brand_id else []),
            channels_json=["instagram"],
        )
        db.add(camp)
        db.flush()
        return serialize_campaign(camp)


@router.get("/campaigns/{campaign_id}")
async def get_campaign(request: Request, campaign_id: str):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        camp = get_owned(db, Campaign, campaign_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not camp:
            raise HTTPException(404, "Campaign not found")
        AuthService.assert_brand_permission(db, ctx, camp.brand_id, "view")
        return serialize_campaign(camp)


@router.post("/campaigns/{campaign_id}/transition")
async def transition_campaign(request: Request, campaign_id: str, payload: CampaignTransitionIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        camp = get_owned(db, Campaign, campaign_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not camp:
            raise HTTPException(404, "Campaign not found")
        AuthService.assert_brand_permission(db, ctx, camp.brand_id, "edit")
        camp.status = payload.status
        camp.version += 1
        db.flush()
        return serialize_campaign(camp)


@router.get("/ops/overview")
async def ops_overview(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        kw = dict(
            workspace_id=ctx.workspace_id,
            allowed_brand_ids=ctx.allowed_brand_ids,
            brand_access_mode=ctx.brand_access_mode,
        )
        accounts = list_owned(db, InstagramAccount, ctx.user_id, **kw)
        content_list = list_owned(db, ContentItem, ctx.user_id, **kw)
        jobs = list_owned(db, PublishJob, ctx.user_id, **kw)
        campaigns = list_owned(db, Campaign, ctx.user_id, **kw)
        assets = list_owned(db, MediaAsset, ctx.user_id, **kw)

    connected_count = sum(1 for a in accounts if a.eligible and a.status == "connected")
    drafts = sum(1 for c in content_list if c.status in ("DRAFT", "IN_REVIEW"))
    approved = sum(1 for c in content_list if c.status == "APPROVED")
    published = sum(1 for c in content_list if c.status == "PUBLISHED")
    scheduled_jobs = sum(1 for j in jobs if j.status == "SCHEDULED")
    failed_jobs = sum(1 for j in jobs if j.status in ("FAILED", "UNCERTAIN", "DEAD_LETTER"))

    alerts = []
    if failed_jobs:
        alerts.append({"kind": "publishing_exceptions", "count": failed_jobs, "brand": "Workspace"})
    reauth = sum(1 for a in accounts if a.status in ("reauth_required", "revoked"))
    if reauth:
        alerts.append({"kind": "instagram_reauth_required", "count": reauth, "brand": "Instagram"})

    return {
        "workspace_id": ctx.workspace_id,
        "accounts_connected": connected_count,
        "awaiting_approval": drafts,
        "approved_ready": approved,
        "published": published,
        "scheduled_jobs": scheduled_jobs,
        "failed_jobs": failed_jobs,
        "campaigns": {
            "draft": sum(1 for c in campaigns if c.status == "draft"),
            "active": sum(1 for c in campaigns if c.status == "active"),
            "paused": sum(1 for c in campaigns if c.status == "paused"),
            "completed": sum(1 for c in campaigns if c.status == "completed"),
        },
        "creative_imports": len(assets),
        "alerts": alerts,
        "outbox": {"pending": scheduled_jobs, "failed": failed_jobs},
    }


@router.post("/ai/caption-suggestions")
async def generate_caption_suggestions(request: Request, payload: CaptionSuggestIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    request.app.state.billing.check_quota(ctx.workspace_id, metric="ai_generations_monthly", increment=1)
    brand_ref = payload.brand_id or payload.brand
    if brand_ref:
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            b_id = resolve_owned_brand_id(db, ctx.user_id, brand_ref, workspace_id=ctx.workspace_id)
            if b_id:
                AuthService.assert_brand_permission(db, ctx, b_id, "edit")
    out = await request.app.state.intelligence.generate_captions(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        brand_id_or_name=brand_ref,
        topic=payload.topic,
        content_type=payload.content_type,
        styles=payload.styles or ([payload.tone] if payload.tone else None),
        language=payload.language,
        objective=payload.objective,
        verified_facts=payload.verified_facts,
    )
    request.app.state.billing.record_usage(
        ctx.workspace_id, user_id=ctx.user_id, metric="ai_generations", quantity=1, metadata={"kind": "captions"}
    )
    return out
