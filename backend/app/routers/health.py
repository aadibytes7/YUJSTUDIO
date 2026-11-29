"""Health check endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.config.settings import EnvMode

router = APIRouter(tags=["health"])


@router.get("/health/live")
async def health_live(request: Request):
    cfg = request.app.state.config
    return {"status": "ok", "service": "yuj-studio", "mode": cfg.resolved_mode.value}


@router.get("/health/ready")
async def health_ready(request: Request):
    cfg = request.app.state.config
    db_ok = request.app.state.db.healthcheck()

    if not cfg.redis_url:
        redis_status = "not_configured"
        redis_ok = cfg.resolved_mode != EnvMode.PRODUCTION
    else:
        try:
            import redis

            client = redis.Redis.from_url(cfg.redis_url, socket_connect_timeout=2)
            redis_ok = bool(client.ping())
            redis_status = "ok" if redis_ok else "error"
        except Exception:
            redis_ok = False
            redis_status = "error"

    ready = db_ok and redis_ok
    return JSONResponse(
        {
            "status": "ready" if ready else "degraded",
            "mode": cfg.resolved_mode.value,
            "database": "ok" if db_ok else "error",
            "redis": redis_status,
        },
        status_code=200 if ready else 503,
    )
