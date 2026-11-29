# YUJ STUDIO — Database & Persistence Audit (Phase 0 Baseline)

**Audit Date:** 2026-11-28

---

## 1. Current Persistence State

Despite `docs/DATABASE_SCHEMA.md` describing SQLite tables (`campaigns`, `plans`, `plan_slots`, `content`, `accounts`, `jobs`), the actual deployed runtime in `backend/gateway.py` **has zero database persistence**:

```python
# backend/gateway.py lines 40-44
UPLOADED_ASSETS = []
CREATED_CAMPAIGNS = []
CREATED_CONTENT = []
CREATED_JOBS = []
```

### Observed Consequences
1. **Total Data Loss on Restart/Scale:** Any Render/Docker restart or multi-worker deployment wipes all campaigns, drafts, approvals, uploaded asset records, and job history.
2. **Supabase Dependency Misuse:** `backend/requirements.txt` includes `supabase>=2.0.0`, and `gateway.py` imports `from supabase import create_client` solely for an optional try/except storage upload in `local_asset_upload` using a hardcoded fallback `SUPABASE_URL = "https://wztnopehqmufawgkjzya.supabase.co"`. No PostgreSQL or Supabase Auth/DB tables exist in the repository.
3. **No Multi-Tenancy or Ownership:** Records have no `user_id` or `tenant_id`. Any caller can read or mutate any record in the global lists.
4. **No Migrations:** No Alembic (`alembic.ini`, `migrations/`) or SQL schema DDL exists in the repository.
5. **No Job Locking / Idempotency:** Jobs are plain dicts appended to `CREATED_JOBS`; there are no unique constraints on `idempotency_key`, no optimistic locking/versioning, no `publish_attempts` history, and no `oauth_states` persistence.
6. **No Content Versioning / Approval Integrity:** Edits to content are not versioned, so approving a draft does not bind approval to an immutable `content_version`.

---

## 2. Target V2.0 PostgreSQL Schema Requirements

YUJ STUDIO V2.0 will replace all process-local lists with SQLAlchemy 2.0 + Alembic migrations targeting PostgreSQL (with Supabase PostgreSQL support and SQLite async/sync test compatibility where needed for fast isolated unit tests, plus real PostgreSQL verification):

1. `users` — multi-tenant user accounts (`id`, `email`, `password_hash`, `full_name`, `role`, `is_active`, `timezone`, timestamps).
2. `user_sessions` — server-side revocable sessions (`id`, `user_id`, `token_hash`, `csrf_secret`, `expires_at`, `revoked_at`, `ip_address`, `user_agent`).
3. `brands` — tenant-owned brand workspaces (`id`, `user_id`, `slug`, `name`, `description`, `approval_required`, `timezone`, timestamps).
4. `instagram_accounts` — connected Instagram Business/Creator accounts (`id`, `user_id`, `brand_id`, `ig_user_id`, `username`, `name`, `account_type`, `profile_picture_url`, `encrypted_access_token`, `key_version`, `token_expires_at`, `last_refreshed_at`, `scopes`, `eligible`, `status`, `last_error`, timestamps).
5. `oauth_states` — short-lived CSRF/PKCE OAuth state records (`id`, `user_id`, `brand_id`, `state_hash`, `code_verifier`, `redirect_uri`, `expires_at`, `consumed_at`).
6. `media_assets` — cloud storage metadata (`id`, `user_id`, `brand_id`, `storage_provider`, `bucket`, `object_key`, `original_filename`, `mime_type`, `media_kind`, `size_bytes`, `width`, `height`, `duration_seconds`, `sha256`, `status`, `public_url`, `url_expires_at`, timestamps).
7. `campaigns` — campaign initiatives (`id`, `user_id`, `brand_id`, `name`, `objective`, `status`, `brands_json`, `version`, timestamps).
8. `content` — posts/Reels/Carousels/Stories (`id`, `user_id`, `brand_id`, `campaign_id`, `media_asset_id`, `carousel_asset_ids`, `cover_asset_id`, `content_type`, `caption`, `hashtags`, `alt_text`, `language`, `status`, `current_version`, `approved_version`, `approved_by_user_id`, `approved_at`, `rejection_reason`, timestamps).
9. `content_versions` — immutable snapshots of caption/media/parameters (`id`, `content_id`, `version_number`, `caption`, `hashtags`, `media_asset_id`, `carousel_asset_ids`, `cover_asset_id`, `content_type`, `created_by_user_id`, `created_at`).
10. `approvals` — auditable approval/rejection decisions tied to `content_version_id` (`id`, `user_id`, `content_id`, `content_version_id`, `decision`, `comment`, `actor_user_id`, `created_at`).
11. `publish_jobs` — scheduled and immediate dispatch jobs (`id`, `user_id`, `brand_id`, `instagram_account_id`, `content_id`, `approved_content_version`, `idempotency_key`, `scheduled_at` UTC, `timezone`, `status`, `ig_container_id`, `remote_media_id`, `permalink`, `retry_count`, `max_retries`, `next_retry_at`, `locked_at`, `locked_by`, `last_error_code`, `last_error_message`, `published_at`, timestamps).
12. `publish_attempts` — per-attempt execution trace (`id`, `publish_job_id`, `attempt_number`, `stage`, `status`, `ig_container_id`, `remote_media_id`, `http_status`, `error_code`, `error_message`, `started_at`, `finished_at`).
13. `insights_snapshots` — historical account & media insights (`id`, `user_id`, `instagram_account_id`, `content_id`, `remote_media_id`, `scope` [`account`|`media`], `metric_date`, `period`, `metrics_json`, `metric_statuses_json`, `synced_at`, `created_at`).
14. `audit_logs` — immutable security & workflow audit trail (`id`, `user_id`, `actor_type`, `action`, `resource_type`, `resource_id`, `metadata_json`, `ip_address`, `created_at`).
15. `webhook_events` & `data_deletion_requests` — idempotent Meta webhook ingestion and compliance tracking.

All tenant-owned tables will include `user_id` foreign keys, composite tenant indexes, unique constraints, and PostgreSQL Row-Level Security (RLS) policies in migrations (`set_config('app.current_user_id', ...)`).
