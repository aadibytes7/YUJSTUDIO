"""YUJ STUDIO V2.0 Gateway compatibility entrypoint.

Re-exports the modular FastAPI application from `app.main`, `Config` from `app.config`,
and allowlist helpers so existing ASGI servers (`uvicorn gateway:app`) and tests
continue to import cleanly.
"""
from __future__ import annotations

from app.config.settings import Config, EnvMode, valid_upstream
from app.main import app, create_app
from app.routers.proxy import ALLOWED_RENDERER, ALLOWED_SOCIAL, allowlisted

__all__ = [
    "ALLOWED_RENDERER",
    "ALLOWED_SOCIAL",
    "Config",
    "EnvMode",
    "allowlisted",
    "app",
    "create_app",
    "valid_upstream",
]
