# Persistent Scheduling, Approvals & Background Workers

## 1. Approval State Machine
`DRAFT` → `IN_REVIEW` → `APPROVED` → `SCHEDULED` → `PUBLISHING` → `PUBLISHED` (alternatives: `REJECTED`, `FAILED`, `UNCERTAIN`, `CANCELLED`, `DEAD_LETTER`).
- Only `reviewer` or `admin` roles may approve or reject.
- Approvals bind to `approved_version == current_version`. Editing approved content automatically resets status to `DRAFT`, clears `approved_version`, records an `invalidated` `Approval`, and increments `current_version`.
- `SchedulingService` and workers re-verify approval before calling Meta unless the owning `Brand` has `approval_required=False`.

## 2. Timezone & Worker Reliability
- User schedules are converted from their configured `timezone` (e.g. `Asia/Kolkata`) to **UTC** before persistence (`publish_jobs.scheduled_at`).
- Workers never execute future-scheduled jobs early.
- **Idempotency & Locks:** Unique `(user_id, idempotency_key)` prevents duplicate job creation; `locked_at` / `locked_by` prevents concurrent execution; `remote_media_id` presence blocks duplicate `media_publish` calls.
- **Retries & Uncertain Outcomes:** Retryable errors (rate limits `4`/`17`/`32`/`613`, `PROCESSING_TIMEOUT`) reschedule with exponential backoff (`30s * 2^(retry_count - 1)`) up to `max_retries`, then move to `DEAD_LETTER`. Network timeouts during `media_publish` enter `UNCERTAIN` and require `POST /api/v1/jobs/{id}/reconcile` (checking container status) rather than blind retry.
