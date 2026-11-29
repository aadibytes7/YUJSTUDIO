# YUJ STUDIO V2.0 — System Architecture

## 1. High-Level Architecture

YUJ STUDIO V2.0 is a multi-tenant, Instagram-first social media automation platform built on FastAPI, SQLAlchemy 2.0 + PostgreSQL (with Alembic & RLS), Redis + ARQ background workers, Supabase Storage, and modular ES2022 frontend components.

```mermaid
flowchart TB
    Browser["Browser SPA + ES Modules (frontend/src/)"] -->|Cookie + X-CSRF-Token| API["FastAPI Backend (backend/app/main.py)"]
    Browser -->|Signed Upload URL (PUT)| Storage["Supabase Storage / Local Dev Fallback"]
    API --> DB[(PostgreSQL + RLS)]
    API --> Redis[(Redis Queue / Locks)]
    Worker["ARQ Background Worker (app.workers.tasks)"] --> Redis
    Worker --> DB
    Worker -->|graph.instagram.com| MetaIG["Instagram API with Instagram Login"]
    API -->|OAuth & Immediate API| MetaIG
    MetaIG -->|Webhooks & Data Deletion| API
```

## 2. Backend Module Layout (`backend/app/`)
- `config/settings.py`: Strict `ENV_MODE` (`demo`, `development`, `production`) and origin/TLS validation.
- `security/`: `TokenCipher` (`MultiFernet` key rotation), scrypt password hashing, revocable DB sessions, CSRF enforcement, path traversal & magic-byte upload guards.
- `models/entities.py`: 16 SQLAlchemy 2.0 relational tables with tenant foreign keys and unique constraints.
- `repositories/base.py`: Tenant-scoped `get_owned` and `list_owned` query helpers.
- `services/`: `InstagramOAuthService`, `MediaStorageService`, `InstagramPublishingService`, `ApprovalService`, `SchedulingService`, `InstagramInsightsService`, `ComplianceService`.
- `routers/`: Modular endpoints (`auth`, `oauth`, `accounts`, `media`, `campaigns`, `approvals`, `publish`, `insights`, `webhooks`, `health`, `proxy`).
- `workers/tasks.py`: ARQ background jobs for scheduled publishing, Reels polling, token refresh, insights sync, and abandoned media cleanup.
- `backend/gateway.py`: Thin compatibility wrapper re-exporting `app`, `create_app`, `Config`, and allowlist helpers.

## 3. Frontend Module Layout (`frontend/src/`)
- `src/api/`: `client.js`, `auth.js`, `instagram.js`, `media.js`, `publishing.js`, `insights.js`.
- `src/components/`: `InstagramConnectButton.js`, `AccountSelector.js`, `MediaUploader.js`, `QuickPublishDrawer.js`, `ApprovalPanel.js`, `PublishingStatus.js`, `AnalyticsDashboard.js`.
- `src/utils/errors.js`: Actionable Meta Graph API error translation.
- `src/main.js`: Mounts Quick Publish Drawer, **Continue with Instagram** onboarding, multi-user login tabs, and Insights sync trigger alongside `app.js` (preserving offline Demo mode).
