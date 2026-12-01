"""Agency Review Links, Client Portal, Notifications, Admin Monitoring, Audit & Privacy Endpoints."""
from __future__ import annotations

from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Request, Response

from app.models.entities import ClientReviewLink, Notification, PublishJob, Workspace
from app.repositories.base import list_owned
from app.routers.publish import serialize_job
from app.schemas.api import (
    AccountDeleteIn,
    NotificationPreferencesIn,
    PrivacySettingsIn,
    PublicReviewDecisionIn,
    ReviewLinkCreateIn,
)
from app.security.auth import SESSION_COOKIE, AuthService

router = APIRouter(tags=["agency-notifications-admin-privacy"])


# ------------------------------------------------------------------
# AGENCY CLIENT COLLABORATION & SHARED PORTALS
# ------------------------------------------------------------------
@router.post("/api/v1/agency/review-links", status_code=201)
async def create_client_review_link(request: Request, payload: ReviewLinkCreateIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="review_link")
    if not ctx.workspace_id:
        raise HTTPException(400, "No active workspace")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        AuthService.assert_brand_permission(db, ctx, payload.brand_id, "view")
    return request.app.state.workspaces.create_review_link(
        workspace_id=ctx.workspace_id,
        actor_user_id=ctx.user_id,
        title=payload.title,
        brand_id=payload.brand_id,
        content_ids=payload.content_ids,
        allow_decision=payload.allow_decision,
        expires_hours=payload.expires_hours,
        brand_access_mode=ctx.brand_access_mode,
        allowed_brand_ids=ctx.allowed_brand_ids,
    )


