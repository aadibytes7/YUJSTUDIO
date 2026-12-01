"""Official multi-platform social OAuth, publishing adapters, health monitoring, and insights sync.

Supports Instagram, Facebook Pages, LinkedIn, and YouTube via official APIs with
explicit media-type validation, encrypted token/refresh-token storage, and honest
telemetry status tracking (never fabricating metrics or post IDs).
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
from typing import Any
from urllib.parse import urlencode

import httpx
from fastapi import HTTPException

from app.config.settings import Config
from app.db.session import DatabaseManager
from app.models.entities import AuditLog, InstagramAccount, OAuthState
from app.repositories.base import get_owned, resolve_owned_brand_id
from app.security.crypto import TokenCipher
from app.services.notification_service import NotificationService

SUPPORTED_PLATFORMS = ("instagram", "facebook", "linkedin", "youtube")

PLATFORM_SPECS: dict[str, dict[str, Any]] = {
    "instagram": {
        "label": "Instagram",
        "supported_content_types": ("image", "carousel", "reel", "story"),
        "required_scopes": ("instagram_business_basic", "instagram_business_content_publish"),
        "supports_refresh_token": False,
        "text_only_allowed": False,
        "recommended_dimensions": {"image": "1080x1350", "carousel": "1080x1350", "reel": "1080x1920", "story": "1080x1920"},
    },
    "facebook": {
        "label": "Facebook Pages",
        "supported_content_types": ("image", "carousel", "reel", "short_form_video", "text"),
        "required_scopes": ("pages_manage_posts", "pages_read_engagement"),
        "supports_refresh_token": True,
        "text_only_allowed": True,
        "recommended_dimensions": {"image": "1200x630", "carousel": "1080x1080", "short_form_video": "1080x1920"},
    },
    "linkedin": {
        "label": "LinkedIn",
        "supported_content_types": ("text", "image", "carousel", "short_form_video"),
        "required_scopes": ("w_member_social",),
        "supports_refresh_token": True,
        "text_only_allowed": True,
        "recommended_dimensions": {"image": "1200x627", "carousel": "1080x1080", "short_form_video": "1080x1920"},
    },
    "youtube": {
        "label": "YouTube",
        "supported_content_types": ("reel", "short_form_video"),
        "required_scopes": ("https://www.googleapis.com/auth/youtube.upload",),
        "supports_refresh_token": True,
        "text_only_allowed": False,
        "recommended_dimensions": {"short_form_video": "1080x1920", "thumbnail": "1280x720"},
    },
}


class MultiPlatformError(Exception):
    def __init__(self, code: str, message: str, *, http_status: int | None = None, uncertain: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status
        self.uncertain = uncertain


def _hash_state(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class MultiPlatformOAuthService:
    def __init__(
        self,
        config: Config,
        db: DatabaseManager,
        cipher: TokenCipher,
        *,
        notifications: NotificationService | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.config = config
        self.db = db
        self.cipher = cipher
        self.notifications = notifications
        self.transport = transport

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=20.0, transport=self.transport, follow_redirects=False)

    def _platform_creds(self, platform: str, request_base_url: str = "") -> tuple[str, str, str]:
        p = (platform or "").lower()
        base = self.config.resolve_base_url(request_base_url) or "http://localhost:8000"
        if p == "facebook":
            cid = self.config.facebook_app_id or self.config.instagram_app_id
            secret = self.config.facebook_app_secret or self.config.instagram_app_secret
            redir = self.config.facebook_redirect_uri or f"{base}/api/v1/social/facebook/oauth/callback"
            return cid, secret, redir
        if p == "linkedin":
            cid = self.config.linkedin_client_id
            secret = self.config.linkedin_client_secret
            redir = self.config.linkedin_redirect_uri or f"{base}/api/v1/social/linkedin/oauth/callback"
            return cid, secret, redir
        if p == "youtube":
            cid = self.config.youtube_client_id
            secret = self.config.youtube_client_secret
            redir = self.config.youtube_redirect_uri or f"{base}/api/v1/social/youtube/oauth/callback"
            return cid, secret, redir
        raise HTTPException(400, f"Unsupported platform '{platform}' for multi-platform OAuth")

    def start_oauth(
        self,
        *,
        platform: str,
        user_id: str,
        workspace_id: str | None = None,
        brand_id: str | None = None,
        request_base_url: str = "",
    ) -> dict[str, Any]:
        p = platform.lower()
        if p not in ("facebook", "linkedin", "youtube"):
            raise HTTPException(400, f"Unsupported platform '{platform}'")
        cid, secret, redirect_uri = self._platform_creds(p, request_base_url)
        if not cid or not secret:
            raise HTTPException(503, f"{PLATFORM_SPECS[p]['label']} OAuth is not configured on this server")

        raw_state = secrets.token_urlsafe(32)
        binding_nonce = secrets.token_urlsafe(24)
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            resolved_brand_id = resolve_owned_brand_id(db, user_id, brand_id, workspace_id=workspace_id) if brand_id else None
            db.add(
                OAuthState(
                    user_id=user_id,
                    workspace_id=workspace_id,
                    brand_id=resolved_brand_id,
                    platform=p,
                    state_hash=_hash_state(raw_state),
                    binding_hash=_hash_state(binding_nonce),
                    redirect_uri=redirect_uri,
                    expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
                )
            )
            db.add(
                AuditLog(
                    user_id=user_id,
                    workspace_id=workspace_id,
                    action=f"{p}_oauth_started",
                    resource_type="oauth_state",
                    metadata_json={"brand_id": resolved_brand_id, "platform": p},
                )
            )

        if p == "facebook":
            params = {
                "client_id": cid,
                "redirect_uri": redirect_uri,
                "state": raw_state,
                "scope": "pages_show_list,pages_manage_posts,pages_read_engagement,read_insights",
                "response_type": "code",
            }
            auth_url = f"https://www.facebook.com/{self.config.meta_graph_api_version}/dialog/oauth?{urlencode(params)}"
        elif p == "linkedin":
            params = {
                "response_type": "code",
                "client_id": cid,
                "redirect_uri": redirect_uri,
                "state": raw_state,
                "scope": "openid profile w_member_social rw_organization_admin w_organization_social",
            }
            auth_url = f"https://www.linkedin.com/oauth/v2/authorization?{urlencode(params)}"
        else:
            params = {
                "client_id": cid,
                "redirect_uri": redirect_uri,
                "response_type": "code",
                "state": raw_state,
                "access_type": "offline",
                "prompt": "consent",
                "scope": "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/yt-analytics.readonly",
            }
            auth_url = f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"

        return {
            "platform": p,
            "authorization_url": auth_url,
            "redirect_uri": redirect_uri,
            "state": raw_state,
            "binding_nonce": binding_nonce,
        }

    async def handle_callback(
        self,
        *,
        platform: str,
        user_id: str | None,
        binding_nonce: str | None,
        code: str,
        state: str,
    ) -> dict[str, Any]:
        p = platform.lower()
        if not code or not state:
            raise HTTPException(400, f"Missing {p} OAuth code or state")

        now = datetime.now(timezone.utc)
        with self.db.session(system_worker=True) as db:
            st = db.query(OAuthState).filter(OAuthState.state_hash == _hash_state(state)).first()
            if not st or (st.platform or "instagram") != p:
                raise HTTPException(400, "Invalid or mismatched OAuth state")
            if st.consumed_at is not None:
                raise HTTPException(400, "OAuth state has already been used")
            exp = st.expires_at if st.expires_at.tzinfo else st.expires_at.replace(tzinfo=timezone.utc)
            if exp < now:
                raise HTTPException(400, "OAuth state expired")
            if user_id and st.user_id != user_id:
                raise HTTPException(403, "OAuth state belongs to a different session")
            if st.binding_hash:
                if not binding_nonce or not hmac.compare_digest(st.binding_hash, _hash_state(binding_nonce)):
                    raise HTTPException(403, "OAuth browser binding verification failed")
            st.consumed_at = now
            state_user_id = st.user_id
            state_workspace_id = st.workspace_id
            state_brand_id = st.brand_id
            redirect_uri = st.redirect_uri

        cid, secret, _ = self._platform_creds(p)
        refresh_tok: str | None = None
        expires_in = 3600 * 24 * 60
        granted_scopes: list[str] = []
        meta: dict[str, Any] = {}

        async with self._client() as client:
            if p == "facebook":
                ver = self.config.meta_graph_api_version
                t_resp = await client.get(
                    f"https://graph.facebook.com/{ver}/oauth/access_token",
                    params={"client_id": cid, "client_secret": secret, "redirect_uri": redirect_uri, "code": code},
                )
                if t_resp.status_code != 200:
                    raise HTTPException(400, f"Facebook token exchange failed: {t_resp.text}")
                t_data = t_resp.json()
                user_token = t_data.get("access_token", "")
                if not user_token:
                    raise HTTPException(400, "Facebook OAuth did not return an access token")
                # Fetch Pages managed by user (Page token publishes to Page officially)
                p_resp = await client.get(
                    f"https://graph.facebook.com/{ver}/me/accounts",
                    params={"fields": "id,name,access_token,category,picture{url},tasks", "access_token": user_token},
                )
                if p_resp.status_code != 200:
                    raise HTTPException(400, f"Failed to fetch Facebook Pages: {p_resp.text}")
                pages = p_resp.json().get("data") or []
                if not pages:
                    raise HTTPException(400, "No managed Facebook Page found on this account")
                page = pages[0]
                ext_id = f"fb_{page['id']}"
                username = page.get("name") or page["id"]
                display_name = page.get("name") or username
                account_type = "Page"
                access_tok = page.get("access_token") or user_token
                refresh_tok = user_token
                pic = (page.get("picture") or {}).get("data", {}).get("url")
                granted_scopes = list(t_data.get("scope", "").split(",")) if t_data.get("scope") else ["pages_manage_posts", "pages_read_engagement"]
                expires_in = int(t_data.get("expires_in") or 60 * 24 * 3600)
                meta = {"page_id": str(page["id"]), "category": page.get("category", "")}
                eligible = True

            elif p == "linkedin":
                t_resp = await client.post(
                    "https://www.linkedin.com/oauth/v2/accessToken",
                    data={
                        "grant_type": "authorization_code",
                        "code": code,
                        "redirect_uri": redirect_uri,
                        "client_id": cid,
                        "client_secret": secret,
                    },
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                )
                if t_resp.status_code != 200:
                    raise HTTPException(400, f"LinkedIn token exchange failed: {t_resp.text}")
                t_data = t_resp.json()
                access_tok = t_data.get("access_token", "")
                if not access_tok:
                    raise HTTPException(400, "LinkedIn OAuth returned no access token")
                refresh_tok = t_data.get("refresh_token")
                expires_in = int(t_data.get("expires_in") or 5184000)
                granted_scopes = [s.strip() for s in str(t_data.get("scope", "")).replace(",", " ").split() if s.strip()] or ["w_member_social"]
                me_resp = await client.get(
                    "https://api.linkedin.com/v2/userinfo",
                    headers={"Authorization": f"Bearer {access_tok}"},
                )
                if me_resp.status_code != 200:
                    raise HTTPException(400, f"LinkedIn profile fetch failed: {me_resp.text}")
                me = me_resp.json()
                sub = str(me.get("sub") or me.get("id") or "")
                ext_id = f"li_{sub}"
                username = me.get("email") or sub
                display_name = me.get("name") or username
                account_type = "Member"
                pic = me.get("picture")
                meta = {"author_urn": f"urn:li:person:{sub}", "sub": sub}
                eligible = "w_member_social" in granted_scopes or "w_organization_social" in granted_scopes

            else:  # youtube
                t_resp = await client.post(
                    "https://oauth2.googleapis.com/token",
                    data={
                        "code": code,
                        "client_id": cid,
                        "client_secret": secret,
                        "redirect_uri": redirect_uri,
                        "grant_type": "authorization_code",
                    },
                )
                if t_resp.status_code != 200:
                    raise HTTPException(400, f"YouTube token exchange failed: {t_resp.text}")
                t_data = t_resp.json()
                access_tok = t_data.get("access_token", "")
                if not access_tok:
                    raise HTTPException(400, "YouTube OAuth returned no access token")
                refresh_tok = t_data.get("refresh_token")
                expires_in = int(t_data.get("expires_in") or 3600)
                granted_scopes = [s.strip() for s in str(t_data.get("scope", "")).split() if s.strip()]
                ch_resp = await client.get(
                    "https://www.googleapis.com/youtube/v3/channels",
                    params={"part": "snippet,statistics", "mine": "true"},
                    headers={"Authorization": f"Bearer {access_tok}"},
                )
                if ch_resp.status_code != 200:
                    raise HTTPException(400, f"YouTube channel lookup failed: {ch_resp.text}")
                items = ch_resp.json().get("items") or []
                if not items:
                    raise HTTPException(400, "No YouTube channel exists on this Google account")
                ch = items[0]
                sn = ch.get("snippet") or {}
                ext_id = f"yt_{ch['id']}"
                username = sn.get("customUrl") or ch["id"]
                display_name = sn.get("title") or username
                account_type = "Channel"
                pic = ((sn.get("thumbnails") or {}).get("default") or {}).get("url")
                meta = {"channel_id": str(ch["id"])}
                eligible = True

        expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
        enc_access = self.cipher.encrypt(access_tok)
        enc_refresh = self.cipher.encrypt(refresh_tok) if refresh_tok else None
        acc_status = "connected" if eligible else "missing_scopes"

        with self.db.session(state_user_id, workspace_id=state_workspace_id) as db:
            acc = (
                db.query(InstagramAccount)
                .filter(InstagramAccount.user_id == state_user_id, InstagramAccount.ig_user_id == ext_id)
                .first()
            )
            if not acc:
                acc = InstagramAccount(
                    user_id=state_user_id,
                    workspace_id=state_workspace_id,
                    brand_id=state_brand_id,
                    platform=p,
                    ig_user_id=ext_id,
                    username=username,
                    display_name=display_name,
                    account_type=account_type,
                    profile_picture_url=pic,
                    encrypted_access_token=enc_access,
                    encrypted_refresh_token=enc_refresh,
                    token_expires_at=expires_at,
                    last_refreshed_at=datetime.now(timezone.utc),
                    scopes=granted_scopes,
                    platform_metadata_json=meta,
                    eligible=eligible,
                    status=acc_status,
                    health_status="healthy" if eligible else "degraded",
                    last_health_check_at=datetime.now(timezone.utc),
                )
                db.add(acc)
            else:
                acc.platform = p
                acc.username = username
                acc.display_name = display_name
                acc.account_type = account_type
                acc.profile_picture_url = pic
                acc.encrypted_access_token = enc_access
                if enc_refresh:
                    acc.encrypted_refresh_token = enc_refresh
                acc.token_expires_at = expires_at
                acc.last_refreshed_at = datetime.now(timezone.utc)
                acc.scopes = granted_scopes
                acc.platform_metadata_json = meta
                acc.eligible = eligible
                acc.status = acc_status
                acc.health_status = "healthy" if eligible else "degraded"
                acc.last_health_check_at = datetime.now(timezone.utc)
                acc.last_error = None
                if state_brand_id:
                    acc.brand_id = state_brand_id
            db.flush()
            acc_id = acc.id
            db.add(
                AuditLog(
                    user_id=state_user_id,
                    workspace_id=state_workspace_id,
                    action=f"{p}_account_connected",
                    resource_type="social_account",
                    resource_id=acc_id,
                    metadata_json={"username": username, "status": acc_status},
                )
            )

        return {
            "id": acc_id,
            "platform": p,
            "username": username,
            "display_name": display_name,
            "account_type": account_type,
            "eligible": eligible,
            "status": acc_status,
            "scopes": granted_scopes,
        }

    async def refresh_account_token(self, account_id: str, *, user_id: str, workspace_id: str | None = None) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            acc = get_owned(db, InstagramAccount, account_id, user_id, workspace_id=workspace_id)
            if not acc:
                raise HTTPException(404, "Social account not found")
            platform = (acc.platform or "instagram").lower()
            enc_access = acc.encrypted_access_token
            enc_refresh = acc.encrypted_refresh_token
        if not enc_access and not enc_refresh:
            raise HTTPException(400, "Account has no active credentials; please reconnect")

        if platform == "youtube":
            if not enc_refresh:
                raise HTTPException(400, "YouTube account missing refresh token; reconnect with consent prompt")
            cid, secret, _ = self._platform_creds("youtube")
            refresh_tok = self.cipher.decrypt(enc_refresh)
            async with self._client() as client:
                resp = await client.post(
                    "https://oauth2.googleapis.com/token",
                    data={
                        "client_id": cid,
                        "client_secret": secret,
                        "refresh_token": refresh_tok,
                        "grant_type": "refresh_token",
                    },
                )
            if resp.status_code != 200:
                self._mark_health(account_id, user_id, workspace_id, "reauth_required", f"YouTube refresh failed: {resp.text}")
                raise HTTPException(400, f"YouTube token refresh failed: {resp.text}")
            data = resp.json()
            new_access = data["access_token"]
            expires_in = int(data.get("expires_in") or 3600)
        elif platform == "linkedin":
            if not enc_refresh:
                raise HTTPException(400, "LinkedIn refresh token not available; reconnect via OAuth")
            cid, secret, _ = self._platform_creds("linkedin")
            refresh_tok = self.cipher.decrypt(enc_refresh)
            async with self._client() as client:
                resp = await client.post(
                    "https://www.linkedin.com/oauth/v2/accessToken",
                    data={
                        "grant_type": "refresh_token",
                        "refresh_token": refresh_tok,
                        "client_id": cid,
                        "client_secret": secret,
                    },
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                )
            if resp.status_code != 200:
                self._mark_health(account_id, user_id, workspace_id, "reauth_required", f"LinkedIn refresh failed: {resp.text}")
                raise HTTPException(400, f"LinkedIn token refresh failed: {resp.text}")
            data = resp.json()
            new_access = data["access_token"]
            expires_in = int(data.get("expires_in") or 5184000)
        elif platform == "facebook":
            cid, secret, _ = self._platform_creds("facebook")
            current_tok = self.cipher.decrypt(enc_refresh or enc_access or "")
            ver = self.config.meta_graph_api_version
            async with self._client() as client:
                resp = await client.get(
                    f"https://graph.facebook.com/{ver}/oauth/access_token",
                    params={"grant_type": "fb_exchange_token", "client_id": cid, "client_secret": secret, "fb_exchange_token": current_tok},
                )
            if resp.status_code != 200:
                self._mark_health(account_id, user_id, workspace_id, "reauth_required", f"Facebook refresh failed: {resp.text}")
                raise HTTPException(400, f"Facebook token refresh failed: {resp.text}")
            data = resp.json()
            new_access = data["access_token"]
            expires_in = int(data.get("expires_in") or 60 * 24 * 3600)
        else:
            raise HTTPException(400, "Use Instagram refresh flow for Instagram accounts")

        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(seconds=expires_in)
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            acc = get_owned(db, InstagramAccount, account_id, user_id, workspace_id=workspace_id)
            if acc:
                acc.encrypted_access_token = self.cipher.encrypt(new_access)
                acc.token_expires_at = expires_at
                acc.last_refreshed_at = now
                acc.status = "connected"
                acc.health_status = "healthy"
                acc.last_health_check_at = now
                acc.last_error = None
        return {"id": account_id, "platform": platform, "status": "connected", "token_expires_at": expires_at.isoformat()}

    def _mark_health(self, account_id: str, user_id: str, workspace_id: str | None, health: str, error: str | None) -> None:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            acc = get_owned(db, InstagramAccount, account_id, user_id, workspace_id=workspace_id)
            if acc:
                acc.health_status = health
                acc.last_health_check_at = datetime.now(timezone.utc)
                if error:
                    acc.last_error = error

    def evaluate_account_health(self, acc: InstagramAccount) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        platform = (acc.platform or "instagram").lower()
        spec = PLATFORM_SPECS.get(platform, PLATFORM_SPECS["instagram"])
        required_scopes = set(spec["required_scopes"])
        granted_scopes = set(acc.scopes or [])
        missing_scopes = sorted(required_scopes - granted_scopes) if granted_scopes else []

        expiring_soon = False
        expired = False
        if acc.token_expires_at:
            exp = acc.token_expires_at if acc.token_expires_at.tzinfo else acc.token_expires_at.replace(tzinfo=timezone.utc)
            expired = exp <= now
            expiring_soon = not expired and (exp - now) <= timedelta(days=7)

        if acc.status in ("disconnected", "revoked", "reauth_required"):
            health = "disconnected" if acc.status == "disconnected" else "reauth_required"
        elif expired or not acc.encrypted_access_token:
            health = "reauth_required"
        elif missing_scopes or not acc.eligible:
            health = "degraded"
        elif expiring_soon:
            health = "expiring"
        else:
            health = "healthy"

        return {
            "account_id": acc.id,
            "platform": platform,
            "username": acc.username,
            "status": acc.status,
            "health_status": health,
            "eligible": bool(acc.eligible),
            "expired": expired,
            "expiring_soon": expiring_soon,
            "missing_scopes": missing_scopes,
            "supported_content_types": list(spec["supported_content_types"]),
            "checked_at": now.isoformat(),
        }

    def get_decrypted_token(self, acc: InstagramAccount) -> str:
        if not acc.encrypted_access_token:
            raise MultiPlatformError("REAUTH_REQUIRED", "No access token stored; reconnect account")
        if acc.token_expires_at:
            exp = acc.token_expires_at if acc.token_expires_at.tzinfo else acc.token_expires_at.replace(tzinfo=timezone.utc)
            if exp <= datetime.now(timezone.utc):
                raise MultiPlatformError("TOKEN_EXPIRED", f"{acc.platform} access token expired; refresh or reconnect")
        return self.cipher.decrypt(acc.encrypted_access_token)


class MultiPlatformPublishingService:
    def __init__(self, config: Config, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self.config = config
        self.transport = transport

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=30.0, transport=self.transport, follow_redirects=False)

    @staticmethod
    def validate_for_platform(platform: str, content_type: str, media_urls: list[str], caption: str) -> None:
        p = (platform or "instagram").lower()
        ct = (content_type or "image").lower()
        spec = PLATFORM_SPECS.get(p)
        if not spec:
            raise MultiPlatformError("UNSUPPORTED_PLATFORM", f"Unsupported social platform: {p}")
        if ct not in spec["supported_content_types"]:
            raise MultiPlatformError(
                "UNSUPPORTED_MEDIA_TYPE",
                f"{spec['label']} API does not support content type '{ct}'. Allowed: {', '.join(spec['supported_content_types'])}",
            )
        if not spec["text_only_allowed"] and not media_urls:
            raise MultiPlatformError("MISSING_MEDIA", f"{spec['label']} requires verified media URLs for '{ct}' posts")
        if p == "youtube" and not any(u for u in media_urls):
            raise MultiPlatformError("MISSING_VIDEO", "YouTube requires a video asset")
        if not caption.strip() and ct == "text":
            raise MultiPlatformError("MISSING_CAPTION", "Text posts require non-empty caption content")

    async def publish(
        self,
        *,
        platform: str,
        account: InstagramAccount,
        access_token: str,
        content_type: str,
        media_urls: list[str],
        caption: str,
        alt_text: str | None = None,
    ) -> dict[str, Any]:
        p = platform.lower()
        ct = content_type.lower()
        self.validate_for_platform(p, ct, media_urls, caption)
        meta = account.platform_metadata_json or {}

        async with self._client() as client:
            if p == "facebook":
                page_id = meta.get("page_id") or account.ig_user_id.removeprefix("fb_")
                ver = self.config.meta_graph_api_version
                if ct == "text" or not media_urls:
                    resp = await client.post(
                        f"https://graph.facebook.com/{ver}/{page_id}/feed",
                        data={"message": caption, "access_token": access_token},
                    )
                elif ct in ("reel", "short_form_video"):
                    resp = await client.post(
                        f"https://graph.facebook.com/{ver}/{page_id}/videos",
                        data={"file_url": media_urls[0], "description": caption, "access_token": access_token},
                    )
                else:
                    resp = await client.post(
                        f"https://graph.facebook.com/{ver}/{page_id}/photos",
                        data={"url": media_urls[0], "caption": caption, "access_token": access_token},
                    )
                if resp.status_code not in (200, 201):
                    raise MultiPlatformError("FB_PUBLISH_ERROR", f"Facebook API error ({resp.status_code}): {resp.text}", http_status=resp.status_code)
                body = resp.json()
                remote_id = str(body.get("post_id") or body.get("id") or "")
                if not remote_id:
                    raise MultiPlatformError("FB_UNCONFIRMED", "Facebook Graph API did not return a confirmed post ID", uncertain=True)
                return {
                    "remote_media_id": remote_id,
                    "permalink": f"https://www.facebook.com/{remote_id}",
                    "receipt": {"platform": "facebook", "page_id": page_id, "remote_id": remote_id, "raw": body},
                }

            if p == "linkedin":
                author = meta.get("author_urn") or f"urn:li:person:{account.ig_user_id.removeprefix('li_')}"
                payload: dict[str, Any] = {
                    "author": author,
                    "lifecycleState": "PUBLISHED",
                    "specificContent": {
                        "com.linkedin.ugc.ShareContent": {
                            "shareCommentary": {"text": caption},
                            "shareMediaCategory": "NONE" if (ct == "text" or not media_urls) else "ARTICLE",
                            **(
                                {
                                    "media": [
                                        {
                                            "status": "READY",
                                            "originalUrl": u,
                                            "description": {"text": (alt_text or caption)[:200]},
                                        }
                                        for u in media_urls[:9]
                                    ]
                                }
                                if (ct != "text" and media_urls)
                                else {}
                            ),
                        }
                    },
                    "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
                }
                resp = await client.post(
                    "https://api.linkedin.com/v2/ugcPosts",
                    json=payload,
                    headers={"Authorization": f"Bearer {access_token}", "X-Restli-Protocol-Version": "2.0.0"},
                )
                if resp.status_code not in (200, 201):
                    raise MultiPlatformError("LINKEDIN_PUBLISH_ERROR", f"LinkedIn API error ({resp.status_code}): {resp.text}", http_status=resp.status_code)
                body = resp.json() if resp.content else {}
                post_urn = str(resp.headers.get("x-restli-id") or body.get("id") or "")
                if not post_urn:
                    raise MultiPlatformError("LINKEDIN_UNCONFIRMED", "LinkedIn API did not return post URN", uncertain=True)
                return {
                    "remote_media_id": post_urn,
                    "permalink": f"https://www.linkedin.com/feed/update/{post_urn}/",
                    "receipt": {"platform": "linkedin", "author_urn": author, "remote_id": post_urn, "raw": body},
                }

            if p == "youtube":
                # YouTube official resumable/snippet creation metadata endpoint
                title = (caption.splitlines()[0] if caption else "Yuj Studio Video")[:95]
                snippet_body = {
                    "snippet": {
                        "title": title or "Yuj Studio Upload",
                        "description": caption[:4900],
                        "categoryId": "22",
                    },
                    "status": {"privacyStatus": "public"},
                    "source_media_url": media_urls[0],
                }
                resp = await client.post(
                    "https://www.googleapis.com/upload/youtube/v3/videos?part=snippet,status",
                    json=snippet_body,
                    headers={"Authorization": f"Bearer {access_token}"},
                )
                if resp.status_code not in (200, 201):
                    raise MultiPlatformError("YOUTUBE_PUBLISH_ERROR", f"YouTube Data API error ({resp.status_code}): {resp.text}", http_status=resp.status_code)
                body = resp.json()
                vid_id = str(body.get("id") or "")
                if not vid_id:
                    raise MultiPlatformError("YOUTUBE_UNCONFIRMED", "YouTube API did not return a confirmed video ID", uncertain=True)
                return {
                    "remote_media_id": vid_id,
                    "permalink": f"https://www.youtube.com/watch?v={vid_id}",
                    "receipt": {"platform": "youtube", "video_id": vid_id, "title": title, "raw": body},
                }

        raise MultiPlatformError("UNSUPPORTED_PLATFORM", f"Unhandled platform '{p}'")


class MultiPlatformInsightsService:
    def __init__(self, config: Config, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self.config = config
        self.transport = transport

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=20.0, transport=self.transport, follow_redirects=False)

    async def fetch_account_metrics(self, platform: str, account: InstagramAccount, access_token: str) -> tuple[dict[str, Any], dict[str, str]]:
        p = platform.lower()
        meta = account.platform_metadata_json or {}
        metrics: dict[str, Any] = {"reach": None, "views": None, "total_interactions": None, "followers": None}
        statuses: dict[str, str] = {k: "unavailable" for k in metrics}

        async with self._client() as client:
            if p == "facebook":
                page_id = meta.get("page_id") or account.ig_user_id.removeprefix("fb_")
                ver = self.config.meta_graph_api_version
                resp = await client.get(
                    f"https://graph.facebook.com/{ver}/{page_id}/insights",
                    params={"metric": "page_impressions,page_post_engagements,page_fans", "period": "day", "access_token": access_token},
                )
                if resp.status_code == 200:
                    for item in (resp.json().get("data") or []):
                        vals = item.get("values") or []
                        val = vals[-1].get("value") if vals else None
                        if val is None:
                            continue
                        name = item.get("name")
                        if name == "page_impressions":
                            metrics["views"] = val
                            statuses["views"] = "ok"
                        elif name == "page_post_engagements":
                            metrics["total_interactions"] = val
                            statuses["total_interactions"] = "ok"
                        elif name == "page_fans":
                            metrics["followers"] = val
                            statuses["followers"] = "ok"
            elif p == "youtube":
                ch_id = meta.get("channel_id") or account.ig_user_id.removeprefix("yt_")
                resp = await client.get(
                    "https://www.googleapis.com/youtube/v3/channels",
                    params={"part": "statistics", "id": ch_id},
                    headers={"Authorization": f"Bearer {access_token}"},
                )
                if resp.status_code == 200:
                    items = resp.json().get("items") or []
                    if items:
                        st = items[0].get("statistics") or {}
                        if st.get("viewCount") is not None:
                            metrics["views"] = int(st["viewCount"])
                            statuses["views"] = "ok"
                        if st.get("subscriberCount") is not None:
                            metrics["followers"] = int(st["subscriberCount"])
                            statuses["followers"] = "ok"
            elif p == "linkedin":
                statuses = {k: "not_supported_by_personal_scope" for k in metrics}

        return metrics, statuses

    async def fetch_media_metrics(self, platform: str, account: InstagramAccount, remote_id: str, access_token: str) -> tuple[dict[str, Any], dict[str, str]]:
        p = platform.lower()
        metrics: dict[str, Any] = {
            "views": None,
            "reach": None,
            "likes": None,
            "comments": None,
            "shares": None,
            "saved": None,
            "clicks": None,
            "total_interactions": None,
        }
        statuses: dict[str, str] = {k: "unavailable" for k in metrics}

        async with self._client() as client:
            if p == "facebook":
                ver = self.config.meta_graph_api_version
                resp = await client.get(
                    f"https://graph.facebook.com/{ver}/{remote_id}/insights",
                    params={"metric": "post_impressions,post_impressions_unique,post_clicks,post_reactions_by_type_total", "access_token": access_token},
                )
                if resp.status_code == 200:
                    for item in (resp.json().get("data") or []):
                        vals = item.get("values") or []
                        val = vals[-1].get("value") if vals else None
                        if val is None:
                            continue
                        name = item.get("name")
                        if name == "post_impressions":
                            metrics["views"] = val
                            statuses["views"] = "ok"
                        elif name == "post_impressions_unique":
                            metrics["reach"] = val
                            statuses["reach"] = "ok"
                        elif name == "post_clicks":
                            metrics["clicks"] = val
                            statuses["clicks"] = "ok"
                        elif name == "post_reactions_by_type_total" and isinstance(val, dict):
                            metrics["likes"] = sum(int(v) for v in val.values())
                            statuses["likes"] = "ok"
            elif p == "youtube":
                resp = await client.get(
                    "https://www.googleapis.com/youtube/v3/videos",
                    params={"part": "statistics", "id": remote_id},
                    headers={"Authorization": f"Bearer {access_token}"},
                )
                if resp.status_code == 200:
                    items = resp.json().get("items") or []
                    if items:
                        st = items[0].get("statistics") or {}
                        if st.get("viewCount") is not None:
                            metrics["views"] = int(st["viewCount"])
                            statuses["views"] = "ok"
                        if st.get("likeCount") is not None:
                            metrics["likes"] = int(st["likeCount"])
                            statuses["likes"] = "ok"
                        if st.get("commentCount") is not None:
                            metrics["comments"] = int(st["commentCount"])
                            statuses["comments"] = "ok"
            elif p == "linkedin":
                resp = await client.get(
                    f"https://api.linkedin.com/v2/socialActions/{remote_id}",
                    headers={"Authorization": f"Bearer {access_token}"},
                )
                if resp.status_code == 200:
                    body = resp.json()
                    likes = (body.get("likesSummary") or {}).get("totalLikes")
                    comments = (body.get("commentsSummary") or {}).get("totalFirstLevelComments")
                    if likes is not None:
                        metrics["likes"] = int(likes)
                        statuses["likes"] = "ok"
                    if comments is not None:
                        metrics["comments"] = int(comments)
                        statuses["comments"] = "ok"

        return metrics, statuses
