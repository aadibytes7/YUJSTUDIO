"""ARQ background workers for scheduled publishing, token refresh, insights sync, and cleanup."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from arq.connections import RedisSettings

from app.config.settings import Config
from app.db.session import DatabaseManager
from app.models.entities import InstagramAccount, PublishJob
from app.security.crypto import TokenCipher
from app.services.instagram_insights import InstagramInsightsService
from app.services.instagram_oauth import InstagramOAuthService
from app.services.instagram_publishing import InstagramPublishingService
from app.services.media_storage import MediaStorageService
from app.services.notification_service import NotificationService
from app.services.scheduling_service import SchedulingService


def _build_services(config: Config | None = None) -> dict[str, Any]:
    cfg = config or Config.from_env()
    db = DatabaseManager(cfg.effective_database_url)
    db.create_all()
    cipher = TokenCipher(cfg.token_encryption_keys, fallback_secret=cfg.effective_session_secret)
    notifications = NotificationService(cfg, db)
    oauth = InstagramOAuthService(cfg, db, cipher, notifications=notifications)
    uploads_dir = Path(__file__).resolve().parents[3] / "frontend" / "uploads"
    storage = MediaStorageService(cfg, db, uploads_dir)
    publisher = InstagramPublishingService(cfg)
    scheduler = SchedulingService(cfg, db, oauth, storage, publisher, notifications=notifications)
    insights = InstagramInsightsService(cfg, db, oauth)
    return {
        "config": cfg,
        "db": db,
        "notifications": notifications,
        "oauth": oauth,
        "storage": storage,
        "publisher": publisher,
        "scheduler": scheduler,
        "insights": insights,
    }


async def run_due_publish_jobs(ctx: dict) -> int:
    services = ctx.get("services") or _build_services()
    scheduler: SchedulingService = services["scheduler"]
    due_ids = scheduler.get_due_job_ids(limit=25)
    processed = 0
    for job_id in due_ids:
        await scheduler.execute_publish_job(job_id, worker_id="arq-worker")
        processed += 1
    return processed


async def refresh_expiring_tokens(ctx: dict) -> int:
    services = ctx.get("services") or _build_services()
    db: DatabaseManager = services["db"]
    oauth: InstagramOAuthService = services["oauth"]
    notifications: NotificationService = services["notifications"]
    now = datetime.now(timezone.utc)
    threshold = now + timedelta(days=15)
    warn_threshold = now + timedelta(days=7)

    refreshed = 0
    with db.session(system_worker=True) as s:
        accounts = (
            s.query(InstagramAccount)
            .filter(
                InstagramAccount.status == "connected",
                InstagramAccount.eligible.is_(True),
                InstagramAccount.token_expires_at.is_not(None),
                InstagramAccount.token_expires_at <= threshold,
            )
            .all()
        )
        targets = [(a.user_id, a.workspace_id, a.id, a.username, a.token_expires_at) for a in accounts]

    for user_id, wks_id, acc_id, uname, exp_at in targets:
        try:
            res = await oauth.refresh_account_token(user_id=user_id, account_id=acc_id, workspace_id=wks_id)
            if res.get("refreshed"):
                refreshed += 1
        except Exception:
            if exp_at and exp_at.replace(tzinfo=timezone.utc) <= warn_threshold:
                notifications.emit(
                    workspace_id=wks_id,
                    user_id=user_id,
                    event_type="instagram_token_expiring",
                    severity="warning",
                    title=f"Instagram token expiring for @{uname}",
                    message=f"Automatic token refresh failed for @{uname}. Please reconnect before {exp_at.isoformat()}.",
                    resource_type="instagram_account",
                    resource_id=acc_id,
                )
            continue
    return refreshed


async def sync_all_insights(ctx: dict) -> int:
    services = ctx.get("services") or _build_services()
    db: DatabaseManager = services["db"]
    insights: InstagramInsightsService = services["insights"]
    synced = 0
    with db.session(system_worker=True) as s:
        accounts = (
            s.query(InstagramAccount)
            .filter(InstagramAccount.status == "connected", InstagramAccount.eligible.is_(True))
            .all()
        )
        acc_targets = [(a.user_id, a.workspace_id, a.id) for a in accounts]
        jobs = (
            s.query(PublishJob)
            .filter(PublishJob.status == "PUBLISHED", PublishJob.remote_media_id.is_not(None))
            .order_by(PublishJob.published_at.desc())
            .limit(50)
            .all()
        )
        media_targets = [(j.user_id, j.workspace_id, j.instagram_account_id, j.remote_media_id, j.content_id) for j in jobs]

    for user_id, wks_id, acc_id in acc_targets:
        try:
            await insights.sync_account_insights(user_id=user_id, account_id=acc_id, workspace_id=wks_id)
            synced += 1
        except Exception:
            continue

    for user_id, wks_id, acc_id, media_id, content_id in media_targets:
        try:
            await insights.sync_media_insights(
                user_id=user_id, account_id=acc_id, remote_media_id=media_id, content_id=content_id, workspace_id=wks_id
            )
            synced += 1
        except Exception:
            continue
    return synced


async def cleanup_abandoned_media(ctx: dict) -> dict:
    services = ctx.get("services") or _build_services()
    storage: MediaStorageService = services["storage"]
    db: DatabaseManager = services["db"]
    now = datetime.now(timezone.utc)
    media_cleaned = storage.cleanup_abandoned_uploads(max_age_hours=24)
    with db.session(system_worker=True) as s:
        from app.models.entities import OAuthState, UserSession

        sessions_pruned = int(s.query(UserSession).filter(UserSession.expires_at < now).delete() or 0)
        states_pruned = int(s.query(OAuthState).filter(OAuthState.expires_at < now).delete() or 0)
    return {"media_abandoned": media_cleaned, "sessions_pruned": sessions_pruned, "states_pruned": states_pruned}


async def startup(ctx: dict) -> None:
    ctx["services"] = _build_services()


class WorkerSettings:
    functions = [run_due_publish_jobs, refresh_expiring_tokens, sync_all_insights, cleanup_abandoned_media]
    on_startup = startup

    @staticmethod
    def redis_settings() -> RedisSettings:
        url = Config.from_env().redis_url or "redis://127.0.0.1:6379/0"
        return RedisSettings.from_dsn(url)
