# YUJ STUDIO V2.0 — Master Implementation Plan

**Created:** 2026-11-28  
**Execution Strategy:** Execute strictly in dependency order across Stages 1–12. Verify every stage with automated tests before advancing.

---

## Stage-by-Stage Execution Plan

### Stage 1: Security Remediation & Modular Core Skeleton (Phases 1 & 11 Foundation)
- Create modular `backend/app/` package structure (`config/`, `security/`, `models/`, `schemas/`, `repositories/`, `services/`, `routers/`, `middleware/`, `workers/`, `main.py`).
- Keep `backend/gateway.py` as a thin compatibility entrypoint importing `app` and `create_app` from `app.main` so existing deployment commands (`uvicorn gateway:app`) and compatibility tests continue working cleanly.
- Remove `yuj_admin_secret_key_1234567890_v05` from `backend/gateway.py`, `frontend/app.js`, and `frontend/engine15.html`.
- Implement strict `ENV_MODE` (`demo` | `development` | `production`), removing `or True` hacks.
- Fix CORS (`YUJ_CONSOLE_ORIGIN`, no `*` with `allow_credentials=True`), origin validation, strict CSRF (`403` on missing or invalid `X-CSRF-Token`), `require_session()` across all protected routes, RBAC (`admin`, `reviewer`, `editor`, `viewer`), and `Fernet` / `MultiFernet` token encryption with key rotation.
- Harden `/uploads/{filename}` (path traversal prevention, UUID object keys, strict extension/MIME allowlist).

### Stage 2: PostgreSQL Multi-Tenant Database & Alembic (Phase 7)
- Implement SQLAlchemy 2.0 ORM models for all 14+ core entities (`users`, `user_sessions`, `brands`, `instagram_accounts`, `oauth_states`, `media_assets`, `campaigns`, `content`, `content_versions`, `approvals`, `publish_jobs`, `publish_attempts`, `insights_snapshots`, `audit_logs`, `webhook_events`, `data_deletion_requests`).
- Add Alembic configuration and initial migration including PostgreSQL Row-Level Security (RLS) policies, foreign keys, unique constraints, and UTC timestamps.
- Implement tenant-scoped repositories enforcing `(id, user_id)` on every read/write query.
- Support multi-user registration/login (`POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`) plus backward-compatible `/api/login`, `/api/logout`, `/api/session` for single-operator console password setups.

### Stage 3: Instagram Professional Account Onboarding (Phase 2)
- Implement `InstagramOAuthService` targeting official **Instagram API with Instagram Login**:
  - `https://www.instagram.com/oauth/authorize` with `instagram_business_basic`, `instagram_business_content_publish`, `instagram_business_manage_insights`, optional `instagram_business_manage_comments`.
  - Server-side `oauth_states` persistence and verification.
  - Code exchange via `POST https://api.instagram.com/oauth/access_token`.
  - Short-lived → long-lived exchange via `GET https://graph.instagram.com/access_token?grant_type=ig_exchange_token`.
  - Profile & eligibility check via `GET https://graph.instagram.com/{version}/me?fields=id,user_id,username,account_type,name,profile_picture_url`.
  - Explicit rejection of `Personal` accounts with guided conversion steps (`"Your Instagram account is currently Personal. YUJ STUDIO requires a Business or Creator account for publishing and supported insights."`).
  - Encrypt access token with `MultiFernet`, store scopes, expiration, and brand assignment.
  - Implement token refresh via `GET https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token` (>=24h old, unexpired), revocation handling, and disconnection.

### Stage 4: Supabase Media Storage & Upload Pipeline (Phase 4)
- Implement `MediaStorageService` using signed upload URLs (`POST /api/v1/media/upload-url`), browser direct-to-Supabase upload, backend validation (`POST /api/v1/media/{asset_id}/finalize`) verifying MIME type, magic bytes, file size, media dimensions/specs, tenant-isolated keys (`tenants/{user_id}/brands/{brand_id}/{uuid}.{ext}`), and Meta-fetchable HTTPS signed/public URL generation with bounded expiry.
- Remove the 8 MB cap for video/Reels (supporting configurable limits up to Meta Reels specs, e.g. 300 MB / 1 GB).
- Implement abandoned upload cleanup worker.

