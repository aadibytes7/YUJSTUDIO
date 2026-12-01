"""Health check endpoints."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.config.settings import EnvMode
from app.models.entities import WorkerHeartbeat

router = APIRouter(tags=["health"])


@router.get("/health/live")
async def health_live(request: Request):
    cfg = request.app.state.config
    return {"status": "ok", "service": "yuj-studio", "mode": cfg.resolved_mode.value}


@router.get("/health/ready")
async def health_ready(request: Request):
    cfg = request.app.state.config
    db_ok = request.app.state.db.healthcheck()

    worker_status = "not_started"
    if not cfg.redis_url:
        redis_status = "not_configured"
        redis_ok = cfg.resolved_mode != EnvMode.PRODUCTION
    else:
        try:
            import redis

            client = redis.Redis.from_url(cfg.redis_url, socket_connect_timeout=2, socket_timeout=2)
            redis_ok = bool(client.ping())
            redis_status = "ok" if redis_ok else "error"
            if redis_ok and client.get("yuj:worker:heartbeat:latest"):
                worker_status = "ok"
        except Exception:
            redis_ok = False
            redis_status = "error"

    if db_ok and worker_status != "ok":
        try:
            cutoff = datetime.now(timezone.utc) - timedelta(seconds=cfg.worker_heartbeat_ttl_seconds)
            with request.app.state.db.session(system_worker=True) as db:
                hb = (
                    db.query(WorkerHeartbeat)
                    .filter(WorkerHeartbeat.status == "running")
                    .order_by(WorkerHeartbeat.last_heartbeat_at.desc())
                    .first()
                )
                if hb and hb.last_heartbeat_at:
                    last_hb = hb.last_heartbeat_at
                    if last_hb.tzinfo is None:
                        last_hb = last_hb.replace(tzinfo=timezone.utc)
                    worker_status = "ok" if last_hb >= cutoff else "stale"
        except Exception:
            pass

    ready = db_ok and redis_ok
    return JSONResponse(
        {
            "status": "ready" if ready else "degraded",
            "mode": cfg.resolved_mode.value,
            "database": "ok" if db_ok else "error",
            "redis": redis_status,
            "worker": worker_status,
        },
        status_code=200 if ready else 503,
    )
