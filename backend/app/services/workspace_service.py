"""SaaS Workspace, Team, Agency Client Portal, Audit, Privacy & Data Lifecycle Services."""
from __future__ import annotations

import hashlib
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException

from app.config.settings import Config
from app.db.session import DatabaseManager
from app.models.entities import (
    Approval,
    AuditLog,
    Brand,
    BrandPermission,
    BrandProfile,
    Campaign,
    ClientReviewLink,
    ContentItem,
    ContentVersion,
    InsightsSnapshot,
    InstagramAccount,
    MediaAsset,
    PublishAttempt,
    PublishJob,
    User,
    UserSession,
    WorkerHeartbeat,
    Workspace,
    WorkspaceInvitation,
    WorkspaceMember,
)
from app.security.auth import SAAS_ROLES, normalize_role
from app.security.crypto import verify_password
from app.services.billing_service import BillingService
from app.services.notification_service import NotificationService


def _hash_secret(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class WorkspaceService:
    """Manages multi-tenant workspaces, team invitations, brand ACLs, agency links, audit & privacy."""

    def __init__(
        self,
        config: Config,
        db: DatabaseManager,
        billing: BillingService,
        notifications: NotificationService,
    ) -> None:
        self.config = config
        self.db = db
        self.billing = billing
        self.notifications = notifications

    @staticmethod
    def serialize_workspace(wks: Workspace, member: WorkspaceMember | None = None) -> dict[str, Any]:
        return {
            "id": wks.id,
            "name": wks.name,
            "slug": wks.slug,
            "kind": wks.kind,
            "client_name": wks.client_name,
            "owner_user_id": wks.owner_user_id,
            "plan_tier": wks.plan_tier,
            "subscription_status": wks.subscription_status,
            "your_role": member.role if member else None,
            "brand_access_mode": member.brand_access_mode if member else None,
            "privacy_settings": wks.privacy_settings_json or {},
            "created_at": wks.created_at.isoformat() if wks.created_at else None,
        }

    def list_user_workspaces(self, user_id: str) -> list[dict[str, Any]]:
        with self.db.session(user_id) as db:
            rows = (
                db.query(Workspace, WorkspaceMember)
                .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
                .filter(WorkspaceMember.user_id == user_id, WorkspaceMember.status == "active")
                .order_by(Workspace.created_at.asc())
                .all()
            )
            return [self.serialize_workspace(w, m) for w, m in rows]

    def create_workspace(
        self,
        *,
        user_id: str,
        active_workspace_id: str | None,
        name: str,
        kind: str = "standard",
        client_name: str | None = None,
        plan_tier: str | None = None,
    ) -> dict[str, Any]:
        if kind not in ("standard", "agency", "client"):
            raise HTTPException(400, "Workspace kind must be standard, agency, or client")
        if kind == "client":
            # Creating additional client workspaces requires AGENCY/ENTERPRISE on caller's primary workspace
            self.billing.check_quota(active_workspace_id, metric="brands", increment=0, feature="agency_features")

        base_slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:50] or "workspace"
        slug = f"{base_slug}-{secrets.token_hex(4)}"

        with self.db.session(user_id) as db:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                raise HTTPException(404, "User not found")
            # Never auto-upgrade or fabricate paid billing tiers on creation;
            # new workspaces always start STARTER unless explicitly inherited from caller's verified active Agency workspace.
            resolved_tier = "STARTER"
            resolved_sub = "active_free"
            if kind == "client" and active_workspace_id:
                parent_wks = db.query(Workspace).filter(Workspace.id == active_workspace_id).first()
                if parent_wks and parent_wks.plan_tier in ("AGENCY", "ENTERPRISE"):
                    resolved_tier = parent_wks.plan_tier
                    resolved_sub = parent_wks.subscription_status

            wks = Workspace(
                name=name.strip(),
                slug=slug,
                kind=kind,
                client_name=client_name.strip() if client_name else None,
                owner_user_id=user_id,
                billing_email=user.email,
                plan_tier=resolved_tier,
                subscription_status=resolved_sub,
            )
            db.add(wks)
            db.flush()
            member = WorkspaceMember(
                workspace_id=wks.id,
                user_id=user_id,
                role="OWNER",
                brand_access_mode="all",
                status="active",
            )
            db.add(member)
            db.add(
                AuditLog(
                    user_id=user_id,
                    workspace_id=wks.id,
                    action="workspace_created",
                    resource_type="workspace",
                    resource_id=wks.id,
                    metadata_json={"kind": kind, "client_name": client_name},
                )
            )
            db.flush()
            return self.serialize_workspace(wks, member)

    def switch_workspace(self, *, user_id: str, session_id: str, target_workspace_id: str) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=target_workspace_id) as db:
            row = (
                db.query(Workspace, WorkspaceMember)
                .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
                .filter(
                    Workspace.id == target_workspace_id,
                    WorkspaceMember.user_id == user_id,
                    WorkspaceMember.status == "active",
                )
                .first()
            )
            if not row:
                raise HTTPException(404, "Workspace not found or access denied")
            wks, member = row
            sess = db.query(UserSession).filter(UserSession.id == session_id, UserSession.user_id == user_id).first()
            if sess:
                sess.workspace_id = wks.id
            db.add(
                AuditLog(
                    user_id=user_id,
                    workspace_id=wks.id,
                    action="workspace_switched",
                    resource_type="workspace",
                    resource_id=wks.id,
                )
            )
            db.flush()
            return self.serialize_workspace(wks, member)

    def list_members_and_invitations(self, workspace_id: str) -> dict[str, Any]:
        with self.db.session(workspace_id=workspace_id) as db:
            members = (
                db.query(WorkspaceMember, User)
                .join(User, User.id == WorkspaceMember.user_id)
                .filter(WorkspaceMember.workspace_id == workspace_id, WorkspaceMember.status == "active")
                .order_by(WorkspaceMember.created_at.asc())
                .all()
            )
            brand_perms = (
                db.query(BrandPermission)
                .filter(BrandPermission.workspace_id == workspace_id)
                .all()
            )
            perms_by_user: dict[str, list[dict]] = {}
            for p in brand_perms:
                perms_by_user.setdefault(p.user_id, []).append({
                    "brand_id": p.brand_id,
                    "can_view": p.can_view,
                    "can_edit": p.can_edit,
                    "can_approve": p.can_approve,
                    "can_publish": p.can_publish,
                })

            invites = (
                db.query(WorkspaceInvitation)
                .filter(WorkspaceInvitation.workspace_id == workspace_id, WorkspaceInvitation.status == "pending")
                .order_by(WorkspaceInvitation.created_at.desc())
                .all()
            )

            return {
                "members": [
                    {
                        "id": m.id,
                        "user_id": u.id,
                        "email": u.email,
                        "full_name": u.full_name,
                        "role": m.role,
                        "brand_access_mode": m.brand_access_mode,
                        "brand_permissions": perms_by_user.get(u.id, []),
                        "joined_at": m.created_at.isoformat() if m.created_at else None,
                    }
                    for m, u in members
                ],
                "invitations": [
                    {
                        "id": i.id,
                        "email": i.email,
                        "role": i.role,
                        "allowed_brand_ids": i.allowed_brand_ids_json or [],
                        "status": i.status,
                        "expires_at": i.expires_at.isoformat() if i.expires_at else None,
                        "created_at": i.created_at.isoformat() if i.created_at else None,
                    }
                    for i in invites
                ],
            }

    def invite_member(
        self,
        *,
        workspace_id: str,
        actor_user_id: str,
        actor_role: str,
        email: str,
        role: str,
        allowed_brand_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        target_role = normalize_role(role)
        if target_role not in SAAS_ROLES:
            raise HTTPException(400, f"Role must be one of: {', '.join(SAAS_ROLES)}")
        if target_role == "OWNER" and normalize_role(actor_role) != "OWNER":
            raise HTTPException(403, "Only workspace OWNER can invite another OWNER")

        clean_email = email.strip().lower()
        if "@" not in clean_email or len(clean_email) < 5:
            raise HTTPException(400, "Valid invite email is required")

        self.billing.check_quota(workspace_id, metric="team_members", increment=1)

        raw_token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(days=7)

        with self.db.session(actor_user_id, workspace_id=workspace_id) as db:
            valid_brands: list[str] = []
            for bid in allowed_brand_ids or []:
                b = db.query(Brand).filter(Brand.id == bid, Brand.workspace_id == workspace_id).first()
                if not b:
                    raise HTTPException(404, f"Brand {bid} not found in workspace")
                valid_brands.append(b.id)

            inv = WorkspaceInvitation(
                workspace_id=workspace_id,
                email=clean_email,
                role=target_role,
                allowed_brand_ids_json=valid_brands,
                token_hash=_hash_secret(raw_token),
                invited_by_user_id=actor_user_id,
                status="pending",
                expires_at=expires_at,
            )
            db.add(inv)
            db.add(
                AuditLog(
                    user_id=actor_user_id,
                    workspace_id=workspace_id,
                    action="team_member_invited",
                    resource_type="workspace_invitation",
                    resource_id=inv.id,
                    metadata_json={"email": clean_email, "role": target_role},
                )
            )
            db.flush()
            return {
                "id": inv.id,
                "workspace_id": workspace_id,
                "email": clean_email,
                "role": target_role,
                "allowed_brand_ids": valid_brands,
                "invite_token": raw_token,
                "expires_at": expires_at.isoformat(),
                "status": inv.status,
            }

    def accept_invitation(self, *, user_id: str, user_email: str, invite_token: str) -> dict[str, Any]:
        token_hash = _hash_secret(invite_token.strip())
        now = datetime.now(timezone.utc)

        with self.db.session(user_id, system_worker=True) as db:
            inv = db.query(WorkspaceInvitation).filter(WorkspaceInvitation.token_hash == token_hash).first()
            if not inv or inv.status != "pending":
                raise HTTPException(404, "Invitation is invalid or no longer pending")
            exp = inv.expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if exp <= now:
                inv.status = "expired"
                raise HTTPException(400, "Invitation has expired")
            if inv.email.lower() != user_email.strip().lower():
                raise HTTPException(403, "Invitation email does not match signed-in account")

            wks = db.query(Workspace).filter(Workspace.id == inv.workspace_id).first()
            if not wks:
                raise HTTPException(404, "Workspace no longer exists")

            member = (
                db.query(WorkspaceMember)
                .filter(WorkspaceMember.workspace_id == wks.id, WorkspaceMember.user_id == user_id)
                .first()
            )
            restricted = bool(inv.allowed_brand_ids_json)
            if not member:
                member = WorkspaceMember(
                    workspace_id=wks.id,
                    user_id=user_id,
                    role=inv.role,
                    brand_access_mode="restricted" if restricted else "all",
                    status="active",
                    invited_by_user_id=inv.invited_by_user_id,
                )
                db.add(member)
            else:
                member.role = inv.role
                member.status = "active"
                member.brand_access_mode = "restricted" if restricted else "all"

            if restricted:
                db.query(BrandPermission).filter(
                    BrandPermission.workspace_id == wks.id, BrandPermission.user_id == user_id
                ).delete()
                for bid in inv.allowed_brand_ids_json or []:
                    db.add(
                        BrandPermission(
                            workspace_id=wks.id,
                            user_id=user_id,
                            brand_id=bid,
                            can_view=True,
                            can_edit=inv.role in ("OWNER", "ADMIN", "EDITOR"),
                            can_approve=inv.role in ("OWNER", "ADMIN", "APPROVER"),
                            can_publish=inv.role in ("OWNER", "ADMIN", "EDITOR"),
                        )
                    )

            inv.status = "accepted"
            inv.accepted_at = now
            db.add(
                AuditLog(
                    user_id=user_id,
                    workspace_id=wks.id,
                    action="team_invitation_accepted",
                    resource_type="workspace_member",
                    resource_id=member.id,
                    metadata_json={"role": inv.role},
                )
            )
            db.flush()
            return self.serialize_workspace(wks, member)

    def update_member_permissions(
        self,
        *,
        workspace_id: str,
        actor_user_id: str,
        actor_role: str,
        target_user_id: str,
        new_role: str | None = None,
        brand_access_mode: str | None = None,
        brand_permissions: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        with self.db.session(actor_user_id, workspace_id=workspace_id) as db:
            member = (
                db.query(WorkspaceMember)
                .filter(
                    WorkspaceMember.workspace_id == workspace_id,
                    WorkspaceMember.user_id == target_user_id,
                    WorkspaceMember.status == "active",
                )
                .first()
            )
            if not member:
                raise HTTPException(404, "Workspace member not found")

            if new_role is not None:
                norm = normalize_role(new_role)
                if (member.role == "OWNER" or norm == "OWNER") and normalize_role(actor_role) != "OWNER":
                    raise HTTPException(403, "Only workspace OWNER can assign or modify OWNER role")
                if member.role == "OWNER" and norm != "OWNER":
                    owner_cnt = (
                        db.query(WorkspaceMember)
                        .filter(
                            WorkspaceMember.workspace_id == workspace_id,
                            WorkspaceMember.role == "OWNER",
                            WorkspaceMember.status == "active",
                        )
                        .count()
                    )
                    if owner_cnt <= 1:
                        raise HTTPException(409, "Workspace must always retain at least one OWNER")
                member.role = norm

            if brand_access_mode in ("all", "restricted"):
                member.brand_access_mode = brand_access_mode

            if brand_permissions is not None:
                db.query(BrandPermission).filter(
                    BrandPermission.workspace_id == workspace_id,
                    BrandPermission.user_id == target_user_id,
                ).delete()
                for bp in brand_permissions:
                    bid = bp.get("brand_id")
                    brand = db.query(Brand).filter(Brand.id == bid, Brand.workspace_id == workspace_id).first()
                    if not brand:
                        raise HTTPException(404, f"Brand {bid} not found in workspace")
                    db.add(
                        BrandPermission(
                            workspace_id=workspace_id,
                            user_id=target_user_id,
                            brand_id=bid,
                            can_view=bool(bp.get("can_view", True)),
                            can_edit=bool(bp.get("can_edit", False)),
                            can_approve=bool(bp.get("can_approve", False)),
                            can_publish=bool(bp.get("can_publish", False)),
                        )
                    )

            db.add(
                AuditLog(
                    user_id=actor_user_id,
                    workspace_id=workspace_id,
                    action="member_permissions_updated",
                    resource_type="workspace_member",
                    resource_id=target_user_id,
                    metadata_json={"role": member.role, "brand_access_mode": member.brand_access_mode},
                )
            )
            db.flush()
            return {
                "user_id": target_user_id,
                "role": member.role,
                "brand_access_mode": member.brand_access_mode,
            }

    # ------------------------------------------------------------------
    # AGENCY CLIENT REVIEW LINKS & REPORTING
    # ------------------------------------------------------------------
    def create_review_link(
        self,
        *,
        workspace_id: str,
        actor_user_id: str,
        title: str,
        brand_id: str | None = None,
        content_ids: list[str] | None = None,
        allow_decision: bool = True,
        expires_hours: int = 168,
        brand_access_mode: str = "all",
        allowed_brand_ids: tuple[str, ...] = (),
    ) -> dict[str, Any]:
        self.billing.check_quota(workspace_id, metric="brands", increment=0, feature="client_review_links")
        raw_token = f"crl_{secrets.token_urlsafe(24)}"
        exp = datetime.now(timezone.utc) + timedelta(hours=max(1, min(720, expires_hours)))

        with self.db.session(actor_user_id, workspace_id=workspace_id) as db:
            if brand_access_mode == "restricted":
                if not brand_id or brand_id not in allowed_brand_ids:
                    raise HTTPException(403, "Access denied for this brand")
            if brand_id:
                b = db.query(Brand).filter(Brand.id == brand_id, Brand.workspace_id == workspace_id).first()
                if not b:
                    raise HTTPException(404, "Brand not found in workspace")
            valid_cids = []
            for cid in content_ids or []:
                c = db.query(ContentItem).filter(ContentItem.id == cid, ContentItem.workspace_id == workspace_id).first()
                if not c:
                    raise HTTPException(404, f"Content {cid} not found in workspace")
                if brand_access_mode == "restricted" and c.brand_id not in allowed_brand_ids:
                    raise HTTPException(403, f"Access denied for content {cid} brand")
                valid_cids.append(c.id)

            link = ClientReviewLink(
                workspace_id=workspace_id,
                created_by_user_id=actor_user_id,
                brand_id=brand_id,
                title=title.strip() or "Client Content Review",
                token_hash=_hash_secret(raw_token),
                content_ids_json=valid_cids,
                allow_decision=allow_decision,
                expires_at=exp,
            )
            db.add(link)
            db.add(
                AuditLog(
                    user_id=actor_user_id,
                    workspace_id=workspace_id,
                    action="client_review_link_created",
                    resource_type="client_review_link",
                    resource_id=link.id,
                    metadata_json={"brand_id": brand_id, "allow_decision": allow_decision},
                )
            )
            db.flush()
            return {
                "id": link.id,
                "title": link.title,
                "brand_id": link.brand_id,
                "content_ids": valid_cids,
                "allow_decision": allow_decision,
                "expires_at": exp.isoformat(),
                "token": raw_token,
                "share_url": f"/?review_token={raw_token}",
            }

    def get_public_review_portal(self, token: str) -> dict[str, Any]:
        token_hash = _hash_secret(token.strip())
        now = datetime.now(timezone.utc)

        with self.db.session(system_worker=True) as db:
            link = db.query(ClientReviewLink).filter(ClientReviewLink.token_hash == token_hash).first()
            if not link or link.revoked_at is not None:
                raise HTTPException(404, "Client review link is invalid or revoked")
            exp = link.expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if exp <= now:
                raise HTTPException(410, "Client review link has expired")

            link.last_accessed_at = now
            wks = db.query(Workspace).filter(Workspace.id == link.workspace_id).first()
            q = db.query(ContentItem).filter(ContentItem.workspace_id == link.workspace_id)
            if link.brand_id:
                q = q.filter(ContentItem.brand_id == link.brand_id)
            if link.content_ids_json:
                q = q.filter(ContentItem.id.in_(link.content_ids_json))
            items = q.order_by(ContentItem.created_at.desc()).limit(50).all()

            brands_map = {
                b.id: b.name
                for b in db.query(Brand).filter(Brand.workspace_id == link.workspace_id).all()
            }
            media_ids = [i.media_asset_id for i in items if i.media_asset_id]
            media_map = (
                {m.id: m.public_url for m in db.query(MediaAsset).filter(MediaAsset.id.in_(media_ids)).all()}
                if media_ids
                else {}
            )

            return {
                "title": link.title,
                "workspace_name": wks.name if wks else "YUJ Studio Client Portal",
                "allow_decision": link.allow_decision,
                "expires_at": exp.isoformat(),
                "items": [
                    {
                        "id": c.id,
                        "brand_name": brands_map.get(c.brand_id or "", "Brand"),
                        "content_type": c.content_type,
                        "caption": c.caption,
                        "hashtags": c.hashtags or [],
                        "language": c.language,
                        "status": c.status,
                        "current_version": c.current_version,
                        "preview_url": media_map.get(c.media_asset_id or "", ""),
                        "creative_brief": c.creative_brief_json,
                    }
                    for c in items
                ],
            }

    def submit_public_review_decision(
        self,
        *,
        token: str,
        content_id: str,
        decision: str,
        comment: str | None = None,
        reviewer_name: str = "Client Reviewer",
    ) -> dict[str, Any]:
        if decision not in ("approved", "rejected"):
            raise HTTPException(400, "Decision must be approved or rejected")
        token_hash = _hash_secret(token.strip())
        now = datetime.now(timezone.utc)

        with self.db.session(system_worker=True) as db:
            link = db.query(ClientReviewLink).filter(ClientReviewLink.token_hash == token_hash).first()
            if not link or link.revoked_at is not None or not link.allow_decision:
                raise HTTPException(403, "Review link does not permit approval decisions")
            exp = link.expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if exp <= now:
                raise HTTPException(410, "Client review link has expired")

            item = db.query(ContentItem).filter(
                ContentItem.id == content_id, ContentItem.workspace_id == link.workspace_id
            ).first()
            if not item:
                raise HTTPException(404, "Content item not found in review scope")
            if link.brand_id and item.brand_id != link.brand_id:
                raise HTTPException(403, "Content item outside review link brand scope")
            if link.content_ids_json and item.id not in link.content_ids_json:
                raise HTTPException(403, "Content item outside review link allowlist")
            if item.status not in ("DRAFT", "IN_REVIEW"):
                raise HTTPException(409, f"Content in {item.status} state cannot be reviewed")

            ver = (
                db.query(ContentVersion)
                .filter(
                    ContentVersion.content_id == item.id,
                    ContentVersion.version_number == item.current_version,
                )
                .first()
            )
            if decision == "approved":
                item.status = "APPROVED"
                item.approved_version = item.current_version
                item.approved_at = now
                item.rejection_reason = None
            else:
                item.status = "REJECTED"
                item.approved_version = None
                item.rejection_reason = (comment or "Revision requested by client reviewer")[:1000]

            if ver:
                db.add(
                    Approval(
                        user_id=item.user_id,
                        content_id=item.id,
                        content_version_id=ver.id,
                        version_number=item.current_version,
                        decision=decision,
                        comment=f"[{reviewer_name[:60]}] {comment or ''}".strip(),
                        actor_user_id=link.created_by_user_id or item.user_id,
                    )
                )
            db.add(
                AuditLog(
                    user_id=item.user_id,
                    workspace_id=link.workspace_id,
                    actor_type="client_review_link",
                    action=f"client_review_{decision}",
                    resource_type="content",
                    resource_id=item.id,
                    metadata_json={"link_id": link.id, "reviewer_name": reviewer_name[:80]},
                )
            )
            db.flush()
            wks_id = link.workspace_id
            owner_uid = item.user_id

        self.notifications.emit(
            workspace_id=wks_id,
            user_id=owner_uid,
            event_type="content_approved" if decision == "approved" else "content_rejected",
            severity="success" if decision == "approved" else "warning",
            title=f"Client {decision} draft",
            message=f"{reviewer_name} marked content {content_id} as {decision}." + (f" Note: {comment}" if comment else ""),
            resource_type="content",
            resource_id=content_id,
        )
        return {"status": "success", "content_id": content_id, "decision": decision}

    def get_agency_report(self, *, user_id: str) -> dict[str, Any]:
        with self.db.session(user_id, system_worker=True) as db:
            memberships = (
                db.query(Workspace, WorkspaceMember)
                .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
                .filter(WorkspaceMember.user_id == user_id, WorkspaceMember.status == "active")
                .all()
            )
            rows = []
            for wks, mem in memberships:
                brand_q = db.query(Brand).filter(Brand.workspace_id == wks.id)
                content_q = db.query(ContentItem).filter(ContentItem.workspace_id == wks.id)
                jobs_q = db.query(PublishJob).filter(PublishJob.workspace_id == wks.id)
                if mem.brand_access_mode == "restricted":
                    allowed = [
                        p.brand_id
                        for p in db.query(BrandPermission)
                        .filter(
                            BrandPermission.workspace_id == wks.id,
                            BrandPermission.user_id == user_id,
                            BrandPermission.can_view.is_(True),
                        )
                        .all()
                    ]
                    brand_q = brand_q.filter(Brand.id.in_(allowed)) if allowed else brand_q.filter(False)
                    content_q = content_q.filter(ContentItem.brand_id.in_(allowed)) if allowed else content_q.filter(False)
                    jobs_q = jobs_q.filter(PublishJob.brand_id.in_(allowed)) if allowed else jobs_q.filter(False)

                brands_cnt = brand_q.count()
                pending_rev = content_q.filter(ContentItem.status.in_(("DRAFT", "IN_REVIEW"))).count()
                approved_cnt = content_q.filter(ContentItem.status == "APPROVED").count()
                published_cnt = jobs_q.filter(PublishJob.status == "PUBLISHED").count()
                scheduled_cnt = jobs_q.filter(PublishJob.status == "SCHEDULED").count()
                failed_cnt = jobs_q.filter(PublishJob.status.in_(("FAILED", "DEAD_LETTER", "UNCERTAIN"))).count()
                rows.append({
                    "workspace_id": wks.id,
                    "workspace_name": wks.name,
                    "kind": wks.kind,
                    "client_name": wks.client_name,
                    "plan_tier": wks.plan_tier,
                    "your_role": mem.role,
                    "brands": brands_cnt,
                    "awaiting_approval": pending_rev,
                    "approved_ready": approved_cnt,
                    "scheduled_jobs": scheduled_cnt,
                    "published_posts": published_cnt,
                    "failed_jobs": failed_cnt,
                })
            return {"workspaces": rows, "total_workspaces": len(rows)}

    # ------------------------------------------------------------------
    # ADMIN MONITORING, AUDIT, PRIVACY, EXPORT & DELETION
    # ------------------------------------------------------------------
    def get_admin_audit_data(self, workspace_id: str, limit: int = 100) -> dict[str, Any]:
        with self.db.session(workspace_id=workspace_id) as db:
            logs = (
                db.query(AuditLog)
                .filter(AuditLog.workspace_id == workspace_id)
                .order_by(AuditLog.created_at.desc())
                .limit(limit)
                .all()
            )
            users_map = {
                u.id: u.email
                for u, _m in db.query(User, WorkspaceMember)
                .join(WorkspaceMember, WorkspaceMember.user_id == User.id)
                .filter(WorkspaceMember.workspace_id == workspace_id)
                .all()
            }
            accounts = db.query(InstagramAccount).filter(InstagramAccount.workspace_id == workspace_id).all()
            jobs = (
                db.query(PublishJob)
                .filter(PublishJob.workspace_id == workspace_id)
                .order_by(PublishJob.created_at.desc())
                .limit(50)
                .all()
            )
            attempts = (
                db.query(PublishAttempt)
                .filter(PublishAttempt.publish_job_id.in_([j.id for j in jobs]))
                .order_by(PublishAttempt.started_at.desc())
                .limit(100)
                .all()
                if jobs
                else []
            )
            account_history = [
                {
                    "id": row.id,
                    "action": row.action,
                    "resource_id": row.resource_id,
                    "actor": users_map.get(row.user_id or "", row.actor_type),
                    "metadata": row.metadata_json,
                    "created_at": row.created_at.isoformat() if row.created_at else None,
                }
                for row in logs
                if "instagram" in row.action or "oauth" in row.action or row.resource_type == "instagram_account"
            ]
            reauth_accounts = [a.id for a in accounts if a.status in ("reauth_required", "revoked")]
            now = datetime.now(timezone.utc)
            expiring_threshold = now + timedelta(days=7)
            expiring_accounts = [
                a.id
                for a in accounts
                if a.status == "connected"
                and a.token_expires_at is not None
                and (a.token_expires_at.replace(tzinfo=timezone.utc) if a.token_expires_at.tzinfo is None else a.token_expires_at) <= expiring_threshold
            ]
            stale_cutoff = now - timedelta(minutes=self.config.stale_job_lock_minutes)
            pending_jobs = [j.id for j in jobs if j.status == "SCHEDULED"]
            published_jobs = [j.id for j in jobs if j.status == "PUBLISHED"]
            failed_jobs = [j.id for j in jobs if j.status in ("FAILED", "DEAD_LETTER", "UNCERTAIN")]
            uncertain_jobs = [j.id for j in jobs if j.status == "UNCERTAIN"]
            stale_jobs = [
                j.id
                for j in jobs
                if j.status in ("PROCESSING", "PUBLISHING")
                and (j.locked_at is None or (j.locked_at.replace(tzinfo=timezone.utc) if j.locked_at.tzinfo is None else j.locked_at) < stale_cutoff)
            ]
            completed_count = len(published_jobs) + len(failed_jobs)
            success_rate = round((len(published_jobs) / completed_count) * 100, 1) if completed_count else None
            latest_sync = (
                db.query(InsightsSnapshot.synced_at)
                .filter(InsightsSnapshot.workspace_id == workspace_id)
                .order_by(InsightsSnapshot.synced_at.desc())
                .first()
            )
            hb = (
                db.query(WorkerHeartbeat)
                .order_by(WorkerHeartbeat.last_heartbeat_at.desc())
                .first()
            )
            hb_cutoff = now - timedelta(seconds=self.config.worker_heartbeat_ttl_seconds)
            worker_status = "not_started"
            worker_last_hb = None
            if hb and hb.last_heartbeat_at:
                last_hb = hb.last_heartbeat_at.replace(tzinfo=timezone.utc) if hb.last_heartbeat_at.tzinfo is None else hb.last_heartbeat_at
                worker_last_hb = last_hb.isoformat()
                worker_status = "ok" if (hb.status == "running" and last_hb >= hb_cutoff) else "stale"

            alerts: list[dict[str, str]] = []
            if worker_status == "stale":
                alerts.append({"code": "worker_inactive", "severity": "danger", "message": "Background worker heartbeat is stale."})
            if len(failed_jobs) >= 3:
                alerts.append({"code": "repeated_publishing_failures", "severity": "danger", "message": f"{len(failed_jobs)} publishing jobs failed or require attention."})
            if reauth_accounts:
                alerts.append({"code": "expired_social_accounts", "severity": "warning", "message": f"{len(reauth_accounts)} social account(s) require reconnection."})
            if expiring_accounts:
                alerts.append({"code": "expiring_tokens", "severity": "warning", "message": f"{len(expiring_accounts)} social token(s) expire within 7 days."})
            if uncertain_jobs:
                alerts.append({"code": "unresolved_publication_states", "severity": "warning", "message": f"{len(uncertain_jobs)} job(s) in UNCERTAIN state require reconciliation."})
            if len(pending_jobs) >= 25:
                alerts.append({"code": "queue_backlog", "severity": "warning", "message": f"{len(pending_jobs)} scheduled jobs pending in queue."})

            return {
                "audit_logs": [
                    {
                        "id": row.id,
                        "user_email": users_map.get(row.user_id or "", row.actor_type),
                        "actor_type": row.actor_type,
                        "action": row.action,
                        "resource_type": row.resource_type,
                        "resource_id": row.resource_id,
                        "metadata": row.metadata_json,
                        "created_at": row.created_at.isoformat() if row.created_at else None,
                    }
                    for row in logs
                ],
                "account_history": account_history,
                "publishing_history": [
                    {
                        "job_id": j.id,
                        "status": j.status,
                        "remote_media_id": j.remote_media_id,
                        "retry_count": j.retry_count,
                        "error_code": j.last_error_code,
                        "error_message": j.last_error_message,
                        "scheduled_at": (j.scheduled_at.replace(tzinfo=timezone.utc) if j.scheduled_at.tzinfo is None else j.scheduled_at.astimezone(timezone.utc)).isoformat() if j.scheduled_at else None,
                        "published_at": (j.published_at.replace(tzinfo=timezone.utc) if j.published_at.tzinfo is None else j.published_at.astimezone(timezone.utc)).isoformat() if j.published_at else None,
                    }
                    for j in jobs
                ],
                "attempts_count": len(attempts),
                "monitoring": {
                    "accounts_total": len(accounts),
                    "accounts_needing_reauth": len(reauth_accounts),
                    "expiring_tokens_count": len(expiring_accounts),
                    "pending_jobs": len(pending_jobs),
                    "published_jobs": len(published_jobs),
                    "stale_jobs": len(stale_jobs),
                    "uncertain_jobs": len(uncertain_jobs),
                    "failed_or_uncertain_jobs": len(failed_jobs),
                    "publishing_success_rate": success_rate,
                    "last_sync_at": latest_sync[0].isoformat() if latest_sync and latest_sync[0] else None,
                    "worker_status": worker_status,
                    "worker_last_heartbeat_at": worker_last_hb,
                    "alerts": alerts,
                },
            }

    def export_workspace_data(self, *, user_id: str, workspace_id: str, role: str) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            user = db.query(User).filter(User.id == user_id).first()
            wks = db.query(Workspace).filter(Workspace.id == workspace_id).first()
            if not wks:
                raise HTTPException(404, "Workspace not found")

            brands = db.query(Brand).filter(Brand.workspace_id == workspace_id).all()
            profiles = db.query(BrandProfile).filter(BrandProfile.brand_id.in_([b.id for b in brands])).all() if brands else []
            accounts = db.query(InstagramAccount).filter(InstagramAccount.workspace_id == workspace_id).all()
            campaigns = db.query(Campaign).filter(Campaign.workspace_id == workspace_id).all()
            content = db.query(ContentItem).filter(ContentItem.workspace_id == workspace_id).all()
            jobs = db.query(PublishJob).filter(PublishJob.workspace_id == workspace_id).all()
            ins = (
                db.query(InsightsSnapshot)
                .filter(InsightsSnapshot.instagram_account_id.in_([a.id for a in accounts]))
                .limit(200)
                .all()
                if accounts
                else []
            )
            audit_rows = (
                db.query(AuditLog).filter(AuditLog.workspace_id == workspace_id).order_by(AuditLog.created_at.desc()).limit(250).all()
                if normalize_role(role) in ("OWNER", "ADMIN")
                else []
            )
            db.add(
                AuditLog(
                    user_id=user_id,
                    workspace_id=workspace_id,
                    action="workspace_data_exported",
                    resource_type="workspace",
                    resource_id=workspace_id,
                )
            )
            priv = wks.privacy_settings_json or {}
            redact_email = bool(priv.get("redact_emails_in_exports", False))
            exported_user = None
            if user:
                exported_user = {
                    "id": user.id,
                    "email": "***@redacted" if redact_email else user.email,
                    "full_name": user.full_name,
                }
            return {
                "exported_at": datetime.now(timezone.utc).isoformat(),
                "user": exported_user,
                "workspace": self.serialize_workspace(wks),
                "brands": [{"id": b.id, "name": b.name, "slug": b.slug} for b in brands],
                "brand_profiles": [{"brand_id": p.brand_id, "industry": p.industry, "preferred_language": p.preferred_language} for p in profiles],
                # Never include encrypted tokens or secrets in exports!
                "social_accounts": [{"id": a.id, "username": a.username, "account_type": a.account_type, "status": a.status} for a in accounts],
                "campaigns": [{"id": c.id, "name": c.name, "objective": c.objective, "status": c.status} for c in campaigns],
                "content": [{"id": c.id, "content_type": c.content_type, "caption": c.caption, "status": c.status, "current_version": c.current_version} for c in content],
                "publish_jobs": [{"id": j.id, "status": j.status, "remote_media_id": j.remote_media_id, "scheduled_at": j.scheduled_at.isoformat() if j.scheduled_at else None} for j in jobs],
                "insights_snapshots": [{"scope": s.scope, "metric_date": s.metric_date, "metrics": s.metrics_json} for s in ins],
                "audit_logs": [{"action": a.action, "resource_type": a.resource_type, "created_at": a.created_at.isoformat() if a.created_at else None} for a in audit_rows],
            }

    def delete_workspace(self, *, workspace_id: str, actor_user_id: str, actor_role: str) -> dict[str, str]:
        if normalize_role(actor_role) != "OWNER":
            raise HTTPException(403, "Only workspace OWNER can delete a workspace")
        with self.db.session(actor_user_id, workspace_id=workspace_id) as db:
            wks = db.query(Workspace).filter(Workspace.id == workspace_id).first()
            if not wks:
                raise HTTPException(404, "Workspace not found")
            # Wipe OAuth tokens explicitly before deleting workspace
            for acc in db.query(InstagramAccount).filter(InstagramAccount.workspace_id == workspace_id).all():
                acc.encrypted_access_token = None
                acc.status = "deleted_by_user_request"
            db.query(UserSession).filter(UserSession.workspace_id == workspace_id).update({UserSession.workspace_id: None})
            db.delete(wks)
            db.flush()
            return {"status": "deleted", "workspace_id": workspace_id}

    def delete_user_account(self, *, user_id: str, password: str | None = None, confirm_phrase: str | None = None) -> dict[str, Any]:
        with self.db.session(user_id) as db:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                raise HTTPException(404, "User not found")
            if confirm_phrase is not None and confirm_phrase not in ("DELETE", "DELETE MY ACCOUNT"):
                raise HTTPException(400, "Confirmation phrase must be 'DELETE MY ACCOUNT'")
            if user.email != "admin@yuj.local":
                if not password or not verify_password(password, user.password_hash):
                    raise HTTPException(403, "Valid current password required to delete account")
            elif confirm_phrase not in ("DELETE", "DELETE MY ACCOUNT"):
                raise HTTPException(400, "Confirmation required")

            # For every workspace owned solely by this user, wipe tokens and delete workspace; if co-owned, transfer to remaining OWNER.
            owned_wks = db.query(Workspace).filter(Workspace.owner_user_id == user_id).all()
            deleted_wks = []
            for wks in owned_wks:
                other_owner = (
                    db.query(WorkspaceMember)
                    .filter(
                        WorkspaceMember.workspace_id == wks.id,
                        WorkspaceMember.user_id != user_id,
                        WorkspaceMember.role == "OWNER",
                        WorkspaceMember.status == "active",
                    )
                    .first()
                )
                if other_owner:
                    wks.owner_user_id = other_owner.user_id
                else:
                    for acc in db.query(InstagramAccount).filter(InstagramAccount.workspace_id == wks.id).all():
                        acc.encrypted_access_token = None
                    deleted_wks.append(wks.id)
                    db.delete(wks)

            db.flush()
            db.query(UserSession).filter(UserSession.user_id == user_id).delete()
            db.delete(user)
            db.flush()
            return {"status": "account_deleted", "user_id": user_id, "deleted_workspaces": deleted_wks}
