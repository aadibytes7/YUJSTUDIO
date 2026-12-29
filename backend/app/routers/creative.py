"""Creative production endpoints: platform image resizing, thumbnails, carousel slides, and Engine15 status."""
from __future__ import annotations

from fastapi import APIRouter, File, Request, UploadFile

from app.schemas.api import (
    CarouselSlidesGenerateIn,
    ImageGenerateIn,
    ImageToReelIn,
    ImageTransformIn,
    ThumbnailGenerateIn,
)
from app.security.auth import AuthService

router = APIRouter(prefix="/api/v1/creative", tags=["creative"])


@router.get("/status")
async def creative_capabilities(request: Request):
    request.app.state.auth.require_session(request, write=False)
    return request.app.state.creative.get_capabilities()


@router.post("/transform-image")
async def transform_image_asset(request: Request, payload: ImageTransformIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    if payload.brand_id:
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            AuthService.assert_brand_permission(db, ctx, payload.brand_id, "edit")
    base_url = request.app.state.config.resolve_base_url(str(request.base_url))
    return request.app.state.creative.transform_image(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        media_asset_id=payload.media_asset_id,
        preset=payload.preset,
        brand_id=payload.brand_id,
        headline_overlay=payload.headline_overlay,
        base_url=base_url,
    )


@router.post("/thumbnail")
async def generate_thumbnail_asset(request: Request, payload: ThumbnailGenerateIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    if payload.brand_id:
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            AuthService.assert_brand_permission(db, ctx, payload.brand_id, "edit")
    base_url = request.app.state.config.resolve_base_url(str(request.base_url))
    return request.app.state.creative.generate_thumbnail(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        title=payload.title,
        subtitle=payload.subtitle,
        media_asset_id=payload.media_asset_id,
        brand_id=payload.brand_id,
        accent_hex=payload.accent_hex,
        base_url=base_url,
    )


@router.post("/carousel-slides")
async def generate_carousel_slides_assets(request: Request, payload: CarouselSlidesGenerateIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    if payload.brand_id:
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            AuthService.assert_brand_permission(db, ctx, payload.brand_id, "edit")
    base_url = request.app.state.config.resolve_base_url(str(request.base_url))
    return request.app.state.creative.generate_carousel_slides(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        title=payload.title,
        slides=payload.slides,
        preset=payload.preset,
        brand_id=payload.brand_id,
        accent_hex=payload.accent_hex,
        base_url=base_url,
    )


@router.post("/generate-image")
async def generate_ai_image_asset(request: Request, payload: ImageGenerateIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    if payload.brand_id:
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            AuthService.assert_brand_permission(db, ctx, payload.brand_id, "edit")
    base_url = request.app.state.config.resolve_base_url(str(request.base_url))
    return await request.app.state.creative.generate_ai_image(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        prompt=payload.prompt,
        preset=payload.preset,
        style=payload.style,
        brand_id=payload.brand_id,
        provider=payload.provider,
        base_url=base_url,
    )


@router.post("/image-to-reel")
async def generate_image_to_reel_asset(request: Request, payload: ImageToReelIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    if payload.brand_id:
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            AuthService.assert_brand_permission(db, ctx, payload.brand_id, "edit")
    base_url = request.app.state.config.resolve_base_url(str(request.base_url))
    return request.app.state.creative.generate_image_to_reel(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        media_asset_id=payload.media_asset_id,
        hook_text=payload.hook_text,
        cta_text=payload.cta_text,
        duration_seconds=payload.duration_seconds,
        motion=payload.motion,
        brand_id=payload.brand_id,
        accent_hex=payload.accent_hex,
        base_url=base_url,
    )


@router.post("/auto-fit-video")
async def auto_fit_video_upload(request: Request, file: UploadFile = File(...), max_duration: int = 90):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    raw_bytes = await file.read()
    base_url = request.app.state.config.resolve_base_url(str(request.base_url))
    return request.app.state.creative.auto_fit_video_bytes(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        raw_bytes=raw_bytes,
        original_filename=file.filename or "video.mp4",
        max_duration=max(3, min(180, max_duration)),
        base_url=base_url,
    )