### Stage 5: Instagram Publishing Engines — Photo, Reels, Carousel, Stories (Phases 5 & 6)
- Implement `InstagramPublishingService` using `https://graph.instagram.com/{version}/`:
  - **Photo:** validate image MIME/dimensions → create container → check status → `media_publish` → verify `remote_media_id` & permalink.
  - **Reels:** validate MP4/MOV specs (duration, aspect ratio, size) → create `media_type=REELS` container (with `video_url`, `caption`, optional `cover_url`, `share_to_feed`) → non-blocking async polling with exponential backoff handling `IN_PROGRESS`, `FINISHED`, `ERROR`, `EXPIRED`, unknown, timeout → `media_publish` → verify.
  - **Carousel:** validate 2–10 items → create `is_carousel_item=true` child containers → poll any video children → create `media_type=CAROUSEL` parent container → poll parent → `media_publish` → verify.
  - **Stories:** validate account eligibility (`Business`) and image/video specs → `media_type=STORIES` → poll if video → `media_publish`.
- Enforce idempotency keys, publishing quota checks (`content_publishing_limit`), and structured Meta error translation.

### Stage 6: Approval Enforcement & Persistent Scheduling (Phases 8 & 9)
- Enforce strict state machine (`DRAFT` → `IN_REVIEW` → `APPROVED` → `SCHEDULED` → `PUBLISHING` → `PUBLISHED`; `REJECTED`, `FAILED`, `UNCERTAIN`, `CANCELLED`).
- Bind approvals to exact `content_version`; editing approved content invalidates prior approval (`DRAFT` + increment version).
- Enforce backend approval check on both scheduling and worker execution (unless brand has `approval_required=False` explicitly configured by admin).
- Store `scheduled_at` in UTC + user `timezone`; never publish future-scheduled jobs early.

### Stage 7: Background Workers (Redis + ARQ) (Phase 8)
- Implement ARQ workers + scheduler loop with Redis locking, retries with exponential backoff, max retries, dead-letter handling, restart recovery, and reconciliation for `UNCERTAIN` publish outcomes.
- Workers for: scheduled publishing, Reels container status polling, token lifecycle refresh, Insights sync, abandoned media cleanup.

### Stage 8: Instagram Insights & Analytics (Phase 10)
- Implement `InstagramInsightsService` querying `graph.instagram.com/{version}/{ig_user_id}/insights` and `/{ig_media_id}/insights` with `views`, `reach`, `likes`, `comments`, `shares`, `saved`, `total_interactions`.
- Store historical `insights_snapshots`, tolerate 48-hour Meta latency, track `metric_statuses` (`ok`, `pending`, `unavailable`, `rate_limited`), and never fabricate data or coerce missing values to `0`.

### Stage 9: Webhooks, Meta Compliance & App Review Readiness (Phases 3 & 15)
- Implement `/privacy-policy`, `/data-deletion-callback` (signed_request HMAC-SHA256 verification + status tracking URL `/deletion-status`), `/api/v1/webhooks/meta` (GET challenge verification + POST `X-Hub-Signature-256` verification + idempotent persistence).
- Create `docs/META_APP_REVIEW.md`.

### Stage 10: Frontend Modularization & Quick Publish Drawer (Phases 12, 13, 14)
- Modularize `frontend/src/` (`api/`, `components/`, `pages/`, `state/`, `utils/`) while preserving existing YUJ STUDIO Obsidian/Orange/Teal visual identity and existing `frontend/tests/*.cjs` compatibility.
- Add **Continue with Instagram** one-click OAuth onboarding, Personal account conversion guide, brand assignment, and **Quick Publish Drawer** (drag-and-drop Photo/Reel/Carousel/Story, account selector, caption + hashtag generator, live stage tracking `UPLOADING` → `PROCESSING` → `AWAITING_APPROVAL` → `SCHEDULED` → `PUBLISHING` → `PUBLISHED` / `FAILED` / `UNCERTAIN`, and friendly Meta error explanations).

### Stage 11: Docker, CI/CD & Production Deployment (Phase 16)
- Fix `backend/Dockerfile` + add root `Dockerfile`, `docker-compose.yml` (PostgreSQL, Redis, API, ARQ Worker, Frontend), `.dockerignore`, updated `.env.example`, and `.github/workflows/ci.yml`.

### Stage 12: Comprehensive Testing & Full Documentation (Phases 17 & 18)
- Fix `test_gateway.py` and eliminate hard dependency on local Downloads folders.
- Add comprehensive `pytest` suites covering all required scenarios (Security, Instagram OAuth, Media, Reels, Scheduling, Approval, Database, Analytics, Webhooks/Compliance) + Node frontend tests.
- Complete all 14+ documents under `docs/`.
