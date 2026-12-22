"""Application configuration and strict environment mode separation."""
from __future__ import annotations

import os
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from urllib.parse import urlsplit


class EnvMode(str, Enum):
    DEMO = "demo"
    DEVELOPMENT = "development"
    PRODUCTION = "production"


def valid_upstream(url: str, allow_http: bool) -> str:
    url = url.rstrip("/")
    parts = urlsplit(url)
    if (
        not parts.hostname
        or parts.username
        or parts.password
        or parts.fragment
        or parts.query
        or parts.path not in ("", "/")
    ):
        raise ValueError("Upstream must be an explicit origin URL without path, credentials, query or fragment")
    if parts.scheme != "https":
        if not allow_http or parts.scheme != "http":
            raise ValueError("Upstream URL must use HTTPS except explicitly permitted local test setups")
    return url


def _parse_bool(val: str | None, default: bool = False) -> bool:
    if val is None or val == "":
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


def _normalize_public_base_url(raw: str) -> str:
    val = (raw or "").strip().strip('"').strip("'").strip().rstrip("/")
    if not val:
        return ""
    if "://" not in val:
        host_part = val.split("/", 1)[0].split(":", 1)[0].lower()
        scheme = "http" if host_part in ("localhost", "127.0.0.1") else "https"
        val = f"{scheme}://{val}"
    return val


