# YUJ STUDIO V2.0 — Database Schema

## 1. Persistence Engine & Migrations
- **Database:** PostgreSQL 16 (compatible with Supabase PostgreSQL; SQLite supported for local development and isolated unit tests).
- **ORM & Migrations:** SQLAlchemy 2.0 (`backend/app/models/entities.py`) and Alembic (`backend/alembic/versions/0001_initial_v2_schema.py`).
- **Row-Level Security (RLS):** On PostgreSQL, `0001_initial_v2_schema.py` enables RLS policies (`tenant_isolation_<table>`) scoped to `app.current_user_id` on all tenant-owned tables, alongside backend repository enforcement (`get_owned`, `list_owned`).

## 2. Core Tables
1. `users`: `id`, `email` (unique), `password_hash` (scrypt), `full_name`, `role`, `timezone`, `is_active`, UTC timestamps.
2. `user_sessions`: `id`, `user_id` (FK), `token_hash` (unique), `csrf_token`, `ip_address`, `user_agent`, `expires_at`, `revoked_at`.
3. `brands`: `id`, `user_id` (FK), `slug` (unique per user), `name`, `description`, `approval_required`, `timezone`.
4. `instagram_accounts`: `id`, `user_id` (FK), `brand_id` (FK), `ig_user_id` (unique per user), `username`, `display_name`, `account_type`, `encrypted_access_token`, `token_expires_at`, `last_refreshed_at`, `scopes` (JSON), `eligible`, `status`, `last_error`.
5. `oauth_states`: `id`, `user_id` (FK), `brand_id`, `state_hash` (unique), `redirect_uri`, `expires_at`, `consumed_at`.
6. `media_assets`: `id`, `user_id` (FK), `brand_id`, `storage_provider`, `bucket`, `object_key` (unique per user), `stored_filename`, `original_filename`, `mime_type`, `media_kind`, `size_bytes`, `width`, `height`, `duration_seconds`, `sha256`, `status`, `public_url`, `url_expires_at`.
7. `campaigns`: `id`, `user_id` (FK), `brand_id`, `name`, `objective`, `status`, `brands_json`, `channels_json`, `version`.
8. `content`: `id`, `user_id` (FK), `brand_id`, `campaign_id`, `media_asset_id`, `carousel_asset_ids`, `cover_asset_id`, `content_type`, `caption`, `hashtags`, `alt_text`, `language`, `status`, `current_version`, `approved_version`, `approved_by_user_id`, `approved_at`, `rejection_reason`.
9. `content_versions`: immutable snapshots (`content_id`, `version_number` unique pair).
10. `approvals`: immutable audit trail (`content_id`, `content_version_id`, `version_number`, `decision`, `comment`, `actor_user_id`).
11. `publish_jobs`: `id`, `user_id`, `brand_id`, `instagram_account_id`, `content_id`, `approved_content_version`, `idempotency_key` (unique per user), `scheduled_at` (UTC), `timezone`, `status`, `ig_container_id`, `remote_media_id`, `permalink`, `retry_count`, `max_retries`, `next_retry_at`, `locked_at`, `locked_by`, `last_error_code`, `last_error_message`, `published_at`.
12. `publish_attempts`: per-attempt execution trace (`publish_job_id`, `attempt_number`, `stage`, `status`, `ig_container_id`, `remote_media_id`, `error_code`, `error_message`).
13. `insights_snapshots`: historical `account` and `media` insights (`metrics_json`, `metric_statuses_json`, `metric_date`, `synced_at`).
14. `audit_logs`: security and workflow audit trail.
15. `webhook_events`: idempotent Meta webhook log (`event_key` unique).
16. `data_deletion_requests`: Meta Data Deletion Callback tracking (`confirmation_code` unique).

## 3. Backup & Recovery Strategy
- **PostgreSQL:** Enable automated daily `pg_dump` / Supabase Point-in-Time Recovery (PITR) and retain WAL archives.
- **Encryption Keys:** Back up `TOKEN_ENCRYPTION_KEYS` in a secure secret manager (AWS Secrets Manager / Vault / Render Secret Files) separately from DB backups.
