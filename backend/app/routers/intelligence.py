"""AI Marketing Intelligence Engine endpoints (Strategy, Captions, Creative Briefs, Scoring, Learning)."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.models.entities import CreativeBrief, MarketingStrategy
from app.repositories.base import list_owned, resolve_owned_brand_id
from app.schemas.api import (
    CaptionSuggestIn,
    ContentQualityScoreIn,
    CreativeBriefGenerateIn,
    StrategyGenerateIn,
)
from app.security.auth import AuthService

router = APIRouter(prefix="/api/v1/intelligence", tags=["marketing-intelligence"])


def _serialize_strategy(s: MarketingStrategy) -> dict:
    return {
        "id": s.id,
        "brand_id": s.brand_id,
        "campaign_id": s.campaign_id,
        "editorial_plan_id": s.editorial_plan_id,
        "horizon": s.horizon,
        "title": s.title,
        "start_date": s.start_date,
        "objective": s.objective,
        "pillars": s.pillars_json or [],
        "campaign_themes": s.themes_json or [],
        "items": s.weekly_items_json or [],
        "learning_context": s.learning_context_json or {},
        "generation_source": s.generation_source,
        "status": s.status,
        "created_at": s.created_at.isoformat() if s.created_at else None,
    }


def _serialize_brief(b: CreativeBrief) -> dict:
    return {
        "id": b.id,
        "brand_id": b.brand_id,
        "campaign_id": b.campaign_id,
        "content_id": b.content_id,
        "format_type": b.format_type,
        "topic": b.topic,
        "caption_style": b.caption_style,
        "language": b.language,
        "concept": b.concept,
        "hook": b.hook,
        "visual_direction": b.visual_direction,
        "scene_breakdown": b.scenes_json or [],
        "on_screen_text": b.on_screen_text_json or [],
        "caption": b.caption,
        "hashtags": b.hashtags_json or [],
        "cta": b.cta,
        "cover_design_guidance": b.cover_design_guidance,
        "brand_consistency_notes": b.brand_consistency_notes,
        "generation_source": b.generation_source,
        "created_at": b.created_at.isoformat() if b.created_at else None,
    }


@router.post("/strategy", status_code=201)
async def create_strategy(request: Request, payload: StrategyGenerateIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    request.app.state.billing.check_quota(ctx.workspace_id, metric="ai_generations_monthly", increment=1)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        b_id = resolve_owned_brand_id(db, ctx.user_id, payload.brand_id, workspace_id=ctx.workspace_id)
        if b_id:
            AuthService.assert_brand_permission(db, ctx, b_id, "edit")
    out = await request.app.state.intelligence.generate_strategy(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        brand_id=payload.brand_id,
        campaign_id=payload.campaign_id,
        horizon=payload.horizon,
        objective=payload.objective,
        focus_topic=payload.focus_topic,
        start_date_str=payload.start_date,
        count=payload.count,
        sync_to_plan=payload.sync_to_plan,
    )
    request.app.state.billing.record_usage(
        ctx.workspace_id, user_id=ctx.user_id, metric="ai_generations", quantity=1, metadata={"kind": "strategy"}
    )
    return out


@router.get("/strategies")
async def list_strategies(request: Request, brand_id: str | None = None):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        rows = list_owned(
            db,
            MarketingStrategy,
            ctx.user_id,
            workspace_id=ctx.workspace_id,
            allowed_brand_ids=ctx.allowed_brand_ids,
            brand_access_mode=ctx.brand_access_mode,
            limit=50,
        )
        if brand_id:
            resolved = resolve_owned_brand_id(db, ctx.user_id, brand_id, workspace_id=ctx.workspace_id)
            if not resolved:
                raise HTTPException(404, "Brand not found")
            AuthService.assert_brand_permission(db, ctx, resolved, "view")
            rows = [r for r in rows if r.brand_id == resolved]
        return [_serialize_strategy(r) for r in rows]


@router.post("/captions")
async def generate_captions(request: Request, payload: CaptionSuggestIn):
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
        styles=payload.styles or None,
        language=payload.language,
        objective=payload.objective,
        verified_facts=payload.verified_facts,
    )
    request.app.state.billing.record_usage(
        ctx.workspace_id, user_id=ctx.user_id, metric="ai_generations", quantity=1, metadata={"kind": "captions"}
    )
    return out


@router.post("/brief", status_code=201)
async def create_creative_brief(request: Request, payload: CreativeBriefGenerateIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    request.app.state.billing.check_quota(ctx.workspace_id, metric="ai_generations_monthly", increment=1)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        b_id = resolve_owned_brand_id(db, ctx.user_id, payload.brand_id, workspace_id=ctx.workspace_id)
        if b_id:
            AuthService.assert_brand_permission(db, ctx, b_id, "edit")
    out = await request.app.state.intelligence.generate_creative_brief(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        brand_id=payload.brand_id,
        campaign_id=payload.campaign_id,
        format_type=payload.format_type,
        topic=payload.topic,
        caption_style=payload.caption_style,
        language=payload.language,
        marketing_objective=payload.marketing_objective,
        content_pillar=payload.content_pillar,
        verified_facts=payload.verified_facts,
        save_as_draft=payload.save_as_draft,
        media_asset_id=payload.media_asset_id,
        carousel_asset_ids=payload.carousel_asset_ids,
        cover_asset_id=payload.cover_asset_id,
    )
    request.app.state.billing.record_usage(
        ctx.workspace_id, user_id=ctx.user_id, metric="ai_generations", quantity=1, metadata={"kind": "creative_brief"}
    )
    return out


@router.get("/briefs")
async def list_creative_briefs(request: Request, brand_id: str | None = None):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        rows = list_owned(
            db,
            CreativeBrief,
            ctx.user_id,
            workspace_id=ctx.workspace_id,
            allowed_brand_ids=ctx.allowed_brand_ids,
            brand_access_mode=ctx.brand_access_mode,
            limit=50,
        )
        if brand_id:
            resolved = resolve_owned_brand_id(db, ctx.user_id, brand_id, workspace_id=ctx.workspace_id)
            if not resolved:
                raise HTTPException(404, "Brand not found")
            AuthService.assert_brand_permission(db, ctx, resolved, "view")
            rows = [r for r in rows if r.brand_id == resolved]
        return [_serialize_brief(r) for r in rows]


@router.post("/score")
async def score_content(request: Request, payload: ContentQualityScoreIn):
    ctx = request.app.state.auth.require_session(request, write=True, min_role="EDITOR")
    return request.app.state.intelligence.score_content(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        content_id=payload.content_id,
        brand_id=payload.brand_id,
        content_type=payload.content_type,
        caption=payload.caption,
        hashtags=payload.hashtags,
        creative_brief=payload.creative_brief,
        verified_facts=payload.verified_facts,
    )


@router.get("/learning")
async def get_learning_insights(request: Request, brand_id: str | None = None, days: int = 90):
    ctx = request.app.state.auth.require_session(request, write=False)
    return request.app.state.intelligence.compute_learning_summary(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        brand_id=brand_id,
        days=max(7, min(365, days)),
        allowed_brand_ids=ctx.allowed_brand_ids,
        brand_access_mode=ctx.brand_access_mode,
    )
