# YUJ STUDIO V2.0 — Remaining Bugs & External Dependencies

**Date:** 2026-11-29

All **CRITICAL**, **HIGH**, **MEDIUM**, and **LOW** software defects identified during the independent adversarial audit have been fixed and verified via automated tests. The items below represent **environment/external-service dependencies** and **planned non-blocking items** that require external infrastructure or Meta approval rather than code patches:

1. **Live Meta Instagram OAuth & Publishing End-to-End Verification (External Credential Dependency — HIGH for Production Launch):**
   - `INSTAGRAM_APP_ID`, `INSTAGRAM_APP_SECRET`, `INSTAGRAM_REDIRECT_URI` (HTTPS), and a Meta Instagram Tester Business/Creator account are required to execute a real non-mocked OAuth handshake and live container publish against `https://graph.instagram.com`.
   - Public external users require **Meta App Review approval** for Advanced Access (`instagram_business_basic`, `instagram_business_content_publish`, `instagram_business_manage_insights`).

2. **Docker Daemon Not Present on Local Windows Host (Environment Dependency — MEDIUM):**
   - `docker` CLI is not installed on the local machine (`The term 'docker' is not recognized`). `Dockerfile`, `docker-compose.yml`, and `.github/workflows/ci.yml` were authored and verified structurally, but `docker build` / `docker compose up` must be executed in CI or on a host with Docker installed.

3. **Live PostgreSQL & Redis Runtime Verification (Environment Dependency — MEDIUM):**
   - Backend unit/integration/Alembic tests and PostgreSQL RLS DDL were verified using SQLite and mocked transports; live PostgreSQL 16 (`FORCE ROW LEVEL SECURITY` runtime enforcement) and live Redis 7 + ARQ worker execution (`arq app.workers.tasks.WorkerSettings`) require running the `docker-compose.yml` stack or managed Postgres/Redis instances.

4. **Engine15 Legacy `engine15.html` Inline Rendering vs. Server-Side Video `ffprobe` (LOW):**
   - Direct-to-Supabase browser video uploads rely on HTML5 `<video>` metadata for duration/dimension extraction before `finalize`. Adding optional `ffprobe` inspection inside the ARQ worker container is recommended if strict server-side H.264/AAC codec pre-verification is desired before sending `video_url` to Meta.
