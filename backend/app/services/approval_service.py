"""Backend-enforced content versioning and human approval workflow service."""
from __future__ import annotations

from datetime import datetime, timezone
from fastapi import HTTPException

from app.db.session import DatabaseManager
from app.models.entities import Approval, AuditLog, Brand, BrandProfile, Campaign, ContentItem, ContentQualityScore, ContentVersion, InstagramAccount, MediaAsset, WorkspaceMember
from app.repositories.base import assert_owned_fk, get_owned, resolve_owned_brand_id
from app.security.auth import ROLE_CAPABILITIES, normalize_role

VALID_CONTENT_STATES = {
    "DRAFT",
    "IN_REVIEW",
    "CHANGES_REQUESTED",
    "APPROVED",
    "SCHEDULED",
    "PUBLISHING",
    "PUBLISHED",
    "PARTIALLY_PUBLISHED",
    "REJECTED",
    "FAILED",
    "UNCERTAIN",
    "CANCELLED",
}


class ApprovalService:
    def __init__(self, db: DatabaseManager, notifications=None) -> None:
        self.db = db
        self.notifications = notifications

    def create_content(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        brand_id: str | None,
        campaign_id: str | None,
        media_asset_id: str | None,
        carousel_asset_ids: list[str],
        cover_asset_id: str | None,
        content_type: str,
        caption: str,
        hashtags: list[str],
        alt_text: str | None,
        language: str,
        category: str = "campaign_creative",
        template_id: str | None = None,
        intended_account_ids: list[str] | None = None,
        reviewer_user_id: str | None = None,
        creative_brief: dict | None = None,
        intelligence_meta: dict | None = None,
    ) -> ContentItem:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            owned_brand_id = resolve_owned_brand_id(db, user_id, brand_id, workspace_id=workspace_id)
            owned_campaign_id = assert_owned_fk(db, Campaign, campaign_id, user_id, "Campaign", workspace_id=workspace_id)
            owned_media_id = assert_owned_fk(db, MediaAsset, media_asset_id, user_id, "Media asset", workspace_id=workspace_id)
            owned_cover_id = assert_owned_fk(db, MediaAsset, cover_asset_id, user_id, "Cover asset", workspace_id=workspace_id)
            owned_carousel_ids = [
                assert_owned_fk(db, MediaAsset, cid, user_id, "Carousel media asset", workspace_id=workspace_id)
                for cid in (carousel_asset_ids or [])
            ]
            owned_account_ids = [
                assert_owned_fk(db, InstagramAccount, aid, user_id, "Social account", workspace_id=workspace_id)
                for aid in (intended_account_ids or [])
                if aid
            ]
            item = ContentItem(
                user_id=user_id,
                workspace_id=workspace_id,
                brand_id=owned_brand_id,
                campaign_id=owned_campaign_id,
                media_asset_id=owned_media_id,
                carousel_asset_ids=owned_carousel_ids,
                cover_asset_id=owned_cover_id,
                content_type=content_type,
                category=category or "campaign_creative",
                template_id=template_id,
                intended_account_ids=owned_account_ids,
                reviewer_user_id=reviewer_user_id,
                caption=caption,
                hashtags=hashtags,
                alt_text=alt_text,
                language=language,
                creative_brief_json=creative_brief,
                intelligence_meta_json=intelligence_meta,
                status="DRAFT",
                current_version=1,
            )
            db.add(item)
            db.flush()

            ver = ContentVersion(
                user_id=user_id,
                workspace_id=workspace_id,
                content_id=item.id,
                version_number=1,
                content_type=content_type,
                category=item.category,
                intended_account_ids=owned_account_ids,
                caption=caption,
                hashtags=hashtags,
                alt_text=alt_text,
                media_asset_id=owned_media_id,
                carousel_asset_ids=owned_carousel_ids,
                cover_asset_id=owned_cover_id,
                creative_brief_json=creative_brief,
                intelligence_meta_json=intelligence_meta,
                created_by_user_id=user_id,
            )
            db.add(ver)
            db.add(
                AuditLog(
                    user_id=user_id,
                    workspace_id=workspace_id,
                    action="content_created",
                    resource_type="content",
                    resource_id=item.id,
                    metadata_json={"version": 1, "content_type": content_type},
                )
            )
            db.flush()
            return item

    def edit_content(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        content_id: str,
        content_type: str | None = None,
        category: str | None = None,
        template_id: str | None = None,
        intended_account_ids: list[str] | None = None,
        reviewer_user_id: str | None = None,
        caption: str | None = None,
        hashtags: list[str] | None = None,
        alt_text: str | None = None,
        media_asset_id: str | None = None,
        carousel_asset_ids: list[str] | None = None,
        cover_asset_id: str | None = None,
        creative_brief: dict | None = None,
        intelligence_meta: dict | None = None,
    ) -> ContentItem:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            item = get_owned(db, ContentItem, content_id, user_id, workspace_id=workspace_id)
            if not item:
                raise HTTPException(404, "Content not found")
            if item.status in ("PUBLISHING", "PUBLISHED", "PARTIALLY_PUBLISHED", "UNCERTAIN"):
                raise HTTPException(409, f"Cannot edit content in {item.status} state")

            was_approved = item.status in ("APPROVED", "SCHEDULED") and item.approved_version is not None
            if was_approved:
                prior_ver = (
                    db.query(ContentVersion)
                    .filter(
                        ContentVersion.content_id == item.id,
                        ContentVersion.version_number == item.current_version,
                    )
                    .first()
                )
                if prior_ver:
                    db.add(
                        Approval(
                            user_id=item.user_id,
                            workspace_id=item.workspace_id or workspace_id,
                            content_id=item.id,
                            content_version_id=prior_ver.id,
                            version_number=item.current_version,
                            decision="invalidated",
                            comment="Content modified after approval; re-approval required.",
                            actor_user_id=user_id,
                        )
                    )

            if content_type is not None:
                item.content_type = content_type
            if category is not None:
                item.category = category
            if template_id is not None:
                item.template_id = template_id
            if intended_account_ids is not None:
                item.intended_account_ids = [
                    assert_owned_fk(db, InstagramAccount, aid, user_id, "Social account", workspace_id=workspace_id)
                    for aid in intended_account_ids
                    if aid
                ]
            if reviewer_user_id is not None:
                item.reviewer_user_id = reviewer_user_id
            if caption is not None:
                item.caption = caption
            if hashtags is not None:
                item.hashtags = hashtags
            if alt_text is not None:
                item.alt_text = alt_text
            if media_asset_id is not None:
                item.media_asset_id = assert_owned_fk(db, MediaAsset, media_asset_id, user_id, "Media asset", workspace_id=workspace_id)
            if carousel_asset_ids is not None:
                item.carousel_asset_ids = [
                    assert_owned_fk(db, MediaAsset, cid, user_id, "Carousel media asset", workspace_id=workspace_id)
                    for cid in carousel_asset_ids
                ]
            if cover_asset_id is not None:
                item.cover_asset_id = assert_owned_fk(db, MediaAsset, cover_asset_id, user_id, "Cover asset", workspace_id=workspace_id)
            if creative_brief is not None:
                item.creative_brief_json = creative_brief
            if intelligence_meta is not None:
                item.intelligence_meta_json = intelligence_meta

            item.current_version += 1
            item.status = "DRAFT"
            item.approved_version = None
            item.approved_by_user_id = None
            item.approved_at = None
            item.rejection_reason = None

            db.add(
                ContentVersion(
                    user_id=user_id,
                    workspace_id=item.workspace_id or workspace_id,
                    content_id=item.id,
                    version_number=item.current_version,
                    content_type=item.content_type,
                    category=item.category,
                    intended_account_ids=item.intended_account_ids or [],
                    caption=item.caption,
                    hashtags=item.hashtags,
                    alt_text=item.alt_text,
                    media_asset_id=item.media_asset_id,
                    carousel_asset_ids=item.carousel_asset_ids,
                    cover_asset_id=item.cover_asset_id,
                    creative_brief_json=item.creative_brief_json,
                    intelligence_meta_json=item.intelligence_meta_json,
                    created_by_user_id=user_id,
                )
            )
            db.add(
                AuditLog(
                    user_id=user_id,
                    workspace_id=item.workspace_id or workspace_id,
                    action="content_edited_approval_invalidated" if was_approved else "content_edited",
                    resource_type="content",
                    resource_id=item.id,
                    metadata_json={"new_version": item.current_version, "was_approved": was_approved},
                )
            )
            db.flush()
            return item

    def submit_for_review(self, *, user_id: str, content_id: str, workspace_id: str | None = None) -> ContentItem:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            item = get_owned(db, ContentItem, content_id, user_id, workspace_id=workspace_id)
            if not item:
                raise HTTPException(404, "Content not found")
            if item.status not in ("DRAFT", "REJECTED", "CHANGES_REQUESTED"):
                raise HTTPException(409, f"Cannot submit content from {item.status} state")
            if item.brand_id:
                prof = db.query(BrandProfile).filter(BrandProfile.brand_id == item.brand_id).first()
                min_score = int((prof.automation_policy_json or {}).get("min_quality_score") or 0) if prof else 0
                if min_score > 0:
                    latest_score = (
                        db.query(ContentQualityScore)
                        .filter(
                            ContentQualityScore.content_id == item.id,
                            ContentQualityScore.version_number == item.current_version,
                        )
                        .order_by(ContentQualityScore.created_at.desc())
                        .first()
                    )
                    if not latest_score or latest_score.overall_score < min_score:
                        curr = latest_score.overall_score if latest_score else "unscored"
                        raise HTTPException(
                            422,
                            f"Quality threshold gate: version {item.current_version} scored {curr}, below brand minimum ({min_score}). Improve draft and re-run quality audit.",
                        )
            item.status = "IN_REVIEW"
            item.rejection_reason = None
            wks_id = item.workspace_id or workspace_id
            db.flush()
        if self.notifications:
            self.notifications.emit(
                workspace_id=wks_id,
                user_id=user_id,
                event_type="content_awaiting_approval",
                severity="info",
                title="Draft awaiting approval",
                message=f"Content draft {content_id} (v{item.current_version}) was submitted for human review.",
                resource_type="content",
                resource_id=content_id,
            )
        return item

    def approve_content(
        self,
        *,
        user_id: str,
        actor_user_id: str,
        actor_role: str,
        content_id: str,
        comment: str | None = None,
        workspace_id: str | None = None,
    ) -> ContentItem:
        norm_role = normalize_role(actor_role)
        if "approve_reject" not in ROLE_CAPABILITIES.get(norm_role, set()):
            raise HTTPException(403, "Only APPROVER, ADMIN, or OWNER roles can approve content")
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            item = get_owned(db, ContentItem, content_id, user_id, workspace_id=workspace_id)
            if not item:
                raise HTTPException(404, "Content not found")
            if item.status not in ("DRAFT", "IN_REVIEW"):
                raise HTTPException(409, f"Content in {item.status} state cannot be approved")

            ver = (
                db.query(ContentVersion)
                .filter(
                    ContentVersion.content_id == item.id,
                    ContentVersion.version_number == item.current_version,
                )
                .first()
            )
            if not ver:
                raise HTTPException(500, "Missing immutable content version record")

            now = datetime.now(timezone.utc)
            item.status = "APPROVED"
            item.approved_version = item.current_version
            item.approved_by_user_id = actor_user_id
            item.approved_at = now
            item.rejection_reason = None
            wks_id = item.workspace_id or workspace_id

            db.add(
                Approval(
                    user_id=item.user_id,
                    workspace_id=wks_id,
                    content_id=item.id,
                    content_version_id=ver.id,
                    version_number=item.current_version,
                    decision="approved",
                    comment=comment,
                    actor_user_id=actor_user_id,
                )
            )
            db.add(
                AuditLog(
                    user_id=actor_user_id,
                    workspace_id=wks_id,
                    action="content_approved",
                    resource_type="content",
                    resource_id=item.id,
                    metadata_json={"version": item.current_version},
                )
            )
            db.flush()
        if self.notifications:
            self.notifications.emit(
                workspace_id=wks_id,
                user_id=item.user_id,
                event_type="content_approved",
                severity="success",
                title="Creative approved",
                message=f"Content {content_id} (v{item.approved_version}) is approved and ready to schedule.",
                resource_type="content",
                resource_id=content_id,
            )
        return item

    def reject_content(
        self,
        *,
        user_id: str,
        actor_user_id: str,
        actor_role: str,
        content_id: str,
        comment: str | None = None,
        workspace_id: str | None = None,
    ) -> ContentItem:
        norm_role = normalize_role(actor_role)
        if "approve_reject" not in ROLE_CAPABILITIES.get(norm_role, set()):
            raise HTTPException(403, "Only APPROVER, ADMIN, or OWNER roles can reject content")
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            item = get_owned(db, ContentItem, content_id, user_id, workspace_id=workspace_id)
            if not item:
                raise HTTPException(404, "Content not found")
            if item.status not in ("DRAFT", "IN_REVIEW", "APPROVED"):
                raise HTTPException(409, f"Cannot reject content in {item.status} state")

            ver = (
                db.query(ContentVersion)
                .filter(
                    ContentVersion.content_id == item.id,
                    ContentVersion.version_number == item.current_version,
                )
                .first()
            )
            item.status = "REJECTED"
            item.approved_version = None
            item.approved_by_user_id = None
            item.approved_at = None
            item.rejection_reason = comment or "Rejected by reviewer"
            wks_id = item.workspace_id or workspace_id

            if ver:
                db.add(
                    Approval(
                        user_id=item.user_id,
                        workspace_id=wks_id,
                        content_id=item.id,
                        content_version_id=ver.id,
                        version_number=item.current_version,
                        decision="rejected",
                        comment=item.rejection_reason,
                        actor_user_id=actor_user_id,
                    )
                )
            db.add(
                AuditLog(
                    user_id=actor_user_id,
                    workspace_id=wks_id,
                    action="content_rejected",
                    resource_type="content",
                    resource_id=item.id,
                    metadata_json={"version": item.current_version, "reason": item.rejection_reason},
                )
            )
            db.flush()
        if self.notifications:
            self.notifications.emit(
                workspace_id=wks_id,
                user_id=item.user_id,
                event_type="content_rejected",
                severity="warning",
                title="Creative rejected",
                message=f"Content {content_id} was rejected: {item.rejection_reason}",
                resource_type="content",
                resource_id=content_id,
            )
        return item

    def request_changes(
        self,
        *,
        user_id: str,
        actor_user_id: str,
        actor_role: str,
        content_id: str,
        comment: str,
        workspace_id: str | None = None,
    ) -> ContentItem:
        norm_role = normalize_role(actor_role)
        if "approve_reject" not in ROLE_CAPABILITIES.get(norm_role, set()):
            raise HTTPException(403, "Only APPROVER, ADMIN, or OWNER roles can request changes")
        clean_comment = (comment or "").strip() or "Changes requested by reviewer"
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            item = get_owned(db, ContentItem, content_id, user_id, workspace_id=workspace_id)
            if not item:
                raise HTTPException(404, "Content not found")
            if item.status not in ("DRAFT", "IN_REVIEW", "APPROVED"):
                raise HTTPException(409, f"Cannot request changes in {item.status} state")
            ver = (
                db.query(ContentVersion)
                .filter(
                    ContentVersion.content_id == item.id,
                    ContentVersion.version_number == item.current_version,
                )
                .first()
            )
            item.status = "CHANGES_REQUESTED"
            item.approved_version = None
            item.approved_by_user_id = None
            item.approved_at = None
            item.rejection_reason = clean_comment
            wks_id = item.workspace_id or workspace_id
            if ver:
                db.add(
                    Approval(
                        user_id=item.user_id,
                        workspace_id=wks_id,
                        content_id=item.id,
                        content_version_id=ver.id,
                        version_number=item.current_version,
                        decision="changes_requested",
                        comment=clean_comment,
                        actor_user_id=actor_user_id,
                    )
                )
            db.add(
                AuditLog(
                    user_id=actor_user_id,
                    workspace_id=wks_id,
                    action="content_changes_requested",
                    resource_type="content",
                    resource_id=item.id,
                    metadata_json={"version": item.current_version, "comment": clean_comment},
                )
            )
            db.flush()
        if self.notifications:
            self.notifications.emit(
                workspace_id=wks_id,
                user_id=item.user_id,
                event_type="content_rejected",
                severity="warning",
                title="Revisions requested",
                message=f"Reviewer requested changes on {content_id}: {clean_comment}",
                resource_type="content",
                resource_id=content_id,
            )
        return item

    def assign_reviewer(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        content_id: str,
        reviewer_user_id: str,
    ) -> ContentItem:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            item = get_owned(db, ContentItem, content_id, user_id, workspace_id=workspace_id)
            if not item:
                raise HTTPException(404, "Content not found")
            wks_id = item.workspace_id or workspace_id
            if wks_id:
                mem = (
                    db.query(WorkspaceMember)
                    .filter(WorkspaceMember.workspace_id == wks_id, WorkspaceMember.user_id == reviewer_user_id)
                    .first()
                )
                if not mem:
                    raise HTTPException(404, "Reviewer is not a member of this workspace")
            item.reviewer_user_id = reviewer_user_id
            db.add(
                AuditLog(
                    user_id=user_id,
                    workspace_id=wks_id,
                    action="content_reviewer_assigned",
                    resource_type="content",
                    resource_id=item.id,
                    metadata_json={"reviewer_user_id": reviewer_user_id},
                )
            )
            db.flush()
        if self.notifications:
            self.notifications.emit(
                workspace_id=wks_id,
                user_id=reviewer_user_id,
                event_type="content_awaiting_approval",
                severity="info",
                title="Assigned to review content",
                message=f"You were assigned as reviewer for content {content_id}.",
                resource_type="content",
                resource_id=content_id,
            )
        return item

    def duplicate_content(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        content_id: str,
    ) -> ContentItem:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            src = get_owned(db, ContentItem, content_id, user_id, workspace_id=workspace_id)
            if not src:
                raise HTTPException(404, "Content not found")
            clone_args = dict(
                brand_id=src.brand_id,
                campaign_id=src.campaign_id,
                media_asset_id=src.media_asset_id,
                carousel_asset_ids=list(src.carousel_asset_ids or []),
                cover_asset_id=src.cover_asset_id,
                content_type=src.content_type,
                category=src.category or "campaign_creative",
                template_id=src.template_id,
                intended_account_ids=list(src.intended_account_ids or []),
                caption=src.caption,
                hashtags=list(src.hashtags or []),
                alt_text=src.alt_text,
                language=src.language,
                creative_brief=src.creative_brief_json,
                intelligence_meta=src.intelligence_meta_json,
            )
        return self.create_content(user_id=user_id, workspace_id=workspace_id, **clone_args)

    @staticmethod
    def assert_publish_allowed(db, user_id: str, item: ContentItem, expected_version: int | None = None) -> None:
        """Strictly verifies approval gate in backend/database before scheduling or publishing."""
        approval_required = True
        if item.brand_id:
            brand = get_owned(db, Brand, item.brand_id, item.user_id, workspace_id=item.workspace_id)
            if brand is not None:
                approval_required = brand.approval_required

        if not approval_required:
            if item.status in ("REJECTED", "CANCELLED", "CHANGES_REQUESTED"):
                raise HTTPException(409, f"Content is in {item.status} state and cannot be published")
            return

        allowed_statuses = (
            ("APPROVED", "SCHEDULED", "PUBLISHING", "PUBLISHED", "PARTIALLY_PUBLISHED", "UNCERTAIN", "FAILED")
            if expected_version is not None
            else ("APPROVED", "SCHEDULED", "PUBLISHING")
        )
        if item.status not in allowed_statuses:
            raise HTTPException(
                409,
                f"Approval required: content status is {item.status}. Approve the current version before publishing.",
            )
        if item.approved_version is None or item.approved_version != item.current_version:
            raise HTTPException(
                409,
                "Approval invalidated: content was modified after approval. Re-approve the latest version.",
            )
        if expected_version is not None and item.approved_version != expected_version:
            raise HTTPException(
                409,
                "Approved content version changed since scheduling. Re-approval and rescheduling required.",
            )

        approval_rec = (
            db.query(Approval)
            .filter(
                Approval.content_id == item.id,
                Approval.user_id == user_id,
                Approval.version_number == item.current_version,
                Approval.decision == "approved",
            )
            .first()
        )
        if not approval_rec:
            raise HTTPException(409, "No valid approval record found for current content version")
