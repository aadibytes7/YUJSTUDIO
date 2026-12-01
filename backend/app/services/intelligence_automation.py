"""Master Prompt 03: Strategy approval, AI Content Planner, Competitor Intel, Self-Improving Feedback Loop, Assistant & Automation Controls."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

import httpx
from fastapi import HTTPException

from app.config.settings import Config
from app.db.session import DatabaseManager
from app.models.entities import (
    AssistantInteraction,
    AuditLog,
    Brand,
    BrandProfile,
    CompetitorBenchmark,
    ContentItem,
    ContentQualityScore,
    EditorialPlan,
    MarketingStrategy,
    PublishJob,
    StrategyRecommendation,
)
from app.repositories.base import get_owned, list_owned, resolve_owned_brand_id
from app.security.auth import ROLE_CAPABILITIES, normalize_role
from app.services.marketing_intelligence import CAUSAL_DISCLAIMER, MarketingIntelligenceService
from app.services.scheduling_service import SchedulingService

PLAN_CATEGORIES = ("educational", "promotional", "engagement", "storytelling")


class IntelligenceAutomationService:
    def __init__(
        self,
        config: Config,
        db: DatabaseManager,
        intel: MarketingIntelligenceService,
        scheduler: SchedulingService,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.config = config
        self.db = db
        self.intel = intel
        self.scheduler = scheduler
        self.transport = transport

    # ------------------------------------------------------------------
    # PHASE 2 & 3: Strategy Approval & Content Plan Lifecycle
    # ------------------------------------------------------------------
    def approve_strategy(
        self, *, user_id: str, actor_role: str, workspace_id: str | None, strategy_id: str
    ) -> dict[str, Any]:
        norm = normalize_role(actor_role)
        if "approve_reject" not in ROLE_CAPABILITIES.get(norm, set()):
            raise HTTPException(403, "Only APPROVER, ADMIN, or OWNER roles can approve strategies")
        now = datetime.now(timezone.utc)
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            strat = get_owned(db, MarketingStrategy, strategy_id, user_id, workspace_id=workspace_id)
            if not strat:
                raise HTTPException(404, "Strategy not found")
            strat.status = "approved"
            strat.approved_by_user_id = user_id
            strat.approved_at = now
            db.add(
                AuditLog(
                    user_id=user_id,
                    workspace_id=strat.workspace_id or workspace_id,
                    action="ai_strategy_approved",
                    resource_type="marketing_strategy",
                    resource_id=strat.id,
                    metadata_json={"brand_id": strat.brand_id},
                )
            )
            db.flush()
            return {
                "id": strat.id,
                "brand_id": strat.brand_id,
                "status": strat.status,
                "approved_by_user_id": strat.approved_by_user_id,
                "approved_at": strat.approved_at.isoformat() if strat.approved_at else None,
            }

    async def generate_content_plan(
        self,
        *,
        user_id: str,
        workspace_id: str | None,
        brand_id: str,
        campaign_id: str | None = None,
        strategy_id: str | None = None,
        horizon: str = "weekly",
        start_date_str: str | None = None,
        platforms: list[str] | None = None,
        objective: str | None = None,
        count: int | None = None,
    ) -> dict[str, Any]:
        slot_count = count or (1 if horizon == "daily" else (12 if horizon == "monthly" else 5))
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            brand_ctx = self.intel._load_isolated_brand_context(db, user_id, brand_id, workspace_id=workspace_id)
            if strategy_id:
                strat = get_owned(db, MarketingStrategy, strategy_id, user_id, workspace_id=workspace_id)
                if strat:
                    objective = objective or strat.objective
        learning = self.intel.compute_learning_summary(user_id=user_id, workspace_id=workspace_id, brand_id=brand_ctx["id"])
        start_str = start_date_str or (datetime.now(timezone.utc).date() + timedelta(days=1)).isoformat()
        start_dt = date.fromisoformat(start_str)
        target_platforms = [p.lower() for p in (platforms or ["instagram"]) if p.lower() in ("instagram", "facebook", "linkedin", "youtube")] or ["instagram"]
        pillars = brand_ctx["content_pillars"]
        step_days = 2 if horizon == "monthly" else 1
        top_fmts = [f["format"] for f in learning.get("best_formats", []) if f.get("format")] or ["image", "carousel", "reel", "story"]

        slots: list[dict[str, Any]] = []
        for idx in range(slot_count):
            cat = PLAN_CATEGORIES[idx % len(PLAN_CATEGORIES)]
            plat = target_platforms[idx % len(target_platforms)]
            fmt = "short_form_video" if plat == "youtube" else ("text" if plat == "linkedin" and idx % 2 == 0 else top_fmts[idx % len(top_fmts)])
            pillar = pillars[idx % len(pillars)]
            day_dt = start_dt + timedelta(days=idx * step_days)
            slots.append({
                "id": f"slot_{idx}_{brand_ctx['slug'][:6]}_{datetime.now(timezone.utc).strftime('%H%M%S')}",
                "brand": brand_ctx["id"],
                "campaign_id": campaign_id,
                "platform": plat,
                "category": cat,
                "pillar": pillar,
                "recommended_format": fmt,
                "topic": f"[{cat.title()}] {pillar} spotlight for {brand_ctx['name']}",
                "marketing_objective": objective or "awareness",
                "scheduled_at": f"{day_dt.isoformat()}T11:00:00+00:00",
                "state": "proposed",
                "evidence": f"Confidence={learning['confidence_level']} · Pillar={pillar}",
                "position": idx,
            })

        with self.db.session(user_id, workspace_id=workspace_id) as db:
            plan = EditorialPlan(
                user_id=user_id,
                workspace_id=workspace_id,
                brand_id=brand_ctx["id"],
                campaign_id=campaign_id,
                strategy_id=strategy_id,
                start_date=start_str,
                timezone=brand_ctx["timezone"],
                slots_json=slots,
                status="draft",
            )
            db.add(plan)
            db.flush()
            return {
                "id": plan.id,
                "brand_id": plan.brand_id,
                "campaign_id": plan.campaign_id,
                "strategy_id": plan.strategy_id,
                "start_date": plan.start_date,
                "timezone": plan.timezone,
                "status": plan.status or "draft",
                "slots": plan.slots_json,
                "created_at": plan.created_at.isoformat() if plan.created_at else None,
            }

    def update_editorial_plan(self, *, user_id: str, workspace_id: str | None, plan_id: str, slots: list[dict]) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            plan = get_owned(db, EditorialPlan, plan_id, user_id, workspace_id=workspace_id)
            if not plan:
                raise HTTPException(404, "Editorial plan not found")
            plan.slots_json = slots
            plan.status = "draft"
            plan.approved_by_user_id = None
            plan.approved_at = None
            db.flush()
            return {"id": plan.id, "status": plan.status, "slots": plan.slots_json}

    def approve_editorial_plan(self, *, user_id: str, actor_role: str, workspace_id: str | None, plan_id: str) -> dict[str, Any]:
        norm = normalize_role(actor_role)
        if "approve_reject" not in ROLE_CAPABILITIES.get(norm, set()):
            raise HTTPException(403, "Only APPROVER, ADMIN, or OWNER roles can approve content plans")
        now = datetime.now(timezone.utc)
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            plan = get_owned(db, EditorialPlan, plan_id, user_id, workspace_id=workspace_id)
            if not plan:
                raise HTTPException(404, "Editorial plan not found")
            plan.status = "approved"
            plan.approved_by_user_id = user_id
            plan.approved_at = now
            db.flush()
            return {"id": plan.id, "status": plan.status, "approved_at": now.isoformat()}

    # ------------------------------------------------------------------
    # PHASE 7: Competitor & Market Intelligence (Approved Public Data Only)
    # ------------------------------------------------------------------
    def add_competitor_benchmark(
        self,
        *,
        user_id: str,
        workspace_id: str | None,
        brand_id: str,
        competitor_name: str,
        platform: str = "instagram",
        handle: str = "",
        follower_count: int | None = None,
        posting_frequency_per_week: float | None = None,
        avg_engagement_rate: float | None = None,
        content_themes: list[str] | None = None,
        top_formats: list[str] | None = None,
        trending_hashtags: list[str] | None = None,
        notes: str = "",
    ) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            resolved = resolve_owned_brand_id(db, user_id, brand_id, workspace_id=workspace_id)
            brand = get_owned(db, Brand, resolved, user_id, workspace_id=workspace_id) if resolved else None
            if not brand:
                raise HTTPException(404, "Brand not found")
            rec = CompetitorBenchmark(
                user_id=user_id,
                workspace_id=workspace_id or brand.workspace_id,
                brand_id=brand.id,
                competitor_name=competitor_name.strip(),
                platform=(platform or "instagram").lower(),
                handle=handle.strip()[:120],
                source_type="operator_observed",
                follower_count=follower_count,
                posting_frequency_per_week=posting_frequency_per_week,
                avg_engagement_rate=avg_engagement_rate,
                content_themes_json=[t.strip() for t in (content_themes or []) if t.strip()][:20],
                top_formats_json=[f.strip() for f in (top_formats or []) if f.strip()][:10],
                trending_hashtags_json=[h.strip() for h in (trending_hashtags or []) if h.strip()][:25],
                notes=notes.strip()[:2000],
            )
            db.add(rec)
            db.flush()
            return self._serialize_competitor(rec)

    @staticmethod
    def _serialize_competitor(c: CompetitorBenchmark) -> dict[str, Any]:
        return {
            "id": c.id,
            "brand_id": c.brand_id,
            "competitor_name": c.competitor_name,
            "platform": c.platform,
            "handle": c.handle,
            "source_type": c.source_type,
            "follower_count": c.follower_count,
            "posting_frequency_per_week": c.posting_frequency_per_week,
            "avg_engagement_rate": c.avg_engagement_rate,
            "content_themes": c.content_themes_json or [],
            "top_formats": c.top_formats_json or [],
            "trending_hashtags": c.trending_hashtags_json or [],
            "notes": c.notes,
            "collected_at": c.collected_at.isoformat() if c.collected_at else None,
        }

    def get_competitor_intelligence(
        self,
        *,
        user_id: str,
        workspace_id: str | None,
        brand_id: str,
    ) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            brand_ctx = self.intel._load_isolated_brand_context(db, user_id, brand_id, workspace_id=workspace_id)
            rows = (
                db.query(CompetitorBenchmark)
                .filter(CompetitorBenchmark.brand_id == brand_ctx["id"])
                .order_by(CompetitorBenchmark.created_at.desc())
                .limit(25)
                .all()
            )
            benchmarks = [self._serialize_competitor(r) for r in rows]

        brand_pillars_lower = {p.lower() for p in brand_ctx["content_pillars"]}
        competitor_themes = []
        competitor_hashtags = []
        for b in benchmarks:
            competitor_themes.extend(b["content_themes"])
            competitor_hashtags.extend(b["trending_hashtags"])
        gaps = [t for t in dict.fromkeys(competitor_themes) if t.lower() not in brand_pillars_lower]

        opportunities = [
            {
                "topic": g,
                "reason": f"Covered in observed competitor benchmarks for {brand_ctx['industry']} without overlap in current brand pillars.",
                "suggested_format": "carousel",
            }
            for g in gaps[:4]
        ]
        if not opportunities:
            opportunities = [
                {
                    "topic": f"{brand_ctx['content_pillars'][0]} Deep Dive",
                    "reason": "Differentiate via transparent proof points instead of generic category messaging.",
                    "suggested_format": "reel",
                }
            ]

        return {
            "brand_id": brand_ctx["id"],
            "brand_name": brand_ctx["name"],
            "benchmarks": benchmarks,
            "data_policy": "Only official public APIs or operator-verified public observations are stored; zero unauthorized scraping.",
            "market_positioning_insights": [
                f"Brand positioning leverages voice '{brand_ctx['brand_voice']}' across {len(brand_ctx['content_pillars'])} pillars.",
                f"Tracking {len(benchmarks)} competitor benchmark(s) in {brand_ctx['industry']}.",
            ],
            "trending_hashtags": list(dict.fromkeys(competitor_hashtags))[:12],
            "content_opportunities": opportunities,
        }

    # ------------------------------------------------------------------
    # PHASE 9: Self-Improving Feedback Recommendations
    # ------------------------------------------------------------------
    def generate_recommendations(
        self,
        *,
        user_id: str,
        workspace_id: str | None,
        brand_id: str,
    ) -> list[dict[str, Any]]:
        learning = self.intel.compute_learning_summary(user_id=user_id, workspace_id=workspace_id, brand_id=brand_id)
        comp = self.get_competitor_intelligence(user_id=user_id, workspace_id=workspace_id, brand_id=brand_id)
        self_imp = learning.get("self_improvement") or {}
        confidence = learning.get("confidence_level", "low")

        candidates: list[dict[str, Any]] = []
        for fmt in self_imp.get("formats_to_increase") or []:
            candidates.append({
                "category": "format_increase",
                "title": f"Increase {fmt.upper()} share",
                "recommendation": f"Prioritize '{fmt}' in next cycle; observed reach leads other formats in recent {learning['observed_with_insights']} post sample(s).",
                "evidence": {"observed_with_insights": learning["observed_with_insights"], "best_formats": learning["best_formats"][:2]},
            })
        for fmt in self_imp.get("formats_to_reduce") or []:
            candidates.append({
                "category": "format_reduce",
                "title": f"Reduce reliance on {fmt.upper()}",
                "recommendation": f"Reallocate slots away from '{fmt}' due to comparatively lower observed engagement/reach in recent history.",
                "evidence": {"best_formats": learning["best_formats"]},
            })
        if learning.get("content_fatigue"):
            candidates.append({
                "category": "creative_approach",
                "title": "Rotate creative cadence to counter fatigue",
                "recommendation": learning["content_fatigue"][0]["note"],
                "evidence": learning["content_fatigue"][0],
            })
        for opp in (comp.get("content_opportunities") or [])[:2]:
            candidates.append({
                "category": "topic_explore",
                "title": f"Explore topic: {opp['topic']}",
                "recommendation": opp["reason"],
                "evidence": opp,
            })
        if self_imp.get("posting_time_advice") and "Insufficient" not in self_imp["posting_time_advice"]:
            candidates.append({
                "category": "posting_time",
                "title": f"Test slot around {self_imp['posting_time_advice']}",
                "recommendation": f"Historical observations clustered strongest engagement near {self_imp['posting_time_advice']}.",
                "evidence": {"top_windows": learning["engagement_patterns"].get("top_windows", [])[:2]},
            })
        if not candidates:
            candidates.append({
                "category": "campaign_optimization",
                "title": "Gather baseline telemetry before shifting mix",
                "recommendation": "Publish and sync Insights on 2-5 varied posts across Image, Carousel, and Reel/Video before modifying strategy.",
                "evidence": {"confidence_level": confidence, "data_limitations": learning["data_limitations"]},
            })

        out: list[dict[str, Any]] = []
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            resolved_bid = resolve_owned_brand_id(db, user_id, brand_id, workspace_id=workspace_id)
            brand = get_owned(db, Brand, resolved_bid, user_id, workspace_id=workspace_id)
            if not brand:
                raise HTTPException(404, "Brand not found")
            for cand in candidates:
                row = StrategyRecommendation(
                    user_id=user_id,
                    workspace_id=workspace_id or brand.workspace_id,
                    brand_id=brand.id,
                    category=cand["category"],
                    title=cand["title"][:200],
                    recommendation=cand["recommendation"],
                    evidence_json=cand["evidence"],
                    confidence_level=confidence,
                    status="pending",
                )
                db.add(row)
                db.flush()
                out.append(self._serialize_recommendation(row))
        return out

    @staticmethod
    def _serialize_recommendation(r: StrategyRecommendation) -> dict[str, Any]:
        return {
            "id": r.id,
            "brand_id": r.brand_id,
            "strategy_id": r.strategy_id,
            "category": r.category,
            "title": r.title,
            "recommendation": r.recommendation,
            "evidence": r.evidence_json or {},
            "confidence_level": r.confidence_level,
            "status": r.status,
            "acted_at": r.acted_at.isoformat() if r.acted_at else None,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }

    def list_recommendations(self, *, user_id: str, workspace_id: str | None, brand_id: str | None = None) -> list[dict[str, Any]]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            rows = list_owned(db, StrategyRecommendation, user_id, workspace_id=workspace_id, limit=50)
            if brand_id:
                bid = resolve_owned_brand_id(db, user_id, brand_id, workspace_id=workspace_id)
                rows = [r for r in rows if r.brand_id == bid]
            return [self._serialize_recommendation(r) for r in rows]

    def act_on_recommendation(
        self, *, user_id: str, actor_role: str, workspace_id: str | None, rec_id: str, action: str, note: str | None = None
    ) -> dict[str, Any]:
        norm = normalize_role(actor_role)
        if action == "apply" and "approve_reject" not in ROLE_CAPABILITIES.get(norm, set()):
            raise HTTPException(403, "Human APPROVER/ADMIN/OWNER sign-off is required to apply strategy changes")
        now = datetime.now(timezone.utc)
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            rec = get_owned(db, StrategyRecommendation, rec_id, user_id, workspace_id=workspace_id)
            if not rec:
                raise HTTPException(404, "Recommendation not found")
            rec.status = "applied" if action == "apply" else "dismissed"
            rec.acted_by_user_id = user_id
            rec.acted_at = now
            db.add(
                AuditLog(
                    user_id=user_id,
                    workspace_id=rec.workspace_id or workspace_id,
                    action=f"strategy_recommendation_{rec.status}",
                    resource_type="strategy_recommendation",
                    resource_id=rec.id,
                    metadata_json={"note": note or "", "brand_id": rec.brand_id},
                )
            )
            db.flush()
            return self._serialize_recommendation(rec)

    # ------------------------------------------------------------------
    # PHASE 11: Automation Levels 1-4 & Approved Execution Policy
    # ------------------------------------------------------------------
    def update_automation_policy(
        self,
        *,
        user_id: str,
        actor_role: str,
        workspace_id: str | None,
        brand_id: str,
        automation_level: int,
        min_quality_score: int,
        allowed_platforms: list[str],
        daily_post_cap: int,
        require_human_strategy_approval: bool,
    ) -> dict[str, Any]:
        norm = normalize_role(actor_role)
        if "manage_workspace" not in ROLE_CAPABILITIES.get(norm, set()) and "approve_reject" not in ROLE_CAPABILITIES.get(norm, set()):
            raise HTTPException(403, "Only APPROVER, ADMIN, or OWNER can change automation levels")
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            bid = resolve_owned_brand_id(db, user_id, brand_id, workspace_id=workspace_id)
            brand = get_owned(db, Brand, bid, user_id, workspace_id=workspace_id) if bid else None
            if not brand:
                raise HTTPException(404, "Brand not found")
            prof = db.query(BrandProfile).filter(BrandProfile.brand_id == brand.id).first()
            if not prof:
                prof = BrandProfile(user_id=user_id, workspace_id=brand.workspace_id or workspace_id, brand_id=brand.id)
                db.add(prof)
            policy = {
                "min_quality_score": min_quality_score,
                "allowed_platforms": [p.lower() for p in allowed_platforms],
                "daily_post_cap": daily_post_cap,
                "require_human_strategy_approval": require_human_strategy_approval,
            }
            prof.automation_level = automation_level
            prof.automation_policy_json = policy
            db.add(
                AuditLog(
                    user_id=user_id,
                    workspace_id=workspace_id or brand.workspace_id,
                    action="automation_policy_updated",
                    resource_type="brand_profile",
                    resource_id=brand.id,
                    metadata_json={"automation_level": automation_level, **policy},
                )
            )
            db.flush()
            return {"brand_id": brand.id, "automation_level": automation_level, "automation_policy": policy}

    async def run_approved_automation(
        self,
        *,
        user_id: str,
        workspace_id: str | None,
        brand_id: str,
        account_ids: list[str],
        start_at: datetime | None = None,
    ) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            ctx_brand = self.intel._load_isolated_brand_context(db, user_id, brand_id, workspace_id=workspace_id)
            level = int(ctx_brand.get("automation_level") or 2)
            policy = ctx_brand.get("automation_policy") or {}
            if level < 3:
                raise HTTPException(
                    403,
                    f"Brand automation_level is Level {level}; Level 3+ (Approved Automation) is required before automated scheduling.",
                )
            min_q = int(policy.get("min_quality_score") or 0)
            daily_cap = int(policy.get("daily_post_cap") or 3)
            approved_items = (
                db.query(ContentItem)
                .filter(ContentItem.brand_id == ctx_brand["id"], ContentItem.status == "APPROVED")
                .order_by(ContentItem.created_at.asc())
                .limit(daily_cap)
                .all()
            )
            eligible_items: list[str] = []
            skipped: list[dict[str, Any]] = []
            for item in approved_items:
                if min_q > 0:
                    sc = (
                        db.query(ContentQualityScore)
                        .filter(ContentQualityScore.content_id == item.id, ContentQualityScore.version_number == item.current_version)
                        .order_by(ContentQualityScore.created_at.desc())
                        .first()
                    )
                    if not sc or sc.overall_score < min_q:
                        skipped.append({"content_id": item.id, "reason": f"Below min_quality_score ({min_q})"})
                        continue
                eligible_items.append(item.id)

        if not eligible_items or not account_ids:
            return {"scheduled_count": 0, "job_ids": [], "skipped": skipped, "automation_level": level}

        base_dt = start_at or (datetime.now(timezone.utc) + timedelta(hours=2))
        job_ids: list[str] = []
        for idx, cid in enumerate(eligible_items):
            run_dt = base_dt + timedelta(hours=idx * 4)
            jobs = self.scheduler.schedule_content(
                user_id=user_id,
                workspace_id=workspace_id,
                content_id=cid,
                account_ids=account_ids,
                scheduled_at=run_dt,
                tz_name="UTC",
                immediate=False,
            )
            await self.scheduler.enqueue_jobs(jobs)
            job_ids.extend(j.id for j in jobs)

        return {"automation_level": level, "scheduled_count": len(job_ids), "job_ids": job_ids, "skipped": skipped}

    # ------------------------------------------------------------------
    # PHASE 10: Centralized AI Automation Assistant (Workspace + Role Scoped)
    # ------------------------------------------------------------------
    async def run_assistant(
        self,
        *,
        user_id: str,
        actor_role: str,
        workspace_id: str | None,
        prompt: str,
        brand_id: str | None = None,
        campaign_id: str | None = None,
        execute_action: bool = True,
        allowed_brand_ids: tuple[str, ...] = (),
        brand_access_mode: str = "all",
    ) -> dict[str, Any]:
        lower = prompt.strip().lower()
        norm_role = normalize_role(actor_role)
        can_edit = "create_edit" in ROLE_CAPABILITIES.get(norm_role, set())
        est_tokens = max(60, len(prompt.split()) * 4 + 180)

        with self.db.session(user_id, workspace_id=workspace_id) as db:
            owned_brands = list_owned(
                db,
                Brand,
                user_id,
                workspace_id=workspace_id,
                allowed_brand_ids=allowed_brand_ids,
                brand_access_mode=brand_access_mode,
            )
            if not owned_brands and not brand_id:
                raise HTTPException(404, "No accessible brand found in this workspace")
            target_brand = resolve_owned_brand_id(db, user_id, brand_id, workspace_id=workspace_id) if brand_id else owned_brands[0].id
            if not target_brand:
                raise HTTPException(404, "Requested brand not found or access denied")

        intent = "opportunities"
        action_taken = "advisory_only"
        payload: dict[str, Any] = {}
        summary = ""

        if "compare" in lower and "brand" in lower:
            intent = "compare_brands"
            comparisons = []
            for b in owned_brands[:6]:
                ls = self.intel.compute_learning_summary(user_id=user_id, workspace_id=workspace_id, brand_id=b.id)
                comparisons.append({
                    "brand_id": b.id,
                    "brand_name": b.name,
                    "sample_size": ls["sample_size"],
                    "observed_with_insights": ls["observed_with_insights"],
                    "confidence_level": ls["confidence_level"],
                })
            payload = {"brand_comparisons": comparisons}
            summary = f"Compared {len(comparisons)} permitted brand(s) in your active workspace without cross-tenant leakage."

        elif any(k in lower for k in ("underperform", "analy", "previous month", "performance")):
            intent = "analyze_performance"
            learning = self.intel.compute_learning_summary(user_id=user_id, workspace_id=workspace_id, brand_id=target_brand)
            payload = {
                "learning": learning,
                "underperforming_posts": learning.get("underperforming_posts", []),
                "recommendations": learning.get("recommendations", []),
            }
            summary = f"Analyzed {learning['observed_with_insights']} observed post(s) (confidence: {learning['confidence_level']}). {learning['recommendations'][0]}"

        elif "strategy" in lower:
            intent = "generate_strategy"
            if execute_action and can_edit:
                strat = await self.intel.generate_strategy(
                    user_id=user_id,
                    workspace_id=workspace_id,
                    brand_id=target_brand,
                    campaign_id=campaign_id,
                    horizon="monthly" if "month" in lower else "weekly",
                    focus_topic=prompt[:180],
                )
                action_taken = "created_strategy_draft"
                payload = {"strategy": strat}
                summary = f"Generated {strat['horizon']} marketing strategy draft '{strat['title']}' requiring human review."
            else:
                summary = "Strategy creation requires EDITOR+ role with execute_action=True."

        elif any(k in lower for k in ("calendar", "weekly plan", "content plan")):
            intent = "generate_content_plan"
            if execute_action and can_edit:
                plan = await self.generate_content_plan(
                    user_id=user_id,
                    workspace_id=workspace_id,
                    brand_id=target_brand,
                    campaign_id=campaign_id,
                    horizon="monthly" if "month" in lower else "weekly",
                )
                action_taken = "created_editorial_plan"
                payload = {"plan": plan}
                summary = f"Generated {len(plan['slots'])}-slot content plan draft starting {plan['start_date']}."
            else:
                summary = "Content planning requires EDITOR+ role."

        elif any(k in lower for k in ("reel", "carousel", "script", "brief")):
            intent = "create_creative_brief"
            fmt = "reel" if "reel" in lower or "script" in lower else ("carousel" if "carousel" in lower else "image")
            if execute_action and can_edit:
                brief = await self.intel.generate_creative_brief(
                    user_id=user_id,
                    workspace_id=workspace_id,
                    brand_id=target_brand,
                    campaign_id=campaign_id,
                    format_type=fmt,
                    topic=prompt[:220],
                    save_as_draft=False,
                )
                action_taken = "created_creative_brief"
                payload = {"brief": brief}
                summary = f"Prepared {fmt} creative brief '{brief['topic']}' in isolated brand voice."
            else:
                summary = "Creative brief generation requires EDITOR+ role."

        elif "caption" in lower:
            intent = "generate_captions"
            caps = await self.intel.generate_captions(
                user_id=user_id,
                workspace_id=workspace_id,
                brand_id_or_name=target_brand,
                topic=prompt[:200],
            )
            action_taken = "generated_caption_variants"
            payload = {"captions": caps}
            summary = f"Generated {len(caps.get('variants', []))} caption variant(s) tailored to brand voice."

        else:
            intent = "opportunities"
            comp = self.get_competitor_intelligence(user_id=user_id, workspace_id=workspace_id, brand_id=target_brand)
            recs = self.generate_recommendations(user_id=user_id, workspace_id=workspace_id, brand_id=target_brand)
            action_taken = "synthesized_opportunities"
            payload = {"competitor_intelligence": comp, "recommendations": recs}
            summary = f"Identified {len(comp['content_opportunities'])} content opportunities and {len(recs)} evidence-backed recommendations."

        with self.db.session(user_id, workspace_id=workspace_id) as db:
            log = AssistantInteraction(
                user_id=user_id,
                workspace_id=workspace_id,
                brand_id=target_brand,
                prompt=prompt[:2000],
                detected_intent=intent,
                action_taken=action_taken,
                response_summary=summary,
                payload_json=payload,
                generation_source="gemini" if self.config.gemini_api_key else "brand_intelligence_engine",
                estimated_tokens=est_tokens,
            )
            db.add(log)
            db.flush()
            inter_id = log.id

        return {
            "id": inter_id,
            "brand_id": target_brand,
            "detected_intent": intent,
            "action_taken": action_taken,
            "summary": summary,
            "estimated_tokens": est_tokens,
            "payload": payload,
            "causal_disclaimer": CAUSAL_DISCLAIMER,
        }

    # ------------------------------------------------------------------
    # PHASE 12: Consolidated Intelligence Dashboard
    # ------------------------------------------------------------------
    def get_dashboard(self, *, user_id: str, workspace_id: str | None, brand_id: str) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            brand_ctx = self.intel._load_isolated_brand_context(db, user_id, brand_id, workspace_id=workspace_id)
            bid = brand_ctx["id"]
            strategies = db.query(MarketingStrategy).filter(MarketingStrategy.brand_id == bid).order_by(MarketingStrategy.created_at.desc()).limit(5).all()
            plans = db.query(EditorialPlan).filter(EditorialPlan.brand_id == bid).order_by(EditorialPlan.created_at.desc()).limit(5).all()
            scores = db.query(ContentQualityScore).filter(ContentQualityScore.brand_id == bid).order_by(ContentQualityScore.created_at.desc()).limit(10).all()
            recs = db.query(StrategyRecommendation).filter(StrategyRecommendation.brand_id == bid).order_by(StrategyRecommendation.created_at.desc()).limit(10).all()
            scheduled_cnt = db.query(PublishJob).filter(PublishJob.brand_id == bid, PublishJob.status == "SCHEDULED").count()
            published_cnt = db.query(PublishJob).filter(PublishJob.brand_id == bid, PublishJob.status == "PUBLISHED").count()

        learning = self.intel.compute_learning_summary(user_id=user_id, workspace_id=workspace_id, brand_id=bid)
        competitor = self.get_competitor_intelligence(user_id=user_id, workspace_id=workspace_id, brand_id=bid)
        avg_quality = round(sum(s.overall_score for s in scores) / len(scores), 1) if scores else None

        next_actions: list[dict[str, str]] = []
        if not strategies:
            next_actions.append({"action": "Generate Brand Strategy", "reason": "No active marketing strategy exists for this brand yet."})
        elif any(s.status == "draft" for s in strategies):
            next_actions.append({"action": "Approve Draft Strategy", "reason": "A generated strategy draft is awaiting human review."})
        if learning["observed_with_insights"] < 2:
            next_actions.append({"action": "Publish & Sync Insights", "reason": "Baseline observed metrics (<2 posts) needed to boost recommendation confidence."})
        elif recs:
            next_actions.append({"action": "Review Pending AI Recommendations", "reason": f"{sum(1 for r in recs if r.status == 'pending')} evidence-backed recommendation(s) queued."})

        return {
            "brand_summary": {
                "brand_id": bid,
                "name": brand_ctx["name"],
                "industry": brand_ctx["industry"],
                "positioning": brand_ctx.get("positioning", ""),
                "automation_level": brand_ctx.get("automation_level", 2),
                "automation_policy": brand_ctx.get("automation_policy", {}),
                "pillars": brand_ctx["content_pillars"],
                "scheduled_posts": scheduled_cnt,
                "published_posts": published_cnt,
            },
            "strategy_status": [
                {"id": s.id, "title": s.title, "horizon": s.horizon, "status": s.status, "strategy_spec": s.strategy_spec_json or {}}
                for s in strategies
            ],
            "calendar_recommendations": [
                {"id": p.id, "start_date": p.start_date, "status": p.status or "draft", "slot_count": len(p.slots_json or [])}
                for p in plans
            ],
            "quality_overview": {
                "avg_score": avg_quality,
                "evaluated_count": len(scores),
                "recent_scores": [
                    {"content_id": s.content_id, "score": s.overall_score, "readiness": s.readiness_level}
                    for s in scores[:5]
                ],
            },
            "performance_intelligence": learning,
            "competitor_intelligence": competitor,
            "recommendations": [self._serialize_recommendation(r) for r in recs],
            "recommended_next_actions": next_actions,
        }
