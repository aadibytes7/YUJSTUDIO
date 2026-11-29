"""Pydantic v2 API request and response schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class PasswordIn(BaseModel):
    password: str = Field(min_length=1, max_length=400)


class RegisterIn(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=12, max_length=400)
    full_name: str = Field(min_length=1, max_length=120)
    timezone: str = Field(default="Asia/Kolkata", max_length=64)


class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=400)


class BrandProfileIn(BaseModel):
    identity_summary: str = Field(default="", max_length=2000)
    target_audience: str = Field(default="", max_length=2000)
    industry: str = Field(default="", max_length=120)
    brand_voice: str = Field(default="", max_length=240)
    tone_guidelines: str = Field(default="", max_length=1500)
    content_pillars: list[str] = Field(default_factory=list, max_length=20)
    products_services: list[str] = Field(default_factory=list, max_length=30)
    competitors: list[str] = Field(default_factory=list, max_length=20)
    visual_identity: str = Field(default="", max_length=2000)
    brand_colors: list[str] = Field(default_factory=list, max_length=12)
    logo_asset_id: Optional[str] = Field(default=None, max_length=64)
    logo_url: Optional[str] = Field(default=None, max_length=1000)
    content_restrictions: str = Field(default="", max_length=2000)
    preferred_language: str = Field(default="en", max_length=32)


class BrandCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    slug: Optional[str] = Field(default=None, max_length=80)
    description: str = Field(default="", max_length=500)
    approval_required: bool = True
    timezone: str = Field(default="Asia/Kolkata", max_length=64)
    profile: Optional[BrandProfileIn] = None


class BrandAssignAccountIn(BaseModel):
    brand_id: str = Field(min_length=3, max_length=64)


class OAuthStartIn(BaseModel):
    brand_id: Optional[str] = Field(default=None, max_length=64)
    include_comments_scope: bool = False


class MediaUploadUrlIn(BaseModel):
    brand_id: Optional[str] = Field(default=None, max_length=64)
    filename: str = Field(min_length=1, max_length=255)
    mime_type: str = Field(min_length=3, max_length=64)
    size_bytes: int = Field(gt=0)


class MediaFinalizeIn(BaseModel):
    asset_id: str = Field(min_length=3, max_length=64)
    duration_seconds: Optional[float] = Field(default=None, ge=0)
    width: Optional[int] = Field(default=None, ge=1)
    height: Optional[int] = Field(default=None, ge=1)


class CampaignCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    objective: str = Field(default="awareness", max_length=64)
    brands: list[str] = Field(default_factory=list)
    brand_id: Optional[str] = Field(default=None, max_length=64)


class CampaignTransitionIn(BaseModel):
    status: Literal["draft", "active", "paused", "completed", "archived"]


class ContentCreateIn(BaseModel):
    brand_id: Optional[str] = Field(default=None, max_length=64)
    brand: Optional[str] = Field(default=None, max_length=120)
    campaign_id: Optional[str] = Field(default=None, max_length=80)
    media_id: Optional[str] = Field(default=None, max_length=64)
    media_asset_id: Optional[str] = Field(default=None, max_length=64)
    carousel_asset_ids: list[str] = Field(default_factory=list)
    cover_asset_id: Optional[str] = Field(default=None, max_length=64)
    content_type: Literal["image", "reel", "carousel", "story"] = "image"
    caption: str = Field(default="", max_length=2200)
    hashtags: list[str] = Field(default_factory=list)
    alt_text: Optional[str] = Field(default=None, max_length=1000)
    language: str = Field(default="en", max_length=32)
    creative_brief: Optional[dict] = None
    intelligence_meta: Optional[dict] = None


class ContentPatchIn(BaseModel):
    caption: Optional[str] = Field(default=None, max_length=2200)
    hashtags: Optional[list[str]] = None
    alt_text: Optional[str] = Field(default=None, max_length=1000)
    media_asset_id: Optional[str] = Field(default=None, max_length=64)
    carousel_asset_ids: Optional[list[str]] = None
    cover_asset_id: Optional[str] = Field(default=None, max_length=64)
    creative_brief: Optional[dict] = None
    intelligence_meta: Optional[dict] = None


class ApprovalDecisionIn(BaseModel):
    comment: Optional[str] = Field(default=None, max_length=1000)
    approver: Optional[str] = Field(default=None, max_length=120)


class PublishNowIn(BaseModel):
    content_id: str = Field(min_length=3, max_length=64)
    account_ids: list[str] = Field(min_length=1)
    idempotency_key: Optional[str] = Field(default=None, max_length=128)


class ScheduleIn(BaseModel):
    account_ids: list[str] = Field(default_factory=list)
    scheduled_at: Optional[datetime] = None
    timezone: str = Field(default="Asia/Kolkata", max_length=64)
    idempotency_key: Optional[str] = Field(default=None, max_length=128)


class RescheduleIn(BaseModel):
    scheduled_at: datetime
    timezone: Optional[str] = Field(default=None, max_length=64)


class CaptionSuggestIn(BaseModel):
    topic: str = Field(default="", max_length=300)
    brand: str = Field(default="", max_length=120)
    brand_id: Optional[str] = Field(default=None, max_length=64)
    tone: str = Field(default="educational", max_length=64)
    content_type: str = Field(default="image", max_length=32)
    styles: list[str] = Field(default_factory=list, max_length=10)
    language: Optional[str] = Field(default=None, max_length=32)
    objective: Optional[str] = Field(default=None, max_length=64)
    verified_facts: list[str] = Field(default_factory=list, max_length=10)


class StrategyGenerateIn(BaseModel):
    brand_id: str = Field(min_length=1, max_length=120)
    campaign_id: Optional[str] = Field(default=None, max_length=80)
    horizon: Literal["monthly", "weekly"] = "monthly"
    objective: Optional[str] = Field(default=None, max_length=64)
    focus_topic: Optional[str] = Field(default=None, max_length=300)
    start_date: Optional[str] = Field(default=None, max_length=32)
    count: Optional[int] = Field(default=None, ge=3, le=20)
    sync_to_plan: bool = False


class CreativeBriefGenerateIn(BaseModel):
    brand_id: str = Field(min_length=1, max_length=120)
    campaign_id: Optional[str] = Field(default=None, max_length=80)
    format_type: Literal["reel", "image", "carousel", "story"] = "reel"
    topic: str = Field(min_length=2, max_length=300)
    caption_style: str = Field(default="educational", max_length=32)
    language: Optional[str] = Field(default=None, max_length=32)
    marketing_objective: Optional[str] = Field(default=None, max_length=180)
    content_pillar: Optional[str] = Field(default=None, max_length=120)
    verified_facts: list[str] = Field(default_factory=list, max_length=10)
    save_as_draft: bool = False
    media_asset_id: Optional[str] = Field(default=None, max_length=64)
    carousel_asset_ids: list[str] = Field(default_factory=list, max_length=10)
    cover_asset_id: Optional[str] = Field(default=None, max_length=64)


class ContentQualityScoreIn(BaseModel):
    content_id: Optional[str] = Field(default=None, max_length=64)
    brand_id: Optional[str] = Field(default=None, max_length=120)
    content_type: Literal["image", "reel", "carousel", "story"] = "image"
    caption: Optional[str] = Field(default=None, max_length=2200)
    hashtags: Optional[list[str]] = None
    creative_brief: Optional[dict] = None
    verified_facts: list[str] = Field(default_factory=list, max_length=10)


class WorkspaceCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    kind: Literal["standard", "agency", "client"] = "standard"
    client_name: Optional[str] = Field(default=None, max_length=160)


class WorkspaceInviteIn(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    role: Literal["OWNER", "ADMIN", "EDITOR", "APPROVER", "VIEWER"] = "EDITOR"
    allowed_brand_ids: list[str] = Field(default_factory=list, max_length=50)


class WorkspaceInviteAcceptIn(BaseModel):
    invite_token: str = Field(min_length=8, max_length=256)


class BrandPermissionEntryIn(BaseModel):
    brand_id: str = Field(min_length=3, max_length=64)
    can_view: bool = True
    can_edit: bool = False
    can_approve: bool = False
    can_publish: bool = False


class WorkspaceMemberUpdateIn(BaseModel):
    role: Optional[Literal["OWNER", "ADMIN", "EDITOR", "APPROVER", "VIEWER"]] = None
    brand_access_mode: Optional[Literal["all", "restricted"]] = None
    brand_permissions: Optional[list[BrandPermissionEntryIn]] = None


class CheckoutSessionIn(BaseModel):
    target_tier: Literal["PRO", "AGENCY", "ENTERPRISE"]
    success_url: str = Field(min_length=5, max_length=500)
    cancel_url: str = Field(min_length=5, max_length=500)


class ReviewLinkCreateIn(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    brand_id: Optional[str] = Field(default=None, max_length=64)
    content_ids: list[str] = Field(default_factory=list, max_length=50)
    allow_decision: bool = True
    expires_hours: int = Field(default=168, ge=1, le=720)


class PublicReviewDecisionIn(BaseModel):
    content_id: str = Field(min_length=3, max_length=64)
    decision: Literal["approved", "rejected"]
    comment: Optional[str] = Field(default=None, max_length=1000)
    reviewer_name: str = Field(default="Client Reviewer", max_length=80)


class NotificationPreferencesIn(BaseModel):
    in_app_enabled: Optional[bool] = None
    email_enabled: Optional[bool] = None
    email_address: Optional[str] = Field(default=None, max_length=255)
    events: Optional[dict[str, dict[str, bool] | bool]] = None


class PrivacySettingsIn(BaseModel):
    retention_days: int = Field(default=365, ge=30, le=3650)
    allow_client_review_links: bool = True
    redact_emails_in_exports: bool = False


class AccountDeleteIn(BaseModel):
    password: Optional[str] = Field(default=None, max_length=400)
    confirm_phrase: Optional[str] = Field(default=None, max_length=32)
