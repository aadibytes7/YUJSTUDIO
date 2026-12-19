"""Authentication, session verification, RBAC, origin checking, and strict CSRF enforcement."""
from __future__ import annotations

import hmac
import secrets
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

from fastapi import HTTPException, Request

from app.config.settings import Config
from app.db.session import DatabaseManager
from app.models.entities import BrandPermission, User, UserSession, Workspace, WorkspaceMember
from app.security.crypto import hash_password, hmac_digest, verify_password

SESSION_COOKIE = "yuj_console_session"
OAUTH_BINDING_COOKIE = "yuj_oauth_binding"
SESSION_SECONDS = 8 * 60 * 60

SAAS_ROLES = ("OWNER", "ADMIN", "EDITOR", "APPROVER", "VIEWER")

ROLE_LEVELS = {
    "VIEWER": 10,
    "viewer": 10,
    "EDITOR": 20,
    "editor": 20,
    "APPROVER": 30,
    "approver": 30,
    "reviewer": 30,
    "ADMIN": 40,
    "admin": 40,
    "OWNER": 50,
    "owner": 50,
}

ROLE_CAPABILITIES: dict[str, set[str]] = {
    "VIEWER": {"read"},
    "EDITOR": {"read", "create_edit", "schedule_publish", "connect_account", "sync_insights"},
    "APPROVER": {"read", "approve_reject", "review_link"},
    "ADMIN": {
        "read",
        "create_edit",
        "schedule_publish",
        "connect_account",
        "sync_insights",
        "approve_reject",
        "review_link",
        "manage_team",
        "manage_brands",
        "disconnect_account",
        "view_audit",
        "manage_privacy",
    },
    "OWNER": {
        "read",
        "create_edit",
        "schedule_publish",
        "connect_account",
        "sync_insights",
        "approve_reject",
        "review_link",
        "manage_team",
        "manage_brands",
        "disconnect_account",
        "view_audit",
        "manage_privacy",
        "manage_billing",
        "delete_workspace",
        "transfer_ownership",
    },
}


def normalize_role(role: str | None) -> str:
    raw = (role or "VIEWER").strip().lower()
    mapping = {
        "owner": "OWNER",
        "admin": "ADMIN",
        "reviewer": "APPROVER",
        "approver": "APPROVER",
        "editor": "EDITOR",
        "viewer": "VIEWER",
    }
    return mapping.get(raw, "VIEWER")


@dataclass(frozen=True)
class AuthContext:
    user_id: str
    email: str
    full_name: str
    role: str
    timezone: str
    session_id: str
    csrf_token: str
    raw_token: str
    workspace_id: str | None = None
    workspace_role: str = "OWNER"
    brand_access_mode: str = "all"
    allowed_brand_ids: tuple[str, ...] = ()


class RateLimiter:
    """Sliding-window rate limiter with optional Redis backing for multi-worker deployments."""

    def __init__(
        self,
        max_attempts: int = 10,
        window_seconds: int = 300,
        *,
        redis_url: str = "",
        namespace: str = "rl",
    ) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.redis_url = redis_url
        self.namespace = namespace
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._redis = None

    def _get_redis(self):
        if not self.redis_url:
            return None
        if self._redis is None:
            try:
                import redis

                self._redis = redis.Redis.from_url(self.redis_url, socket_connect_timeout=1, socket_timeout=1)
            except Exception:
                self._redis = False
        return self._redis or None

    def _redis_key(self, key: str) -> str:
        return f"yuj:{self.namespace}:{key}"

    def check(self, key: str) -> None:
        r = self._get_redis()
        if r is not None:
            try:
                now_ms = int(time.time() * 1000)
                cutoff = now_ms - (self.window_seconds * 1000)
                rk = self._redis_key(key)
                r.zremrangebyscore(rk, 0, cutoff)
                if int(r.zcard(rk) or 0) >= self.max_attempts:
                    raise HTTPException(429, "Too many attempts. Please try again later.")
                return
            except HTTPException:
                raise
            except Exception:
                pass
        now = time.monotonic()
        bucket = self._buckets[key]
        while bucket and bucket[0] < now - self.window_seconds:
            bucket.popleft()
        if len(bucket) >= self.max_attempts:
            raise HTTPException(429, "Too many attempts. Please try again later.")

    def record_failure(self, key: str) -> None:
        r = self._get_redis()
        if r is not None:
            try:
                now_ms = int(time.time() * 1000)
                rk = self._redis_key(key)
                member = f"{now_ms}:{secrets.token_hex(4)}"
                pipe = r.pipeline()
                pipe.zadd(rk, {member: now_ms})
                pipe.expire(rk, self.window_seconds + 5)
                pipe.execute()
                return
            except Exception:
                pass
        self._buckets[key].append(time.monotonic())

    def consume(self, key: str) -> None:
        self.check(key)
        self.record_failure(key)

    def clear(self, key: str) -> None:
        r = self._get_redis()
        if r is not None:
            try:
                r.delete(self._redis_key(key))
            except Exception:
                pass
        self._buckets.pop(key, None)


