"""YUJ STUDIO V2.0 Gateway compatibility entrypoint.

Re-exports the modular FastAPI application from `app.main`, `Config` from `app.config`,
and allowlist helpers so existing ASGI servers (`uvicorn gateway:app`) and tests
continue to import cleanly.
"""
from __future__ import annotations

import sys
from pathlib import Path

_BACKEND_DIR = str(Path(__file__).resolve().parent)
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from app.config.settings import Config, EnvMode, valid_upstream  # noqa: E402
from app.main import app, create_app  # noqa: E402
from app.routers.proxy import ALLOWED_RENDERER, ALLOWED_SOCIAL, allowlisted  # noqa: E402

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
