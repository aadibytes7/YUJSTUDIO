"""Multi-tenant SQLAlchemy 2.0 ORM models for YUJ STUDIO V2.0."""
from __future__ import annotations

import secrets
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, utcnow


def _id(prefix: str) -> str:
    return f"{prefix}_{secrets.token_hex(8)}"


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("usr"))
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False, default="Operator")
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="admin")  # admin|reviewer|editor|viewer
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="Asia/Kolkata")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class UserSession(Base):
    __tablename__ = "user_sessions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("ses"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="SET NULL"), nullable=True, index=True)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    csrf_token: Mapped[str] = mapped_column(String(128), nullable=False)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class Brand(Base):
    __tablename__ = "brands"
    __table_args__ = (
        UniqueConstraint("user_id", "slug", name="uq_brands_user_slug"),
        Index("ix_brands_user_id", "user_id"),
        Index("ix_brands_workspace_id", "workspace_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("brd"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    slug: Mapped[str] = mapped_column(String(80), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    client_label: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    approval_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="Asia/Kolkata")
    publishing_preferences_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, default=dict)
    preferred_categories_json: Mapped[Optional[list]] = mapped_column(JSON, nullable=True, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class InstagramAccount(Base):
    __tablename__ = "instagram_accounts"
    __table_args__ = (
        UniqueConstraint("user_id", "ig_user_id", name="uq_ig_accounts_user_ig_id"),
        Index("ix_ig_accounts_user_brand", "user_id", "brand_id"),
        Index("ix_ig_accounts_workspace_id", "workspace_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("acc"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    brand_id: Mapped[Optional[str]] = mapped_column(ForeignKey("brands.id", ondelete="SET NULL"), nullable=True)
    platform: Mapped[str] = mapped_column(String(32), nullable=False, default="instagram")
    ig_user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    username: Mapped[str] = mapped_column(String(120), nullable=False)
    display_name: Mapped[str] = mapped_column(String(180), nullable=False, default="")
    account_type: Mapped[str] = mapped_column(String(48), nullable=False)  # Business | Media_Creator | Personal | Page | Organization | Channel
    profile_picture_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    encrypted_access_token: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    encrypted_refresh_token: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    token_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_refreshed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    scopes: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    platform_metadata_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, default=dict)
    eligible: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(48), nullable=False, default="pending")  # connected|unsupported_personal|reauth_required|revoked|disconnected
    health_status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True, default="healthy")  # healthy|expiring|degraded|disconnected|unknown
    last_health_check_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class OAuthState(Base):
    __tablename__ = "oauth_states"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("ost"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    brand_id: Mapped[Optional[str]] = mapped_column(ForeignKey("brands.id", ondelete="SET NULL"), nullable=True)
    platform: Mapped[Optional[str]] = mapped_column(String(32), nullable=True, default="instagram")
    metadata_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, default=dict)
    state_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    binding_hash: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    redirect_uri: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class EditorialPlan(Base):
    __tablename__ = "editorial_plans"
    __table_args__ = (
        Index("ix_editorial_plans_user_id", "user_id"),
        Index("ix_editorial_plans_workspace_id", "workspace_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("pln"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    campaign_id: Mapped[Optional[str]] = mapped_column(ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True)
    start_date: Mapped[str] = mapped_column(String(32), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="Asia/Kolkata")
    slots_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    brand_id: Mapped[Optional[str]] = mapped_column(ForeignKey("brands.id", ondelete="SET NULL"), nullable=True)
    strategy_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True, default="draft")  # draft|approved
    approved_by_user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class MediaAsset(Base):
    __tablename__ = "media_assets"
    __table_args__ = (
        UniqueConstraint("user_id", "object_key", name="uq_media_user_object_key"),
        Index("ix_media_user_brand", "user_id", "brand_id"),
        Index("ix_media_workspace_id", "workspace_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("med"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    brand_id: Mapped[Optional[str]] = mapped_column(ForeignKey("brands.id", ondelete="SET NULL"), nullable=True)
    storage_provider: Mapped[str] = mapped_column(String(32), nullable=False, default="supabase")  # supabase | local
    bucket: Mapped[str] = mapped_column(String(120), nullable=False, default="yuj-media-assets")
    object_key: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(128), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(64), nullable=False)
    media_kind: Mapped[str] = mapped_column(String(16), nullable=False, default="image")  # image | video
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    width: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    height: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    duration_seconds: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    sha256: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending_upload")  # pending_upload|ready|abandoned|deleted
    public_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    url_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class Campaign(Base):
    __tablename__ = "campaigns"
    __table_args__ = (
        Index("ix_campaigns_user_id", "user_id"),
        Index("ix_campaigns_workspace_id", "workspace_id"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True, default=lambda: _id("camp"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    brand_id: Mapped[Optional[str]] = mapped_column(ForeignKey("brands.id", ondelete="SET NULL"), nullable=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    objective: Mapped[str] = mapped_column(String(64), nullable=False, default="awareness")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    brands_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    channels_json: Mapped[list] = mapped_column(JSON, nullable=False, default=lambda: ["instagram"])
    attribution_code: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class ContentItem(Base):
    __tablename__ = "content"
    __table_args__ = (
        Index("ix_content_user_status", "user_id", "status"),
        Index("ix_content_workspace_status", "workspace_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("cnt"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    brand_id: Mapped[Optional[str]] = mapped_column(ForeignKey("brands.id", ondelete="SET NULL"), nullable=True)
    campaign_id: Mapped[Optional[str]] = mapped_column(ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True)
    media_asset_id: Mapped[Optional[str]] = mapped_column(ForeignKey("media_assets.id", ondelete="SET NULL"), nullable=True)
    carousel_asset_ids: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    cover_asset_id: Mapped[Optional[str]] = mapped_column(ForeignKey("media_assets.id", ondelete="SET NULL"), nullable=True)
    content_type: Mapped[str] = mapped_column(String(32), nullable=False, default="image")  # image|reel|carousel|story|short_form_video|text
    category: Mapped[Optional[str]] = mapped_column(String(48), nullable=True, default="campaign_creative")  # educational|promotional|product_announcement|campaign_creative
    template_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    intended_account_ids: Mapped[Optional[list]] = mapped_column(JSON, nullable=True, default=list)
    caption: Mapped[str] = mapped_column(Text, nullable=False, default="")
    hashtags: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    alt_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="en")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="DRAFT")
    # Lifecycle: DRAFT|IN_REVIEW|CHANGES_REQUESTED|APPROVED|SCHEDULED|PUBLISHING|PUBLISHED|REJECTED|FAILED|UNCERTAIN|CANCELLED
    current_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    approved_version: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    approved_by_user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewer_user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    creative_brief_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    intelligence_meta_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class ContentVersion(Base):
    __tablename__ = "content_versions"
    __table_args__ = (
        UniqueConstraint("content_id", "version_number", name="uq_content_version_number"),
        Index("ix_content_versions_content_id", "content_id"),
        Index("ix_content_versions_workspace_id", "workspace_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("cv"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    content_id: Mapped[str] = mapped_column(ForeignKey("content.id", ondelete="CASCADE"), nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    content_type: Mapped[str] = mapped_column(String(32), nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String(48), nullable=True, default="campaign_creative")
    intended_account_ids: Mapped[Optional[list]] = mapped_column(JSON, nullable=True, default=list)
    caption: Mapped[str] = mapped_column(Text, nullable=False, default="")
    hashtags: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    alt_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    media_asset_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    carousel_asset_ids: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    cover_asset_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    creative_brief_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    intelligence_meta_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_by_user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class Approval(Base):
    __tablename__ = "approvals"
    __table_args__ = (
        Index("ix_approvals_content_id", "content_id"),
        Index("ix_approvals_workspace_id", "workspace_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("apr"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    content_id: Mapped[str] = mapped_column(ForeignKey("content.id", ondelete="CASCADE"), nullable=False)
    content_version_id: Mapped[str] = mapped_column(ForeignKey("content_versions.id", ondelete="CASCADE"), nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    decision: Mapped[str] = mapped_column(String(24), nullable=False)  # approved | rejected | invalidated
    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    actor_user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class PublishJob(Base):
    __tablename__ = "publish_jobs"
    __table_args__ = (
        UniqueConstraint("user_id", "idempotency_key", name="uq_publish_jobs_user_idempotency"),
        Index("ix_publish_jobs_due", "status", "scheduled_at"),
        Index("ix_publish_jobs_locked_status", "status", "locked_at"),
        Index("ix_publish_jobs_content_account", "content_id", "instagram_account_id"),
        Index("ix_publish_jobs_wks_idempotency", "workspace_id", "idempotency_key"),
        Index("ix_publish_jobs_user_id", "user_id"),
        Index("ix_publish_jobs_workspace_id", "workspace_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("job"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    brand_id: Mapped[Optional[str]] = mapped_column(ForeignKey("brands.id", ondelete="SET NULL"), nullable=True)
    platform: Mapped[Optional[str]] = mapped_column(String(32), nullable=True, default="instagram")
    instagram_account_id: Mapped[str] = mapped_column(ForeignKey("instagram_accounts.id", ondelete="CASCADE"), nullable=False)
    content_id: Mapped[str] = mapped_column(ForeignKey("content.id", ondelete="CASCADE"), nullable=False)
    approved_content_version: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    approved_content_version_id: Mapped[Optional[str]] = mapped_column(ForeignKey("content_versions.id", ondelete="SET NULL"), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="UTC")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="SCHEDULED")
    # SCHEDULED|PROCESSING|PUBLISHING|PUBLISHED|FAILED|UNCERTAIN|CANCELLED|DEAD_LETTER
    ig_container_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    remote_media_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    permalink: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    receipt_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, default=dict)
    reminder_sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, nullable=False, default=4)
    next_retry_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    locked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    locked_by: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    last_error_code: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    last_error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class PublishAttempt(Base):
    __tablename__ = "publish_attempts"
    __table_args__ = (
        Index("ix_publish_attempts_job_id", "publish_job_id"),
        Index("ix_publish_attempts_workspace_id", "workspace_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("att"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    publish_job_id: Mapped[str] = mapped_column(ForeignKey("publish_jobs.id", ondelete="CASCADE"), nullable=False)
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False)
    stage: Mapped[str] = mapped_column(String(32), nullable=False)  # container_create|polling|publish|reconcile
    status: Mapped[str] = mapped_column(String(32), nullable=False)  # started|succeeded|failed|uncertain
    ig_container_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    remote_media_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    http_status: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    error_code: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class InsightsSnapshot(Base):
    __tablename__ = "insights_snapshots"
    __table_args__ = (
        Index("ix_insights_user_account_date", "user_id", "instagram_account_id", "metric_date"),
        Index("ix_insights_remote_media", "user_id", "remote_media_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("ins"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    instagram_account_id: Mapped[str] = mapped_column(ForeignKey("instagram_accounts.id", ondelete="CASCADE"), nullable=False)
    brand_id: Mapped[Optional[str]] = mapped_column(ForeignKey("brands.id", ondelete="SET NULL"), nullable=True)
    platform: Mapped[Optional[str]] = mapped_column(String(32), nullable=True, default="instagram")
    content_id: Mapped[Optional[str]] = mapped_column(ForeignKey("content.id", ondelete="SET NULL"), nullable=True)
    remote_media_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    scope: Mapped[str] = mapped_column(String(16), nullable=False)  # account | media
    metric_date: Mapped[str] = mapped_column(String(16), nullable=False)  # YYYY-MM-DD
    period: Mapped[str] = mapped_column(String(24), nullable=False, default="day")
    metrics_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    metric_statuses_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_user_created", "user_id", "created_at"),
        Index("ix_audit_logs_workspace_created", "workspace_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("aud"))
    user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="SET NULL"), nullable=True)
    actor_type: Mapped[str] = mapped_column(String(32), nullable=False, default="user")
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class WebhookEvent(Base):
    __tablename__ = "webhook_events"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("whk"))
    provider: Mapped[str] = mapped_column(String(32), nullable=False, default="meta")
    event_key: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    object_type: Mapped[str] = mapped_column(String(64), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="received")  # received|processed|failed
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class DataDeletionRequest(Base):
    __tablename__ = "data_deletion_requests"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("del"))
    confirmation_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    ig_or_meta_user_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed")
    details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class BrandProfile(Base):
    __tablename__ = "brand_profiles"
    __table_args__ = (
        UniqueConstraint("brand_id", name="uq_brand_profiles_brand_id"),
        Index("ix_brand_profiles_user_brand", "user_id", "brand_id"),
        Index("ix_brand_profiles_workspace_id", "workspace_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("brp"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    brand_id: Mapped[str] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"), nullable=False)
    identity_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    target_audience: Mapped[str] = mapped_column(Text, nullable=False, default="")
    industry: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    brand_voice: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    tone_guidelines: Mapped[str] = mapped_column(Text, nullable=False, default="")
    content_pillars_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    products_services_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    competitors_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    visual_identity: Mapped[str] = mapped_column(Text, nullable=False, default="")
    brand_colors_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    logo_asset_id: Mapped[Optional[str]] = mapped_column(ForeignKey("media_assets.id", ondelete="SET NULL"), nullable=True)
    logo_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    content_restrictions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    preferred_language: Mapped[str] = mapped_column(String(32), nullable=False, default="en")
    unique_selling_propositions_json: Mapped[Optional[list]] = mapped_column(JSON, nullable=True, default=list)
    brand_guidelines: Mapped[Optional[str]] = mapped_column(Text, nullable=True, default="")
    positioning: Mapped[Optional[str]] = mapped_column(Text, nullable=True, default="")
    customer_personas_json: Mapped[Optional[list]] = mapped_column(JSON, nullable=True, default=list)
    marketing_objectives_json: Mapped[Optional[list]] = mapped_column(JSON, nullable=True, default=list)
    geographic_market: Mapped[Optional[str]] = mapped_column(String(240), nullable=True, default="")
    content_preferences_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, default=dict)
    automation_level: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, default=2)  # 1|2|3|4
    automation_policy_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class BrandTemplate(Base):
    __tablename__ = "brand_templates"
    __table_args__ = (
        Index("ix_brand_templates_brand_id", "brand_id"),
        Index("ix_brand_templates_workspace_id", "workspace_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("tpl"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    brand_id: Mapped[str] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(48), nullable=False, default="campaign_creative")
    content_type: Mapped[str] = mapped_column(String(32), nullable=False, default="image")
    platform: Mapped[str] = mapped_column(String(32), nullable=False, default="instagram")
    caption_template: Mapped[str] = mapped_column(Text, nullable=False, default="")
    hashtags_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    visual_direction: Mapped[str] = mapped_column(Text, nullable=False, default="")
    dimensions: Mapped[str] = mapped_column(String(32), nullable=False, default="1080x1350")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class MarketingStrategy(Base):
    __tablename__ = "marketing_strategies"
    __table_args__ = (Index("ix_marketing_strategies_user_brand", "user_id", "brand_id"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("str"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    brand_id: Mapped[Optional[str]] = mapped_column(ForeignKey("brands.id", ondelete="SET NULL"), nullable=True)
    campaign_id: Mapped[Optional[str]] = mapped_column(ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True)
    editorial_plan_id: Mapped[Optional[str]] = mapped_column(ForeignKey("editorial_plans.id", ondelete="SET NULL"), nullable=True)
    horizon: Mapped[str] = mapped_column(String(24), nullable=False, default="monthly")  # monthly | weekly
    title: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    start_date: Mapped[str] = mapped_column(String(32), nullable=False, default="")
    objective: Mapped[str] = mapped_column(String(64), nullable=False, default="awareness")
    pillars_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    themes_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    weekly_items_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    learning_context_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    strategy_spec_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, default=dict)
    approved_by_user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    generation_source: Mapped[str] = mapped_column(String(48), nullable=False, default="brand_intelligence_engine")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class CreativeBrief(Base):
    __tablename__ = "creative_briefs"
    __table_args__ = (Index("ix_creative_briefs_user_brand", "user_id", "brand_id"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("brf"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    brand_id: Mapped[Optional[str]] = mapped_column(ForeignKey("brands.id", ondelete="SET NULL"), nullable=True)
    campaign_id: Mapped[Optional[str]] = mapped_column(ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True)
    content_id: Mapped[Optional[str]] = mapped_column(ForeignKey("content.id", ondelete="SET NULL"), nullable=True)
    format_type: Mapped[str] = mapped_column(String(24), nullable=False, default="image")  # reel|image|carousel|story
    topic: Mapped[str] = mapped_column(Text, nullable=False, default="")
    caption_style: Mapped[str] = mapped_column(String(32), nullable=False, default="educational")
    language: Mapped[str] = mapped_column(String(32), nullable=False, default="en")
    concept: Mapped[str] = mapped_column(Text, nullable=False, default="")
    hook: Mapped[str] = mapped_column(Text, nullable=False, default="")
    visual_direction: Mapped[str] = mapped_column(Text, nullable=False, default="")
    scenes_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    on_screen_text_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    caption: Mapped[str] = mapped_column(Text, nullable=False, default="")
    hashtags_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    cta: Mapped[str] = mapped_column(Text, nullable=False, default="")
    cover_design_guidance: Mapped[str] = mapped_column(Text, nullable=False, default="")
    brand_consistency_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    creative_spec_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, default=dict)
    generation_source: Mapped[str] = mapped_column(String(48), nullable=False, default="brand_intelligence_engine")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class ContentQualityScore(Base):
    __tablename__ = "content_quality_scores"
    __table_args__ = (
        Index("ix_content_quality_user_content", "user_id", "content_id"),
        Index("ix_content_quality_workspace_id", "workspace_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("cqs"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    brand_id: Mapped[Optional[str]] = mapped_column(ForeignKey("brands.id", ondelete="SET NULL"), nullable=True)
    content_id: Mapped[Optional[str]] = mapped_column(ForeignKey("content.id", ondelete="CASCADE"), nullable=True)
    version_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    overall_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    readiness_level: Mapped[str] = mapped_column(String(32), nullable=False, default="needs_refinement")
    dimensions_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    suggestions_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    restrictions_triggered_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    evaluation_source: Mapped[str] = mapped_column(String(48), nullable=False, default="brand_intelligence_engine")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class Workspace(Base):
    __tablename__ = "workspaces"
    __table_args__ = (Index("ix_workspaces_owner", "owner_user_id"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("wks"))
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(String(96), unique=True, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(24), nullable=False, default="standard")  # standard|agency|client
    client_name: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    owner_user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    billing_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    plan_tier: Mapped[str] = mapped_column(String(24), nullable=False, default="STARTER")  # STARTER|PRO|AGENCY|ENTERPRISE
    subscription_status: Mapped[str] = mapped_column(String(32), nullable=False, default="active_free")  # active_free|trialing|active|past_due|canceled|unpaid
    stripe_customer_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, index=True)
    stripe_subscription_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, index=True)
    billing_period_end: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    billing_limits_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    privacy_settings_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class WorkspaceMember(Base):
    __tablename__ = "workspace_members"
    __table_args__ = (
        UniqueConstraint("workspace_id", "user_id", name="uq_workspace_member_user"),
        Index("ix_workspace_members_user", "user_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("wmb"))
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[str] = mapped_column(String(24), nullable=False, default="VIEWER")  # OWNER|ADMIN|EDITOR|APPROVER|VIEWER
    brand_access_mode: Mapped[str] = mapped_column(String(24), nullable=False, default="all")  # all|restricted
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="active")  # active|removed
    invited_by_user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class WorkspaceInvitation(Base):
    __tablename__ = "workspace_invitations"
    __table_args__ = (Index("ix_workspace_invitations_wks", "workspace_id", "email"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("inv"))
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(24), nullable=False, default="EDITOR")
    allowed_brand_ids_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    invited_by_user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")  # pending|accepted|revoked|expired
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    accepted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class BrandPermission(Base):
    __tablename__ = "brand_permissions"
    __table_args__ = (
        UniqueConstraint("workspace_id", "user_id", "brand_id", name="uq_brand_permission_member"),
        Index("ix_brand_permissions_lookup", "workspace_id", "user_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("bpm"))
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    brand_id: Mapped[str] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"), nullable=False)
    can_view: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    can_edit: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    can_approve: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    can_publish: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class ClientReviewLink(Base):
    __tablename__ = "client_review_links"
    __table_args__ = (Index("ix_client_review_links_wks", "workspace_id"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("crl"))
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
    created_by_user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    brand_id: Mapped[Optional[str]] = mapped_column(ForeignKey("brands.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    content_ids_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    allow_decision: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_accessed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_wks_user", "workspace_id", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("ntf"))
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(16), nullable=False, default="info")
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    resource_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    resource_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    email_status: Mapped[str] = mapped_column(String(24), nullable=False, default="skipped")  # skipped|sent|failed|unconfigured
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class NotificationPreference(Base):
    __tablename__ = "notification_preferences"
    __table_args__ = (UniqueConstraint("workspace_id", "user_id", name="uq_notif_pref_wks_user"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("npf"))
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    in_app_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    email_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    email_address: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    events_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class UsageRecord(Base):
    __tablename__ = "usage_records"
    __table_args__ = (Index("ix_usage_records_wks_metric", "workspace_id", "metric", "period_month"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("usg"))
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    metric: Mapped[str] = mapped_column(String(64), nullable=False)  # ai_generations|scheduled_posts|media_bytes|exports
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    period_month: Mapped[str] = mapped_column(String(7), nullable=False)  # YYYY-MM
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class BillingEvent(Base):
    __tablename__ = "billing_events"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("blv"))
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="SET NULL"), nullable=True)
    provider: Mapped[str] = mapped_column(String(32), nullable=False, default="stripe")
    provider_event_id: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(128), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="processed")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class WorkerHeartbeat(Base):
    __tablename__ = "worker_heartbeats"

    worker_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    hostname: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    pid: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="running")  # running|idle|stopped
    jobs_processed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_heartbeat_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)


class CompetitorBenchmark(Base):
    __tablename__ = "competitor_benchmarks"
    __table_args__ = (
        Index("ix_competitor_benchmarks_brand", "brand_id"),
        Index("ix_competitor_benchmarks_wks", "workspace_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("cmp"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    brand_id: Mapped[str] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"), nullable=False)
    competitor_name: Mapped[str] = mapped_column(String(160), nullable=False)
    platform: Mapped[str] = mapped_column(String(32), nullable=False, default="instagram")
    handle: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="operator_observed")  # official_api | operator_observed
    follower_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    posting_frequency_per_week: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    avg_engagement_rate: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    content_themes_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    top_formats_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    trending_hashtags_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class StrategyRecommendation(Base):
    __tablename__ = "strategy_recommendations"
    __table_args__ = (
        Index("ix_strategy_recs_brand", "brand_id"),
        Index("ix_strategy_recs_wks", "workspace_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("rec"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    brand_id: Mapped[str] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"), nullable=False)
    strategy_id: Mapped[Optional[str]] = mapped_column(ForeignKey("marketing_strategies.id", ondelete="SET NULL"), nullable=True)
    category: Mapped[str] = mapped_column(String(48), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    confidence_level: Mapped[str] = mapped_column(String(24), nullable=False, default="low")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")  # pending|applied|dismissed
    acted_by_user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    acted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class AssistantInteraction(Base):
    __tablename__ = "assistant_interactions"
    __table_args__ = (
        Index("ix_assistant_interactions_brand", "brand_id"),
        Index("ix_assistant_interactions_wks", "workspace_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("asi"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    brand_id: Mapped[Optional[str]] = mapped_column(ForeignKey("brands.id", ondelete="SET NULL"), nullable=True)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    detected_intent: Mapped[str] = mapped_column(String(64), nullable=False)
    action_taken: Mapped[str] = mapped_column(String(64), nullable=False, default="advisory_only")
    response_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    generation_source: Mapped[str] = mapped_column(String(48), nullable=False, default="brand_intelligence_engine")
    estimated_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class Offer(Base):
    """Step 1: Product, Gurukul Program, or Startup Venture offer definition."""

    __tablename__ = "offers"
    __table_args__ = (
        Index("ix_offers_user_id", "user_id"),
        Index("ix_offers_workspace_id", "workspace_id"),
        Index("ix_offers_brand_id", "brand_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("ofr"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    brand_id: Mapped[Optional[str]] = mapped_column(ForeignKey("brands.id", ondelete="SET NULL"), nullable=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    category: Mapped[str] = mapped_column(String(48), nullable=False, default="physical_product")
    customer_mode: Mapped[str] = mapped_column(String(24), nullable=False, default="both")
    kpi_focus: Mapped[str] = mapped_column(String(48), nullable=False, default="see_yuj")
    config_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    is_validated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class Persona(Base):
    """Step 2: Audience persona, locale/language, and lifecycle journey rules."""

    __tablename__ = "personas"
    __table_args__ = (
        Index("ix_personas_user_id", "user_id"),
        Index("ix_personas_workspace_id", "workspace_id"),
        Index("ix_personas_offer_id", "offer_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("prs"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    brand_id: Mapped[Optional[str]] = mapped_column(ForeignKey("brands.id", ondelete="SET NULL"), nullable=True)
    offer_id: Mapped[Optional[str]] = mapped_column(ForeignKey("offers.id", ondelete="SET NULL"), nullable=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    segment_type: Mapped[str] = mapped_column(String(32), nullable=False, default="b2c")
    language: Mapped[str] = mapped_column(String(24), nullable=False, default="en")
    rules_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    journey_stages_json: Mapped[list] = mapped_column(JSON, nullable=False, default=lambda: ["visitor", "lead", "qualified", "customer", "active", "retention"])
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class EventLog(Base):
    """Step 6: Append-only idempotent event sourcing backbone."""

    __tablename__ = "event_logs"
    __table_args__ = (
        UniqueConstraint("user_id", "idempotency_key", name="uq_event_logs_user_idempotency"),
        Index("ix_event_logs_workspace_type", "workspace_id", "event_type"),
        Index("ix_event_logs_status", "status"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("evt"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    source_domain: Mapped[str] = mapped_column(String(48), nullable=False, default="step_6")
    entity_type: Mapped[Optional[str]] = mapped_column(String(48), nullable=True)
    entity_id: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="recorded")
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    dispatched_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class EventSubscription(Base):
    """Step 6: Domain subscriptions for bidirectional event routing."""

    __tablename__ = "event_subscriptions"
    __table_args__ = (
        Index("ix_event_subs_workspace_type", "workspace_id", "event_type"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("sub"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    target_domain: Mapped[str] = mapped_column(String(48), nullable=False)
    handler_name: Mapped[str] = mapped_column(String(96), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class FieldLeadCapture(Base):
    """Step 6 + Step 15: Consent-gated offline/QR/field lead capture."""

    __tablename__ = "field_lead_captures"
    __table_args__ = (
        Index("ix_field_leads_workspace_id", "workspace_id"),
        Index("ix_field_leads_attribution_code", "attribution_code"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("fld"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    campaign_id: Mapped[Optional[str]] = mapped_column(ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True)
    attribution_code: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    offer_id: Mapped[Optional[str]] = mapped_column(ForeignKey("offers.id", ondelete="SET NULL"), nullable=True)
    persona_id: Mapped[Optional[str]] = mapped_column(ForeignKey("personas.id", ondelete="SET NULL"), nullable=True)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    phone_or_email: Mapped[str] = mapped_column(String(180), nullable=False)
    account_type: Mapped[str] = mapped_column(String(32), nullable=False, default="individual")
    source_channel: Mapped[str] = mapped_column(String(48), nullable=False, default="qr_scan")
    consent_granted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    consent_text: Mapped[str] = mapped_column(String(300), nullable=False, default="User consented to YUJ outreach")
    event_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class CRMRecord(Base):
    """Step 9: Unified CRM for B2C consumers, B2B partners, and Startup/Founder/Mentor accounts."""

    __tablename__ = "crm_records"
    __table_args__ = (
        Index("ix_crm_records_workspace_type", "workspace_id", "account_type"),
        Index("ix_crm_records_user_id", "user_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("crm"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    account_type: Mapped[str] = mapped_column(String(32), nullable=False, default="b2c")  # b2c|b2b|startup_mentor
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    phone_or_email: Mapped[str] = mapped_column(String(180), nullable=False)
    persona_id: Mapped[Optional[str]] = mapped_column(ForeignKey("personas.id", ondelete="SET NULL"), nullable=True)
    offer_id: Mapped[Optional[str]] = mapped_column(ForeignKey("offers.id", ondelete="SET NULL"), nullable=True)
    attribution_code: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    stage: Mapped[str] = mapped_column(String(48), nullable=False, default="lead")
    lead_score: Mapped[int] = mapped_column(Integer, nullable=False, default=50)
    consent_granted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    location_city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    location_pincode: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    mentor_skills_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    matched_mentor_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class FieldTask(Base):
    """Step 9: Field team task lifecycle with overdue escalation."""

    __tablename__ = "field_tasks"
    __table_args__ = (
        Index("ix_field_tasks_workspace_status", "workspace_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("ftk"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    crm_record_id: Mapped[Optional[str]] = mapped_column(ForeignKey("crm_records.id", ondelete="SET NULL"), nullable=True)
    assigned_to: Mapped[str] = mapped_column(String(120), nullable=False, default="field-team")
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="created")
    due_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    escalated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    outcome: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class SalesProHandoff(Base):
    """Step 10: B2B lead/account handoff to Sales Pro using the Appendix export schema."""

    __tablename__ = "sales_pro_handoffs"
    __table_args__ = (
        UniqueConstraint("user_id", "idempotency_key", name="uq_sales_pro_user_idem"),
        Index("ix_sales_pro_workspace_status", "workspace_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("sph"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    crm_record_id: Mapped[str] = mapped_column(ForeignKey("crm_records.id", ondelete="CASCADE"), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    delivery_mode: Mapped[str] = mapped_column(String(24), nullable=False, default="realtime")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="sent")
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class LifecycleEntity(Base):
    """Step 11: Generic 3-template lifecycle engine (gurukul_batch, startup_venture, product_stock)."""

    __tablename__ = "lifecycle_entities"
    __table_args__ = (
        Index("ix_lifecycle_workspace_tpl", "workspace_id", "template_type"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("lce"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    offer_id: Mapped[Optional[str]] = mapped_column(ForeignKey("offers.id", ondelete="SET NULL"), nullable=True)
    template_type: Mapped[str] = mapped_column(String(32), nullable=False)  # gurukul_batch|startup_venture|product_stock
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    stage: Mapped[str] = mapped_column(String(48), nullable=False, default="draft")
    capacity_limit: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    current_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    low_threshold: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    ads_paused: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    milestones_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class D2COrder(Base):
    """Step 10: Self-serve D2C order with idempotent payment and stock deduction."""

    __tablename__ = "d2c_orders"
    __table_args__ = (
        UniqueConstraint("user_id", "idempotency_key", name="uq_d2c_orders_user_idem"),
        Index("ix_d2c_orders_workspace_status", "workspace_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("ord"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    crm_record_id: Mapped[Optional[str]] = mapped_column(ForeignKey("crm_records.id", ondelete="SET NULL"), nullable=True)
    lifecycle_entity_id: Mapped[Optional[str]] = mapped_column(ForeignKey("lifecycle_entities.id", ondelete="SET NULL"), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    amount_inr: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="paid")
    stock_deducted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    paid_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class GoalCampaignRule(Base):
    """Step 7: Goal-based automation rule that auto-stops promos once a user converts."""

    __tablename__ = "goal_campaign_rules"
    __table_args__ = (Index("ix_goal_rules_workspace", "workspace_id"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("gcr"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    campaign_id: Mapped[Optional[str]] = mapped_column(ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True)
    goal_event: Mapped[str] = mapped_column(String(48), nullable=False, default="purchase")
    stopped_contacts_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class ChatbotConversation(Base):
    """Step 8: AI Chatbot, <85% confidence human handoff, and Store Locator logs."""

    __tablename__ = "chatbot_conversations"
    __table_args__ = (Index("ix_chatbot_workspace", "workspace_id"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("bot"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    crm_record_id: Mapped[Optional[str]] = mapped_column(ForeignKey("crm_records.id", ondelete="SET NULL"), nullable=True)
    channel: Mapped[str] = mapped_column(String(32), nullable=False, default="whatsapp")
    message_text: Mapped[str] = mapped_column(Text, nullable=False)
    detected_intent: Mapped[str] = mapped_column(String(64), nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.9)
    reply_text: Mapped[str] = mapped_column(Text, nullable=False)
    handoff_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    handoff_reason: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    store_results_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    model_used: Mapped[str] = mapped_column(String(64), nullable=False, default="gemini-2.5-flash")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class CostBudgetPolicy(Base):
    """Engineering Standard #8: Monthly API/LLM budget with 80% soft alert and 100% auto-fallback."""

    __tablename__ = "cost_budget_policies"
    __table_args__ = (Index("ix_cost_budget_workspace", "workspace_id"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("cbp"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    monthly_budget_inr: Mapped[float] = mapped_column(Float, nullable=False, default=5000.0)
    spent_inr: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    soft_threshold_pct: Mapped[int] = mapped_column(Integer, nullable=False, default=80)
    primary_model: Mapped[str] = mapped_column(String(64), nullable=False, default="gemini-2.5-flash")
    fallback_model: Mapped[str] = mapped_column(String(64), nullable=False, default="gemini-2.5-flash-lite")
    soft_alert_triggered: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    hard_limit_fallback_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class ABExperiment(Base):
    """Step 12: A/B testing with statistical significance calculation."""

    __tablename__ = "ab_experiments"
    __table_args__ = (Index("ix_ab_exp_workspace", "workspace_id"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: _id("abx"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[Optional[str]] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    campaign_id: Mapped[Optional[str]] = mapped_column(ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    variant_a_views: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    variant_a_conversions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    variant_b_views: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    variant_b_conversions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    winner: Mapped[str] = mapped_column(String(24), nullable=False, default="inconclusive")
    p_value: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    is_significant: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
