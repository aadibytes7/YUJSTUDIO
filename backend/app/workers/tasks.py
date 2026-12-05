"""ARQ background workers for scheduled publishing, stale-job recovery, heartbeats, token refresh, insights sync, and cleanup."""
from __future__ import annotations

import json
import logging
import os
import socket
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from arq.connections import RedisSettings
from arq.cron import cron

from app.config.settings import Config, EnvMode
from app.db.session import DatabaseManager
from app.models.entities import InstagramAccount, PublishJob, WorkerHeartbeat
from app.security.crypto import TokenCipher
from app.services.instagram_insights import InstagramInsightsService
from app.services.instagram_oauth import InstagramOAuthService
from app.services.instagram_publishing import InstagramPublishingService
from app.services.media_storage import MediaStorageService
from app.services.notification_service import NotificationService
from app.services.scheduling_service import SchedulingService
from app.services.social_platforms import (
    MultiPlatformInsightsService,
    MultiPlatformOAuthService,
    MultiPlatformPublishingService,
)

logger = logging.getLogger("yuj.worker")
if not logger.handlers:
    logger.addHandler(logging.StreamHandler())
logger.setLevel(logging.INFO)


def _build_services(config: Config | None = None) -> dict[str, Any]:
    cfg = config or Config.from_env()
    cfg.validate()
    db = DatabaseManager(cfg.effective_database_url)
    if cfg.should_auto_create_tables:
        db.create_all()
    cipher = TokenCipher(
        cfg.token_encryption_keys,
        fallback_secret="" if cfg.resolved_mode == EnvMode.PRODUCTION else cfg.effective_session_secret,
    )
    notifications = NotificationService(cfg, db)
    oauth = InstagramOAuthService(cfg, db, cipher, notifications=notifications)
    social_oauth = MultiPlatformOAuthService(cfg, db, cipher, notifications=notifications)
    uploads_dir = Path(__file__).resolve().parents[3] / "frontend" / "uploads"
    storage = MediaStorageService(cfg, db, uploads_dir)
    publisher = InstagramPublishingService(cfg)
    social_publisher = MultiPlatformPublishingService(cfg)
    scheduler = SchedulingService(
        cfg,
        db,
        oauth,
        storage,
        publisher,
        notifications=notifications,
        social_oauth=social_oauth,
        social_publisher=social_publisher,
    )
    insights = InstagramInsightsService(cfg, db, oauth)
    social_insights = MultiPlatformInsightsService(cfg)
    return {
        "config": cfg,
        "db": db,
        "notifications": notifications,
        "oauth": oauth,
        "social_oauth": social_oauth,
        "storage": storage,
        "publisher": publisher,
        "social_publisher": social_publisher,
        "scheduler": scheduler,
        "insights": insights,
        "social_insights": social_insights,
    }


def _record_heartbeat(ctx: dict, *, status: str = "running", jobs_delta: int = 0) -> None:
    services = ctx.get("services")
    if not services:
        return
    db: DatabaseManager = services["db"]
    cfg: Config = services["config"]
    worker_id = ctx.get("worker_id") or f"arq-{socket.gethostname()}-{os.getpid()}"
    now = datetime.now(timezone.utc)
    try:
        with db.session(system_worker=True) as s:
            hb = s.query(WorkerHeartbeat).filter(WorkerHeartbeat.worker_id == worker_id).first()
            if not hb:
                hb = WorkerHeartbeat(
                    worker_id=worker_id,
                    hostname=socket.gethostname()[:120],
                    pid=os.getpid(),
                    status=status,
                    jobs_processed=max(0, jobs_delta),
                    last_heartbeat_at=now,
                    started_at=now,
                    metadata_json={"mode": cfg.resolved_mode.value},
                )
                s.add(hb)
            else:
                hb.status = status
                hb.last_heartbeat_at = now
                hb.jobs_processed = int(hb.jobs_processed or 0) + max(0, jobs_delta)
    except Exception as exc:
        logger.warning(json.dumps({"event": "worker_heartbeat_db_error", "error": str(exc)}))

    if cfg.redis_url:
        try:
            import redis

            r = redis.Redis.from_url(cfg.redis_url, socket_connect_timeout=2, socket_timeout=2)
            r.setex(
                f"yuj:worker:heartbeat:{worker_id}",
                cfg.worker_heartbeat_ttl_seconds,
                json.dumps({"worker_id": worker_id, "status": status, "ts": now.isoformat()}),
            )
            r.setex("yuj:worker:heartbeat:latest", cfg.worker_heartbeat_ttl_seconds, now.isoformat())
        except Exception:
            pass


async def emit_worker_heartbeat(ctx: dict) -> str:
    if not ctx.get("services"):
        ctx["services"] = _build_services()
    _record_heartbeat(ctx, status="running")
    return ctx.get("worker_id") or "arq-worker"


