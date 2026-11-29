# Instagram OAuth Flow (Instagram API with Instagram Login)

## 1. Sequence
1. User clicks **CONTINUE WITH INSTAGRAM** -> frontend calls `POST /api/v1/instagram/oauth/start`.
2. Backend creates a cryptographic `state` (SHA-256 hash saved in `oauth_states` with 10-minute expiry) and returns `https://www.instagram.com/oauth/authorize?...` with scopes `instagram_business_basic,instagram_business_content_publish,instagram_business_manage_insights` (and optional `instagram_business_manage_comments`).
3. Instagram redirects back to `GET /api/v1/instagram/oauth/callback?code=...&state=...`.
4. Backend verifies single-use `oauth_states` record and exchanges `code` via `POST https://api.instagram.com/oauth/access_token`.
5. Backend exchanges the short-lived token (1 hour) for a long-lived token (60 days) via `GET https://graph.instagram.com/access_token?grant_type=ig_exchange_token`.
6. Backend fetches profile via `GET https://graph.instagram.com/{version}/me?fields=id,user_id,username,account_type,name,profile_picture_url`.
7. **Eligibility Gate:**
   - `Business` or `Media_Creator` -> token encrypted with `MultiFernet`, stored with `eligible=True`, `status="connected"`.
   - `Personal` -> token NOT stored for publishing; account marked `unsupported_personal` with guided instructions to switch to Business or Creator.

## 2. Token Refresh Lifecycle
- Instagram Login uses `GET https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token` (no OAuth2 `refresh_token` exists).
- Tokens must be >= 24 hours old and unexpired to refresh.
- Background ARQ job `refresh_expiring_tokens` renews tokens within 15 days of expiry; revocation errors (`code=190`) mark the account `revoked` and surface a reconnection alert.
