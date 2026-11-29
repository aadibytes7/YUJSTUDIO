"""Official Instagram API with Instagram Login OAuth & token lifecycle service."""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx
from fastapi import HTTPException

from app.config.settings import Config
from app.db.session import DatabaseManager
from app.models.entities import AuditLog, InstagramAccount, OAuthState
from app.repositories.base import get_owned, resolve_owned_brand_id
from app.security.crypto import TokenCipher, TokenDecryptionError, hmac_digest

INSTAGRAM_AUTHORIZE_URL = "https://www.instagram.com/oauth/authorize"
INSTAGRAM_TOKEN_URL = "https://api.instagram.com/oauth/access_token"
INSTAGRAM_GRAPH_BASE = "https://graph.instagram.com"

BASE_SCOPES = [
    "instagram_business_basic",
    "instagram_business_content_publish",
    "instagram_business_manage_insights",
]
OPTIONAL_COMMENTS_SCOPE = "instagram_business_manage_comments"

PERSONAL_ACCOUNT_GUIDANCE = (
    "Your Instagram account is currently Personal. YUJ STUDIO requires a Business or Creator "
    "account for publishing and supported insights."
)

CONVERSION_STEPS = [
    "Open the Instagram app and go to your Profile.",
    "Tap the menu (≡) → Settings and privacy → Account type and tools.",
    "Tap 'Switch to professional account'.",
    "Choose 'Business' or 'Creator', select your category, and save.",
    "Return to YUJ STUDIO and click 'Continue with Instagram' again.",
]


