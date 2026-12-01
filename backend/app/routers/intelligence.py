"""AI Marketing Intelligence Engine endpoints (Strategy, Captions, Creative Briefs, Scoring, Learning)."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.models.entities import ContentItem, CreativeBrief, EditorialPlan, MarketingStrategy, StrategyRecommendation
from app.repositories.base import get_owned, list_owned, resolve_owned_brand_id
from app.schemas.api import (
    AssistantQueryIn,
    AutomationPolicyUpdateIn,
    AutomationRunIn,
    CaptionSuggestIn,
    CompetitorBenchmarkIn,
    ContentPlanGenerateIn,
    ContentQualityScoreIn,
    CreativeBriefGenerateIn,
    EditorialPlanPatchIn,
    RecommendationActionIn,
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
        "strategy_spec": s.strategy_spec_json or {},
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
        "creative_spec": b.creative_spec_json or {},
        "generation_source": b.generation_source,
        "created_at": b.created_at.isoformat() if b.created_at else None,
    }


@router.post("/strategy", status_code=201)
async def create_strategy(request: Request, payload: StrategyGenerateIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    request.app.state.auth.ai_limiter.consume(ctx.user_id)
    request.app.state.billing.check_quota(ctx.workspace_id, metric="ai_generations_monthly", increment=1)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        b_id = resolve_owned_brand_id(db, ctx.user_id, payload.brand_id, workspace_id=ctx.workspace_id)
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
        platforms=payload.platforms,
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
    request.app.state.auth.ai_limiter.consume(ctx.user_id)
    request.app.state.billing.check_quota(ctx.workspace_id, metric="ai_generations_monthly", increment=1)
    brand_ref = payload.brand_id or payload.brand
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        b_id = resolve_owned_brand_id(db, ctx.user_id, brand_ref, workspace_id=ctx.workspace_id) if brand_ref else None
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
    request.app.state.auth.ai_limiter.consume(ctx.user_id)
    request.app.state.billing.check_quota(ctx.workspace_id, metric="ai_generations_monthly", increment=1)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        b_id = resolve_owned_brand_id(db, ctx.user_id, payload.brand_id, workspace_id=ctx.workspace_id)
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
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        target_brand_id = None
        if payload.content_id:
            item = get_owned(db, ContentItem, payload.content_id, ctx.user_id, workspace_id=ctx.workspace_id)
            if not item:
                raise HTTPException(404, "Content not found")
            target_brand_id = item.brand_id
        elif payload.brand_id:
            target_brand_id = resolve_owned_brand_id(db, ctx.user_id, payload.brand_id, workspace_id=ctx.workspace_id)
        AuthService.assert_brand_permission(db, ctx, target_brand_id, "view")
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


@router.post("/strategies/{strategy_id}/approve")
async def approve_strategy(request: Request, strategy_id: str):
    ctx = request.app.state.auth.require_session(request, write=True, capability="approve_reject")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        strat = get_owned(db, MarketingStrategy, strategy_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not strat:
            raise HTTPException(404, "Strategy not found")
        AuthService.assert_brand_permission(db, ctx, strat.brand_id, "approve")
    return request.app.state.intelligence_auto.approve_strategy(
        user_id=ctx.user_id,
        actor_role=ctx.workspace_role,
        workspace_id=ctx.workspace_id,
        strategy_id=strategy_id,
    )


@router.post("/plans/generate", status_code=201)
async def generate_content_plan(request: Request, payload: ContentPlanGenerateIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    request.app.state.auth.ai_limiter.consume(ctx.user_id)
    request.app.state.billing.check_quota(ctx.workspace_id, metric="ai_generations_monthly", increment=1)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        b_id = resolve_owned_brand_id(db, ctx.user_id, payload.brand_id, workspace_id=ctx.workspace_id)
        AuthService.assert_brand_permission(db, ctx, b_id, "edit")
    plan = await request.app.state.intelligence_auto.generate_content_plan(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        brand_id=payload.brand_id,
        campaign_id=payload.campaign_id,
        strategy_id=payload.strategy_id,
        horizon=payload.horizon,
        start_date_str=payload.start_date,
        platforms=payload.platforms,
        objective=payload.objective,
        count=payload.count,
    )
    request.app.state.billing.record_usage(
        ctx.workspace_id, user_id=ctx.user_id, metric="ai_generations", quantity=1, metadata={"kind": "content_plan"}
    )
    return plan


@router.patch("/plans/{plan_id}")
async def update_content_plan(request: Request, plan_id: str, payload: EditorialPlanPatchIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        plan = get_owned(db, EditorialPlan, plan_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not plan:
            raise HTTPException(404, "Content plan not found")
        AuthService.assert_brand_permission(db, ctx, plan.brand_id, "edit")
    return request.app.state.intelligence_auto.update_editorial_plan(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, plan_id=plan_id, slots=payload.slots
    )


@router.post("/plans/{plan_id}/approve")
async def approve_content_plan(request: Request, plan_id: str):
    ctx = request.app.state.auth.require_session(request, write=True, capability="approve_reject")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        plan = get_owned(db, EditorialPlan, plan_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not plan:
            raise HTTPException(404, "Content plan not found")
        AuthService.assert_brand_permission(db, ctx, plan.brand_id, "approve")
    return request.app.state.intelligence_auto.approve_editorial_plan(
        user_id=ctx.user_id, actor_role=ctx.workspace_role, workspace_id=ctx.workspace_id, plan_id=plan_id
    )


@router.post("/competitors", status_code=201)
async def add_competitor(request: Request, payload: CompetitorBenchmarkIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        b_id = resolve_owned_brand_id(db, ctx.user_id, payload.brand_id, workspace_id=ctx.workspace_id)
        AuthService.assert_brand_permission(db, ctx, b_id, "edit")
    return request.app.state.intelligence_auto.add_competitor_benchmark(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        brand_id=payload.brand_id,
        competitor_name=payload.competitor_name,
        platform=payload.platform,
        handle=payload.handle,
        follower_count=payload.follower_count,
        posting_frequency_per_week=payload.posting_frequency_per_week,
        avg_engagement_rate=payload.avg_engagement_rate,
        content_themes=payload.content_themes,
        top_formats=payload.top_formats,
        trending_hashtags=payload.trending_hashtags,
        notes=payload.notes,
    )


@router.get("/competitors")
async def get_competitors(request: Request, brand_id: str):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        b_id = resolve_owned_brand_id(db, ctx.user_id, brand_id, workspace_id=ctx.workspace_id)
        AuthService.assert_brand_permission(db, ctx, b_id, "view")
    return request.app.state.intelligence_auto.get_competitor_intelligence(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, brand_id=brand_id
    )


@router.post("/recommendations/generate", status_code=201)
async def generate_recommendations(request: Request, brand_id: str):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        b_id = resolve_owned_brand_id(db, ctx.user_id, brand_id, workspace_id=ctx.workspace_id)
        AuthService.assert_brand_permission(db, ctx, b_id, "view")
    return request.app.state.intelligence_auto.generate_recommendations(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, brand_id=brand_id
    )


@router.get("/recommendations")
async def list_recommendations(request: Request, brand_id: str | None = None):
    ctx = request.app.state.auth.require_session(request, write=False)
    if brand_id:
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            b_id = resolve_owned_brand_id(db, ctx.user_id, brand_id, workspace_id=ctx.workspace_id)
            AuthService.assert_brand_permission(db, ctx, b_id, "view")
    return request.app.state.intelligence_auto.list_recommendations(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, brand_id=brand_id
    )


@router.post("/recommendations/{rec_id}/action")
async def act_on_recommendation(request: Request, rec_id: str, payload: RecommendationActionIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        rec = get_owned(db, StrategyRecommendation, rec_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not rec:
            raise HTTPException(404, "Recommendation not found")
        AuthService.assert_brand_permission(db, ctx, rec.brand_id, "edit")
    return request.app.state.intelligence_auto.act_on_recommendation(
        user_id=ctx.user_id,
        actor_role=ctx.workspace_role,
        workspace_id=ctx.workspace_id,
        rec_id=rec_id,
        action=payload.action,
        note=payload.note,
    )


@router.put("/automation/{brand_id}")
async def update_automation_policy(request: Request, brand_id: str, payload: AutomationPolicyUpdateIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="approve_reject")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        b_id = resolve_owned_brand_id(db, ctx.user_id, brand_id, workspace_id=ctx.workspace_id)
        AuthService.assert_brand_permission(db, ctx, b_id, "edit")
    return request.app.state.intelligence_auto.update_automation_policy(
        user_id=ctx.user_id,
        actor_role=ctx.workspace_role,
        workspace_id=ctx.workspace_id,
        brand_id=brand_id,
        automation_level=payload.automation_level,
        min_quality_score=payload.min_quality_score,
        allowed_platforms=payload.allowed_platforms,
        daily_post_cap=payload.daily_post_cap,
        require_human_strategy_approval=payload.require_human_strategy_approval,
    )


@router.post("/automation/run")
async def run_approved_automation(request: Request, payload: AutomationRunIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="schedule_publish")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        b_id = resolve_owned_brand_id(db, ctx.user_id, payload.brand_id, workspace_id=ctx.workspace_id)
        AuthService.assert_brand_permission(db, ctx, b_id, "publish")
    return await request.app.state.intelligence_auto.run_approved_automation(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        brand_id=payload.brand_id,
        account_ids=payload.account_ids,
        start_at=payload.start_at,
    )


@router.post("/assistant")
async def query_ai_assistant(request: Request, payload: AssistantQueryIn):
    ctx = request.app.state.auth.require_session(request, write=True)
    request.app.state.auth.ai_limiter.consume(ctx.user_id)
    request.app.state.billing.check_quota(ctx.workspace_id, metric="ai_generations_monthly", increment=1)
    if payload.brand_id:
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            b_id = resolve_owned_brand_id(db, ctx.user_id, payload.brand_id, workspace_id=ctx.workspace_id)
            AuthService.assert_brand_permission(db, ctx, b_id, "view")
    out = await request.app.state.intelligence_auto.run_assistant(
        user_id=ctx.user_id,
        actor_role=ctx.workspace_role,
        workspace_id=ctx.workspace_id,
        prompt=payload.prompt,
        brand_id=payload.brand_id,
        campaign_id=payload.campaign_id,
        execute_action=payload.execute_action,
        allowed_brand_ids=ctx.allowed_brand_ids,
        brand_access_mode=ctx.brand_access_mode,
    )
    request.app.state.billing.record_usage(
        ctx.workspace_id,
        user_id=ctx.user_id,
        metric="ai_generations",
        quantity=1,
        metadata={"kind": "assistant", "estimated_tokens": out.get("estimated_tokens", 0)},
    )
    return out


@router.get("/dashboard")
async def intelligence_dashboard(request: Request, brand_id: str):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        b_id = resolve_owned_brand_id(db, ctx.user_id, brand_id, workspace_id=ctx.workspace_id)
        AuthService.assert_brand_permission(db, ctx, b_id, "view")
    return request.app.state.intelligence_auto.get_dashboard(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, brand_id=brand_id
    )
