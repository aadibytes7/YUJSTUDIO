"""Authenticated compatibility proxy & standalone dispatch for /api/social/* and /api/renderer/*."""
from __future__ import annotations

import re
import secrets
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.config.settings import EnvMode, valid_upstream
from app.models.entities import Campaign, ContentItem, EditorialPlan, InstagramAccount, MediaAsset, PublishJob
from app.repositories.base import get_owned, list_owned, resolve_owned_brand_id
from app.routers.accounts import _serialize_account
from app.routers.approvals import serialize_content
from app.routers.campaigns import serialize_campaign
from app.routers.publish import serialize_job
from app.schemas.api import (
    ApprovalDecisionIn,
    CampaignCreateIn,
    CampaignTransitionIn,
    ContentCreateIn,
    ContentPatchIn,
    RescheduleIn,
    ScheduleIn,
)
from app.security.auth import AuthService


def _social_route_capability(method: str, route: str) -> str | None:
    if method in ("GET", "HEAD", "OPTIONS"):
        return None
    if route.endswith("/approve") or route.endswith("/reject"):
        return "approve_reject"
    if route.endswith("/schedule") or route.endswith("/reschedule"):
        return "schedule_publish"
    return "create_edit"

router = APIRouter(tags=["compatibility-proxy"])

SAFE_PATH = re.compile(r"^[a-zA-Z0-9._/-]{1,220}$")

ALLOWED_SOCIAL = {
    "GET": [
        r"/health/(?:live|ready)",
        r"/v1/accounts",
        r"/v1/campaigns",
        r"/campaigns",
        r"/v1/campaigns/[a-zA-Z0-9._-]{3,100}",
        r"/v1/plans",
        r"/v1/plans/[a-zA-Z0-9._-]{1,80}",
        r"/v1/content",
        r"/v1/jobs",
        r"/v1/calendar",
        r"/v1/production/status",
        r"/v1/production/jobs",
        r"/v1/production/jobs/[a-zA-Z0-9._-]{1,80}",
        r"/v1/ops/overview",
        r"/v1/analytics/overview",
        r"/v1/analytics/campaigns",
        r"/v1/creative/imports",
        r"/v1/metrics",
        r"/v1/assets",
        r"/v1/assets/[a-zA-Z0-9._-]{1,80}",
    ],
    "POST": [
        r"/v1/campaigns",
        r"/campaigns",
        r"/v1/campaigns/[a-zA-Z0-9._-]{3,100}/transition",
        r"/v1/planning/objective-preview",
        r"/v1/plans/weekly",
        r"/v1/production/slots/[a-zA-Z0-9._-]{1,80}",
        r"/v1/production/jobs/[a-zA-Z0-9._-]{1,80}/caption-suggestions",
        r"/v1/content",
        r"/v1/content/[a-zA-Z0-9._-]{1,80}/approve",
        r"/v1/content/[a-zA-Z0-9._-]{1,80}/reject",
        r"/v1/content/[a-zA-Z0-9._-]{1,80}/schedule",
        r"/v1/jobs/[a-zA-Z0-9._-]{1,80}/reschedule",
        r"/v1/assets",
    ],
    "PATCH": [r"/v1/content/[a-zA-Z0-9._-]{1,80}"],
}

ALLOWED_RENDERER = {
    "GET": [
        r"/health/(?:live|ready)",
        r"/v1/capabilities",
        r"/v1/metrics",
        r"/v1/render-jobs/[a-zA-Z0-9._:-]{1,120}",
    ]
}


def allowlisted(method: str, route: str, table: dict[str, list[str]]) -> bool:
    if not SAFE_PATH.fullmatch(route) or ".." in route or "//" in route or "\\" in route:
        return False
    return any(re.fullmatch(pattern, route) for pattern in table.get(method, []))


