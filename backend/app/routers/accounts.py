"""Brand, Brand Intelligence Profile, and connected Instagram account endpoints."""
from __future__ import annotations

import re
from urllib.parse import urlsplit
from fastapi import APIRouter, HTTPException, Request

from app.models.entities import AuditLog, Brand, BrandProfile, BrandTemplate, InstagramAccount, MediaAsset
from app.repositories.base import assert_owned_fk, get_owned, list_owned, resolve_owned_brand_id
from app.schemas.api import BrandAssignAccountIn, BrandCreateIn, BrandPatchIn, BrandProfileIn, BrandTemplateIn
from app.security.auth import AuthService
from app.services.social_platforms import PLATFORM_SPECS

router = APIRouter(prefix="/api/v1", tags=["accounts"])

HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")


def _serialize_account(acc: InstagramAccount) -> dict:
    # NEVER return encrypted_access_token, encrypted_refresh_token, or decrypted secrets to clients
    plat = (acc.platform or "instagram").lower()
    spec = PLATFORM_SPECS.get(plat, PLATFORM_SPECS["instagram"])
    handle = f"@{acc.username}" if plat == "instagram" else (acc.display_name or acc.username)
    return {
        "id": acc.id,
        "brand": acc.brand_id or "default",
        "brand_id": acc.brand_id,
        "platform": plat,
        "ig_user_id": acc.ig_user_id,
        "external_account_id": acc.ig_user_id,
        "username": acc.username,
        "name": handle,
        "label": f"{handle} · {spec['label']} ({acc.account_type})",
        "display_name": acc.display_name,
        "account_type": acc.account_type,
        "profile_picture_url": acc.profile_picture_url,
        "eligible": acc.eligible,
        "ready": bool(acc.eligible and acc.status == "connected"),
        "status": acc.status,
        "health_status": acc.health_status or ("healthy" if acc.status == "connected" else acc.status),
        "last_health_check_at": acc.last_health_check_at.isoformat() if acc.last_health_check_at else None,
        "supported_content_types": list(spec["supported_content_types"]),
        "scopes": acc.scopes or [],
        "token_expires_at": acc.token_expires_at.isoformat() if acc.token_expires_at else None,
        "last_refreshed_at": acc.last_refreshed_at.isoformat() if acc.last_refreshed_at else None,
        "last_error": acc.last_error,
    }


def _clean_list(items: list[str] | None, *, max_items: int = 25) -> list[str]:
    seen: set[str] = set()
    cleaned: list[str] = []
    for raw in items or []:
        val = str(raw).strip()
        if not val or val.lower() in seen:
            continue
        seen.add(val.lower())
        cleaned.append(val[:160])
        if len(cleaned) >= max_items:
            break
    return cleaned


def _clean_colors(items: list[str] | None) -> list[str]:
    out: list[str] = []
    for raw in items or []:
        c = str(raw).strip()
        if HEX_COLOR_RE.fullmatch(c):
            out.append(c.upper())
        if len(out) >= 12:
            break
    return out


def _safe_logo_url(raw: str | None) -> str | None:
    if not raw:
        return None
    val = raw.strip()
    if not val:
        return None
    if val.startswith("/uploads/") or val.startswith("assets/"):
        return val
    parts = urlsplit(val)
    if parts.scheme in ("https", "http") and parts.netloc:
        return val
    raise HTTPException(400, "Logo URL must use http(s) or a valid uploaded asset path")