class AuthService:
    def __init__(self, config: Config, db: DatabaseManager) -> None:
        self.config = config
        self.db = db
        r_url = config.redis_url
        self.login_limiter = RateLimiter(max_attempts=10, window_seconds=300, redis_url=r_url, namespace="login")
        self.email_limiter = RateLimiter(max_attempts=8, window_seconds=300, redis_url=r_url, namespace="email")
        self.register_limiter = RateLimiter(max_attempts=20, window_seconds=600, redis_url=r_url, namespace="register")
        self.upload_limiter = RateLimiter(max_attempts=40, window_seconds=300, redis_url=r_url, namespace="upload")
        self.ai_limiter = RateLimiter(max_attempts=30, window_seconds=300, redis_url=r_url, namespace="ai")
        self.public_portal_limiter = RateLimiter(max_attempts=60, window_seconds=60, redis_url=r_url, namespace="portal")
        self.oauth_limiter = RateLimiter(max_attempts=20, window_seconds=300, redis_url=r_url, namespace="oauth")

    def client_ip(self, request: Request) -> str:
        direct = request.client.host if request.client else "unknown"
        if self.config.trusted_proxies:
            trusted = {p.strip() for p in self.config.trusted_proxies.split(",") if p.strip()}
            if direct in trusted or "*" in trusted:
                xff = request.headers.get("x-forwarded-for", "")
                if xff:
                    return xff.split(",")[0].strip()[:64]
        return direct[:64]

    def _secret(self) -> str:
        return self.config.effective_session_secret

    def hash_token(self, raw_token: str) -> str:
        return hmac_digest(self._secret(), f"session:{raw_token}")

    def derive_csrf(self, raw_token: str) -> str:
        return hmac_digest(self._secret(), f"csrf:{raw_token}")

    def hash_oauth_binding(self, nonce: str) -> str:
        return hmac_digest(self._secret(), f"oauth_bind:{nonce}")

    def _ensure_default_workspace(self, db, user: User) -> WorkspaceMember:
        """Guarantees every active user has an active primary workspace membership."""
        member = (
            db.query(WorkspaceMember)
            .filter(WorkspaceMember.user_id == user.id, WorkspaceMember.status == "active")
            .order_by(WorkspaceMember.created_at.asc())
            .first()
        )
        if member:
            return member

        slug = f"wks-{user.id.replace('_', '')[:10]}-{secrets.token_hex(3)}"
        wks = Workspace(
            name=f"{user.full_name or 'Workspace'}'s Workspace",
            slug=slug,
            kind="standard",
            owner_user_id=user.id,
            billing_email=user.email,
            plan_tier="STARTER",
            subscription_status="active_free",
        )
        db.add(wks)
        db.flush()
        norm = normalize_role(user.role)
        if user.email == "admin@yuj.local" or user.role == "admin":
            norm = "OWNER"
        member = WorkspaceMember(
            workspace_id=wks.id,
            user_id=user.id,
            role=norm,
            brand_access_mode="all",
            status="active",
        )
        db.add(member)
        db.flush()
        return member

    def ensure_default_admin(self) -> User | None:
        """Creates or synchronizes the single-operator default admin if YUJ_CONSOLE_PASSWORD is set."""
        if not self.config.console_password:
            return None
        with self.db.session(system_worker=True) as db:
            user = db.query(User).filter(User.email == "admin@yuj.local").first()
            if not user:
                user = User(
                    email="admin@yuj.local",
                    password_hash=hash_password(self.config.console_password),
                    full_name="Workspace Admin",
                    role="OWNER",
                    timezone="Asia/Kolkata",
                    is_active=True,
                )
                db.add(user)
                db.flush()
            elif not verify_password(self.config.console_password, user.password_hash):
                user.password_hash = hash_password(self.config.console_password)
                db.flush()
            self._ensure_default_workspace(db, user)
            return user

    def register_user(
        self,
        *,
        email: str,
        password: str,
        full_name: str,
        role: str = "OWNER",
        tz_name: str = "Asia/Kolkata",
    ) -> User:
        clean_email = email.strip().lower()
        if "@" not in clean_email or len(clean_email) < 5:
            raise HTTPException(400, "Valid email address is required")
        if len(password) < 12:
            raise HTTPException(400, "Password must be at least 12 characters")
        if role not in ROLE_LEVELS:
            raise HTTPException(400, "Invalid role")
        with self.db.session(system_worker=True) as db:
            existing = db.query(User).filter(User.email == clean_email).first()
            if existing:
                raise HTTPException(409, "An account with this email already exists")
            user = User(
                email=clean_email,
                password_hash=hash_password(password),
                full_name=full_name.strip() or clean_email.split("@")[0],
                role=role,
                timezone=tz_name,
                is_active=True,
            )
            db.add(user)
            db.flush()
            self._ensure_default_workspace(db, user)
            return user

    def authenticate_operator_password(self, password: str) -> User:
        if not self.config.console_password:
            raise HTTPException(503, "Operator password sign-in is not configured")
        if not hmac.compare_digest(password, self.config.console_password):
            raise HTTPException(401, "Incorrect console credentials")
        user = self.ensure_default_admin()
        if not user or not user.is_active:
            raise HTTPException(401, "Account is inactive")
        return user

    def authenticate_email_password(self, email: str, password: str) -> User:
        clean_email = email.strip().lower()
        with self.db.session() as db:
            user = db.query(User).filter(User.email == clean_email).first()
            if not user or not user.is_active or not verify_password(password, user.password_hash):
                raise HTTPException(401, "Invalid email or password")
            return user

    def create_session(self, user: User, ip_address: str = "", user_agent: str = "") -> AuthContext:
        raw_token = secrets.token_urlsafe(32)
        token_hash = self.hash_token(raw_token)
        csrf_token = self.derive_csrf(raw_token)
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=SESSION_SECONDS)

        with self.db.session(system_worker=True) as db:
            member = self._ensure_default_workspace(db, user)
            allowed: tuple[str, ...] = ()
            if member.brand_access_mode == "restricted":
                perms = (
                    db.query(BrandPermission)
                    .filter(
                        BrandPermission.workspace_id == member.workspace_id,
                        BrandPermission.user_id == user.id,
                        BrandPermission.can_view.is_(True),
                    )
                    .all()
                )
                allowed = tuple(p.brand_id for p in perms)

            sess = UserSession(
                user_id=user.id,
                workspace_id=member.workspace_id,
                token_hash=token_hash,
                csrf_token=csrf_token,
                ip_address=ip_address[:64] if ip_address else None,
                user_agent=user_agent[:255] if user_agent else None,
                expires_at=expires_at,
            )
            db.add(sess)
            db.flush()
            return AuthContext(
                user_id=user.id,
                email=user.email,
                full_name=user.full_name,
                role=member.role,
                timezone=user.timezone,
                session_id=sess.id,
                csrf_token=csrf_token,
                raw_token=raw_token,
                workspace_id=member.workspace_id,
                workspace_role=member.role,
                brand_access_mode=member.brand_access_mode,
                allowed_brand_ids=allowed,
            )

    def get_session(self, request: Request) -> AuthContext | None:
        if self.config.is_demo:
            return None
        raw_token = request.cookies.get(SESSION_COOKIE, "")
        if not raw_token or len(raw_token) > 256:
            return None
        token_hash = self.hash_token(raw_token)
        now = datetime.now(timezone.utc)
        requested_wks = (request.headers.get("X-YUJ-Workspace-Id") or "").strip()
        if request.url.path in ("/api/session", "/api/auth/me", "/api/v1/workspaces", "/api/logout"):
            requested_wks = ""

        with self.db.session() as db:
            row = (
                db.query(UserSession, User)
                .join(User, User.id == UserSession.user_id)
                .filter(UserSession.token_hash == token_hash)
                .first()
            )
            if not row:
                return None
            sess, user = row
            if sess.revoked_at is not None or not user.is_active:
                return None
            exp = sess.expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if exp <= now:
                return None

            target_wks_id = requested_wks or sess.workspace_id
            member = None
            if target_wks_id:
                member = (
                    db.query(WorkspaceMember)
                    .filter(
                        WorkspaceMember.workspace_id == target_wks_id,
                        WorkspaceMember.user_id == user.id,
                        WorkspaceMember.status == "active",
                    )
                    .first()
                )
            if requested_wks and not member:
                raise HTTPException(403, "Access to requested workspace is denied")
            if not member:
                member = self._ensure_default_workspace(db, user)
                sess.workspace_id = member.workspace_id

            allowed: tuple[str, ...] = ()
            if member.brand_access_mode == "restricted":
                perms = (
                    db.query(BrandPermission)
                    .filter(
                        BrandPermission.workspace_id == member.workspace_id,
                        BrandPermission.user_id == user.id,
                        BrandPermission.can_view.is_(True),
                    )
                    .all()
                )
                allowed = tuple(p.brand_id for p in perms)

            return AuthContext(
                user_id=user.id,
                email=user.email,
                full_name=user.full_name,
                role=member.role,
                timezone=user.timezone,
                session_id=sess.id,
                csrf_token=sess.csrf_token,
                raw_token=raw_token,
                workspace_id=member.workspace_id,
                workspace_role=member.role,
                brand_access_mode=member.brand_access_mode,
                allowed_brand_ids=allowed,
            )

    def revoke_session(self, session_id: str) -> None:
        with self.db.session() as db:
            sess = db.query(UserSession).filter(UserSession.id == session_id).first()
            if sess and sess.revoked_at is None:
                sess.revoked_at = datetime.now(timezone.utc)

    def cleanup_expired_sessions(self) -> int:
        now = datetime.now(timezone.utc)
        with self.db.session(system_worker=True) as db:
            removed = db.query(UserSession).filter(UserSession.expires_at < now).delete()
            return int(removed or 0)

    def _origin_matches(self, candidate_origin: str, request: Request) -> bool:
        clean_origin = candidate_origin.strip().rstrip("/")
        if not clean_origin or clean_origin == "null":
            return False
        if clean_origin in self.config.allowed_origins:
            return True
        incoming = urlsplit(clean_origin)
        return (
            bool(incoming.netloc)
            and incoming.netloc.lower() == request.url.netloc.lower()
            and incoming.scheme == request.url.scheme
        )

    def validate_origin(self, request: Request) -> None:
        origin = request.headers.get("origin")
        if origin is not None:
            if not self._origin_matches(origin, request):
                raise HTTPException(403, "Cross-origin operator requests are forbidden")
            return

        referer = request.headers.get("referer")
        if referer:
            p = urlsplit(referer)
            ref_origin = f"{p.scheme}://{p.netloc}" if p.scheme and p.netloc else ""
            if not self._origin_matches(ref_origin, request):
                raise HTTPException(403, "Cross-origin referer requests are forbidden")
            return

        # Reject cross-site fetch metadata in all modes
        if request.headers.get("sec-fetch-site") in ("cross-site",):
            raise HTTPException(403, "Cross-site requests are forbidden")

    @staticmethod
    def enforce_capability(ctx: AuthContext, capability: str) -> None:
        eff_role = normalize_role(ctx.workspace_role or ctx.role)
        if capability not in ROLE_CAPABILITIES.get(eff_role, set()):
            raise HTTPException(403, f"Role '{eff_role}' lacks permission for '{capability}'")

    def require_session(
        self,
        request: Request,
        *,
        write: bool | None = None,
        min_role: str = "viewer",
        capability: str | None = None,
    ) -> AuthContext:
        if self.config.is_demo:
            raise HTTPException(503, "Demo mode has no live session endpoints")

        if write is None:
            write = request.method.upper() in ("POST", "PUT", "PATCH", "DELETE")

        ctx = self.get_session(request)
        if not ctx:
            raise HTTPException(401, "Authentication required")

        if write:
            self.validate_origin(request)
            csrf_header = request.headers.get("X-CSRF-Token", "")
            if not csrf_header or not hmac.compare_digest(csrf_header, ctx.csrf_token):
                raise HTTPException(403, "Invalid or missing CSRF token")

        eff_role = normalize_role(ctx.workspace_role or ctx.role)
        if capability:
            if capability not in ROLE_CAPABILITIES.get(eff_role, set()):
                raise HTTPException(403, f"Role '{eff_role}' lacks permission for '{capability}'")
        elif ROLE_LEVELS.get(eff_role, 0) < ROLE_LEVELS.get(min_role, 999):
            raise HTTPException(403, f"Insufficient permissions: requires {min_role.upper()} role")

        return ctx

    @staticmethod
    def assert_brand_permission(db, ctx: AuthContext, brand_id: str | None, action: str = "view") -> None:
        if ctx.brand_access_mode != "restricted" or not ctx.workspace_id:
            return
        if normalize_role(ctx.workspace_role) in ("OWNER", "ADMIN"):
            return
        if not brand_id:
            raise HTTPException(403, "Restricted members must select an authorized brand")
        perm = (
            db.query(BrandPermission)
            .filter(
                BrandPermission.workspace_id == ctx.workspace_id,
                BrandPermission.user_id == ctx.user_id,
                BrandPermission.brand_id == brand_id,
            )
            .first()
        )
        if not perm:
            raise HTTPException(403, "Access denied for this brand")
        col = f"can_{action}"
        if hasattr(perm, col) and not getattr(perm, col):
            raise HTTPException(403, f"You do not have '{action}' access for this brand")