async def forward(
    request: Request,
    upstream: str,
    key: str,
    header: str,
    allow: dict[str, list[str]],
    route: str,
):
    cap = _social_route_capability(request.method.upper(), route)
    request.app.state.auth.require_session(request, write=request.method != "GET", capability=cap)
    if not allowlisted(request.method, route, allow):
        raise HTTPException(404, "This service operation is not exposed in the console")

    content_length = request.headers.get("content-length", "")
    if content_length:
        try:
            declared_length = int(content_length)
        except ValueError:
            raise HTTPException(400, "Invalid request content length")
        if declared_length < 0 or declared_length > 10 * 1024 * 1024:
            raise HTTPException(413, "Console request exceeds size limit")

    raw = b""
    if request.method in {"POST", "PATCH"}:
        chunks: list[bytes] = []
        total = 0
        async for chunk in request.stream():
            total += len(chunk)
            if total > 10 * 1024 * 1024:
                raise HTTPException(413, "Console request exceeds size limit")
            chunks.append(chunk)
        raw = b"".join(chunks)

    headers = {header: key}
    content_type = request.headers.get("content-type", "")
    if content_type:
        headers["Content-Type"] = content_type

    url = upstream.rstrip("/") + route
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(25, connect=5),
            transport=request.app.state.outbound_transport,
            follow_redirects=False,
            trust_env=False,
        ) as client:
            r = await client.request(
                request.method,
                url,
                params=request.query_params.multi_items(),
                headers=headers,
                content=raw or None,
            )
    except (httpx.RequestError, httpx.TimeoutException):
        raise HTTPException(502, "Upstream service unreachable")

    if 300 <= r.status_code < 400:
        raise HTTPException(502, "Unexpected upstream redirect refused")
    if len(r.content) > 4 * 1024 * 1024:
        raise HTTPException(502, "Upstream response too large for the console")
    allowed_type = r.headers.get("content-type", "application/json")
    if "application/json" not in allowed_type:
        raise HTTPException(502, "Unexpected upstream response type")
    return Response(content=r.content, media_type="application/json", status_code=r.status_code)


