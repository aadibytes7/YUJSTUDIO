# YUJ STUDIO V2.0 — API Reference

All state-changing cookie-authenticated requests require `X-CSRF-Token` and an allowed `Origin`.

## Auth & Session
- `GET /api/config` — Public runtime mode & feature flags (`demo` | `development` | `production`).
- `GET /api/session` — Current session status & CSRF token.
- `POST /api/login` — Single-operator console password login.
- `POST /api/auth/register` / `POST /api/auth/login` / `GET /api/auth/me` — Multi-tenant email/password auth.
- `POST /api/logout` — Revokes server session & clears cookie.

## Instagram OAuth & Accounts
- `POST /api/v1/instagram/oauth/start` — Generates `OAuthState` and Instagram Login URL.
- `GET /api/v1/instagram/oauth/callback` — Exchanges code, upgrades to long-lived token, enforces Business/Creator eligibility.
- `GET /api/v1/accounts`, `POST /api/v1/accounts/{id}/refresh-token`, `DELETE /api/v1/accounts/{id}`, `POST /api/v1/accounts/{id}/assign-brand`.
- `GET /api/v1/brands`, `POST /api/v1/brands`.

## Media Storage
- `POST /api/v1/media/upload-url` — Returns signed direct upload URL.
- `POST /api/v1/media/finalize` — Validates uploaded asset & issues Meta-fetchable HTTPS URL.
- `POST /api/v1/media/upload` — Multipart fallback upload.
- `GET /api/v1/media/assets`, `GET /api/v1/media/assets/{id}`.

## Content, Approvals & Publishing
- `GET /api/v1/content`, `POST /api/v1/content`, `PATCH /api/v1/content/{id}`, `GET /api/v1/content/{id}/versions`.
- `POST /api/v1/content/{id}/submit-review`, `POST /api/v1/content/{id}/approve`, `POST /api/v1/content/{id}/reject`.
- `POST /api/v1/publish/now`, `POST /api/v1/content/{id}/schedule`.
- `GET /api/v1/jobs`, `GET /api/v1/jobs/{id}`, `GET /api/v1/calendar`.
- `POST /api/v1/jobs/{id}/reschedule`, `POST /api/v1/jobs/{id}/cancel`, `POST /api/v1/jobs/{id}/reconcile`.

## Insights, Compliance & Health
- `POST /api/v1/insights/sync/account/{account_id}`, `POST /api/v1/insights/sync/media/{account_id}/{remote_media_id}`, `GET /api/v1/insights/overview`.
- `GET /privacy-policy`, `POST /data-deletion-callback`, `GET /deletion-status`, `GET/POST /api/v1/webhooks/meta`.
- `GET /health/live`, `GET /health/ready`.
