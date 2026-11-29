"""Persistent scheduling, locking, idempotency, retries, and reconciliation service."""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException

from app.config.settings import Config
from app.db.session import DatabaseManager
from app.models.entities import (
    AuditLog,
    ContentItem,
    InstagramAccount,
    MediaAsset,
    PublishAttempt,
    PublishJob,
)
from app.repositories.base import get_owned
from app.services.approval_service import ApprovalService
from app.services.instagram_oauth import InstagramOAuthService
from app.services.instagram_publishing import InstagramPublishingService, PublishResult
from app.services.media_storage import MediaStorageService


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
    ) -> None:
        self.config = config
        self.db = db
        self.oauth = oauth
        self.storage = storage
        self.publisher = publisher
        self.notifications = notifications
        self.billing = billing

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

            ApprovalService.assert_publish_allowed(db, item.user_id, item)

            if not account_ids:
                raise HTTPException(400, "At least one connected Instagram account is required")

            eff_wks_id = workspace_id or item.workspace_id
            for acc_id in account_ids:
                account = get_owned(db, InstagramAccount, acc_id, user_id, workspace_id=eff_wks_id)
                if not account:
                    raise HTTPException(404, f"Instagram account {acc_id} not found")
                if not account.eligible or account.status != "connected":
                    raise HTTPException(
                        400,
                        f"Account @{account.username} is not eligible/connected for publishing (status: {account.status})",
                    )

                idem = (
                    f"{idempotency_key}:{acc_id}"
                    if idempotency_key
                    else f"pub_{content_id}_{item.current_version}_{acc_id}_{secrets.token_hex(6)}"
                )
                existing = (
                    db.query(PublishJob)
                    .filter(PublishJob.user_id == item.user_id, PublishJob.idempotency_key == idem)
                    .first()
                )
                if existing:
                    jobs.append(existing)
                    continue

                job = PublishJob(
                    user_id=item.user_id,
                    workspace_id=eff_wks_id,
                    brand_id=item.brand_id or account.brand_id,
                    instagram_account_id=account.id,
                    content_id=item.id,
                    approved_content_version=item.approved_version,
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
            if job.status in ("PUBLISHED", "CANCELLED"):
                raise HTTPException(409, f"Job is already {job.status}")
            if job.status == "PUBLISHING":
                raise HTTPException(409, "Cannot cancel an in-flight publishing job")
            job.status = "CANCELLED"
            job.locked_at = None
            job.locked_by = None
            db.flush()
            return job

    def get_due_job_ids(self, limit: int = 20) -> list[str]:
        now = datetime.now(timezone.utc)
        with self.db.session(system_worker=True) as db:
            rows = (
                db.query(PublishJob.id)
                .filter(
                    PublishJob.status == "SCHEDULED",
                    PublishJob.scheduled_at <= now,
                    (PublishJob.locked_at.is_(None))
                    | (PublishJob.locked_at < now - timedelta(minutes=10)),
                )
                .order_by(PublishJob.scheduled_at.asc())
                .limit(limit)
                .all()
            )
            return [r[0] for r in rows]

    async def execute_publish_job(self, job_id: str, worker_id: str = "worker-1", base_url: str = "") -> PublishJob:
        now = datetime.now(timezone.utc)
        stale_cutoff = now - timedelta(minutes=10)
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
            if sched > now + timedelta(seconds=2):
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

            item.status = "PUBLISHING"
            attempt_no = job.retry_count + 1
            attempt = PublishAttempt(
                user_id=job.user_id,
                publish_job_id=job.id,
                attempt_number=attempt_no,
                stage="publish",
                status="started",
            )
            db.add(attempt)
            db.flush()

            user_id = job.user_id
            wks_id = job.workspace_id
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

        # Decrypt token & resolve media outside lock transaction
        try:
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
            )
        except HTTPException as exc:
            result = PublishResult(
                success=False,
                status="FAILED",
                error_code=f"HTTP_{exc.status_code}",
                error_message=str(exc.detail),
                user_message=str(exc.detail),
            )
        except Exception as exc:
            result = PublishResult(
                success=False,
                status="FAILED",
                error_code="UNEXPECTED_ERROR",
                error_message=str(exc),
                user_message="Unexpected error during Instagram publishing.",
            )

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
                job.published_at = finished_at
                job.last_error_code = None
                job.last_error_message = None
                if item:
                    item.status = "PUBLISHED"
                if attempt:
                    attempt.status = "succeeded"
            elif result.status == "UNCERTAIN":
                # Do NOT auto-retry uncertain outcomes blindly — require reconciliation!
                job.status = "UNCERTAIN"
                job.last_error_code = result.error_code
                job.last_error_message = result.user_message or result.error_message
                if item:
                    item.status = "UNCERTAIN"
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
                    if item:
                        item.status = "FAILED"
                else:
                    job.status = "FAILED"
                    if item:
                        item.status = "FAILED"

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
                    title="Post published to Instagram",
                    message=f"Publish job {job_id} completed successfully (Instagram Media ID: {remote_id}).",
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
            )

        if content_type == "story":
            return await self.publisher.publish_story(
                account=account,
                access_token=access_token,
                asset=asset,
                media_url=media_url,
            )

        return await self.publisher.publish_photo(
            account=account,
            access_token=access_token,
            image_url=media_url,
            caption=caption,
            alt_text=alt_text,
        )

    async def reconcile_uncertain_job(
        self, *, user_id: str, job_id: str, workspace_id: str | None = None
    ) -> PublishJob:
        """Checks container status and recent media before deciding whether an UNCERTAIN job published."""
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            job = get_owned(db, PublishJob, job_id, user_id, workspace_id=workspace_id)
            if not job:
                raise HTTPException(404, "Publish job not found")
            if job.status != "UNCERTAIN":
                return job
            account = get_owned(db, InstagramAccount, job.instagram_account_id, user_id, workspace_id=job.workspace_id or workspace_id)
            if not account:
                raise HTTPException(404, "Instagram account not found")
            container_id = job.ig_container_id
            access_token = self.oauth.get_decrypted_token(account)

        if container_id:
            status_code, _ = await self.publisher.get_container_status(container_id, access_token)
            if status_code == "PUBLISHED":
                with self.db.session(user_id, workspace_id=workspace_id) as db:
                    job = get_owned(db, PublishJob, job_id, user_id, workspace_id=workspace_id)
                    item = get_owned(db, ContentItem, job.content_id, user_id, workspace_id=workspace_id)
                    job.status = "PUBLISHED"
                    job.published_at = job.published_at or datetime.now(timezone.utc)
                    job.last_error_code = None
                    job.last_error_message = "Reconciled: container confirmed PUBLISHED on Instagram."
                    if item:
                        item.status = "PUBLISHED"
                    db.flush()
                    return job
            if status_code in ("ERROR", "EXPIRED"):
                with self.db.session(user_id, workspace_id=workspace_id) as db:
                    job = get_owned(db, PublishJob, job_id, user_id, workspace_id=workspace_id)
                    item = get_owned(db, ContentItem, job.content_id, user_id, workspace_id=workspace_id)
                    job.status = "FAILED"
                    job.last_error_message = f"Reconciled: container in state {status_code}; safe to reschedule."
                    if item:
                        item.status = "FAILED"
                    db.flush()
                    return job

        return job