def _serialize_plan(p: EditorialPlan) -> dict:
    return {
        "id": p.id,
        "campaign_id": p.campaign_id,
        "start_date": p.start_date,
        "timezone": p.timezone,
        "slots": p.slots_json or [],
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


@router.api_route("/api/social/{path:path}", methods=["GET", "POST", "PATCH", "DELETE"])
async def social_proxy(path: str, request: Request):
    # Enforce authentication & CSRF on EVERY social_proxy route
    ctx = request.app.state.auth.require_session(
        request, write=request.method in ("POST", "PUT", "PATCH", "DELETE")
    )
    cfg = request.app.state.config
    route = "/" + path.lstrip("/")

    if cfg.social_base_url:
        # Legacy upstream receives a shared service key and has no verified tenant context.
        # Keep it development-only and owner/admin-only until scoped upstream auth exists.
        if cfg.resolved_mode == EnvMode.PRODUCTION or ctx.brand_access_mode == "restricted" or ctx.workspace_role.upper() not in ("OWNER", "ADMIN"):
            raise HTTPException(403, "Unscoped legacy social gateway is disabled for this session")
        return await forward(
            request,
            valid_upstream(cfg.social_base_url, cfg.allow_http_upstream),
            cfg.social_api_key,
            "X-YUJ-Social-Key",
            ALLOWED_SOCIAL,
            route,
        )

    if not allowlisted(request.method, route, ALLOWED_SOCIAL):
        raise HTTPException(404, "This service operation is not exposed in the console")

    def _require_cap(cap: str) -> None:
        AuthService.enforce_capability(ctx, cap)

    if request.method == "POST" and route == "/v1/assets":
        _require_cap("create_edit")
        request.app.state.auth.upload_limiter.consume(ctx.user_id)
        max_possible = max(cfg.max_image_bytes, cfg.max_video_bytes)
        form = await request.form()
        file = form.get("file") or form.get("asset")
        if not file:
            raise HTTPException(400, "No file uploaded")
        brand_id = form.get("brand_id") or form.get("brand") or None
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            b_id = resolve_owned_brand_id(db, ctx.user_id, str(brand_id), workspace_id=ctx.workspace_id) if brand_id else None
            AuthService.assert_brand_permission(db, ctx, b_id, "edit")
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = await file.read(64 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > max_possible:
                raise HTTPException(413, "Upload exceeds maximum allowed size")
            chunks.append(chunk)
        data = b"".join(chunks)
        request.app.state.billing.check_quota(ctx.workspace_id, metric="media_storage_mb", increment=len(data))
        asset = request.app.state.storage.store_bytes_directly(
            user_id=ctx.user_id,
            workspace_id=ctx.workspace_id,
            brand_id=str(brand_id) if brand_id else None,
            original_filename=getattr(file, "filename", "asset.bin") or "asset.bin",
            declared_mime=getattr(file, "content_type", "") or "",
            data=data,
            base_url=cfg.resolve_base_url(str(request.base_url)),
        )
        return JSONResponse(
            {
                "status": "success",
                "id": asset["id"],
                "url": asset["url"],
                "preview_url": asset["preview_url"],
                "message": "Asset uploaded successfully",
                "asset": asset,
            }
        )

    body = {}
    if request.method in ("POST", "PATCH") and "application/json" in request.headers.get("content-type", ""):
        body = await request.json()

    scope_kw = dict(
        workspace_id=ctx.workspace_id,
        allowed_brand_ids=ctx.allowed_brand_ids,
        brand_access_mode=ctx.brand_access_mode,
    )

    def _query_limit(default: int = 200) -> int:
        raw = request.query_params.get("limit")
        if not raw:
            return default
        try:
            return max(1, min(int(raw), 500))
        except ValueError:
            return default

    if request.method == "GET" and route == "/v1/accounts":
        limit = _query_limit(200)

        def _get_accounts():
            with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
                return [_serialize_account(a) for a in list_owned(db, InstagramAccount, ctx.user_id, limit=limit, **scope_kw)]

        return await run_in_threadpool(_get_accounts)

    if request.method == "GET" and route in ("/v1/campaigns", "/campaigns"):
        limit = _query_limit(200)

        def _get_campaigns():
            with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
                return [serialize_campaign(c) for c in list_owned(db, Campaign, ctx.user_id, limit=limit, **scope_kw)]

        return await run_in_threadpool(_get_campaigns)

    if request.method == "POST" and route in ("/v1/campaigns", "/campaigns"):
        _require_cap("create_edit")
        payload = CampaignCreateIn(**body)
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            owned_brand_id = resolve_owned_brand_id(db, ctx.user_id, payload.brand_id, workspace_id=ctx.workspace_id)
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
            return JSONResponse(serialize_campaign(camp), status_code=201)

    if request.method == "POST" and route.startswith("/v1/campaigns/") and route.endswith("/transition"):
        _require_cap("create_edit")
        camp_id = route.split("/")[3]
        payload = CampaignTransitionIn(**body)
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            camp = get_owned(db, Campaign, camp_id, ctx.user_id, workspace_id=ctx.workspace_id)
            if not camp:
                raise HTTPException(404, "Campaign not found")
            AuthService.assert_brand_permission(db, ctx, camp.brand_id, "edit")
            camp.status = payload.status
            camp.version += 1
            db.flush()
            return serialize_campaign(camp)

    if request.method == "GET" and route == "/v1/plans":
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            return [_serialize_plan(p) for p in list_owned(db, EditorialPlan, ctx.user_id, **scope_kw)]

    if request.method == "POST" and route == "/v1/planning/objective-preview":
        _require_cap("create_edit")
        request.app.state.billing.check_quota(ctx.workspace_id, metric="ai_generations_monthly", increment=1)
        seed = str(body.get("seed_topic") or "Brand story").strip()
        count = max(1, min(7, int(body.get("count") or 5)))
        brand_ref = str(body.get("brand") or body.get("brand_id") or "").strip()
        if brand_ref:
            try:
                strat = await request.app.state.intelligence.generate_strategy(
                    user_id=ctx.user_id,
                    workspace_id=ctx.workspace_id,
                    brand_id=brand_ref,
                    campaign_id=body.get("campaign_id"),
                    horizon="weekly",
                    focus_topic=seed,
                    count=max(3, count),
                    sync_to_plan=False,
                )
                request.app.state.billing.record_usage(
                    ctx.workspace_id, user_id=ctx.user_id, metric="ai_generations", quantity=1
                )
                return {
                    "suggested_topics": [item["topic"] for item in strat["items"][:count]],
                    "strategy": strat,
                }
            except HTTPException:
                pass
        templates = [
            f"Introduction to {seed}",
            f"Practical daily questions about {seed}",
            f"Behind the scenes: {seed}",
            f"Common misconceptions around {seed}",
            f"Community takeaways from {seed}",
            f"Step-by-step guide to {seed}",
            f"Highlights & reflections on {seed}",
        ]
        return {"suggested_topics": templates[:count]}

    if request.method == "POST" and route.startswith("/v1/production/jobs/") and route.endswith("/caption-suggestions"):
        _require_cap("create_edit")
        request.app.state.billing.check_quota(ctx.workspace_id, metric="ai_generations_monthly", increment=1)
        job_id = route.split("/")[3]
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            job = get_owned(db, PublishJob, job_id, ctx.user_id, workspace_id=ctx.workspace_id)
            brand_ref = (job.brand_id if job else "") or str(body.get("brand") or "")
        out = await request.app.state.intelligence.generate_captions(
            user_id=ctx.user_id,
            workspace_id=ctx.workspace_id,
            brand_id_or_name=brand_ref,
            topic=str(body.get("topic") or "Brand story"),
            content_type=str(body.get("content_type") or "image"),
            styles=body.get("styles") or None,
        )
        request.app.state.billing.record_usage(
            ctx.workspace_id, user_id=ctx.user_id, metric="ai_generations", quantity=1
        )
        return out

    if request.method == "POST" and route == "/v1/plans/weekly":
        _require_cap("create_edit")
        campaign_id = body.get("campaign_id")
        week_start = str(body.get("week_start") or datetime.now(timezone.utc).date().isoformat())
        tz_name = str(body.get("timezone") or ctx.timezone or "Asia/Kolkata")
        lines = body.get("lines") or []
        slots = []
        base_dt = datetime.fromisoformat(f"{week_start}T11:00:00+00:00")
        idx = 0
        for line in lines:
            brand = line.get("brand") or "default"
            platform = line.get("platform") or "instagram"
            for topic in line.get("topics") or []:
                slots.append({
                    "id": f"slot_{secrets.token_hex(6)}",
                    "campaign_id": campaign_id,
                    "brand": brand,
                    "platform": platform,
                    "topic": str(topic).strip(),
                    "state": "proposed",
                    "scheduled_at": (base_dt + timedelta(days=idx)).isoformat(),
                    "evidence": "editorial_slot_brief",
                    "position": idx,
                })
                idx += 1

        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            if campaign_id and not get_owned(db, Campaign, campaign_id, ctx.user_id, workspace_id=ctx.workspace_id):
                raise HTTPException(404, "Campaign not found")
            plan = EditorialPlan(
                user_id=ctx.user_id,
                workspace_id=ctx.workspace_id,
                campaign_id=campaign_id,
                start_date=week_start,
                timezone=tz_name,
                slots_json=slots,
            )
            db.add(plan)
            db.flush()
            return JSONResponse(_serialize_plan(plan), status_code=201)

    if request.method == "GET" and route == "/v1/content":
        limit = _query_limit(200)

        def _get_content():
            with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
                return [serialize_content(c) for c in list_owned(db, ContentItem, ctx.user_id, limit=limit, **scope_kw)]

        return await run_in_threadpool(_get_content)

    if request.method == "POST" and route == "/v1/content":
        _require_cap("create_edit")
        payload = ContentCreateIn(**body)
        brand_ref = payload.brand_id or payload.brand
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            b_id = resolve_owned_brand_id(db, ctx.user_id, brand_ref, workspace_id=ctx.workspace_id) if brand_ref else None
            AuthService.assert_brand_permission(db, ctx, b_id, "edit")
        item = request.app.state.approvals.create_content(
            user_id=ctx.user_id,
            workspace_id=ctx.workspace_id,
            brand_id=brand_ref,
            campaign_id=payload.campaign_id,
            media_asset_id=payload.media_asset_id or payload.media_id,
            carousel_asset_ids=payload.carousel_asset_ids,
            cover_asset_id=payload.cover_asset_id,
            content_type=payload.content_type,
            caption=payload.caption,
            hashtags=payload.hashtags,
            alt_text=payload.alt_text,
            language=payload.language,
            creative_brief=payload.creative_brief,
            intelligence_meta=payload.intelligence_meta,
        )
        return JSONResponse(serialize_content(item), status_code=201)

    if request.method == "PATCH" and route.startswith("/v1/content/"):
        _require_cap("create_edit")
        content_id = route.split("/")[3]
        payload = ContentPatchIn(**body)
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            existing = get_owned(db, ContentItem, content_id, ctx.user_id, workspace_id=ctx.workspace_id)
            if not existing:
                raise HTTPException(404, "Content not found")
            AuthService.assert_brand_permission(db, ctx, existing.brand_id, "edit")
        item = request.app.state.approvals.edit_content(
            user_id=ctx.user_id,
            workspace_id=ctx.workspace_id,
            content_id=content_id,
            caption=payload.caption,
            hashtags=payload.hashtags,
            alt_text=payload.alt_text,
            media_asset_id=payload.media_asset_id,
            carousel_asset_ids=payload.carousel_asset_ids,
            cover_asset_id=payload.cover_asset_id,
            creative_brief=payload.creative_brief,
            intelligence_meta=payload.intelligence_meta,
        )
        return serialize_content(item)

    if request.method == "POST" and route.startswith("/v1/content/") and route.endswith("/approve"):
        _require_cap("approve_reject")
        content_id = route.split("/")[3]
        payload = ApprovalDecisionIn(**body)
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            existing = get_owned(db, ContentItem, content_id, ctx.user_id, workspace_id=ctx.workspace_id)
            if not existing:
                raise HTTPException(404, "Content not found")
            AuthService.assert_brand_permission(db, ctx, existing.brand_id, "approve")
        item = request.app.state.approvals.approve_content(
            user_id=ctx.user_id,
            actor_user_id=ctx.user_id,
            actor_role=ctx.workspace_role,
            content_id=content_id,
            comment=payload.comment,
            workspace_id=ctx.workspace_id,
        )
        return {"status": "success", "content": serialize_content(item)}

    if request.method == "POST" and route.startswith("/v1/content/") and route.endswith("/reject"):
        _require_cap("approve_reject")
        content_id = route.split("/")[3]
        payload = ApprovalDecisionIn(**body)
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            existing = get_owned(db, ContentItem, content_id, ctx.user_id, workspace_id=ctx.workspace_id)
            if not existing:
                raise HTTPException(404, "Content not found")
            AuthService.assert_brand_permission(db, ctx, existing.brand_id, "approve")
        item = request.app.state.approvals.reject_content(
            user_id=ctx.user_id,
            actor_user_id=ctx.user_id,
            actor_role=ctx.workspace_role,
            content_id=content_id,
            comment=payload.comment,
            workspace_id=ctx.workspace_id,
        )
        return {"status": "success", "content": serialize_content(item)}

    if request.method == "POST" and route.startswith("/v1/content/") and route.endswith("/schedule"):
        _require_cap("schedule_publish")
        content_id = route.split("/")[3]
        payload = ScheduleIn(**body)
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            existing = get_owned(db, ContentItem, content_id, ctx.user_id, workspace_id=ctx.workspace_id)
            if not existing:
                raise HTTPException(404, "Content not found")
            AuthService.assert_brand_permission(db, ctx, existing.brand_id, "publish")
        immediate = payload.scheduled_at is None
        jobs = request.app.state.scheduler.schedule_content(
            user_id=ctx.user_id,
            workspace_id=ctx.workspace_id,
            content_id=content_id,
            account_ids=payload.account_ids,
            scheduled_at=payload.scheduled_at,
            tz_name=payload.timezone or ctx.timezone,
            idempotency_key=payload.idempotency_key,
            immediate=immediate,
        )
        if immediate:
            base_url = cfg.resolve_base_url(str(request.base_url))
            done_jobs = [
                await request.app.state.scheduler.execute_publish_job(j.id, worker_id="api-immediate", base_url=base_url)
                for j in jobs
            ]
            ok_count = sum(1 for j in done_jobs if j.status == "PUBLISHED")
            partial_ok = 0 < ok_count < len(done_jobs)
            status_label = "success" if ok_count == len(done_jobs) and ok_count > 0 else ("partial_success" if partial_ok else "error")
            return JSONResponse(
                {
                    "status": status_label,
                    "partial_success": partial_ok,
                    "jobs": [serialize_job(j) for j in done_jobs],
                    "error": next((j.last_error_message for j in done_jobs if j.last_error_message), None),
                },
                status_code=200 if ok_count > 0 else 400,
            )
        await request.app.state.scheduler.enqueue_jobs(jobs)
        return [serialize_job(j) for j in jobs]

    if request.method == "GET" and route in ("/v1/jobs", "/v1/calendar"):
        limit = _query_limit(250)

        def _get_jobs():
            with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
                return [serialize_job(j) for j in list_owned(db, PublishJob, ctx.user_id, limit=limit, **scope_kw)]

        return await run_in_threadpool(_get_jobs)

    if request.method == "POST" and route.startswith("/v1/jobs/") and route.endswith("/reschedule"):
        _require_cap("schedule_publish")
        job_id = route.split("/")[3]
        payload = RescheduleIn(**body)
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            existing_job = get_owned(db, PublishJob, job_id, ctx.user_id, workspace_id=ctx.workspace_id)
            if not existing_job:
                raise HTTPException(404, "Publish job not found")
            AuthService.assert_brand_permission(db, ctx, existing_job.brand_id, "publish")
        job = request.app.state.scheduler.reschedule_job(
            user_id=ctx.user_id,
            workspace_id=ctx.workspace_id,
            job_id=job_id,
            scheduled_at=payload.scheduled_at,
            tz_name=payload.timezone,
        )
        return serialize_job(job)

    if request.method == "GET" and route.startswith("/v1/assets/"):
        asset_id = route.split("/")[3]
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            asset = get_owned(db, MediaAsset, asset_id, ctx.user_id, workspace_id=ctx.workspace_id)
            if not asset:
                raise HTTPException(404, "Asset not found")
            AuthService.assert_brand_permission(db, ctx, asset.brand_id, "view")
            return request.app.state.storage._serialize(asset)

    if request.method == "GET" and route == "/v1/assets":
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            return [request.app.state.storage._serialize(a) for a in list_owned(db, MediaAsset, ctx.user_id, **scope_kw)]

    if request.method == "GET" and route == "/v1/ops/overview":
        from app.routers.campaigns import ops_overview

        return await run_in_threadpool(ops_overview, request)

    if request.method == "GET" and route == "/v1/analytics/overview":
        days = int(request.query_params.get("days", "30"))

        def _get_analytics():
            max_days = 90
            if ctx.workspace_id:
                usage = request.app.state.billing.get_workspace_usage(ctx.workspace_id)
                max_days = int(usage["limits"].get("analytics_history_days") or 30)
            return request.app.state.insights.get_overview(
                user_id=ctx.user_id,
                days=max(1, min(days, max_days)),
                workspace_id=ctx.workspace_id,
                allowed_brand_ids=ctx.allowed_brand_ids,
                brand_access_mode=ctx.brand_access_mode,
                brand_id=request.query_params.get("brand_id"),
                platform=request.query_params.get("platform"),
                account_id=request.query_params.get("account_id"),
                campaign_id=request.query_params.get("campaign_id"),
            )

        return await run_in_threadpool(_get_analytics)

    if request.method == "GET" and route == "/v1/production/status":
        return {"renderer_configured": bool(cfg.renderer_base_url), "counts": {}}

    return JSONResponse([])


@router.api_route("/api/renderer/{path:path}", methods=["GET"])
@router.get("/api/renderer")
async def renderer_proxy(path: str = "", request: Request = None):
    request.app.state.auth.require_session(
        request, write=request.method in ("POST", "PUT", "PATCH", "DELETE")
    )
    cfg = request.app.state.config
    route = "/" + path.lstrip("/")
    if not cfg.renderer_base_url:
        if path in ("", "v1/capabilities", "capabilities"):
            return JSONResponse({"status": "unconfigured", "diffusion_enabled": False, "capabilities": []})
        raise HTTPException(503, "Renderer service is not configured")

    return await forward(
        request,
        valid_upstream(cfg.renderer_base_url, cfg.allow_http_upstream),
        cfg.renderer_api_key,
        "X-YUJ-Renderer-Key",
        ALLOWED_RENDERER,
        route,
    )
