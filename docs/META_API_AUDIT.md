# YUJ STUDIO — Meta & Instagram API Audit (Phase 0 Baseline)

**Audit Date:** 2026-11-28  
**Verified Against:** Official Meta for Developers documentation (`Instagram API with Instagram Login`, `graph.instagram.com`, Content Publishing, Insights, Webhooks, Data Deletion Callback).

---

## 1. Current Implementation vs. Current Meta Specifications

| Capability | Current Implementation (`gateway.py`) | Official Meta Specification (`Instagram API with Instagram Login`) | Gap / Defect |
|---|---|---|---|
| **OAuth Login Flow** | None (relies on manual `META_ACCESS_TOKEN` env var) | Authorization via `https://www.instagram.com/oauth/authorize`, code exchange via `POST https://api.instagram.com/oauth/access_token`, long-lived exchange via `GET https://graph.instagram.com/access_token?grant_type=ig_exchange_token`. | **Missing completely.** |
| **API Host Domain** | `https://graph.facebook.com/v21.0/...` | **Instagram Login tokens MUST call `https://graph.instagram.com/{version}/...`** (not `graph.facebook.com`, which is for Facebook Login with Page-linked IG). | **Wrong host for Instagram Login.** |
| **Facebook Page Dependency** | `resolve_meta_context` queries `me/accounts` and requires `TAXILAAUTO_PAGE_ID` fallback `"1331411980059857"`. | Instagram API with Instagram Login authenticates directly to Instagram Business/Creator accounts **without requiring a Facebook Page**. | **Obsolete Page coupling.** |
| **Scopes** | None configured | Modern scopes: `instagram_business_basic`, `instagram_business_content_publish`, `instagram_business_manage_insights`, `instagram_business_manage_comments` (optional). Legacy `instagram_basic` / Basic Display API are retired/deprecated. | **Missing scope management & verification.** |
| **Account Identification & Eligibility** | Hardcoded `"17841450567419332"` and `"Taxilaauto · Instagram"`. | `GET https://graph.instagram.com/{version}/me?fields=id,user_id,username,account_type,name,profile_picture_url`. Eligible `account_type`: `Business` or `Media_Creator` (case-insensitive check; `Personal` is unsupported). | **No account type check; hardcoded IDs.** |
| **Token Refresh** | None | Short-lived (1h) → Long-lived (60d) via `ig_exchange_token`. Long-lived renewal via `GET https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token` (only when token is >=24h old and unexpired; no OAuth2 `refresh_token` exists). | **Missing lifecycle & proactive refresh.** |
| **Photo Publishing** | `POST /{ig_id}/media` (`image_url`, `caption`) → immediate `POST /{ig_id}/media_publish` on `graph.facebook.com`. | `POST https://graph.instagram.com/{version}/{ig_user_id}/media` (`image_url`, `caption`, optional `alt_text`/`user_tags`) → check container status if needed → `POST /{ig_user_id}/media_publish`. | **Uses wrong host, lacks container status check, lacks idempotency & verification.** |
| **Reels Publishing** | Not implemented | `POST /{ig_user_id}/media` with `media_type=REELS`, `video_url` (or resumable upload), `caption`, optional `cover_url`/`thumb_offset`/`share_to_feed` → async poll `GET /{container_id}?fields=status_code,status` (`IN_PROGRESS`, `FINISHED`, `ERROR`, `EXPIRED`, `PUBLISHED`) → `POST /{ig_user_id}/media_publish`. | **Missing completely.** |
| **Carousel Publishing** | Not implemented | Create child containers (`is_carousel_item=true`, up to 10 items) → poll video children if any → create parent container (`media_type=CAROUSEL`, `children=...`, `caption`) → poll parent → `media_publish`. | **Missing completely.** |
| **Stories Publishing** | Not implemented | `POST /{ig_user_id}/media` with `media_type=STORIES` (`image_url` or `video_url`) → poll if video → `media_publish`. Note: Stories API availability is restricted to eligible Business accounts per Meta policy and cannot include interactive stickers via basic containers. | **Missing completely.** |
| **Publishing Quota Check** | Not implemented | `GET /{ig_user_id}/content_publishing_limit?fields=config,quota_usage` (default 50 API-published posts per rolling 24 hours). | **Missing quota awareness.** |
| **Insights & Analytics** | `/analytics/overview` returns `[]`. | Account insights: `GET https://graph.instagram.com/{version}/{ig_user_id}/insights?metric=reach,views,total_interactions&period=day` (requires `instagram_business_manage_insights`, 90-day retention, 100+ followers threshold for some metrics, up to 48h latency). Media insights: `GET /{ig_media_id}/insights`. Organic-only metrics under Instagram Login. | **Missing completely.** |
| **Compliance & Webhooks** | No Privacy Policy route, no Data Deletion Callback, no webhook handler. | Public Privacy Policy URL, signed `POST` Data Deletion Callback (`signed_request` HMAC-SHA256 verification returning `{url, confirmation_code}`), status page, and Meta webhook verification (`hub.mode`, `hub.verify_token`, `hub.challenge`) + `X-Hub-Signature-256`. | **Missing completely.** |

---

## 2. Critical Meta API Constraints to Enforce in V2.0

1. **API Version Configurability:** Never hardcode `v21.0` across files; centralize `META_GRAPH_API_VERSION` (defaulting to current `v21.0` / `v22.0` configurable via env) and `INSTAGRAM_GRAPH_BASE_URL=https://graph.instagram.com`.
2. **Never Mix Login Domains:** Tokens issued by `api.instagram.com/oauth/access_token` must call `graph.instagram.com`, while optional legacy Facebook Page publishing (if kept as a separate adapter) uses `graph.facebook.com`.
3. **Resilient Reels Specs Validation:**
   - Container: MP4 / MOV; video codec H.264/HEVC; audio codec AAC (44.1/48 kHz); aspect ratio recommended 9:16 (supported 0.01:1 to 10:1, Reels feed 9:16); duration 3s–15m (IG Reels API max 15 min / 900s, min 3s); max size up to 1 GB (or 300 MB depending on upload method — validate configurable platform limits); `moov` atom at start (`faststart`).
4. **Insights Honesty:** Metrics unavailable due to account thresholds (<100 followers), missing `instagram_business_manage_insights` permission, unsupported media type, or 48h Meta delay must be recorded as `unavailable` / `pending`, **never** zero or fabricated.
5. **App Review vs. Development Mode:** Clearly separate Standard Access (test users/roles only) from Advanced Access (public users after Meta App Review approval).
