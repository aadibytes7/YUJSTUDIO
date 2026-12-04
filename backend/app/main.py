"""YUJ STUDIO V2.0 FastAPI application factory."""
from __future__ import annotations

import json
import logging
import mimetypes
import os
import secrets
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.config.settings import Config, EnvMode
from app.db.session import DatabaseManager
from app.routers import (
    accounts,
    approvals,
    auth as auth_router,
    billing,
    campaigns,
    creative,
    health,
    insights,
    intelligence,
    media,
    oauth,
    proxy,
    publish,
    saas,
    webhooks,
    workspaces,
)
from app.security.auth import AuthService
from app.security.crypto import TokenCipher
from app.services.approval_service import ApprovalService
from app.services.billing_service import BillingService
from app.services.compliance_service import ComplianceService
from app.services.creative_studio import CreativeStudioService
from app.services.instagram_insights import InstagramInsightsService
from app.services.instagram_oauth import InstagramOAuthService
from app.services.instagram_publishing import InstagramPublishingService
from app.services.intelligence_automation import IntelligenceAutomationService
from app.services.marketing_intelligence import MarketingIntelligenceService
from app.services.media_storage import MediaStorageService
from app.services.notification_service import NotificationService
from app.services.scheduling_service import SchedulingService
from app.services.social_platforms import (
    MultiPlatformInsightsService,
    MultiPlatformOAuthService,
    MultiPlatformPublishingService,
)
from app.services.workspace_service import WorkspaceService


def _resolve_frontend_dir() -> Path:
    here = Path(__file__).resolve().parents[1]  # backend/
    repo_root = here.parent
    override = os.getenv("YUJ_FRONTEND_DIR", "").strip()
    if override:
        custom = Path(override).expanduser().resolve()
        if (custom / "index.html").is_file():
            return custom
    legacy_flag = os.getenv("YUJ_FRONTEND_LEGACY", "").strip().lower() in ("1", "true", "yes")
    legacy_dir = repo_root / "frontend"
    flutter_web_dir = repo_root / "frontend_flutter" / "build" / "web"
    if legacy_flag and (legacy_dir / "index.html").is_file():
        return legacy_dir
    if (flutter_web_dir / "index.html").is_file():
        return flutter_web_dir
    if (legacy_dir / "index.html").is_file():
        return legacy_dir
    return here


def _resolve_uploads_dir(frontend_dir: Path) -> Path:
    repo_root = Path(__file__).resolve().parents[2]
    if (repo_root / "frontend").is_dir():
        return repo_root / "frontend" / "uploads"
    return frontend_dir / "uploads"


def _configure_logging(config: Config) -> logging.Logger:
    logger = logging.getLogger("yuj")
    if not logger.handlers:
        handler = logging.StreamHandler()
        logger.addHandler(handler)
    logger.setLevel(logging.INFO if config.resolved_mode == EnvMode.PRODUCTION else logging.DEBUG)
    return logger


