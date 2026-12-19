"""Persistent scheduling, locking, idempotency, retries, and reconciliation service."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException

from app.config.settings import Config
from app.db.session import DatabaseManager
from app.models.entities import (
    AuditLog,
    ContentItem,
    ContentVersion,
    InstagramAccount,
    MediaAsset,
    PublishAttempt,
    PublishJob,
)
from app.repositories.base import get_owned
from app.services.publish_safety import aggregate_status, brands_match, stable_key
from app.services.approval_service import ApprovalService
from app.services.instagram_oauth import InstagramOAuthService
from app.services.instagram_publishing import InstagramPublishingService, PublishResult
from app.services.media_storage import MediaStorageService
from app.services.social_platforms import (
    PLATFORM_SPECS,
    MultiPlatformError,
    MultiPlatformOAuthService,
    MultiPlatformPublishingService,
)


def normalize_to_utc(dt: datetime, tz_name: str = "UTC") -> datetime:
    if dt.tzinfo is None:
        try:
            tz = ZoneInfo(tz_name or "UTC")
        except ZoneInfoNotFoundError as exc:
            raise HTTPException(400, f"Invalid timezone: {tz_name}") from exc
        dt = dt.replace(tzinfo=tz)
    return dt.astimezone(timezone.utc)


class SchedulingService:
    def __init__(
        self,
        config: Config,
        db: DatabaseManager,
        oauth: InstagramOAuthService,
        storage: MediaStorageService,
        publisher: InstagramPublishingService,
        notifications=None,
        billing=None,
        social_oauth: MultiPlatformOAuthService | None = None,
        social_publisher: MultiPlatformPublishingService | None = None,
    ) -> None:
        self.config = config
        self.db = db
        self.oauth = oauth
        self.storage = storage
        self.publisher = publisher
        self.notifications = notifications
        self.billing = billing
        self.social_oauth = social_oauth or MultiPlatformOAuthService(config, db, oauth.cipher, notifications=notifications)
        self.social_publisher = social_publisher or MultiPlatformPublishingService(config)

    def schedule_content(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        content_id: str,
        account_ids: list[str],
        scheduled_at: datetime | None,
        tz_name: str = "Asia/Kolkata",
        idempotency_key: str | None = None,
        immediate: bool = False,
    ) -> list[PublishJob]:
        now = datetime.now(timezone.utc)
        if immediate:
            run_at_utc = now
        else:
            if not scheduled_at:
                raise HTTPException(400, "scheduled_at is required for scheduled publishing")
            run_at_utc = normalize_to_utc(scheduled_at, tz_name)
            if run_at_utc <= now:
                raise HTTPException(400, "Scheduled publish time must be in the future")

        if self.billing and workspace_id:
            self.billing.check_quota(workspace_id, metric="scheduled_posts_monthly", increment=max(1, len(account_ids or [])))

        jobs: list[PublishJob] = []
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            item = get_owned(db, ContentItem, content_id, user_id, workspace_id=workspace_id)
            if not item:
                raise HTTPException(404, "Content not found")

            # Serialize scheduling for this content before checking for duplicates.
            item = db.query(ContentItem).filter(ContentItem.id == item.id).populate_existing().with_for_update().one()
            ApprovalService.assert_publish_allowed(db, item.user_id, item)

            if not account_ids:
                raise HTTPException(400, "At least one connected Instagram account is required")
            dedup_account_ids = list(dict.fromkeys(account_ids))

            eff_wks_id = workspace_id or item.workspace_id
            approved_ver_num = item.approved_version if item.approved_version is not None else item.current_version
            ver_row = (
                db.query(ContentVersion)
                .filter(
                    ContentVersion.content_id == item.id,
                    ContentVersion.version_number == approved_ver_num,
                )
                .first()
            )

            for acc_id in dedup_account_ids:
                account = get_owned(db, InstagramAccount, acc_id, user_id, workspace_id=eff_wks_id)
                if not account:
                    raise HTTPException(404, f"Instagram account {acc_id} not found")
                if not account.eligible or account.status != "connected":
                    raise HTTPException(
                        400,
                        f"Account @{account.username} is not eligible/connected for publishing (status: {account.status})",
                    )
                if not brands_match(item.brand_id, account.brand_id):
                    raise HTTPException(
                        400,
                        f"Account @{account.username} belongs to a different brand than this content",
                    )

                plat = (account.platform or "instagram").lower()
                spec = PLATFORM_SPECS.get(plat, PLATFORM_SPECS["instagram"])
                if item.content_type.lower() not in spec["supported_content_types"]:
                    raise HTTPException(
                        400,
                        f"{spec['label']} does not support '{item.content_type}' content type (allowed: {', '.join(spec['supported_content_types'])})",
                    )

                idem = (
                    f"{idempotency_key}:{acc_id}"
                    if idempotency_key
                    else stable_key(content_id, item.current_version, acc_id)
                )
                existing = (
                    db.query(PublishJob)
                    .filter(PublishJob.user_id == item.user_id, PublishJob.idempotency_key == idem)
                    .first()
                )
                if existing:
                    if (existing.content_id != item.id or existing.instagram_account_id != account.id
                            or existing.approved_content_version != item.approved_version):
                        raise HTTPException(409, "Idempotency key belongs to a different operation")
                    if existing.status in ("FAILED", "DEAD_LETTER", "CANCELLED"):
                        raise HTTPException(409, "Existing job is terminal; use the explicit retry action")
                    jobs.append(existing)
                    continue

                dup_active = (
                    db.query(PublishJob)
                    .filter(
                        PublishJob.content_id == item.id,
                        PublishJob.instagram_account_id == account.id,
                        PublishJob.approved_content_version == item.approved_version,
                        PublishJob.status.in_(("SCHEDULED", "PROCESSING", "PUBLISHING", "PUBLISHED", "UNCERTAIN")),
                    )
                    .first()
                )
                if dup_active:
                    raise HTTPException(
                        409,
                        f"An active or completed publish job already exists for @{account.username} on this content version",
                    )

                job = PublishJob(
                    user_id=item.user_id,
                    workspace_id=eff_wks_id,
                    brand_id=item.brand_id or account.brand_id,
                    platform=(account.platform or "instagram").lower(),
                    instagram_account_id=account.id,
                    content_id=item.id,
                    approved_content_version=item.approved_version,
                    approved_content_version_id=ver_row.id if ver_row else None,
                    idempotency_key=idem,
                    scheduled_at=run_at_utc,
                    timezone=tz_name,
                    status="SCHEDULED",
                )
                db.add(job)
                db.flush()
                jobs.append(job)

            if not immediate:
                item.status = "SCHEDULED"

            db.add(
                AuditLog(
                    user_id=user_id,
                    workspace_id=eff_wks_id,
                    action="publish_scheduled" if not immediate else "publish_queued_now",
                    resource_type="content",
                    resource_id=item.id,
                    metadata_json={
                        "job_ids": [j.id for j in jobs],
                        "scheduled_at_utc": run_at_utc.isoformat(),
                    },
                )
            )
            db.flush()
        if self.billing and (workspace_id or (jobs and jobs[0].workspace_id)):
            self.billing.record_usage(
                workspace_id or jobs[0].workspace_id,
                user_id=user_id,
                metric="scheduled_posts",
                quantity=len(jobs),
                metadata={"content_id": content_id},
            )
        return jobs

    def reschedule_job(
        self,
        *,
        user_id: str,
        job_id: str,
        scheduled_at: datetime,
        tz_name: str | None = None,
        workspace_id: str | None = None,
    ) -> PublishJob:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            job = get_owned(db, PublishJob, job_id, user_id, workspace_id=workspace_id)
            if not job:
                raise HTTPException(404, "Publish job not found")
            if job.status not in ("SCHEDULED", "FAILED"):
                raise HTTPException(409, f"Cannot reschedule job in {job.status} state")

            effective_tz = tz_name or job.timezone or "UTC"
            run_at_utc = normalize_to_utc(scheduled_at, effective_tz)
            if run_at_utc <= datetime.now(timezone.utc):
                raise HTTPException(400, "Rescheduled timestamp must be in the future")

            job.scheduled_at = run_at_utc
            job.timezone = effective_tz
            job.status = "SCHEDULED"
            job.next_retry_at = None
            db.flush()
            return job

    def cancel_job(self, *, user_id: str, job_id: str, workspace_id: str | None = None) -> PublishJob:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            job = get_owned(db, PublishJob, job_id, user_id, workspace_id=workspace_id)
            if not job:
                raise HTTPException(404, "Publish job not found")
            if job.status in ("PUBLISHED", "CANCELLED", "UNCERTAIN"):
                raise HTTPException(409, f"Job is already {job.status}")
            if job.status in ("PUBLISHING", "PROCESSING"):
                raise HTTPException(409, "Cannot cancel an in-flight publishing job")
            job.status = "CANCELLED"
            job.locked_at = None
            job.locked_by = None
            db.flush()
            return job

    async def enqueue_jobs(self, jobs: list[PublishJob]) -> None:
        """Best-effort deferred ARQ enqueueing; DB cron poller remains authoritative fallback."""
        if not self.config.redis_url or not jobs:
            return
        try:
            from arq import create_pool
            from arq.connections import RedisSettings

            pool = await create_pool(RedisSettings.from_dsn(self.config.redis_url))
            try:
                for job in jobs:
                    if job.status != "SCHEDULED":
                        continue
                    defer_until = job.scheduled_at
                    if defer_until.tzinfo is None:
                        defer_until = defer_until.replace(tzinfo=timezone.utc)
                    await pool.enqueue_job(
                        "execute_single_publish_job",
                        job.id,
                        _job_id=f"pub:{job.id}:r{job.retry_count}",
                        _defer_until=defer_until,
                    )
            finally:
                await pool.close()
        except Exception:
            # Never fail API scheduling if Redis enqueue fails; persistent cron poller picks up due DB jobs
            return

    def get_due_job_ids(self, limit: int = 20) -> list[str]:
        now = datetime.now(timezone.utc)
        stale_cutoff = now - timedelta(minutes=self.config.stale_job_lock_minutes)
        with self.db.session(system_worker=True) as db:
            rows = (
                db.query(PublishJob.id)
                .filter(
                    PublishJob.status == "SCHEDULED",
                    PublishJob.scheduled_at <= now,
                    (PublishJob.locked_at.is_(None)) | (PublishJob.locked_at < stale_cutoff),
                )
                .order_by(PublishJob.scheduled_at.asc())
                .limit(limit)
                .all()
            )
            return [r[0] for r in rows]

    async def recover_stale_jobs(self, limit: int = 25) -> dict[str, int]:
        """Detects worker-crashed PUBLISHING/PROCESSING jobs and reconciles or safely requeues them."""
        now = datetime.now(timezone.utc)
        stale_cutoff = now - timedelta(minutes=self.config.stale_job_lock_minutes)
        stats = {"reconciled": 0, "requeued": 0, "dead_letter": 0, "already_published": 0}
        with self.db.session(system_worker=True) as db:
            stale_jobs = (
                db.query(PublishJob)
                .filter(
                    PublishJob.status.in_(("PROCESSING", "PUBLISHING")),
                    (PublishJob.locked_at.is_(None)) | (PublishJob.locked_at < stale_cutoff),
                )
                .order_by(PublishJob.locked_at.asc())
                .limit(limit)
                .all()
            )
            reconcile_targets: list[tuple[str, str, str | None]] = []
            for job in stale_jobs:
                job.locked_at = None
                job.locked_by = None
                if job.remote_media_id:
                    job.status = "PUBLISHED"
                    job.published_at = job.published_at or now
                    stats["already_published"] += 1
                    continue
                if (job.platform or "instagram").lower() != "instagram":
                    # Other providers lack a durable container receipt in the current schema.
                    # A crash could have occurred after the provider committed publication.
                    job.status = "UNCERTAIN"
                    job.last_error_code = "WORKER_INTERRUPTED_REMOTE_UNKNOWN"
                    job.last_error_message = "Remote publication outcome unknown. Verify provider before retrying."
                    item = db.query(ContentItem).filter(ContentItem.id == job.content_id).first()
                    if item:
                        self._refresh_content_status(db, item, job)
                    continue
                if job.ig_container_id:
                    job.status = "UNCERTAIN"
                    job.last_error_code = "WORKER_INTERRUPTED"
                    job.last_error_message = "Worker interrupted after container creation; reconciling with Instagram."
                    item = db.query(ContentItem).filter(ContentItem.id == job.content_id).first()
                    if item:
                        item.status = "UNCERTAIN"
                    db.add(
                        AuditLog(
                            user_id=job.user_id,
                            workspace_id=job.workspace_id,
                            actor_type="system_worker",
                            action="publish_job_stale_marked_uncertain",
                            resource_type="publish_job",
                            resource_id=job.id,
                            metadata_json={"container_id": job.ig_container_id},
                        )
                    )
                    reconcile_targets.append((job.user_id, job.id, job.workspace_id))
                else:
                    job.retry_count += 1
                    if job.retry_count >= job.max_retries:
                        job.status = "DEAD_LETTER"
                        job.last_error_code = "WORKER_CRASH_MAX_RETRIES"
                        job.last_error_message = "Worker crashed repeatedly before publishing; moved to dead letter."
                        item = db.query(ContentItem).filter(ContentItem.id == job.content_id).first()
                        if item:
                            item.status = "FAILED"
                        stats["dead_letter"] += 1
                    else:
                        backoff = 30 * (2 ** (job.retry_count - 1))
                        job.status = "SCHEDULED"
                        job.next_retry_at = now + timedelta(seconds=backoff)
                        job.scheduled_at = job.next_retry_at
                        job.last_error_code = "WORKER_INTERRUPTED_REQUEUED"
                        job.last_error_message = "Worker crashed before external publish; safely requeued."
                        stats["requeued"] += 1
                    db.add(
                        AuditLog(
                            user_id=job.user_id,
                            workspace_id=job.workspace_id,
                            actor_type="system_worker",
                            action="publish_job_stale_recovered",
                            resource_type="publish_job",
                            resource_id=job.id,
                            metadata_json={"new_status": job.status, "retry_count": job.retry_count},
                        )
                    )
            db.flush()

        for uid, jid, wid in reconcile_targets:
            try:
                await self.reconcile_uncertain_job(user_id=uid, job_id=jid, workspace_id=wid, system_worker=True)
                stats["reconciled"] += 1
            except Exception:
                continue
        return stats

    @staticmethod
    def _refresh_content_status(db, item, job):
        db.flush()
        item = db.query(ContentItem).filter(ContentItem.id == item.id).populate_existing().with_for_update().one()
        statuses = [r[0] for r in db.query(PublishJob.status).filter(
            PublishJob.content_id == item.id,
            PublishJob.approved_content_version == job.approved_content_version,
        ).all()]
        if item.approved_version == job.approved_content_version:
            item.status = aggregate_status(statuses)

    async def execute_publish_job(self, job_id: str, worker_id: str = "worker-1", base_url: str = "") -> PublishJob:
        now = datetime.now(timezone.utc)
        stale_cutoff = now - timedelta(minutes=self.config.stale_job_lock_minutes)
        with self.db.session(system_worker=True) as db:
            job = db.query(PublishJob).filter(PublishJob.id == job_id).first()
            if not job:
                raise HTTPException(404, "Publish job not found")

            # Duplicate prevention: if remote_media_id already recorded, never publish again
            if job.remote_media_id or job.status == "PUBLISHED":
                job.status = "PUBLISHED"
                return job

            if job.status in ("CANCELLED", "DEAD_LETTER", "UNCERTAIN"):
                return job

            sched = job.scheduled_at
            if sched.tzinfo is None:
                sched = sched.replace(tzinfo=timezone.utc)
            if sched > now:
                # Guard: never publish future-scheduled content early
                return job

            # Atomic conditional lock acquisition to prevent concurrent worker race conditions
            claim_res = (
                db.query(PublishJob)
                .filter(
                    PublishJob.id == job_id,
                    PublishJob.status == "SCHEDULED",
                    PublishJob.remote_media_id.is_(None),
                    (PublishJob.locked_at.is_(None)) | (PublishJob.locked_at < stale_cutoff),
                )
                .update(
                    {
                        PublishJob.locked_at: now,
                        PublishJob.locked_by: worker_id,
                        PublishJob.status: "PUBLISHING",
                    },
                    synchronize_session=False,
                )
            )
            if claim_res != 1:
                db.refresh(job)
                return job

            db.refresh(job)
            item = get_owned(db, ContentItem, job.content_id, job.user_id, workspace_id=job.workspace_id)
            account = get_owned(db, InstagramAccount, job.instagram_account_id, job.user_id, workspace_id=job.workspace_id)
            if not item or not account:
                job.status = "FAILED"
                job.locked_at = None
                job.locked_by = None
                job.last_error_message = "Associated content or Instagram account missing"
                return job

            # Revalidate approval in worker before touching Meta API
            try:
                ApprovalService.assert_publish_allowed(db, job.user_id, item, expected_version=job.approved_content_version)
            except HTTPException as exc:
                job.status = "FAILED"
                job.locked_at = None
                job.locked_by = None
                job.last_error_code = "APPROVAL_INVALID"
                job.last_error_message = str(exc.detail)
                return job

            if (not brands_match(item.brand_id, account.brand_id)
                    or (job.platform or "instagram").lower() != (account.platform or "instagram").lower()
                    or not account.eligible or account.status != "connected"):
                job.status = "FAILED"
                job.locked_at = None
                job.locked_by = None
                job.last_error_code = "BRAND_ACCOUNT_MISMATCH"
                job.last_error_message = "Instagram account brand does not match content brand"
                return job

            item.status = "PUBLISHING"
            attempt_no = job.retry_count + 1
            attempt = PublishAttempt(
                user_id=job.user_id,
                workspace_id=job.workspace_id,
                publish_job_id=job.id,
                attempt_number=attempt_no,
                stage="publish",
                status="started",
            )
            db.add(attempt)
            db.flush()

            user_id = job.user_id
            wks_id = job.workspace_id
            job_platform = (job.platform or account.platform or "instagram").lower()
            content_type = item.content_type
            caption = item.caption
            if item.hashtags:
                tags = " ".join(h if h.startswith("#") else f"#{h}" for h in item.hashtags)
                if tags and tags not in caption:
                    caption = f"{caption}\n\n{tags}".strip()
            alt_text = item.alt_text
            media_asset_id = item.media_asset_id
            carousel_asset_ids = list(item.carousel_asset_ids or [])
            cover_asset_id = item.cover_asset_id
            attempt_id = attempt.id

        async def _persist_container(cid: str) -> None:
            with self.db.session(system_worker=True) as db_c:
                j_row = db_c.query(PublishJob).filter(PublishJob.id == job_id).first()
                if j_row:
                    j_row.ig_container_id = cid
                att_row = db_c.query(PublishAttempt).filter(PublishAttempt.id == attempt_id).first()
                if att_row:
                    att_row.ig_container_id = cid

        # Decrypt token & resolve media outside lock transaction
        plat = (account.platform or job_platform or "instagram").lower()
        receipt_data: dict | None = None
        try:
            if plat == "instagram":
                access_token = self.oauth.get_decrypted_token(
                    account, required_scope="instagram_business_content_publish"
                )
                result = await self._dispatch_to_instagram(
                    user_id=user_id,
                    workspace_id=wks_id,
                    account=account,
                    access_token=access_token,
                    content_type=content_type,
                    caption=caption,
                    alt_text=alt_text,
                    media_asset_id=media_asset_id,
                    carousel_asset_ids=carousel_asset_ids,
                    cover_asset_id=cover_asset_id,
                    base_url=base_url,
                    on_container_created=_persist_container,
                )
                if result.success:
                    receipt_data = {
                        "platform": "instagram",
                        "container_id": result.container_id,
                        "remote_id": result.remote_media_id,
                        "permalink": result.permalink,
                    }
            else:
                access_token = self.social_oauth.get_decrypted_token(account)
                media_urls: list[str] = []
                asset_ids = carousel_asset_ids if (content_type == "carousel" and carousel_asset_ids) else ([media_asset_id] if media_asset_id else [])
                for aid in asset_ids:
                    if not aid:
                        continue
                    _, url = self.storage.get_meta_fetchable_url(
                        user_id=user_id, asset_id=aid, base_url=base_url, workspace_id=wks_id
                    )
                    media_urls.append(url)
                yt_tags = None
                thumb_url = None
                if plat == "youtube":
                    raw_tags = (item.intelligence_meta_json or {}).get("youtube_tags") or item.hashtags or []
                    yt_tags = [str(t).lstrip("#").strip() for t in raw_tags if str(t).strip()][:15] or None
                    if item.cover_asset_id:
                        _, thumb_url = self.storage.get_meta_fetchable_url(
                            user_id=user_id, asset_id=item.cover_asset_id, base_url=base_url, workspace_id=wks_id
                        )
                mp_out = await self.social_publisher.publish(
                    platform=plat,
                    account=account,
                    access_token=access_token,
                    content_type=content_type,
                    media_urls=media_urls,
                    caption=caption,
                    alt_text=alt_text,
                    youtube_tags=yt_tags,
                    thumbnail_url=thumb_url,
                )
                receipt_data = mp_out.get("receipt") or {"platform": plat, "remote_id": mp_out["remote_media_id"]}
                result = PublishResult(
                    success=True,
                    status="PUBLISHED",
                    remote_media_id=mp_out["remote_media_id"],
                    permalink=mp_out["permalink"],
                )
        except MultiPlatformError as exc:
            result = PublishResult(
                success=False,
                status="UNCERTAIN" if exc.uncertain else "FAILED",
                error_code=exc.code,
                error_message=exc.message,
                user_message=exc.message,
            )
        except HTTPException as exc:
            result = PublishResult(
                success=False,
                status="FAILED",
                error_code=f"HTTP_{exc.status_code}",
                error_message=str(exc.detail),
                user_message=str(exc.detail),
            )
        except Exception:
            # An exception after contacting the provider is not evidence that no post exists.
            result = PublishResult(
                success=False, status="UNCERTAIN", error_code="UNEXPECTED_REMOTE_OUTCOME",
                user_message=f"Unknown {plat} publication outcome; verify before retrying.",
            )
        if result.success and not result.remote_media_id:
            result.success = False
            result.status = "UNCERTAIN"
            result.error_code = "MISSING_REMOTE_ID"
            result.user_message = "Provider receipt missing; reconcile before retrying."

        finished_at = datetime.now(timezone.utc)
        with self.db.session(system_worker=True) as db:
            job = db.query(PublishJob).filter(PublishJob.id == job_id).first()
            item = db.query(ContentItem).filter(ContentItem.id == job.content_id).first()
            attempt = db.query(PublishAttempt).filter(PublishAttempt.id == attempt_id).first()
            assert job is not None

            job.locked_at = None
            job.locked_by = None
            job.ig_container_id = result.container_id or job.ig_container_id

            if attempt:
                attempt.finished_at = finished_at
                attempt.ig_container_id = result.container_id
                attempt.remote_media_id = result.remote_media_id
                attempt.error_code = result.error_code
                attempt.error_message = result.user_message or result.error_message

            if result.success:
                job.status = "PUBLISHED"
                job.remote_media_id = result.remote_media_id
                job.permalink = result.permalink
                job.receipt_json = receipt_data or {"platform": plat, "remote_id": result.remote_media_id, "permalink": result.permalink}
                job.published_at = finished_at
                job.last_error_code = None
                job.last_error_message = None
                if attempt:
                    attempt.status = "succeeded"
            elif result.status == "UNCERTAIN":
                # Do NOT auto-retry uncertain outcomes blindly — require reconciliation!
                job.status = "UNCERTAIN"
                job.last_error_code = result.error_code
                job.last_error_message = result.user_message or result.error_message
                if attempt:
                    attempt.status = "uncertain"
            else:
                job.retry_count += 1
                job.last_error_code = result.error_code
                job.last_error_message = result.user_message or result.error_message
                if attempt:
                    attempt.status = "failed"
                retryable = result.error_code in ("4", "17", "32", "613", "PROCESSING_TIMEOUT", "HTTP_502", "HTTP_503")
                if retryable and job.retry_count < job.max_retries:
                    backoff = 30 * (2 ** (job.retry_count - 1))
                    job.status = "SCHEDULED"
                    job.next_retry_at = finished_at + timedelta(seconds=backoff)
                    job.scheduled_at = job.next_retry_at
                elif job.retry_count >= job.max_retries:
                    job.status = "DEAD_LETTER"
                else:
                    job.status = "FAILED"

            if item:
                self._refresh_content_status(db, item, job)

            db.flush()
            wks_id = job.workspace_id
            job_uid = job.user_id
            job_status = job.status
            err_msg = job.last_error_message
            remote_id = job.remote_media_id

        if self.notifications:
            if job_status == "PUBLISHED":
                self.notifications.emit(
                    workspace_id=wks_id,
                    user_id=job_uid,
                    event_type="post_published",
                    severity="success",
                    title=f"Post published to {plat.capitalize()}",
                    message=f"Publish job {job_id} completed successfully (External ID: {remote_id}).",
                    resource_type="publish_job",
                    resource_id=job_id,
                )
            elif job_status in ("FAILED", "DEAD_LETTER", "UNCERTAIN"):
                ev = "publishing_failed" if worker_id == "api-immediate" else "scheduled_job_failed"
                self.notifications.emit(
                    workspace_id=wks_id,
                    user_id=job_uid,
                    event_type=ev,
                    severity="danger",
                    title=f"Publishing {job_status.lower()}",
                    message=err_msg or f"Job {job_id} ended in {job_status} state.",
                    resource_type="publish_job",
                    resource_id=job_id,
                )
        return job

    async def _dispatch_to_instagram(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        account: InstagramAccount,
        access_token: str,
        content_type: str,
        caption: str,
        alt_text: str | None,
        media_asset_id: str | None,
        carousel_asset_ids: list[str],
        cover_asset_id: str | None,
        base_url: str,
        on_container_created=None,
    ) -> PublishResult:
        if content_type == "carousel":
            if not carousel_asset_ids:
                raise HTTPException(400, "Carousel content has no media assets attached")
            pairs: list[tuple[MediaAsset, str]] = []
            for aid in carousel_asset_ids:
                pairs.append(
                    self.storage.get_meta_fetchable_url(
                        user_id=user_id, asset_id=aid, base_url=base_url, workspace_id=workspace_id
                    )
                )
            return await self.publisher.publish_carousel(
                account=account,
                access_token=access_token,
                items=pairs,
                caption=caption,
                on_container_created=on_container_created,
            )

        if not media_asset_id:
            raise HTTPException(400, "Content has no media asset attached")

        asset, media_url = self.storage.get_meta_fetchable_url(
            user_id=user_id, asset_id=media_asset_id, base_url=base_url, workspace_id=workspace_id
        )

        if content_type == "reel":
            cover_url = None
            if cover_asset_id:
                _, cover_url = self.storage.get_meta_fetchable_url(
                    user_id=user_id, asset_id=cover_asset_id, base_url=base_url, workspace_id=workspace_id
                )
            return await self.publisher.publish_reel(
                account=account,
                access_token=access_token,
                asset=asset,
                video_url=media_url,
                caption=caption,
                cover_url=cover_url,
                on_container_created=on_container_created,
            )

        if content_type == "story":
            return await self.publisher.publish_story(
                account=account,
                access_token=access_token,
                asset=asset,
                media_url=media_url,
                on_container_created=on_container_created,
            )

        return await self.publisher.publish_photo(
            account=account,
            access_token=access_token,
            image_url=media_url,
            caption=caption,
            alt_text=alt_text,
            on_container_created=on_container_created,
        )

    async def reconcile_uncertain_job(
        self,
        *,
        user_id: str,
        job_id: str,
        workspace_id: str | None = None,
        system_worker: bool = False,
    ) -> PublishJob:
        """Checks container status and recent media before deciding whether an UNCERTAIN job published."""
        with self.db.session(user_id, workspace_id=workspace_id, system_worker=system_worker) as db:
            job = get_owned(db, PublishJob, job_id, user_id, workspace_id=workspace_id)
            if not job:
                raise HTTPException(404, "Publish job not found")
            if job.status != "UNCERTAIN":
                return job
            account = get_owned(db, InstagramAccount, job.instagram_account_id, user_id, workspace_id=job.workspace_id or workspace_id)
            if not account:
                raise HTTPException(404, "Social account not found")
            container_id = job.ig_container_id
            plat = (account.platform or job.platform or "instagram").lower()
            access_token = (
                self.oauth.get_decrypted_token(account)
                if plat == "instagram"
                else self.social_oauth.get_decrypted_token(account)
            )

        if plat == "instagram" and container_id:
            rec = await self.publisher.reconcile_container_and_media(account.ig_user_id, access_token, container_id)
            status_code = rec["status_code"] or "UNKNOWN"
            if status_code == "PUBLISHED" and rec.get("remote_media_id"):
                with self.db.session(user_id, workspace_id=workspace_id, system_worker=system_worker) as db:
                    job = get_owned(db, PublishJob, job_id, user_id, workspace_id=workspace_id)
                    item = get_owned(db, ContentItem, job.content_id, user_id, workspace_id=workspace_id)
                    job.status = "PUBLISHED"
                    job.remote_media_id = rec.get("remote_media_id") or job.remote_media_id
                    job.permalink = rec.get("permalink") or job.permalink
                    job.published_at = job.published_at or datetime.now(timezone.utc)
                    job.last_error_code = None
                    job.last_error_message = "Reconciled: container confirmed PUBLISHED on Instagram."
                    if item:
                        self._refresh_content_status(db, item, job)
                    db.add(
                        PublishAttempt(
                            user_id=job.user_id,
                            workspace_id=job.workspace_id,
                            publish_job_id=job.id,
                            attempt_number=job.retry_count + 1,
                            stage="reconcile",
                            status="succeeded",
                            ig_container_id=container_id,
                            remote_media_id=job.remote_media_id,
                            finished_at=datetime.now(timezone.utc),
                        )
                    )
                    db.flush()
                    return job
            if status_code in ("ERROR", "EXPIRED"):
                with self.db.session(user_id, workspace_id=workspace_id, system_worker=system_worker) as db:
                    job = get_owned(db, PublishJob, job_id, user_id, workspace_id=workspace_id)
                    item = get_owned(db, ContentItem, job.content_id, user_id, workspace_id=workspace_id)
                    job.status = "FAILED"
                    if status_code == "FINISHED":
                        job.last_error_code = "PUBLISH_INCOMPLETE"
                        job.last_error_message = "Reconciled: container finished processing but was not published; safe to reschedule."
                    else:
                        job.last_error_code = f"CONTAINER_{status_code}"
                        job.last_error_message = f"Reconciled: container in state {status_code}; safe to reschedule."
                    if item:
                        self._refresh_content_status(db, item, job)
                    db.add(
                        PublishAttempt(
                            user_id=job.user_id,
                            workspace_id=job.workspace_id,
                            publish_job_id=job.id,
                            attempt_number=job.retry_count + 1,
                            stage="reconcile",
                            status="failed",
                            ig_container_id=container_id,
                            error_code=job.last_error_code,
                            error_message=job.last_error_message,
                            finished_at=datetime.now(timezone.utc),
                        )
                    )
                    db.flush()
                    return job

        return job

    def detect_conflicts(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        scheduled_at: datetime,
        tz_name: str = "UTC",
        brand_id: str | None = None,
        account_ids: list[str] | None = None,
        window_minutes: int = 60,
        exclude_job_id: str | None = None,
    ) -> list[dict]:
        target_utc = normalize_to_utc(scheduled_at, tz_name)
        win_start = target_utc - timedelta(minutes=window_minutes)
        win_end = target_utc + timedelta(minutes=window_minutes)
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            q = db.query(PublishJob).filter(
                PublishJob.user_id == user_id,
                PublishJob.status.in_(("SCHEDULED", "PROCESSING", "PUBLISHING")),
                PublishJob.scheduled_at >= win_start,
                PublishJob.scheduled_at <= win_end,
            )
            if workspace_id:
                q = q.filter(PublishJob.workspace_id == workspace_id)
            if exclude_job_id:
                q = q.filter(PublishJob.id != exclude_job_id)
            rows = q.order_by(PublishJob.scheduled_at.asc()).all()
            conflicts = []
            for j in rows:
                same_account = bool(account_ids and j.instagram_account_id in account_ids)
                same_brand = bool(brand_id and j.brand_id == brand_id)
                if same_account or same_brand or (not account_ids and not brand_id):
                    conflicts.append(
                        {
                            "job_id": j.id,
                            "content_id": j.content_id,
                            "brand_id": j.brand_id,
                            "account_id": j.instagram_account_id,
                            "platform": j.platform or "instagram",
                            "scheduled_at": (j.scheduled_at.replace(tzinfo=timezone.utc) if j.scheduled_at.tzinfo is None else j.scheduled_at.astimezone(timezone.utc)).isoformat() if j.scheduled_at else None,
                            "reason": "Same account scheduled nearby" if same_account else "Same brand scheduled in time window",
                        }
                    )
            return conflicts

    def retry_failed_job(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        job_id: str,
    ) -> PublishJob:
        now = datetime.now(timezone.utc)
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            job = get_owned(db, PublishJob, job_id, user_id, workspace_id=workspace_id)
            if not job:
                raise HTTPException(404, "Publish job not found")
            if job.status == "UNCERTAIN":
                raise HTTPException(409, "Reconcile uncertain publish job with platform before retrying")
            if job.status == "PUBLISHED":
                raise HTTPException(409, "Job is already published")
            if job.status not in ("FAILED", "DEAD_LETTER", "CANCELLED"):
                raise HTTPException(409, f"Cannot manually retry job in status {job.status}")
            job.status = "SCHEDULED"
            job.scheduled_at = now
            job.next_retry_at = None
            job.locked_at = None
            job.locked_by = None
            job.last_error_code = None
            job.last_error_message = "Manual retry requested after reconciliation."
            item = get_owned(db, ContentItem, job.content_id, user_id, workspace_id=workspace_id)
            if item:
                item.status = "SCHEDULED"
            db.add(
                AuditLog(
                    user_id=user_id,
                    workspace_id=job.workspace_id,
                    action="publish_job_manual_retry",
                    resource_type="publish_job",
                    resource_id=job.id,
                    metadata_json={"retry_count": job.retry_count},
                )
            )
            db.flush()
            return job

    def emit_upcoming_publish_reminders(self, window_minutes: int = 30) -> int:
        if not self.notifications:
            return 0
        now = datetime.now(timezone.utc)
        horizon = now + timedelta(minutes=window_minutes)
        sent = 0
        with self.db.session(system_worker=True) as db:
            jobs = (
                db.query(PublishJob)
                .filter(
                    PublishJob.status == "SCHEDULED",
                    PublishJob.scheduled_at >= now,
                    PublishJob.scheduled_at <= horizon,
                    PublishJob.reminder_sent_at.is_(None),
                )
                .limit(25)
                .all()
            )
            targets = [(j.id, j.user_id, j.workspace_id, j.platform or "instagram", j.scheduled_at) for j in jobs]
            for j in jobs:
                j.reminder_sent_at = now
        for jid, uid, wks_id, plat, sched in targets:
            self.notifications.emit(
                workspace_id=wks_id,
                user_id=uid,
                event_type="upcoming_publishing",
                severity="info",
                title=f"Upcoming {plat.capitalize()} scheduled post",
                message=f"Publish job {jid} is scheduled at {sched.isoformat() if sched else 'soon'}.",
                resource_type="publish_job",
                resource_id=jid,
            )
            sent += 1
        return sent