async def execute_single_publish_job(ctx: dict, job_id: str) -> str:
    services = ctx.get("services") or _build_services()
    scheduler: SchedulingService = services["scheduler"]
    worker_id = ctx.get("worker_id") or "arq-worker"
    job = await scheduler.execute_publish_job(job_id, worker_id=worker_id)
    _record_heartbeat(ctx, status="running", jobs_delta=1)
    logger.info(json.dumps({"event": "worker_job_executed", "job_id": job_id, "status": job.status, "worker_id": worker_id}))
    return job.status


async def run_due_publish_jobs(ctx: dict) -> int:
    services = ctx.get("services") or _build_services()
    scheduler: SchedulingService = services["scheduler"]
    notifications: NotificationService = services["notifications"]
    worker_id = ctx.get("worker_id") or "arq-worker"
    try:
        scheduler.emit_upcoming_publish_reminders(window_minutes=30)
    except Exception:
        pass
    due_ids = scheduler.get_due_job_ids(limit=25)
    processed = 0
    for job_id in due_ids:
        try:
            await scheduler.execute_publish_job(job_id, worker_id=worker_id)
            processed += 1
        except Exception as exc:
            logger.error(json.dumps({"event": "worker_job_exception", "job_id": job_id, "error": str(exc)}))
            notifications.emit(
                workspace_id=None,
                event_type="worker_failed",
                severity="danger",
                title="Background worker execution error",
                message=f"Worker {worker_id} encountered an unexpected error on job {job_id}: {exc}",
                resource_type="publish_job",
                resource_id=job_id,
            )
    _record_heartbeat(ctx, status="running", jobs_delta=processed)
    if processed:
        logger.info(json.dumps({"event": "worker_due_jobs_processed", "count": processed, "worker_id": worker_id}))
    return processed


async def recover_stale_jobs_task(ctx: dict) -> dict[str, int]:
    services = ctx.get("services") or _build_services()
    scheduler: SchedulingService = services["scheduler"]
    stats = await scheduler.recover_stale_jobs(limit=25)
    _record_heartbeat(ctx, status="running")
    if any(stats.values()):
        logger.info(json.dumps({"event": "worker_stale_jobs_recovered", "stats": stats}))
    return stats


async def refresh_expiring_tokens(ctx: dict) -> int:
    services = ctx.get("services") or _build_services()
    db: DatabaseManager = services["db"]
    oauth: InstagramOAuthService = services["oauth"]
    social_oauth: MultiPlatformOAuthService | None = services.get("social_oauth")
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
        targets = [(a.user_id, a.workspace_id, a.id, a.username, a.platform or "instagram", a.token_expires_at) for a in accounts]

    for user_id, wks_id, acc_id, uname, plat, exp_at in targets:
        try:
            if plat.lower() == "instagram":
                res = await oauth.refresh_account_token(user_id=user_id, account_id=acc_id, workspace_id=wks_id)
            elif social_oauth is not None:
                res = await social_oauth.refresh_account_token(user_id=user_id, account_id=acc_id, workspace_id=wks_id)
            else:
                res = {"refreshed": False}
            if res.get("refreshed"):
                refreshed += 1
        except Exception:
            if exp_at and exp_at.replace(tzinfo=timezone.utc) <= warn_threshold:
                notifications.emit(
                    workspace_id=wks_id,
                    user_id=user_id,
                    event_type="instagram_token_expiring",
                    severity="warning",
                    title=f"{plat.capitalize()} token expiring for @{uname}",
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
    ctx["worker_id"] = f"arq-{socket.gethostname()}-{os.getpid()}"
    services = _build_services()
    ctx["services"] = services
    _record_heartbeat(ctx, status="running")
    try:
        stats = await services["scheduler"].recover_stale_jobs(limit=25)
        if any(stats.values()):
            logger.info(json.dumps({"event": "worker_startup_recovery", "stats": stats}))
    except Exception as exc:
        logger.warning(json.dumps({"event": "worker_startup_recovery_error", "error": str(exc)}))


async def shutdown(ctx: dict) -> None:
    _record_heartbeat(ctx, status="stopped")


class WorkerSettings:
    functions = [
        execute_single_publish_job,
        run_due_publish_jobs,
        recover_stale_jobs_task,
        emit_worker_heartbeat,
        refresh_expiring_tokens,
        sync_all_insights,
        cleanup_abandoned_media,
    ]
    cron_jobs = [
        cron(run_due_publish_jobs, second={0, 30}, run_at_startup=True),
        cron(recover_stale_jobs_task, second=15, run_at_startup=True),
        cron(emit_worker_heartbeat, second={0, 30}, run_at_startup=True),
        cron(refresh_expiring_tokens, hour={0, 6, 12, 18}, minute=5),
        cron(sync_all_insights, minute=20),
        cron(cleanup_abandoned_media, hour=3, minute=15),
    ]
    on_startup = startup
    on_shutdown = shutdown
    max_jobs = 10
    job_timeout = 300
    keep_result = 300

    # ARQ passes the class attribute directly to Worker; it does not invoke a method.
    redis_settings = RedisSettings.from_dsn(Config.from_env().redis_url or "redis://127.0.0.1:6379/0")
