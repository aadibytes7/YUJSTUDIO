"""YUJ STUDIO V2.0 FastAPI application factory."""
from __future__ import annotations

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
from app.services.instagram_insights import InstagramInsightsService
from app.services.instagram_oauth import InstagramOAuthService
from app.services.instagram_publishing import InstagramPublishingService
from app.services.marketing_intelligence import MarketingIntelligenceService
from app.services.media_storage import MediaStorageService
from app.services.notification_service import NotificationService
from app.services.scheduling_service import SchedulingService
from app.services.workspace_service import WorkspaceService


def _resolve_frontend_dir() -> Path:
    here = Path(__file__).resolve().parents[1]  # backend/
    if (here.parent / "frontend" / "index.html").exists():
        return here.parent / "frontend"
    return here


def create_app(settings: Config | None = None) -> FastAPI:
    config = settings or Config.from_env()
    config.validate()

    frontend_dir = _resolve_frontend_dir()
    uploads_dir = frontend_dir / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)

    db = DatabaseManager(config.effective_database_url)
    db.create_all()

    cipher = TokenCipher(
        config.token_encryption_keys,
        fallback_secret="" if config.resolved_mode == EnvMode.PRODUCTION else config.effective_session_secret,
    )
    auth_service = AuthService(config, db)
    if config.is_live and config.console_password:
        auth_service.ensure_default_admin()

    notification_service = NotificationService(config, db)
    billing_service = BillingService(config, db)
    workspace_service = WorkspaceService(config, db, billing_service, notification_service)

    oauth_service = InstagramOAuthService(config, db, cipher, notifications=notification_service)
    storage_service = MediaStorageService(config, db, uploads_dir)
    publishing_service = InstagramPublishingService(config)
    approval_service = ApprovalService(db, notifications=notification_service)
    scheduling_service = SchedulingService(
        config,
        db,
        oauth_service,
        storage_service,
        publishing_service,
        notifications=notification_service,
        billing=billing_service,
    )
    insights_service = InstagramInsightsService(config, db, oauth_service)
    compliance_service = ComplianceService(config, db, notifications=notification_service)
    intelligence_service = MarketingIntelligenceService(config, db, approvals=approval_service)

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
    app.state.storage = storage_service
    app.state.publisher = publishing_service
    app.state.approvals = approval_service
    app.state.scheduler = scheduling_service
    app.state.insights = insights_service
    app.state.compliance = compliance_service
    app.state.intelligence = intelligence_service
    app.state.outbound_transport = None

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        connect_extra = " ".join(config.allowed_origins)
        if config.supabase_url:
            connect_extra += f" {config.supabase_url.rstrip('/')}"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' https://cdn.tailwindcss.com; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com data:; "
            "img-src 'self' data: blob: https:; "
            "media-src 'self' blob: https:; "
            f"connect-src 'self' {connect_extra}; "
            "object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
        )
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    # Public static frontend files
    @app.get("/")
    async def home():
        return FileResponse(frontend_dir / "index.html", media_type="text/html", headers={"Cache-Control": "no-store"})

    @app.get("/styles.css")
    async def stylesheet():
        return FileResponse(frontend_dir / "styles.css", media_type="text/css")

    @app.get("/app.js")
    async def javascript():
        return FileResponse(frontend_dir / "app.js", media_type="text/javascript", headers={"Cache-Control": "no-cache"})

    @app.get("/engine15.html")
    async def engine15():
        return FileResponse(frontend_dir / "engine15.html", media_type="text/html", headers={"Cache-Control": "no-store"})

    @app.get("/assets/engine15-sample.png")
    async def sample_image():
        return FileResponse(frontend_dir / "assets" / "engine15-sample.png", media_type="image/png")

    @app.get("/src/{asset_path:path}")
    async def serve_frontend_src(asset_path: str):
        src_root = (frontend_dir / "src").resolve()
        candidate = (src_root / asset_path).resolve()
        if not candidate.is_relative_to(src_root) or not candidate.is_file():
            raise HTTPException(404, "Frontend module not found")
        media_type = "text/javascript" if candidate.suffix in (".js", ".mjs") else "text/css" if candidate.suffix == ".css" else "application/octet-stream"
        return FileResponse(candidate, media_type=media_type, headers={"Cache-Control": "no-cache"})

    # Register modular routers
    app.include_router(health.router)
    app.include_router(auth_router.router)
    app.include_router(workspaces.router)
    app.include_router(billing.router)
    app.include_router(saas.router)
    app.include_router(oauth.router)
    app.include_router(accounts.router)
    app.include_router(media.router)
    app.include_router(campaigns.router)
    app.include_router(approvals.router)
    app.include_router(publish.router)
    app.include_router(insights.router)
    app.include_router(intelligence.router)
    app.include_router(webhooks.router)
    app.include_router(proxy.router)

    return app


app = create_app()