@dataclass(frozen=True)
class Config:
    env_mode: str = ""
    database_url: str = ""
    redis_url: str = ""
    social_base_url: str = ""
    social_api_key: str = ""
    renderer_base_url: str = ""
    renderer_api_key: str = ""
    console_password: str = ""
    session_secret: str = ""
    token_encryption_keys: str = ""
    console_origin: str = ""
    cookie_secure: bool = True
    allow_http_upstream: bool = False
    public_base_url: str = ""

    # Meta / Instagram API with Instagram Login
    instagram_app_id: str = ""
    instagram_app_secret: str = ""
    instagram_redirect_uri: str = ""
    meta_graph_api_version: str = "v22.0"
    meta_webhook_verify_token: str = ""
    meta_app_secret: str = ""

    # Multi-Platform Official OAuth (Facebook Pages, LinkedIn, YouTube)
    facebook_app_id: str = ""
    facebook_app_secret: str = ""
    facebook_redirect_uri: str = ""
    linkedin_client_id: str = ""
    linkedin_client_secret: str = ""
    linkedin_redirect_uri: str = ""
    youtube_client_id: str = ""
    youtube_client_secret: str = ""
    youtube_redirect_uri: str = ""
    youtube_api_key: str = ""

    # Supabase Storage
    supabase_url: str = ""
    supabase_service_key: str = ""
    supabase_storage_bucket: str = "yuj-media-assets"
    signed_url_ttl_seconds: int = 3600

    # AI & Media Limits
    gemini_api_key: str = ""
    max_image_bytes: int = 8 * 1024 * 1024
    max_video_bytes: int = 300 * 1024 * 1024

    # Database Migrations, Proxy & Worker Reliability
    auto_create_tables: bool | None = None
    trusted_proxies: str = ""
    worker_heartbeat_ttl_seconds: int = 90
    stale_job_lock_minutes: int = 10

    # SaaS Billing (Stripe) & Plan Overrides
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_price_ids_json: str = ""
    plan_limits_json: str = ""

    # Configurable Email Notifications (SMTP or Resend HTTP)
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    resend_api_key: str = ""

    @property
    def resolved_mode(self) -> EnvMode:
        raw = (self.env_mode or "").strip().lower()
        if raw in (EnvMode.DEMO.value, EnvMode.DEVELOPMENT.value, EnvMode.PRODUCTION.value):
            return EnvMode(raw)
        if (
            self.social_base_url
            or self.database_url
            or self.instagram_app_id
            or self.console_password
        ):
            return EnvMode.DEVELOPMENT
        return EnvMode.DEMO

    @property
    def is_demo(self) -> bool:
        return self.resolved_mode == EnvMode.DEMO

    @property
    def is_live(self) -> bool:
        return not self.is_demo

    @property
    def allowed_origins(self) -> list[str]:
        origins: list[str] = []
        if self.console_origin:
            for raw in self.console_origin.split(","):
                o = raw.strip().rstrip("/")
                if o:
                    origins.append(o)
        elif self.resolved_mode == EnvMode.DEVELOPMENT:
            origins.extend([
                "http://127.0.0.1:8088",
                "http://localhost:8088",
                "http://127.0.0.1:8080",
                "http://localhost:8080",
                "http://127.0.0.1:5173",
                "http://localhost:5173",
            ])
        return origins

    @property
    def effective_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        if self.is_demo:
            return "sqlite:///:memory:"
        default_sqlite = Path(__file__).resolve().parents[2] / "yuj_studio_dev.db"
        return f"sqlite:///{default_sqlite.as_posix()}"

    @property
    def effective_session_secret(self) -> str:
        if self.session_secret:
            return self.session_secret
        if self.resolved_mode == EnvMode.PRODUCTION:
            raise ValueError("YUJ_SESSION_SECRET must be set in production")
        # Ephemeral deterministic-free dev/demo fallback should be avoided; per-process random for dev if unset
        return os.environ.setdefault("_YUJ_DEV_EPHEMERAL_SESSION_SECRET", os.urandom(32).hex())

    @property
    def should_auto_create_tables(self) -> bool:
        if self.auto_create_tables is not None:
            return self.auto_create_tables
        if self.resolved_mode == EnvMode.PRODUCTION:
            return False
        return self.effective_database_url.startswith("sqlite")

    def resolve_base_url(self, request_base_url: str = "") -> str:
        if self.public_base_url:
            return _normalize_public_base_url(self.public_base_url)
        return (request_base_url or "").rstrip("/")

    def platform_capabilities(self) -> dict[str, bool]:
        return {
            "instagram": bool(self.instagram_app_id and self.instagram_app_secret),
            "facebook": bool((self.facebook_app_id or self.instagram_app_id) and (self.facebook_app_secret or self.instagram_app_secret)),
            "linkedin": bool(self.linkedin_client_id and self.linkedin_client_secret),
            "youtube": bool(self.youtube_client_id and self.youtube_client_secret),
            "renderer": bool(self.renderer_base_url),
            "gemini": bool(self.gemini_api_key),
        }

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            env_mode=os.getenv("ENV_MODE", ""),
            database_url=os.getenv("DATABASE_URL", ""),
            redis_url=os.getenv("REDIS_URL", ""),
            social_base_url=os.getenv("SOCIAL_BASE_URL", ""),
            social_api_key=os.getenv("SOCIAL_ADMIN_KEY", ""),
            renderer_base_url=os.getenv("RENDERER_BASE_URL", ""),
            renderer_api_key=os.getenv("RENDERER_API_KEY", ""),
            console_password=os.getenv("YUJ_CONSOLE_PASSWORD", ""),
            session_secret=os.getenv("YUJ_SESSION_SECRET", ""),
            token_encryption_keys=os.getenv("TOKEN_ENCRYPTION_KEYS", ""),
            console_origin=os.getenv("YUJ_CONSOLE_ORIGIN", ""),
            cookie_secure=_parse_bool(os.getenv("YUJ_COOKIE_SECURE"), default=True),
            allow_http_upstream=_parse_bool(os.getenv("YUJ_ALLOW_HTTP_UPSTREAM"), default=False),
            public_base_url=_normalize_public_base_url(os.getenv("PUBLIC_BASE_URL", "")),
            instagram_app_id=os.getenv("INSTAGRAM_APP_ID", "") or os.getenv("META_APP_ID", ""),
            instagram_app_secret=os.getenv("INSTAGRAM_APP_SECRET", "") or os.getenv("META_APP_SECRET", ""),
            instagram_redirect_uri=os.getenv("INSTAGRAM_REDIRECT_URI", ""),
            meta_graph_api_version=os.getenv("META_GRAPH_API_VERSION", "v22.0"),
            meta_webhook_verify_token=os.getenv("META_WEBHOOK_VERIFY_TOKEN", ""),
            meta_app_secret=os.getenv("META_APP_SECRET", "") or os.getenv("INSTAGRAM_APP_SECRET", ""),
            facebook_app_id=os.getenv("FACEBOOK_APP_ID", "") or os.getenv("META_APP_ID", ""),
            facebook_app_secret=os.getenv("FACEBOOK_APP_SECRET", "") or os.getenv("META_APP_SECRET", ""),
            facebook_redirect_uri=os.getenv("FACEBOOK_REDIRECT_URI", ""),
            linkedin_client_id=os.getenv("LINKEDIN_CLIENT_ID", ""),
            linkedin_client_secret=os.getenv("LINKEDIN_CLIENT_SECRET", ""),
            linkedin_redirect_uri=os.getenv("LINKEDIN_REDIRECT_URI", ""),
            youtube_client_id=os.getenv("YOUTUBE_CLIENT_ID", "") or os.getenv("GOOGLE_CLIENT_ID", ""),
            youtube_client_secret=os.getenv("YOUTUBE_CLIENT_SECRET", "") or os.getenv("GOOGLE_CLIENT_SECRET", ""),
            youtube_redirect_uri=os.getenv("YOUTUBE_REDIRECT_URI", ""),
            youtube_api_key=os.getenv("YT_API_KEY", "") or os.getenv("YOUTUBE_API_KEY", ""),
            supabase_url=os.getenv("SUPABASE_URL", ""),
            supabase_service_key=os.getenv("SUPABASE_SERVICE_ROLE_KEY", "") or os.getenv("SUPABASE_SECRET_KEY", ""),
            supabase_storage_bucket=os.getenv("SUPABASE_STORAGE_BUCKET", "yuj-media-assets"),
            signed_url_ttl_seconds=int(os.getenv("MEDIA_SIGNED_URL_TTL", "3600")),
            gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
            max_image_bytes=int(os.getenv("MAX_IMAGE_BYTES", str(8 * 1024 * 1024))),
            max_video_bytes=int(os.getenv("MAX_VIDEO_BYTES", str(300 * 1024 * 1024))),
            auto_create_tables=(
                _parse_bool(os.getenv("YUJ_AUTO_CREATE_TABLES"))
                if os.getenv("YUJ_AUTO_CREATE_TABLES")
                else None
            ),
            trusted_proxies=os.getenv("YUJ_TRUSTED_PROXIES", ""),
            worker_heartbeat_ttl_seconds=int(os.getenv("WORKER_HEARTBEAT_TTL_SECONDS", "90")),
            stale_job_lock_minutes=int(os.getenv("STALE_JOB_LOCK_MINUTES", "10")),
            stripe_secret_key=os.getenv("STRIPE_SECRET_KEY", ""),
            stripe_webhook_secret=os.getenv("STRIPE_WEBHOOK_SECRET", ""),
            stripe_price_ids_json=os.getenv("STRIPE_PRICE_IDS_JSON", ""),
            plan_limits_json=os.getenv("PLAN_LIMITS_JSON", ""),
            smtp_host=os.getenv("SMTP_HOST", ""),
            smtp_port=int(os.getenv("SMTP_PORT", "587")),
            smtp_user=os.getenv("SMTP_USER", ""),
            smtp_password=os.getenv("SMTP_PASSWORD", ""),
            smtp_from=os.getenv("SMTP_FROM", ""),
            resend_api_key=os.getenv("RESEND_API_KEY", ""),
        )

    def validate(self) -> None:
        if self.env_mode and self.env_mode.strip().lower() not in (
            EnvMode.DEMO.value,
            EnvMode.DEVELOPMENT.value,
            EnvMode.PRODUCTION.value,
        ):
            raise ValueError("ENV_MODE must be one of: demo, development, production")

        if bool(self.social_base_url) != bool(self.social_api_key):
            raise ValueError("SOCIAL_BASE_URL and SOCIAL_ADMIN_KEY must both be provided")
        if bool(self.renderer_base_url) != bool(self.renderer_api_key):
            raise ValueError("RENDERER_BASE_URL and RENDERER_API_KEY must both be provided")

        if self.social_base_url:
            valid_upstream(self.social_base_url, self.allow_http_upstream)
            if len(self.console_password) < 12 or len(self.session_secret) < 32:
                raise ValueError("Live upstream mode requires console password >=12 chars and session secret >=32 chars")
        if self.renderer_base_url:
            valid_upstream(self.renderer_base_url, self.allow_http_upstream)

        if self.console_origin:
            for raw_origin in self.console_origin.split(","):
                origin = raw_origin.strip()
                if not origin:
                    continue
                if origin == "*":
                    raise ValueError("YUJ_CONSOLE_ORIGIN must not contain wildcard '*'")
                p = urlsplit(origin)
                if p.scheme not in ("http", "https") or not p.netloc or p.path not in ("", "/"):
                    raise ValueError("YUJ_CONSOLE_ORIGIN must be an explicit browser origin, e.g. https://studio.example.org")

        normalized_public = _normalize_public_base_url(self.public_base_url)
        if normalized_public:
            p = urlsplit(normalized_public)
            allow_http = self.allow_http_upstream or self.resolved_mode != EnvMode.PRODUCTION
            if not p.hostname or p.username or p.password or p.fragment or p.query:
                raise ValueError("PUBLIC_BASE_URL must be a valid base URL without credentials, query or fragment")
            if p.scheme != "https" and (not allow_http or p.scheme != "http"):
                raise ValueError("PUBLIC_BASE_URL must use HTTPS in production")

        if self.resolved_mode == EnvMode.PRODUCTION:
            if len(self.session_secret) < 32:
                raise ValueError("PRODUCTION mode requires YUJ_SESSION_SECRET >= 32 characters")
            if self.console_password and len(self.console_password) < 12:
                raise ValueError("PRODUCTION mode requires YUJ_CONSOLE_PASSWORD >= 12 characters when configured")
            if not self.token_encryption_keys:
                raise ValueError("PRODUCTION mode requires TOKEN_ENCRYPTION_KEYS")
            if not self.console_origin:
                raise ValueError("PRODUCTION mode requires explicit YUJ_CONSOLE_ORIGIN")
            if not self.cookie_secure:
                raise ValueError("PRODUCTION mode requires YUJ_COOKIE_SECURE=true")
            if not self.database_url or self.database_url.startswith("sqlite"):
                raise ValueError("PRODUCTION mode requires a PostgreSQL DATABASE_URL")
            if not self.redis_url:
                raise ValueError("PRODUCTION mode requires REDIS_URL")
            if self.allow_http_upstream:
                raise ValueError("PRODUCTION mode forbids YUJ_ALLOW_HTTP_UPSTREAM=true")


Settings = Config