class InstagramOAuthService:
    def __init__(
        self,
        config: Config,
        db: DatabaseManager,
        cipher: TokenCipher,
        transport: httpx.AsyncBaseTransport | None = None,
        notifications=None,
    ) -> None:
        self.config = config
        self.db = db
        self.cipher = cipher
        self.transport = transport
        self.notifications = notifications

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=20.0, transport=self.transport, follow_redirects=False)

    @staticmethod
    def _hash_state(raw_state: str) -> str:
        return hashlib.sha256(raw_state.encode("utf-8")).hexdigest()

    @staticmethod
    def is_eligible_account_type(account_type: str | None) -> bool:
        normalized = (account_type or "").strip().lower()
        return normalized in ("business", "media_creator", "creator")

    def start_oauth(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        brand_id: str | None = None,
        include_comments_scope: bool = False,
        redirect_uri: str | None = None,
    ) -> dict:
        if not self.config.instagram_app_id:
            raise HTTPException(
                503,
                "Instagram Login is not configured on this server (missing INSTAGRAM_APP_ID).",
            )
        cb_uri = redirect_uri or self.config.instagram_redirect_uri
        if not cb_uri:
            raise HTTPException(
                503,
                "Instagram OAuth redirect URI is not configured (missing INSTAGRAM_REDIRECT_URI).",
            )

        raw_state = secrets.token_urlsafe(32)
        state_hash = self._hash_state(raw_state)
        binding_nonce = secrets.token_urlsafe(24)
        binding_hash = hmac_digest(self.config.effective_session_secret, f"oauth_bind:{binding_nonce}")
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)

        with self.db.session(user_id, workspace_id=workspace_id) as db:
            owned_brand_id = resolve_owned_brand_id(db, user_id, brand_id, workspace_id=workspace_id)
            db.add(
                OAuthState(
                    user_id=user_id,
                    workspace_id=workspace_id,
                    brand_id=owned_brand_id,
                    state_hash=state_hash,
                    binding_hash=binding_hash,
                    redirect_uri=cb_uri,
                    expires_at=expires_at,
                )
            )

        scopes = list(BASE_SCOPES)
        if include_comments_scope:
            scopes.append(OPTIONAL_COMMENTS_SCOPE)

        query = urlencode(
            {
                "client_id": self.config.instagram_app_id,
                "redirect_uri": cb_uri,
                "response_type": "code",
                "scope": ",".join(scopes),
                "state": raw_state,
                "enable_fb_login": "0",
                "force_authentication": "1",
            }
        )
        return {
            "authorization_url": f"{INSTAGRAM_AUTHORIZE_URL}?{query}",
            "state": raw_state,
            "binding_nonce": binding_nonce,
            "scopes": scopes,
            "expires_at": expires_at.isoformat(),
        }

    async def handle_callback(
        self,
        *,
        user_id: str | None,
        binding_nonce: str | None = None,
        code: str,
        state: str,
    ) -> dict:
        if not code or not state:
            raise HTTPException(400, "Missing OAuth authorization code or state parameter")
        if not self.config.instagram_app_id or not self.config.instagram_app_secret:
            raise HTTPException(503, "Instagram App credentials are not configured on this server")

        state_hash = self._hash_state(state)
        now = datetime.now(timezone.utc)
        binding_hash = (
            hmac_digest(self.config.effective_session_secret, f"oauth_bind:{binding_nonce}")
            if binding_nonce
            else None
        )

        with self.db.session(system_worker=True) as db:
            oauth_state = (
                db.query(OAuthState)
                .filter(OAuthState.state_hash == state_hash)
                .first()
            )
            if not oauth_state:
                raise HTTPException(400, "Invalid OAuth state parameter")

            session_matches = bool(user_id and oauth_state.user_id == user_id)
            binding_matches = bool(binding_hash and oauth_state.binding_hash and binding_hash == oauth_state.binding_hash)
            if not session_matches and not binding_matches:
                raise HTTPException(401, "OAuth session verification failed; please sign in and retry")

            resolved_user_id = oauth_state.user_id
            if oauth_state.consumed_at is not None:
                raise HTTPException(400, "OAuth state has already been used")
            exp = oauth_state.expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if exp <= now:
                raise HTTPException(400, "OAuth state expired; please restart Instagram connection")
            oauth_state.consumed_at = now
            redirect_uri = oauth_state.redirect_uri
            brand_id = oauth_state.brand_id
            wks_id = oauth_state.workspace_id

        user_id = resolved_user_id

        clean_code = code.rstrip("#_")
        async with self._client() as client:
            # 1. Exchange authorization code for short-lived Instagram User token
            token_resp = await client.post(
                INSTAGRAM_TOKEN_URL,
                data={
                    "client_id": self.config.instagram_app_id,
                    "client_secret": self.config.instagram_app_secret,
                    "grant_type": "authorization_code",
                    "redirect_uri": redirect_uri,
                    "code": clean_code,
                },
            )
            token_json = token_resp.json()
            if token_resp.status_code != 200 or "access_token" not in token_json:
                msg = token_json.get("error_message") or token_json.get("error", {}).get("message") or "Code exchange failed"
                raise HTTPException(400, f"Instagram OAuth token exchange failed: {msg}")

            short_token = token_json["access_token"]
            granted_scopes = token_json.get("permissions") or list(BASE_SCOPES)
            if isinstance(granted_scopes, str):
                granted_scopes = [s.strip() for s in granted_scopes.split(",") if s.strip()]

            # 2. Exchange short-lived token (1h) for long-lived token (60d)
            long_token = short_token
            expires_in = 3600
            ll_resp = await client.get(
                f"{INSTAGRAM_GRAPH_BASE}/access_token",
                params={
                    "grant_type": "ig_exchange_token",
                    "client_secret": self.config.instagram_app_secret,
                    "access_token": short_token,
                },
            )
            if ll_resp.status_code == 200:
                ll_json = ll_resp.json()
                if "access_token" in ll_json:
                    long_token = ll_json["access_token"]
                    expires_in = int(ll_json.get("expires_in", 5184000))

            # 3. Fetch profile & account_type via graph.instagram.com/me
            version = self.config.meta_graph_api_version
            me_resp = await client.get(
                f"{INSTAGRAM_GRAPH_BASE}/{version}/me",
                params={
                    "fields": "id,user_id,username,account_type,name,profile_picture_url",
                    "access_token": long_token,
                },
            )
            me_json = me_resp.json()
            if me_resp.status_code != 200 or not (me_json.get("user_id") or me_json.get("id")):
                msg = me_json.get("error", {}).get("message", "Could not retrieve Instagram profile")
                raise HTTPException(400, f"Instagram profile lookup failed: {msg}")

        ig_user_id = str(me_json.get("user_id") or me_json["id"])
        username = str(me_json.get("username") or ig_user_id)
        display_name = str(me_json.get("name") or username)
        account_type = str(me_json.get("account_type") or "Personal")
        profile_picture_url = me_json.get("profile_picture_url")
        eligible = self.is_eligible_account_type(account_type)
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)

        encrypted_token = self.cipher.encrypt(long_token) if eligible else None
        status = "connected" if eligible else "unsupported_personal"

        with self.db.session(user_id, workspace_id=wks_id) as db:
            account = (
                db.query(InstagramAccount)
                .filter(
                    InstagramAccount.user_id == user_id,
                    InstagramAccount.ig_user_id == ig_user_id,
                )
                .first()
            )
            if not account:
                account = InstagramAccount(
                    user_id=user_id,
                    workspace_id=wks_id,
                    brand_id=brand_id,
                    platform="instagram",
                    ig_user_id=ig_user_id,
                    username=username,
                    display_name=display_name,
                    account_type=account_type,
                    profile_picture_url=profile_picture_url,
                    encrypted_access_token=encrypted_token,
                    token_expires_at=expires_at if eligible else None,
                    last_refreshed_at=datetime.now(timezone.utc) if eligible else None,
                    scopes=granted_scopes,
                    eligible=eligible,
                    status=status,
                    last_error=None if eligible else PERSONAL_ACCOUNT_GUIDANCE,
                )
                db.add(account)
            else:
                if wks_id:
                    account.workspace_id = wks_id
                if brand_id:
                    account.brand_id = brand_id
                account.username = username
                account.display_name = display_name
                account.account_type = account_type
                account.profile_picture_url = profile_picture_url
                account.encrypted_access_token = encrypted_token
                account.token_expires_at = expires_at if eligible else None
                account.last_refreshed_at = datetime.now(timezone.utc) if eligible else None
                account.scopes = granted_scopes
                account.eligible = eligible
                account.status = status
                account.last_error = None if eligible else PERSONAL_ACCOUNT_GUIDANCE

            db.flush()
            db.add(
                AuditLog(
                    user_id=user_id,
                    workspace_id=wks_id,
                    action="instagram_oauth_connected" if eligible else "instagram_oauth_personal_rejected",
                    resource_type="instagram_account",
                    resource_id=account.id,
                    metadata_json={
                        "ig_user_id": ig_user_id,
                        "username": username,
                        "account_type": account_type,
                        "eligible": eligible,
                    },
                )
            )
            acc_id = account.id

        return {
            "account_id": acc_id,
            "ig_user_id": ig_user_id,
            "username": username,
            "display_name": display_name,
            "account_type": account_type,
            "eligible": eligible,
            "status": status,
            "scopes": granted_scopes,
            "token_expires_at": expires_at.isoformat() if eligible else None,
            "message": None if eligible else PERSONAL_ACCOUNT_GUIDANCE,
            "conversion_guide": [] if eligible else CONVERSION_STEPS,
        }

    def get_decrypted_token(self, account: InstagramAccount, *, required_scope: str | None = None) -> str:
        if not account.eligible or account.status != "connected":
            raise HTTPException(400, f"Instagram account @{account.username} is not connected for publishing")
        if account.token_expires_at:
            exp = account.token_expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if exp <= datetime.now(timezone.utc):
                with self.db.session(account.user_id) as db:
                    acc = get_owned(db, InstagramAccount, account.id, account.user_id)
                    if acc:
                        acc.status = "reauth_required"
                        acc.last_error = "Instagram access token expired; reconnect via Continue with Instagram."
                raise HTTPException(401, f"Instagram access token for @{account.username} has expired; reconnect account")
        if required_scope and account.scopes is not None and required_scope not in account.scopes:
            raise HTTPException(
                403,
                f"Instagram account @{account.username} lacks required permission '{required_scope}'. Please reconnect and grant all permissions.",
            )
        if not account.encrypted_access_token:
            raise HTTPException(401, f"Instagram account @{account.username} requires reauthorization")
        try:
            return self.cipher.decrypt(account.encrypted_access_token)
        except TokenDecryptionError as exc:
            raise HTTPException(401, "Stored Instagram token could not be decrypted; please reconnect account") from exc

    async def refresh_account_token(self, *, user_id: str, account_id: str, workspace_id: str | None = None) -> dict:
        pending_error: str | None = None
        current_token = ""
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            account = get_owned(db, InstagramAccount, account_id, user_id, workspace_id=workspace_id)
            if not account:
                raise HTTPException(404, "Instagram account not found")
            if not account.eligible or not account.encrypted_access_token:
                raise HTTPException(400, "Account does not hold a refreshable Instagram token")

            now = datetime.now(timezone.utc)
            if account.token_expires_at:
                exp = account.token_expires_at
                if exp.tzinfo is None:
                    exp = exp.replace(tzinfo=timezone.utc)
                if exp <= now:
                    account.status = "reauth_required"
                    account.last_error = "Instagram access token expired; reauthorization required."
                    pending_error = "Instagram token has already expired; reauthorization required"

            if not pending_error and account.last_refreshed_at:
                ref = account.last_refreshed_at
                if ref.tzinfo is None:
                    ref = ref.replace(tzinfo=timezone.utc)
                if (now - ref) < timedelta(hours=24):
                    return {
                        "account_id": account.id,
                        "status": account.status,
                        "refreshed": False,
                        "reason": "Meta requires long-lived tokens to be at least 24 hours old before refreshing.",
                        "token_expires_at": account.token_expires_at.isoformat() if account.token_expires_at else None,
                    }

            if not pending_error:
                try:
                    current_token = self.cipher.decrypt(account.encrypted_access_token)
                except TokenDecryptionError:
                    account.status = "reauth_required"
                    account.last_error = "Token decryption failed; reauthorization required."
                    pending_error = "Token decryption failed; reconnect Instagram account"

        if pending_error:
            raise HTTPException(401, pending_error)

        async with self._client() as client:
            resp = await client.get(
                f"{INSTAGRAM_GRAPH_BASE}/refresh_access_token",
                params={"grant_type": "ig_refresh_token", "access_token": current_token},
            )
            data = resp.json()

        refresh_error: str | None = None
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            account = get_owned(db, InstagramAccount, account_id, user_id, workspace_id=workspace_id)
            assert account is not None
            if resp.status_code != 200 or "access_token" not in data:
                err_code = data.get("error", {}).get("code")
                err_msg = data.get("error", {}).get("message", "Token refresh failed")
                account.status = "revoked" if err_code == 190 else "reauth_required"
                account.last_error = err_msg
                db.add(
                    AuditLog(
                        user_id=user_id,
                        workspace_id=account.workspace_id or workspace_id,
                        action="instagram_token_refresh_failed",
                        resource_type="instagram_account",
                        resource_id=account.id,
                        metadata_json={"error_code": err_code, "error": err_msg},
                    )
                )
                refresh_error = f"Instagram token refresh failed: {err_msg}"
            else:
                new_token = data["access_token"]
                expires_in = int(data.get("expires_in", 5184000))
                new_exp = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
                account.encrypted_access_token = self.cipher.encrypt(new_token)
                account.token_expires_at = new_exp
                account.last_refreshed_at = datetime.now(timezone.utc)
                account.status = "connected"
                account.last_error = None
                db.add(
                    AuditLog(
                        user_id=user_id,
                        workspace_id=account.workspace_id or workspace_id,
                        action="instagram_token_refreshed",
                        resource_type="instagram_account",
                        resource_id=account.id,
                        metadata_json={"expires_at": new_exp.isoformat()},
                    )
                )

        if refresh_error:
            raise HTTPException(401, refresh_error)

        return {
            "account_id": account_id,
            "status": "connected",
            "refreshed": True,
            "token_expires_at": new_exp.isoformat(),
        }

    def disconnect_account(self, *, user_id: str, account_id: str, workspace_id: str | None = None) -> dict:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            account = get_owned(db, InstagramAccount, account_id, user_id, workspace_id=workspace_id)
            if not account:
                raise HTTPException(404, "Instagram account not found")
            account.encrypted_access_token = None
            account.token_expires_at = None
            account.status = "disconnected"
            account.eligible = False
            account.last_error = "Disconnected by user"
            wks_id = account.workspace_id or workspace_id
            uname = account.username
            db.add(
                AuditLog(
                    user_id=user_id,
                    workspace_id=wks_id,
                    action="instagram_account_disconnected",
                    resource_type="instagram_account",
                    resource_id=account.id,
                    metadata_json={"ig_user_id": account.ig_user_id, "username": uname},
                )
            )
            db.flush()
        if self.notifications:
            self.notifications.emit(
                workspace_id=wks_id,
                user_id=user_id,
                event_type="account_disconnected",
                severity="warning",
                title=f"Account @{uname} disconnected",
                message=f"Instagram account @{uname} was disconnected and stored OAuth tokens were wiped.",
                resource_type="instagram_account",
                resource_id=account_id,
            )
        return {"account_id": account_id, "status": "disconnected"}
