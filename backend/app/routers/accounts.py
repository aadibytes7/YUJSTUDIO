"""Brand, Brand Intelligence Profile, and connected Instagram account endpoints."""
from __future__ import annotations

import re
from urllib.parse import urlsplit
from fastapi import APIRouter, HTTPException, Request

from app.models.entities import AuditLog, Brand, BrandProfile, InstagramAccount, MediaAsset
from app.repositories.base import assert_owned_fk, get_owned, list_owned, resolve_owned_brand_id
from app.schemas.api import BrandAssignAccountIn, BrandCreateIn, BrandProfileIn
from app.security.auth import AuthService

router = APIRouter(prefix="/api/v1", tags=["accounts"])

HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")


def _serialize_account(acc: InstagramAccount) -> dict:
    # NEVER return encrypted_access_token or decrypted secrets to clients
    return {
        "id": acc.id,
        "brand": acc.brand_id or "default",
        "brand_id": acc.brand_id,
        "platform": acc.platform,
        "ig_user_id": acc.ig_user_id,
        "username": acc.username,
        "name": f"@{acc.username}",
        "label": f"@{acc.username} · Instagram ({acc.account_type})",
        "display_name": acc.display_name,
        "account_type": acc.account_type,
        "profile_picture_url": acc.profile_picture_url,
        "eligible": acc.eligible,
        "ready": bool(acc.eligible and acc.status == "connected"),
        "status": acc.status,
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
        prof = BrandProfile(user_id=user_id, brand_id=brand.id)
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
    db.flush()
    return prof


def _serialize_brand(b: Brand, profile: BrandProfile | None = None) -> dict:
    return {
        "id": b.id,
        "slug": b.slug,
        "name": b.name,
        "description": b.description,
        "approval_required": b.approval_required,
        "timezone": b.timezone,
        "created_at": b.created_at.isoformat() if b.created_at else None,
        "profile": serialize_profile(profile),
    }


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


@router.post("/accounts/{account_id}/refresh-token")
async def refresh_account_token(request: Request, account_id: str):
    ctx = request.app.state.auth.require_session(request, write=True, capability="connect_account")
    return await request.app.state.oauth.refresh_account_token(
        user_id=ctx.user_id, account_id=account_id, workspace_id=ctx.workspace_id
    )


@router.delete("/accounts/{account_id}")
async def disconnect_account(request: Request, account_id: str):
    ctx = request.app.state.auth.require_session(request, write=True, capability="disconnect_account")
    return request.app.state.oauth.disconnect_account(
        user_id=ctx.user_id, account_id=account_id, workspace_id=ctx.workspace_id
    )