def create_app(settings: Config | None = None) -> FastAPI:
    config = settings or Config.from_env()
    config.validate()
    logger = _configure_logging(config)

    frontend_dir = _resolve_frontend_dir()
    uploads_dir = _resolve_uploads_dir(frontend_dir)
    uploads_dir.mkdir(parents=True, exist_ok=True)

    db = DatabaseManager(config.effective_database_url)
    if config.should_auto_create_tables:
        db.create_all()

    cipher = TokenCipher(
        config.token_encryption_keys,
        fallback_secret="" if config.resolved_mode == EnvMode.PRODUCTION else config.effective_session_secret,
    )
    auth_service = AuthService(config, db)
    if config.is_live and config.console_password:
        try:
            auth_service.ensure_default_admin()
        except Exception as exc:
            logger.warning(json.dumps({"event": "default_admin_seed_deferred", "reason": str(exc)}))

    notification_service = NotificationService(config, db)
    billing_service = BillingService(config, db)
    workspace_service = WorkspaceService(config, db, billing_service, notification_service)

    oauth_service = InstagramOAuthService(config, db, cipher, notifications=notification_service)
    social_oauth_service = MultiPlatformOAuthService(config, db, cipher, notifications=notification_service)
    storage_service = MediaStorageService(config, db, uploads_dir)
    publishing_service = InstagramPublishingService(config)
    social_publishing_service = MultiPlatformPublishingService(config)
    approval_service = ApprovalService(db, notifications=notification_service)
    scheduling_service = SchedulingService(
        config,
        db,
        oauth_service,
        storage_service,
        publishing_service,
        notifications=notification_service,
        billing=billing_service,
        social_oauth=social_oauth_service,
        social_publisher=social_publishing_service,
    )
    insights_service = InstagramInsightsService(config, db, oauth_service)
    social_insights_service = MultiPlatformInsightsService(config)
    compliance_service = ComplianceService(config, db, notifications=notification_service)
    intelligence_service = MarketingIntelligenceService(config, db, approvals=approval_service)
    intelligence_auto_service = IntelligenceAutomationService(config, db, intelligence_service, scheduling_service)
    creative_service = CreativeStudioService(config, db, storage_service)

    app = FastAPI(
        title="YUJ STUDIO V2.0",
        docs_url=None if config.resolved_mode == EnvMode.PRODUCTION else "/docs",
        redoc_url=None,
        openapi_url=None if config.resolved_mode == EnvMode.PRODUCTION else "/openapi.json",
    )

    # Explicit CORS origins ONLY — never wildcard '*' with credentials
    allowed_origins = config.allowed_origins
    if allowed_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=allowed_origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["Content-Type", "X-CSRF-Token", "Authorization", "X-YUJ-Workspace-Id"],
        )

    app.state.config = config
    app.state.db = db
    app.state.cipher = cipher
    app.state.auth = auth_service
    app.state.billing = billing_service
    app.state.notifications = notification_service
    app.state.workspaces = workspace_service
    app.state.oauth = oauth_service
    app.state.social_oauth = social_oauth_service
    app.state.storage = storage_service
    app.state.publisher = publishing_service
    app.state.social_publisher = social_publishing_service
    app.state.approvals = approval_service
    app.state.scheduler = scheduling_service
    app.state.insights = insights_service
    app.state.social_insights = social_insights_service
    app.state.compliance = compliance_service
    app.state.intelligence = intelligence_service
    app.state.intelligence_auto = intelligence_auto_service
    app.state.creative = creative_service
    app.state.outbound_transport = None

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        req_id = request.headers.get("X-Request-ID") or f"req_{secrets.token_hex(8)}"
        start = time.monotonic()
        response = await call_next(request)
        elapsed_ms = round((time.monotonic() - start) * 1000, 2)
        response.headers["X-Request-ID"] = req_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if config.resolved_mode == EnvMode.PRODUCTION or config.cookie_secure:
            response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
        connect_extra = " ".join(config.allowed_origins)
        if config.supabase_url:
            connect_extra += f" {config.supabase_url.rstrip('/')}"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval' https://cdn.tailwindcss.com; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com data:; "
            "img-src 'self' data: blob: https:; "
            "media-src 'self' blob: https:; "
            f"connect-src 'self' https://fonts.googleapis.com https://fonts.gstatic.com {connect_extra}; "
            "object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
        )
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        if request.url.path != "/health/live":
            logger.info(
                json.dumps(
                    {
                        "event": "http_request",
                        "request_id": req_id,
                        "method": request.method,
                        "path": request.url.path,
                        "status": response.status_code,
                        "duration_ms": elapsed_ms,
                    }
                )
            )
        return response

    # Register modular API, health, media, and webhook routers FIRST (strict precedence over SPA fallback)
    app.include_router(health.router)
    app.include_router(auth_router.router)
    app.include_router(workspaces.router)
    app.include_router(billing.router)
    app.include_router(saas.router)
    app.include_router(oauth.router)
    app.include_router(oauth.social_router)
    app.include_router(accounts.router)
    app.include_router(media.router)
    app.include_router(campaigns.router)
    app.include_router(approvals.router)
    app.include_router(publish.router)
    app.include_router(insights.router)
    app.include_router(intelligence.router)
    app.include_router(creative.router)
    app.include_router(webhooks.router)
    app.include_router(proxy.router)

    # Static frontend assets & SPA fallback (Flutter Web in production, vanilla frontend as fallback)
    frontend_root = frontend_dir.resolve()
    mimetypes.add_type("application/wasm", ".wasm")
    mimetypes.add_type("text/javascript", ".mjs")
    _static_asset_exts = {
        ".js", ".mjs", ".css", ".map", ".wasm", ".png", ".jpg", ".jpeg",
        ".webp", ".svg", ".ico", ".json", ".ttf", ".otf", ".woff", ".woff2",
        ".txt", ".xml", ".html",
    }
    _no_cache_files = {
        "index.html",
        "flutter_bootstrap.js",
        "flutter_service_worker.js",
        "main.dart.js",
        "version.json",
        "app.js",
    }

    @app.get("/")
    async def home():
        return FileResponse(
            frontend_root / "index.html",
            media_type="text/html",
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/{asset_path:path}")
    async def serve_frontend_spa(asset_path: str):
        clean_path = asset_path.lstrip("/")
        if clean_path.startswith(("api/", "health/", "uploads/")) or clean_path in ("api", "health", "uploads"):
            raise HTTPException(404, "Not found")

        candidate = (frontend_root / clean_path).resolve()
        if candidate.is_relative_to(frontend_root) and candidate.is_file():
            guessed_type, _ = mimetypes.guess_type(str(candidate))
            headers = {"Cache-Control": "no-cache"} if candidate.name in _no_cache_files else {}
            return FileResponse(
                candidate,
                media_type=guessed_type or "application/octet-stream",
                headers=headers,
            )

        if Path(clean_path).suffix.lower() in _static_asset_exts:
            raise HTTPException(404, "Static asset not found")

        index_file = frontend_root / "index.html"
        if not index_file.is_file():
            raise HTTPException(404, "Frontend entrypoint not found")
        return FileResponse(
            index_file,
            media_type="text/html",
            headers={"Cache-Control": "no-store"},
        )

    return app


app = create_app()