def serialize_profile(p: BrandProfile | None) -> dict:
    if not p:
        return {
            "configured": False,
            "identity_summary": "",
            "target_audience": "",
            "industry": "",
            "brand_voice": "",
            "tone_guidelines": "",
            "content_pillars": [],
            "products_services": [],
            "competitors": [],
            "visual_identity": "",
            "brand_colors": [],
            "logo_asset_id": None,
            "logo_url": None,
            "content_restrictions": "",
            "preferred_language": "en",
            "unique_selling_propositions": [],
            "brand_guidelines": "",
            "positioning": "",
            "customer_personas": [],
            "marketing_objectives": [],
            "geographic_market": "",
            "content_preferences": {},
            "automation_level": 2,
            "automation_policy": {"min_quality_score": 0, "allowed_platforms": ["instagram", "facebook", "linkedin", "youtube"], "daily_post_cap": 3, "require_human_strategy_approval": True},
            "updated_at": None,
        }
    configured = any([
        p.identity_summary,
        p.target_audience,
        p.industry,
        p.brand_voice,
        p.tone_guidelines,
        p.content_pillars_json,
        p.products_services_json,
        p.visual_identity,
        p.brand_colors_json,
        p.content_restrictions,
        p.unique_selling_propositions_json,
        p.brand_guidelines,
    ])
    return {
        "id": p.id,
        "configured": configured,
        "identity_summary": p.identity_summary,
        "target_audience": p.target_audience,
        "industry": p.industry,
        "brand_voice": p.brand_voice,
        "tone_guidelines": p.tone_guidelines,
        "content_pillars": p.content_pillars_json or [],
        "products_services": p.products_services_json or [],
        "competitors": p.competitors_json or [],
        "visual_identity": p.visual_identity,
        "brand_colors": p.brand_colors_json or [],
        "logo_asset_id": p.logo_asset_id,
        "logo_url": p.logo_url,
        "content_restrictions": p.content_restrictions,
        "preferred_language": p.preferred_language or "en",
        "unique_selling_propositions": p.unique_selling_propositions_json or [],
        "brand_guidelines": p.brand_guidelines or "",
        "positioning": p.positioning or "",
        "customer_personas": p.customer_personas_json or [],
        "marketing_objectives": p.marketing_objectives_json or [],
        "geographic_market": p.geographic_market or "",
        "content_preferences": p.content_preferences_json or {},
        "automation_level": p.automation_level if p.automation_level is not None else 2,
        "automation_policy": p.automation_policy_json or {"min_quality_score": 0, "allowed_platforms": ["instagram", "facebook", "linkedin", "youtube"], "daily_post_cap": 3, "require_human_strategy_approval": True},
        "updated_at": p.updated_at.isoformat() if p.updated_at else None,
    }


def _upsert_profile_fields(db, user_id: str, brand: Brand, payload: BrandProfileIn, workspace_id: str | None = None) -> BrandProfile:
    logo_asset_id = assert_owned_fk(db, MediaAsset, payload.logo_asset_id, user_id, "Logo asset", workspace_id=workspace_id)
    logo_url = _safe_logo_url(payload.logo_url)
    if logo_asset_id and not logo_url:
        asset = get_owned(db, MediaAsset, logo_asset_id, user_id, workspace_id=workspace_id)
        if asset and asset.public_url:
            logo_url = asset.public_url

    prof = (
        db.query(BrandProfile)
        .filter(BrandProfile.brand_id == brand.id)
        .first()
    )
    if not prof:
        prof = BrandProfile(user_id=user_id, workspace_id=brand.workspace_id or workspace_id, brand_id=brand.id)
        db.add(prof)

    prof.identity_summary = payload.identity_summary.strip()
    prof.target_audience = payload.target_audience.strip()
    prof.industry = payload.industry.strip()
    prof.brand_voice = payload.brand_voice.strip()
    prof.tone_guidelines = payload.tone_guidelines.strip()
    prof.content_pillars_json = _clean_list(payload.content_pillars, max_items=20)
    prof.products_services_json = _clean_list(payload.products_services, max_items=30)
    prof.competitors_json = _clean_list(payload.competitors, max_items=20)
    prof.visual_identity = payload.visual_identity.strip()
    prof.brand_colors_json = _clean_colors(payload.brand_colors)
    prof.logo_asset_id = logo_asset_id
    prof.logo_url = logo_url
    prof.content_restrictions = payload.content_restrictions.strip()
    prof.preferred_language = (payload.preferred_language or "en").strip().lower()[:32]
    prof.unique_selling_propositions_json = _clean_list(payload.unique_selling_propositions, max_items=25)
    prof.brand_guidelines = payload.brand_guidelines.strip()
    prof.positioning = payload.positioning.strip()
    prof.customer_personas_json = _clean_list(payload.customer_personas, max_items=20)
    prof.marketing_objectives_json = _clean_list(payload.marketing_objectives, max_items=20)
    prof.geographic_market = payload.geographic_market.strip()[:240]
    prof.content_preferences_json = payload.content_preferences or {}
    if payload.automation_level is not None:
        prof.automation_level = payload.automation_level
    if payload.automation_policy:
        prof.automation_policy_json = payload.automation_policy
    db.flush()
    return prof