@router.get("/api/v1/agency/review-links")
async def list_client_review_links(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    if not ctx.workspace_id:
        raise HTTPException(400, "No active workspace")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        q = db.query(ClientReviewLink).filter(ClientReviewLink.workspace_id == ctx.workspace_id)
        if ctx.brand_access_mode == "restricted":
            allowed = list(ctx.allowed_brand_ids or ())
            if not allowed:
                return []
            q = q.filter(ClientReviewLink.brand_id.in_(allowed))
        links = q.order_by(ClientReviewLink.created_at.desc()).limit(50).all()
        return [
            {
                "id": lnk.id,
                "title": lnk.title,
                "brand_id": lnk.brand_id,
                "content_ids": lnk.content_ids_json or [],
                "allow_decision": lnk.allow_decision,
                "expires_at": lnk.expires_at.isoformat() if lnk.expires_at else None,
                "revoked": lnk.revoked_at is not None,
                "last_accessed_at": lnk.last_accessed_at.isoformat() if lnk.last_accessed_at else None,
                "created_at": lnk.created_at.isoformat() if lnk.created_at else None,
            }
            for lnk in links
        ]


@router.delete("/api/v1/agency/review-links/{link_id}")
async def revoke_client_review_link(request: Request, link_id: str):
    ctx = request.app.state.auth.require_session(request, write=True, capability="review_link")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        link = (
            db.query(ClientReviewLink)
            .filter(ClientReviewLink.id == link_id, ClientReviewLink.workspace_id == ctx.workspace_id)
            .first()
        )
        if not link:
            raise HTTPException(404, "Review link not found")
        AuthService.assert_brand_permission(db, ctx, link.brand_id, "view")
        link.revoked_at = datetime.now(timezone.utc)
        db.flush()
    return {"status": "revoked", "id": link_id}


@router.get("/api/v1/review-links/{token}")
async def public_review_portal(request: Request, token: str):
    if request.app.state.config.is_demo:
        raise HTTPException(503, "Demo mode has no live review portals")
    auth = request.app.state.auth
    auth.public_portal_limiter.consume(auth.client_ip(request))
    return request.app.state.workspaces.get_public_review_portal(token)


@router.post("/api/v1/review-links/{token}/decision")
async def public_review_decision(request: Request, token: str, payload: PublicReviewDecisionIn):
    if request.app.state.config.is_demo:
        raise HTTPException(503, "Demo mode has no live review portals")
    auth = request.app.state.auth
    auth.validate_origin(request)
    auth.public_portal_limiter.consume(auth.client_ip(request))
    return request.app.state.workspaces.submit_public_review_decision(
        token=token,
        content_id=payload.content_id,
        decision=payload.decision,
        comment=payload.comment,
        reviewer_name=payload.reviewer_name,
    )


@router.get("/api/v1/agency/report")
async def agency_portfolio_report(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    return request.app.state.workspaces.get_agency_report(user_id=ctx.user_id)


@router.get("/api/v1/agency/shared-calendar")
async def agency_shared_calendar(request: Request, brand_id: str | None = None):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        jobs = list_owned(
            db,
            PublishJob,
            ctx.user_id,
            workspace_id=ctx.workspace_id,
            allowed_brand_ids=ctx.allowed_brand_ids,
            brand_access_mode=ctx.brand_access_mode,
        )
        if brand_id:
            jobs = [j for j in jobs if j.brand_id == brand_id]
        return {"workspace_id": ctx.workspace_id, "items": [serialize_job(j) for j in jobs]}


# ------------------------------------------------------------------
# IN-APP & CONFIGURABLE EMAIL NOTIFICATIONS
# ------------------------------------------------------------------
@router.get("/api/v1/notifications")
async def list_notifications(request: Request, limit: int = 50):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        rows = (
            db.query(Notification)
            .filter(
                Notification.user_id == ctx.user_id,
                (Notification.workspace_id == ctx.workspace_id) | (Notification.workspace_id.is_(None)),
            )
            .order_by(Notification.created_at.desc())
            .limit(max(1, min(100, limit)))
            .all()
        )
        unread = sum(1 for r in rows if r.read_at is None)
        return {
            "unread_count": unread,
            "notifications": [
                {
                    "id": n.id,
                    "event_type": n.event_type,
                    "severity": n.severity,
                    "title": n.title,
                    "message": n.message,
                    "resource_type": n.resource_type,
                    "resource_id": n.resource_id,
                    "read": n.read_at is not None,
                    "email_status": n.email_status,
                    "created_at": n.created_at.isoformat() if n.created_at else None,
                }
                for n in rows
            ],
        }


@router.post("/api/v1/notifications/{notification_id}/read")
async def mark_notification_read(request: Request, notification_id: str):
    ctx = request.app.state.auth.require_session(request, write=True)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        ntf = (
            db.query(Notification)
            .filter(Notification.id == notification_id, Notification.user_id == ctx.user_id)
            .first()
        )
        if not ntf:
            raise HTTPException(404, "Notification not found")
        ntf.read_at = datetime.now(timezone.utc)
        db.flush()
    return {"status": "read", "id": notification_id}


@router.post("/api/v1/notifications/read-all")
async def mark_all_notifications_read(request: Request):
    ctx = request.app.state.auth.require_session(request, write=True)
    now = datetime.now(timezone.utc)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        db.query(Notification).filter(
            Notification.user_id == ctx.user_id,
            Notification.workspace_id == ctx.workspace_id,
            Notification.read_at.is_(None),
        ).update({Notification.read_at: now}, synchronize_session=False)
    return {"status": "ok"}


@router.get("/api/v1/notifications/preferences")
async def get_notification_preferences(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    if not ctx.workspace_id:
        raise HTTPException(400, "No active workspace")
    return request.app.state.notifications.get_or_create_preferences(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id
    )


@router.put("/api/v1/notifications/preferences")
async def update_notification_preferences(request: Request, payload: NotificationPreferencesIn):
    ctx = request.app.state.auth.require_session(request, write=True)
    if not ctx.workspace_id:
        raise HTTPException(400, "No active workspace")
    return request.app.state.notifications.update_preferences(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        in_app_enabled=payload.in_app_enabled,
        email_enabled=payload.email_enabled,
        email_address=payload.email_address,
        events=payload.events,
    )


# ------------------------------------------------------------------
# WORKSPACE AUDIT LOGS, MONITORING & USAGE
# ------------------------------------------------------------------
@router.get("/api/v1/admin/audit-logs")
async def admin_audit_logs(request: Request, limit: int = 100):
    ctx = request.app.state.auth.require_session(request, write=False, capability="view_audit")
    if not ctx.workspace_id:
        raise HTTPException(400, "No active workspace")
    data = request.app.state.workspaces.get_admin_audit_data(ctx.workspace_id, limit=min(250, limit))
    return {"workspace_id": ctx.workspace_id, "audit_logs": data["audit_logs"]}


@router.get("/api/v1/admin/activity")
@router.get("/api/v1/admin/monitoring")
async def admin_monitoring_and_activity(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False, capability="view_audit")
    if not ctx.workspace_id:
        raise HTTPException(400, "No active workspace")
    audit = request.app.state.workspaces.get_admin_audit_data(ctx.workspace_id)
    usage = request.app.state.billing.get_workspace_usage(ctx.workspace_id)
    cfg = request.app.state.config
    db_ok = request.app.state.db.healthcheck()
    redis_status = "not_configured"
    queue_depth = 0
    if cfg.redis_url:
        try:
            import redis

            r = redis.Redis.from_url(cfg.redis_url, socket_connect_timeout=1, socket_timeout=1)
            redis_status = "ok" if r.ping() else "error"
            queue_depth = int(r.zcard("arq:queue") or 0) if redis_status == "ok" else 0
        except Exception:
            redis_status = "error"
    monitoring = dict(audit["monitoring"])
    monitoring.update(
        {
            "api_status": "ok",
            "database_ok": db_ok,
            "redis_status": redis_status,
            "queue_depth": queue_depth,
        }
    )
    if not db_ok:
        monitoring["alerts"] = list(monitoring.get("alerts", [])) + [
            {"code": "database_failure", "severity": "danger", "message": "Database health check failed."}
        ]
    return {
        "workspace_id": ctx.workspace_id,
        "monitoring": monitoring,
        "account_history": audit["account_history"],
        "publishing_history": audit["publishing_history"],
        "recent_activity": audit["audit_logs"][:30],
        "usage": usage,
    }


@router.get("/api/v1/admin/usage")
async def workspace_usage_view(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    if not ctx.workspace_id:
        raise HTTPException(400, "No active workspace")
    return request.app.state.billing.get_workspace_usage(ctx.workspace_id)


# ------------------------------------------------------------------
# PRIVACY CONTROLS, DATA EXPORT & ACCOUNT DELETION
# ------------------------------------------------------------------
@router.get("/api/v1/privacy/export")
async def export_data(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    if not ctx.workspace_id:
        raise HTTPException(400, "No active workspace")
    return request.app.state.workspaces.export_workspace_data(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, role=ctx.workspace_role
    )


@router.get("/api/v1/privacy/settings")
async def get_privacy_settings(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        wks = db.query(Workspace).filter(Workspace.id == ctx.workspace_id).first()
        return wks.privacy_settings_json if wks else {}


@router.put("/api/v1/privacy/settings")
async def update_privacy_settings(request: Request, payload: PrivacySettingsIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="manage_privacy")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        wks = db.query(Workspace).filter(Workspace.id == ctx.workspace_id).first()
        if not wks:
            raise HTTPException(404, "Workspace not found")
        wks.privacy_settings_json = payload.model_dump()
        db.flush()
        return wks.privacy_settings_json


@router.delete("/api/v1/account")
async def delete_my_account(request: Request, response: Response, payload: AccountDeleteIn | None = None):
    ctx = request.app.state.auth.require_session(request, write=True)
    body = payload or AccountDeleteIn()
    res = request.app.state.workspaces.delete_user_account(
        user_id=ctx.user_id,
        password=body.password,
        confirm_phrase=body.confirm_phrase,
    )
    response.delete_cookie(
        SESSION_COOKIE,
        path="/",
        secure=request.app.state.config.cookie_secure,
        samesite="strict",
    )
    return res
