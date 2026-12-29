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
    unique_selling_propositions: list[str] = Field(default_factory=list, max_length=25)
    brand_guidelines: str = Field(default="", max_length=4000)
    positioning: str = Field(default="", max_length=2000)
    customer_personas: list[str] = Field(default_factory=list, max_length=20)
    marketing_objectives: list[str] = Field(default_factory=list, max_length=20)
    geographic_market: str = Field(default="", max_length=240)
    content_preferences: dict = Field(default_factory=dict)
    automation_level: int = Field(default=2, ge=1, le=4)
    automation_policy: dict = Field(default_factory=dict)


class BrandCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    slug: Optional[str] = Field(default=None, max_length=80)
    description: str = Field(default="", max_length=500)
    approval_required: bool = True
    timezone: str = Field(default="Asia/Kolkata", max_length=64)
    publishing_preferences: dict = Field(default_factory=dict)
    preferred_categories: list[str] = Field(default_factory=list, max_length=20)
    profile: Optional[BrandProfileIn] = None


class BrandPatchIn(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    description: Optional[str] = Field(default=None, max_length=500)
    approval_required: Optional[bool] = None
    timezone: Optional[str] = Field(default=None, max_length=64)
    publishing_preferences: Optional[dict] = None
    preferred_categories: Optional[list[str]] = None
    profile: Optional[BrandProfileIn] = None


class BrandTemplateIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    category: str = Field(default="campaign_creative", max_length=48)
    content_type: Literal["image", "reel", "carousel", "story", "short_form_video", "text"] = "image"
    platform: str = Field(default="instagram", max_length=32)
    caption_template: str = Field(default="", max_length=2200)
    hashtags: list[str] = Field(default_factory=list, max_length=30)
    visual_direction: str = Field(default="", max_length=1000)
    dimensions: str = Field(default="1080x1350", max_length=32)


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
    content_type: Literal["image", "reel", "carousel", "story", "short_form_video", "text"] = "image"
    category: str = Field(default="campaign_creative", max_length=48)
    template_id: Optional[str] = Field(default=None, max_length=64)
    intended_account_ids: list[str] = Field(default_factory=list, max_length=20)
    reviewer_user_id: Optional[str] = Field(default=None, max_length=64)
    caption: str = Field(default="", max_length=5000)
    hashtags: list[str] = Field(default_factory=list)
    alt_text: Optional[str] = Field(default=None, max_length=1000)
    language: str = Field(default="en", max_length=32)
    creative_brief: Optional[dict] = None
    intelligence_meta: Optional[dict] = None


class ContentPatchIn(BaseModel):
    content_type: Optional[Literal["image", "reel", "carousel", "story", "short_form_video", "text"]] = None
    category: Optional[str] = Field(default=None, max_length=48)
    template_id: Optional[str] = Field(default=None, max_length=64)
    intended_account_ids: Optional[list[str]] = None
    reviewer_user_id: Optional[str] = Field(default=None, max_length=64)
    caption: Optional[str] = Field(default=None, max_length=5000)
    hashtags: Optional[list[str]] = None
    alt_text: Optional[str] = Field(default=None, max_length=1000)
    media_asset_id: Optional[str] = Field(default=None, max_length=64)
    carousel_asset_ids: Optional[list[str]] = None
    cover_asset_id: Optional[str] = Field(default=None, max_length=64)
    creative_brief: Optional[dict] = None
    intelligence_meta: Optional[dict] = None


class ContentAssignReviewerIn(BaseModel):
    reviewer_user_id: str = Field(min_length=2, max_length=64)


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


class BulkScheduleItemIn(BaseModel):
    content_id: str = Field(min_length=3, max_length=64)
    account_ids: list[str] = Field(min_length=1)
    scheduled_at: datetime
    timezone: str = Field(default="Asia/Kolkata", max_length=64)


class BulkScheduleIn(BaseModel):
    items: list[BulkScheduleItemIn] = Field(min_length=1, max_length=50)


class ImageTransformIn(BaseModel):
    media_asset_id: str = Field(min_length=3, max_length=64)
    preset: Literal[
        "instagram_square",
        "instagram_portrait",
        "instagram_story",
        "facebook_feed",
        "linkedin_post",
        "youtube_thumbnail",
    ] = "instagram_portrait"
    brand_id: Optional[str] = Field(default=None, max_length=64)
    headline_overlay: Optional[str] = Field(default=None, max_length=120)


class ThumbnailGenerateIn(BaseModel):
    media_asset_id: Optional[str] = Field(default=None, max_length=64)
    title: str = Field(default="Featured Release", min_length=1, max_length=120)
    subtitle: str = Field(default="", max_length=160)
    brand_id: Optional[str] = Field(default=None, max_length=64)
    accent_hex: str = Field(default="#FF793D", max_length=16)


class CarouselSlidesGenerateIn(BaseModel):
    brand_id: Optional[str] = Field(default=None, max_length=64)
    title: str = Field(min_length=2, max_length=140)
    slides: list[str] = Field(min_length=2, max_length=10)
    preset: Literal["instagram_portrait", "instagram_square", "linkedin_post"] = "instagram_portrait"
    accent_hex: str = Field(default="#FF793D", max_length=16)


class ImageGenerateIn(BaseModel):
    prompt: str = Field(min_length=3, max_length=1000)
    preset: Literal[
        "instagram_square",
        "instagram_portrait",
        "instagram_story",
        "facebook_feed",
        "linkedin_post",
        "youtube_thumbnail",
    ] = "instagram_portrait"
    style: Literal["photorealistic", "editorial", "minimal_product", "illustration", "cinematic"] = "editorial"
    brand_id: Optional[str] = Field(default=None, max_length=64)
    provider: Literal["auto", "gemini", "pollinations"] = "auto"


class ImageToReelIn(BaseModel):
    media_asset_id: str = Field(min_length=3, max_length=64)
    hook_text: str = Field(default="", max_length=140)
    cta_text: str = Field(default="", max_length=100)
    duration_seconds: int = Field(default=6, ge=3, le=30)
    motion: Literal["zoom_in", "zoom_out", "pan_up", "static"] = "zoom_in"
    brand_id: Optional[str] = Field(default=None, max_length=64)
    accent_hex: str = Field(default="#FF793D", max_length=16)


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
    horizon: Literal["monthly", "weekly", "quarterly", "seasonal", "campaign"] = "monthly"
    objective: Optional[str] = Field(default=None, max_length=64)
    focus_topic: Optional[str] = Field(default=None, max_length=300)
    start_date: Optional[str] = Field(default=None, max_length=32)
    count: Optional[int] = Field(default=None, ge=3, le=30)
    platforms: list[str] = Field(default_factory=list, max_length=8)
    sync_to_plan: bool = False


class ContentPlanGenerateIn(BaseModel):
    brand_id: str = Field(min_length=1, max_length=120)
    campaign_id: Optional[str] = Field(default=None, max_length=80)
    strategy_id: Optional[str] = Field(default=None, max_length=64)
    horizon: Literal["daily", "weekly", "monthly"] = "weekly"
    start_date: Optional[str] = Field(default=None, max_length=32)
    platforms: list[str] = Field(default_factory=lambda: ["instagram"], max_length=8)
    objective: Optional[str] = Field(default=None, max_length=64)
    count: Optional[int] = Field(default=None, ge=1, le=30)


class EditorialPlanPatchIn(BaseModel):
    slots: list[dict] = Field(default_factory=list, max_length=60)


class CompetitorBenchmarkIn(BaseModel):
    brand_id: str = Field(min_length=1, max_length=120)
    competitor_name: str = Field(min_length=1, max_length=160)
    platform: str = Field(default="instagram", max_length=32)
    handle: str = Field(default="", max_length=120)
    follower_count: Optional[int] = Field(default=None, ge=0)
    posting_frequency_per_week: Optional[float] = Field(default=None, ge=0, le=100)
    avg_engagement_rate: Optional[float] = Field(default=None, ge=0, le=100)
    content_themes: list[str] = Field(default_factory=list, max_length=20)
    top_formats: list[str] = Field(default_factory=list, max_length=10)
    trending_hashtags: list[str] = Field(default_factory=list, max_length=25)
    notes: str = Field(default="", max_length=2000)


class AssistantQueryIn(BaseModel):
    prompt: str = Field(min_length=2, max_length=2000)
    brand_id: Optional[str] = Field(default=None, max_length=120)
    campaign_id: Optional[str] = Field(default=None, max_length=80)
    execute_action: bool = True


class AutomationPolicyUpdateIn(BaseModel):
    automation_level: int = Field(ge=1, le=4)
    min_quality_score: int = Field(default=70, ge=0, le=100)
    allowed_platforms: list[str] = Field(default_factory=lambda: ["instagram", "facebook", "linkedin", "youtube"])
    daily_post_cap: int = Field(default=3, ge=1, le=20)
    require_human_strategy_approval: bool = True


class AutomationRunIn(BaseModel):
    brand_id: str = Field(min_length=1, max_length=120)
    account_ids: list[str] = Field(default_factory=list, max_length=20)
    start_at: Optional[datetime] = None


class RecommendationActionIn(BaseModel):
    action: Literal["apply", "dismiss"] = "apply"
    note: Optional[str] = Field(default=None, max_length=500)


class CreativeBriefGenerateIn(BaseModel):
    brand_id: str = Field(min_length=1, max_length=120)
    campaign_id: Optional[str] = Field(default=None, max_length=80)
    format_type: Literal["reel", "image", "carousel", "story", "short_form_video", "text"] = "reel"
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
    content_type: Literal["image", "reel", "carousel", "story", "short_form_video", "text"] = "image"
    caption: Optional[str] = Field(default=None, max_length=5000)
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
    decision: Literal["approved", "rejected", "changes_requested"]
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