def _serialize_template(t: BrandTemplate) -> dict:
    return {
        "id": t.id,
        "brand_id": t.brand_id,
        "name": t.name,
        "category": t.category,
        "content_type": t.content_type,
        "platform": t.platform,
        "caption_template": t.caption_template,
        "hashtags": t.hashtags_json or [],
        "visual_direction": t.visual_direction,
        "dimensions": t.dimensions,
        "created_at": t.created_at.isoformat() if t.created_at else None,
    }


def _serialize_brand(b: Brand, profile: BrandProfile | None = None, templates: list[BrandTemplate] | None = None) -> dict:
    out = {
        "id": b.id,
        "slug": b.slug,
        "name": b.name,
        "description": b.description,
        "approval_required": b.approval_required,
        "timezone": b.timezone,
        "publishing_preferences": b.publishing_preferences_json or {},
        "preferred_categories": b.preferred_categories_json or [],
        "created_at": b.created_at.isoformat() if b.created_at else None,
        "profile": serialize_profile(profile),
    }
    if templates is not None:
        out["templates"] = [_serialize_template(t) for t in templates]
    return out


@router.get("/brands")
async def list_brands(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        brands = list_owned(
            db,
            Brand,
            ctx.user_id,
            workspace_id=ctx.workspace_id,
            allowed_brand_ids=ctx.allowed_brand_ids,
            brand_access_mode=ctx.brand_access_mode,
        )
        brand_ids = [b.id for b in brands]
        profiles = (
            db.query(BrandProfile).filter(BrandProfile.brand_id.in_(brand_ids)).all()
            if brand_ids
            else []
        )
        by_brand = {p.brand_id: p for p in profiles}
        return [_serialize_brand(b, by_brand.get(b.id)) for b in brands]


@router.post("/brands", status_code=201)
async def create_brand(request: Request, payload: BrandCreateIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    request.app.state.billing.check_quota(ctx.workspace_id, metric="brands", increment=1)
    raw_slug = payload.slug or re.sub(r"[^a-z0-9]+", "-", payload.name.lower()).strip("-")
    slug = raw_slug[:80] or "brand"
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        if ctx.workspace_id:
            existing_wks = db.query(Brand).filter(Brand.workspace_id == ctx.workspace_id, Brand.slug == slug).first()
            if existing_wks:
                raise HTTPException(409, f"Brand slug '{slug}' already exists")
            existing_user = db.query(Brand).filter(Brand.user_id == ctx.user_id, Brand.slug == slug).first()
            if existing_user:
                slug = f"{slug[:68]}-{ctx.workspace_id[-6:]}"
        else:
            existing = db.query(Brand).filter(Brand.user_id == ctx.user_id, Brand.slug == slug).first()
            if existing:
                raise HTTPException(409, f"Brand slug '{slug}' already exists")
        brand = Brand(
            user_id=ctx.user_id,
            workspace_id=ctx.workspace_id,
            slug=slug,
            name=payload.name.strip(),
            description=payload.description.strip(),
            approval_required=payload.approval_required,
            timezone=payload.timezone,
            publishing_preferences_json=payload.publishing_preferences or {},
            preferred_categories_json=_clean_list(payload.preferred_categories, max_items=20),
        )
        db.add(brand)
        db.flush()
        profile = None
        if payload.profile is not None:
            profile = _upsert_profile_fields(db, ctx.user_id, brand, payload.profile, workspace_id=ctx.workspace_id)
        db.add(
            AuditLog(
                user_id=ctx.user_id,
                workspace_id=ctx.workspace_id,
                action="brand_created",
                resource_type="brand",
                resource_id=brand.id,
                metadata_json={"slug": brand.slug, "name": brand.name},
            )
        )
        db.flush()
        return _serialize_brand(brand, profile)


@router.patch("/brands/{brand_id}")
async def update_brand(request: Request, brand_id: str, payload: BrandPatchIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        resolved_id = resolve_owned_brand_id(db, ctx.user_id, brand_id, workspace_id=ctx.workspace_id)
        brand = get_owned(db, Brand, resolved_id, ctx.user_id, workspace_id=ctx.workspace_id) if resolved_id else None
        if not brand:
            raise HTTPException(404, "Brand not found")
        AuthService.assert_brand_permission(db, ctx, brand.id, "edit")
        if payload.name is not None:
            brand.name = payload.name.strip()
        if payload.description is not None:
            brand.description = payload.description.strip()
        if payload.approval_required is not None:
            brand.approval_required = payload.approval_required
        if payload.timezone is not None:
            brand.timezone = payload.timezone.strip()
        if payload.publishing_preferences is not None:
            brand.publishing_preferences_json = payload.publishing_preferences
        if payload.preferred_categories is not None:
            brand.preferred_categories_json = _clean_list(payload.preferred_categories, max_items=20)
        profile = db.query(BrandProfile).filter(BrandProfile.brand_id == brand.id).first()
        if payload.profile is not None:
            profile = _upsert_profile_fields(db, ctx.user_id, brand, payload.profile, workspace_id=ctx.workspace_id)
        db.add(
            AuditLog(
                user_id=ctx.user_id,
                workspace_id=ctx.workspace_id,
                action="brand_updated",
                resource_type="brand",
                resource_id=brand.id,
                metadata_json={"approval_required": brand.approval_required},
            )
        )
        db.flush()
        templates = db.query(BrandTemplate).filter(BrandTemplate.brand_id == brand.id).all()
        return _serialize_brand(brand, profile, templates)


@router.get("/brands/{brand_id}/templates")
async def list_brand_templates(request: Request, brand_id: str):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        resolved_id = resolve_owned_brand_id(db, ctx.user_id, brand_id, workspace_id=ctx.workspace_id)
        brand = get_owned(db, Brand, resolved_id, ctx.user_id, workspace_id=ctx.workspace_id) if resolved_id else None
        if not brand:
            raise HTTPException(404, "Brand not found")
        AuthService.assert_brand_permission(db, ctx, brand.id, "view")
        rows = db.query(BrandTemplate).filter(BrandTemplate.brand_id == brand.id).order_by(BrandTemplate.created_at.desc()).all()
        return [_serialize_template(t) for t in rows]


@router.post("/brands/{brand_id}/templates", status_code=201)
async def create_brand_template(request: Request, brand_id: str, payload: BrandTemplateIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        resolved_id = resolve_owned_brand_id(db, ctx.user_id, brand_id, workspace_id=ctx.workspace_id)
        brand = get_owned(db, Brand, resolved_id, ctx.user_id, workspace_id=ctx.workspace_id) if resolved_id else None
        if not brand:
            raise HTTPException(404, "Brand not found")
        AuthService.assert_brand_permission(db, ctx, brand.id, "edit")
        tpl = BrandTemplate(
            user_id=ctx.user_id,
            workspace_id=ctx.workspace_id or brand.workspace_id,
            brand_id=brand.id,
            name=payload.name.strip(),
            category=payload.category.strip(),
            content_type=payload.content_type,
            platform=payload.platform.strip().lower(),
            caption_template=payload.caption_template.strip(),
            hashtags_json=_clean_list(payload.hashtags, max_items=30),
            visual_direction=payload.visual_direction.strip(),
            dimensions=payload.dimensions.strip(),
        )
        db.add(tpl)
        db.flush()
        return _serialize_template(tpl)


@router.delete("/brands/{brand_id}/templates/{template_id}")
async def delete_brand_template(request: Request, brand_id: str, template_id: str):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        resolved_id = resolve_owned_brand_id(db, ctx.user_id, brand_id, workspace_id=ctx.workspace_id)
        tpl = get_owned(db, BrandTemplate, template_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not tpl or (resolved_id and tpl.brand_id != resolved_id):
            raise HTTPException(404, "Template not found")
        AuthService.assert_brand_permission(db, ctx, tpl.brand_id, "edit")
        db.delete(tpl)
        return {"deleted": True, "id": template_id}


@router.get("/brands/{brand_id}")
@router.get("/brands/{brand_id}/profile")
async def get_brand_profile(request: Request, brand_id: str):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        resolved_id = resolve_owned_brand_id(db, ctx.user_id, brand_id, workspace_id=ctx.workspace_id)
        brand = get_owned(db, Brand, resolved_id, ctx.user_id, workspace_id=ctx.workspace_id) if resolved_id else None
        if not brand:
            raise HTTPException(404, "Brand not found")
        AuthService.assert_brand_permission(db, ctx, brand.id, "view")
        profile = db.query(BrandProfile).filter(BrandProfile.brand_id == brand.id).first()
        return _serialize_brand(brand, profile)


@router.put("/brands/{brand_id}/profile")
@router.patch("/brands/{brand_id}/profile")
async def upsert_brand_profile(request: Request, brand_id: str, payload: BrandProfileIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        resolved_id = resolve_owned_brand_id(db, ctx.user_id, brand_id, workspace_id=ctx.workspace_id)
        brand = get_owned(db, Brand, resolved_id, ctx.user_id, workspace_id=ctx.workspace_id) if resolved_id else None
        if not brand:
            raise HTTPException(404, "Brand not found")
        AuthService.assert_brand_permission(db, ctx, brand.id, "edit")
        profile = _upsert_profile_fields(db, ctx.user_id, brand, payload, workspace_id=ctx.workspace_id)
        db.add(
            AuditLog(
                user_id=ctx.user_id,
                workspace_id=ctx.workspace_id,
                action="brand_profile_updated",
                resource_type="brand",
                resource_id=brand.id,
                metadata_json={"preferred_language": profile.preferred_language},
            )
        )
        db.flush()
        return _serialize_brand(brand, profile)


@router.get("/accounts")
async def list_accounts(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        accounts = list_owned(
            db,
            InstagramAccount,
            ctx.user_id,
            workspace_id=ctx.workspace_id,
            allowed_brand_ids=ctx.allowed_brand_ids,
            brand_access_mode=ctx.brand_access_mode,
        )
        return [_serialize_account(a) for a in accounts]


@router.post("/accounts/{account_id}/assign-brand")
async def assign_account_brand(request: Request, account_id: str, payload: BrandAssignAccountIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        acc = get_owned(db, InstagramAccount, account_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not acc:
            raise HTTPException(404, "Instagram account not found")
        brand = get_owned(db, Brand, payload.brand_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not brand:
            raise HTTPException(404, "Target brand not found")
        AuthService.assert_brand_permission(db, ctx, brand.id, "edit")
        acc.brand_id = brand.id
        db.flush()
        return _serialize_account(acc)


@router.get("/accounts/{account_id}/health")
async def check_account_health(request: Request, account_id: str):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        acc = get_owned(db, InstagramAccount, account_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not acc:
            raise HTTPException(404, "Social account not found")
        AuthService.assert_brand_permission(db, ctx, acc.brand_id, "view")
        report = request.app.state.social_oauth.evaluate_account_health(acc)
        acc.health_status = report["health_status"]
        from datetime import datetime, timezone
        acc.last_health_check_at = datetime.now(timezone.utc)
        wks_id = acc.workspace_id or ctx.workspace_id
        should_notify = report["expiring_soon"] or report["expired"]
        username = acc.username
        platform = report["platform"]
    if should_notify and hasattr(request.app.state, "notifications"):
        request.app.state.notifications.emit(
            workspace_id=wks_id,
            user_id=ctx.user_id,
            event_type="instagram_token_expiring" if report["expiring_soon"] else "account_disconnected",
            severity="warning" if report["expiring_soon"] else "danger",
            title=f"{platform.capitalize()} connection requires attention",
            message=f"Account {username} token is {'expiring soon' if report['expiring_soon'] else 'expired/needs re-auth'}.",
            resource_type="social_account",
            resource_id=account_id,
        )
    return report


@router.post("/accounts/{account_id}/refresh-token")
async def refresh_account_token(request: Request, account_id: str):
    ctx = request.app.state.auth.require_session(request, write=True, capability="connect_account")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        acc = get_owned(db, InstagramAccount, account_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not acc:
            raise HTTPException(404, "Social account not found")
        AuthService.assert_brand_permission(db, ctx, acc.brand_id, "edit")
        platform = (acc.platform or "instagram").lower()
    if platform == "instagram":
        return await request.app.state.oauth.refresh_account_token(
            user_id=ctx.user_id, account_id=account_id, workspace_id=ctx.workspace_id
        )
    return await request.app.state.social_oauth.refresh_account_token(
        account_id=account_id, user_id=ctx.user_id, workspace_id=ctx.workspace_id
    )


@router.delete("/accounts/{account_id}")
async def disconnect_account(request: Request, account_id: str):
    ctx = request.app.state.auth.require_session(request, write=True, capability="disconnect_account")
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        acc = get_owned(db, InstagramAccount, account_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not acc:
            raise HTTPException(404, "Instagram account not found")
        AuthService.assert_brand_permission(db, ctx, acc.brand_id, "edit")
    return request.app.state.oauth.disconnect_account(
        user_id=ctx.user_id, account_id=account_id, workspace_id=ctx.workspace_id
    )
