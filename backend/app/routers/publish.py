"""Publishing, scheduling, calendar, cancellation, and reconciliation endpoints."""
from __future__ import annotations

from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from app.models.entities import ContentItem, PublishAttempt, PublishJob
from app.repositories.base import get_owned, list_owned, resolve_owned_brand_id
from app.schemas.api import BulkScheduleIn, PublishNowIn, RescheduleIn, ScheduleIn
from app.security.auth import AuthService

router = APIRouter(prefix="/api/v1", tags=["publishing"])


def _utc_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


def serialize_job(j: PublishJob) -> dict:
    return {
        "id": j.id,
        "brand_id": j.brand_id,
        "instagram_account_id": j.instagram_account_id,
        "account_id": j.instagram_account_id,
        "content_id": j.content_id,
        "approved_content_version": j.approved_content_version,
        "platform": j.platform or "instagram",
        "status": j.status,
        "state": j.status,
        "scheduled_at": _utc_iso(j.scheduled_at),
        "run_at": _utc_iso(j.scheduled_at),
        "timezone": j.timezone,
        "ig_container_id": j.ig_container_id,
        "remote_media_id": j.remote_media_id,
        "remote_post_id": j.remote_media_id,
        "permalink": j.permalink,
        "receipt": j.receipt_json or {},
        "retry_count": j.retry_count,
        "error": j.last_error_message,
        "last_error_code": j.last_error_code,
        "published_at": _utc_iso(j.published_at),
        "created_at": _utc_iso(j.created_at),
    }


