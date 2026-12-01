"""Content creation, immutable versioning, and human approval workflow endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.models.entities import Approval, ContentItem, ContentQualityScore, ContentVersion
from app.repositories.base import get_owned, list_owned, resolve_owned_brand_id
from app.schemas.api import ApprovalDecisionIn, ContentAssignReviewerIn, ContentCreateIn, ContentPatchIn
from app.security.auth import AuthService

router = APIRouter(prefix="/api/v1/content", tags=["content-approvals"])


def serialize_content(item: ContentItem) -> dict:
    return {
        "id": item.id,
        "brand": item.brand_id or "default",
        "brand_id": item.brand_id,
        "campaign_id": item.campaign_id,
        "media_id": item.media_asset_id,
        "media_asset_id": item.media_asset_id,
        "carousel_asset_ids": item.carousel_asset_ids or [],
        "cover_asset_id": item.cover_asset_id,
        "content_type": item.content_type,
        "category": item.category or "campaign_creative",
        "template_id": item.template_id,
        "intended_account_ids": item.intended_account_ids or [],
        "reviewer_user_id": item.reviewer_user_id,
        "caption": item.caption,
        "hashtags": item.hashtags or [],
        "alt_text": item.alt_text,
        "language": item.language,
        "creative_brief": item.creative_brief_json,
        "intelligence_meta": item.intelligence_meta_json,
        "status": item.status,
        "state": item.status,
        "current_version": item.current_version,
        "approved_version": item.approved_version,
        "approved_by": item.approved_by_user_id,
        "approved_at": item.approved_at.isoformat() if item.approved_at else None,
        "rejection_reason": item.rejection_reason,
        "created_at": item.created_at.isoformat() if item.created_at else None,
        "updated_at": item.updated_at.isoformat() if item.updated_at else None,
    }


@router.get("")
async def list_content(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        rows = list_owned(
            db,
            ContentItem,
            ctx.user_id,
            workspace_id=ctx.workspace_id,
            allowed_brand_ids=ctx.allowed_brand_ids,
            brand_access_mode=ctx.brand_access_mode,
        )
        return [serialize_content(c) for c in rows]


@router.post("", status_code=201)
async def create_content(request: Request, payload: ContentCreateIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    brand_ref = payload.brand_id or payload.brand
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        b_id = resolve_owned_brand_id(db, ctx.user_id, brand_ref, workspace_id=ctx.workspace_id) if brand_ref else None
        AuthService.assert_brand_permission(db, ctx, b_id, "edit")
    media_id = payload.media_asset_id or payload.media_id
    item = request.app.state.approvals.create_content(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        brand_id=brand_ref,
        campaign_id=payload.campaign_id,
        media_asset_id=media_id,
        carousel_asset_ids=payload.carousel_asset_ids,
        cover_asset_id=payload.cover_asset_id,
        content_type=payload.content_type,
        category=payload.category,
        template_id=payload.template_id,
        intended_account_ids=payload.intended_account_ids,
        reviewer_user_id=payload.reviewer_user_id,
        caption=payload.caption,
        hashtags=payload.hashtags,
        alt_text=payload.alt_text,
        language=payload.language,
        creative_brief=payload.creative_brief,
        intelligence_meta=payload.intelligence_meta,
    )
    return serialize_content(item)


@router.get("/{content_id}")
async def get_content(request: Request, content_id: str):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        item = get_owned(db, ContentItem, content_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not item:
            raise HTTPException(404, "Content not found")
        AuthService.assert_brand_permission(db, ctx, item.brand_id, "view")
        return serialize_content(item)


@router.patch("/{content_id}")
async def patch_content(request: Request, content_id: str, payload: ContentPatchIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        existing = get_owned(db, ContentItem, content_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not existing:
            raise HTTPException(404, "Content not found")
        AuthService.assert_brand_permission(db, ctx, existing.brand_id, "edit")
    item = request.app.state.approvals.edit_content(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        content_id=content_id,
        content_type=payload.content_type,
        category=payload.category,
        template_id=payload.template_id,
        intended_account_ids=payload.intended_account_ids,
        reviewer_user_id=payload.reviewer_user_id,
        caption=payload.caption,
        hashtags=payload.hashtags,
        alt_text=payload.alt_text,
        media_asset_id=payload.media_asset_id,
        carousel_asset_ids=payload.carousel_asset_ids,
        cover_asset_id=payload.cover_asset_id,
        creative_brief=payload.creative_brief,
        intelligence_meta=payload.intelligence_meta,
    )
    return serialize_content(item)


@router.get("/{content_id}/versions")
async def list_content_versions(request: Request, content_id: str):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        item = get_owned(db, ContentItem, content_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not item:
            raise HTTPException(404, "Content not found")
        AuthService.assert_brand_permission(db, ctx, item.brand_id, "view")
        versions = (
            db.query(ContentVersion)
            .filter(ContentVersion.content_id == content_id)
            .order_by(ContentVersion.version_number.desc())
            .all()
        )
        approvals = (
            db.query(Approval)
            .filter(Approval.content_id == content_id)
            .order_by(Approval.created_at.desc())
            .all()
        )
        scores = (
            db.query(ContentQualityScore)
            .filter(ContentQualityScore.content_id == content_id)
            .order_by(ContentQualityScore.created_at.desc())
            .limit(10)
            .all()
        )
        return {
            "versions": [
                {
                    "id": v.id,
                    "version_number": v.version_number,
                    "caption": v.caption,
                    "hashtags": v.hashtags,
                    "media_asset_id": v.media_asset_id,
                    "creative_brief": v.creative_brief_json,
                    "intelligence_meta": v.intelligence_meta_json,
                    "created_at": v.created_at.isoformat() if v.created_at else None,
                }
                for v in versions
            ],
            "approvals": [
                {
                    "id": a.id,
                    "version_number": a.version_number,
                    "decision": a.decision,
                    "comment": a.comment,
                    "actor_user_id": a.actor_user_id,
                    "created_at": a.created_at.isoformat() if a.created_at else None,
                }
                for a in approvals
            ],
            "quality_scores": [
                {
                    "id": s.id,
                    "version_number": s.version_number,
                    "overall_score": s.overall_score,
                    "readiness_level": s.readiness_level,
                    "dimensions": s.dimensions_json,
                    "suggestions": s.suggestions_json,
                    "restrictions_triggered": s.restrictions_triggered_json,
                    "created_at": s.created_at.isoformat() if s.created_at else None,
                }
                for s in scores
            ],
        }


@router.post("/{content_id}/submit-review")
async def submit_review(request: Request, content_id: str):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        existing = get_owned(db, ContentItem, content_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not existing:
            raise HTTPException(404, "Content not found")
        AuthService.assert_brand_permission(db, ctx, existing.brand_id, "edit")
    item = request.app.state.approvals.submit_for_review(
        user_id=ctx.user_id, content_id=content_id, workspace_id=ctx.workspace_id
    )
    return serialize_content(item)


@router.post("/{content_id}/approve")
async def approve_content(request: Request, content_id: str, payload: ApprovalDecisionIn | None = None):
    ctx = request.app.state.auth.require_session(request, write=True, capability="approve_reject")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        existing = get_owned(db, ContentItem, content_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not existing:
            raise HTTPException(404, "Content not found")
        AuthService.assert_brand_permission(db, ctx, existing.brand_id, "approve")
    body = payload or ApprovalDecisionIn()
    item = request.app.state.approvals.approve_content(
        user_id=ctx.user_id,
        actor_user_id=ctx.user_id,
        actor_role=ctx.workspace_role,
        content_id=content_id,
        comment=body.comment,
        workspace_id=ctx.workspace_id,
    )
    return {"status": "success", "content": serialize_content(item)}


@router.post("/{content_id}/reject")
async def reject_content(request: Request, content_id: str, payload: ApprovalDecisionIn | None = None):
    ctx = request.app.state.auth.require_session(request, write=True, capability="approve_reject")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        existing = get_owned(db, ContentItem, content_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not existing:
            raise HTTPException(404, "Content not found")
        AuthService.assert_brand_permission(db, ctx, existing.brand_id, "approve")
    body = payload or ApprovalDecisionIn()
    item = request.app.state.approvals.reject_content(
        user_id=ctx.user_id,
        actor_user_id=ctx.user_id,
        actor_role=ctx.workspace_role,
        content_id=content_id,
        comment=body.comment,
        workspace_id=ctx.workspace_id,
    )
    return {"status": "success", "content": serialize_content(item)}


@router.post("/{content_id}/request-changes")
async def request_content_changes(request: Request, content_id: str, payload: ApprovalDecisionIn | None = None):
    ctx = request.app.state.auth.require_session(request, write=True, capability="approve_reject")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        existing = get_owned(db, ContentItem, content_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not existing:
            raise HTTPException(404, "Content not found")
        AuthService.assert_brand_permission(db, ctx, existing.brand_id, "approve")
    body = payload or ApprovalDecisionIn()
    item = request.app.state.approvals.request_changes(
        user_id=ctx.user_id,
        actor_user_id=ctx.user_id,
        actor_role=ctx.workspace_role,
        content_id=content_id,
        comment=body.comment or "Revisions requested by reviewer",
        workspace_id=ctx.workspace_id,
    )
    return {"status": "changes_requested", "content": serialize_content(item)}


@router.post("/{content_id}/assign-reviewer")
async def assign_content_reviewer(request: Request, content_id: str, payload: ContentAssignReviewerIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        existing = get_owned(db, ContentItem, content_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not existing:
            raise HTTPException(404, "Content not found")
        AuthService.assert_brand_permission(db, ctx, existing.brand_id, "edit")
    item = request.app.state.approvals.assign_reviewer(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        content_id=content_id,
        reviewer_user_id=payload.reviewer_user_id,
    )
    return serialize_content(item)


@router.post("/{content_id}/duplicate", status_code=201)
async def duplicate_content_item(request: Request, content_id: str):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        existing = get_owned(db, ContentItem, content_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not existing:
            raise HTTPException(404, "Content not found")
        AuthService.assert_brand_permission(db, ctx, existing.brand_id, "view")
    item = request.app.state.approvals.duplicate_content(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        content_id=content_id,
    )
    return serialize_content(item)