@router.post("/publish/now")
async def publish_now(request: Request, payload: PublishNowIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="schedule_publish")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        item = get_owned(db, ContentItem, payload.content_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not item:
            raise HTTPException(404, "Content not found")
        AuthService.assert_brand_permission(db, ctx, item.brand_id, "publish")
    scheduler = request.app.state.scheduler
    jobs = scheduler.schedule_content(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        content_id=payload.content_id,
        account_ids=payload.account_ids,
        scheduled_at=None,
        tz_name=ctx.timezone,
        idempotency_key=payload.idempotency_key,
        immediate=True,
    )
    base_url = request.app.state.config.resolve_base_url(str(request.base_url))
    results = []
    for j in jobs:
        done = await scheduler.execute_publish_job(j.id, worker_id="api-immediate", base_url=base_url)
        results.append(serialize_job(done))

    ok_count = sum(1 for r in results if r["status"] == "PUBLISHED")
    all_ok = ok_count == len(results) and ok_count > 0
    partial_ok = 0 < ok_count < len(results)
    status_label = "published" if all_ok else ("partial_success" if partial_ok else "error")
    return JSONResponse(
        {
            "status": status_label,
            "partial_success": partial_ok,
            "published_count": ok_count,
            "total_count": len(results),
            "jobs": results,
            "error": next((r["error"] for r in results if r.get("error")), None),
        },
        status_code=200 if ok_count > 0 else 400,
    )


@router.post("/content/{content_id}/schedule")
async def schedule_content(request: Request, content_id: str, payload: ScheduleIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="schedule_publish")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        item = get_owned(db, ContentItem, content_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not item:
            raise HTTPException(404, "Content not found")
        AuthService.assert_brand_permission(db, ctx, item.brand_id, "publish")
    scheduler = request.app.state.scheduler
    jobs = scheduler.schedule_content(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        content_id=content_id,
        account_ids=payload.account_ids,
        scheduled_at=payload.scheduled_at,
        tz_name=payload.timezone or ctx.timezone,
        idempotency_key=payload.idempotency_key,
        immediate=False,
    )
    await scheduler.enqueue_jobs(jobs)
    return [serialize_job(j) for j in jobs]


@router.get("/jobs")
async def list_jobs(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        rows = list_owned(
            db,
            PublishJob,
            ctx.user_id,
            workspace_id=ctx.workspace_id,
            allowed_brand_ids=ctx.allowed_brand_ids,
            brand_access_mode=ctx.brand_access_mode,
        )
        return [serialize_job(j) for j in rows]


@router.get("/calendar")
async def get_calendar(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        rows = list_owned(
            db,
            PublishJob,
            ctx.user_id,
            workspace_id=ctx.workspace_id,
            allowed_brand_ids=ctx.allowed_brand_ids,
            brand_access_mode=ctx.brand_access_mode,
        )
        return [serialize_job(j) for j in rows]


@router.get("/jobs/{job_id}")
async def get_job_details(request: Request, job_id: str):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        job = get_owned(db, PublishJob, job_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not job:
            raise HTTPException(404, "Publish job not found")
        AuthService.assert_brand_permission(db, ctx, job.brand_id, "view")
        attempts = (
            db.query(PublishAttempt)
            .filter(PublishAttempt.publish_job_id == job_id)
            .order_by(PublishAttempt.attempt_number.asc())
            .all()
        )
        out = serialize_job(job)
        out["attempts"] = [
            {
                "attempt_number": a.attempt_number,
                "stage": a.stage,
                "status": a.status,
                "ig_container_id": a.ig_container_id,
                "remote_media_id": a.remote_media_id,
                "error_code": a.error_code,
                "error_message": a.error_message,
                "started_at": a.started_at.isoformat() if a.started_at else None,
                "finished_at": a.finished_at.isoformat() if a.finished_at else None,
            }
            for a in attempts
        ]
        return out


@router.post("/jobs/{job_id}/reschedule")
async def reschedule_job(request: Request, job_id: str, payload: RescheduleIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="schedule_publish")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        j = get_owned(db, PublishJob, job_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not j:
            raise HTTPException(404, "Publish job not found")
        AuthService.assert_brand_permission(db, ctx, j.brand_id, "publish")
    job = request.app.state.scheduler.reschedule_job(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        job_id=job_id,
        scheduled_at=payload.scheduled_at,
        tz_name=payload.timezone,
    )
    await request.app.state.scheduler.enqueue_jobs([job])
    return serialize_job(job)


@router.post("/jobs/{job_id}/cancel")
async def cancel_job(request: Request, job_id: str):
    ctx = request.app.state.auth.require_session(request, write=True, capability="schedule_publish")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        j = get_owned(db, PublishJob, job_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not j:
            raise HTTPException(404, "Publish job not found")
        AuthService.assert_brand_permission(db, ctx, j.brand_id, "publish")
    job = request.app.state.scheduler.cancel_job(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, job_id=job_id
    )
    return serialize_job(job)


@router.post("/jobs/{job_id}/reconcile")
async def reconcile_job(request: Request, job_id: str):
    ctx = request.app.state.auth.require_session(request, write=True, capability="schedule_publish")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        j = get_owned(db, PublishJob, job_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not j:
            raise HTTPException(404, "Publish job not found")
        AuthService.assert_brand_permission(db, ctx, j.brand_id, "publish")
    job = await request.app.state.scheduler.reconcile_uncertain_job(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, job_id=job_id
    )
    return serialize_job(job)


@router.post("/jobs/{job_id}/retry")
async def retry_job(request: Request, job_id: str):
    ctx = request.app.state.auth.require_session(request, write=True, capability="schedule_publish")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        j = get_owned(db, PublishJob, job_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not j:
            raise HTTPException(404, "Publish job not found")
        AuthService.assert_brand_permission(db, ctx, j.brand_id, "publish")
    job = request.app.state.scheduler.retry_failed_job(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, job_id=job_id
    )
    await request.app.state.scheduler.enqueue_jobs([job])
    return serialize_job(job)


@router.get("/calendar/conflicts")
async def calendar_conflicts(
    request: Request,
    scheduled_at: datetime,
    timezone: str = "UTC",
    brand_id: str | None = None,
    account_id: str | None = None,
    window_minutes: int = 60,
):
    ctx = request.app.state.auth.require_session(request, write=False)
    resolved_brand_id = brand_id
    if brand_id:
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            resolved_brand_id = resolve_owned_brand_id(db, ctx.user_id, brand_id, workspace_id=ctx.workspace_id)
            AuthService.assert_brand_permission(db, ctx, resolved_brand_id, "view")
    conflicts = request.app.state.scheduler.detect_conflicts(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        scheduled_at=scheduled_at,
        tz_name=timezone,
        brand_id=resolved_brand_id,
        account_ids=[account_id] if account_id else None,
        window_minutes=max(5, min(window_minutes, 1440)),
    )
    if ctx.brand_access_mode == "restricted":
        allowed = set(ctx.allowed_brand_ids or ())
        conflicts = [c for c in conflicts if c.get("brand_id") in allowed]
    return {"has_conflicts": bool(conflicts), "conflicts": conflicts}


@router.post("/calendar/bulk-schedule")
async def bulk_schedule(request: Request, payload: BulkScheduleIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="schedule_publish")
    scheduler = request.app.state.scheduler
    scheduled_jobs: list[dict] = []
    for entry in payload.items:
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            item = get_owned(db, ContentItem, entry.content_id, ctx.user_id, workspace_id=ctx.workspace_id)
            if not item:
                raise HTTPException(404, f"Content {entry.content_id} not found")
            AuthService.assert_brand_permission(db, ctx, item.brand_id, "publish")
        jobs = scheduler.schedule_content(
            user_id=ctx.user_id,
            workspace_id=ctx.workspace_id,
            content_id=entry.content_id,
            account_ids=entry.account_ids,
            scheduled_at=entry.scheduled_at,
            tz_name=entry.timezone or ctx.timezone,
            immediate=False,
        )
        await scheduler.enqueue_jobs(jobs)
        scheduled_jobs.extend(serialize_job(j) for j in jobs)
    return {"scheduled_count": len(scheduled_jobs), "jobs": scheduled_jobs}
