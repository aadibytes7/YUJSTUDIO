"""Secure media upload, validation, Supabase signed URLs, and hardened /uploads serving."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse

from app.models.entities import MediaAsset
from app.repositories.base import get_owned, list_owned, resolve_owned_brand_id
from app.schemas.api import MediaFinalizeIn, MediaUploadUrlIn
from app.security.auth import AuthService
from app.security.uploads import (
    MediaValidationError,
    sanitize_storage_filename,
    verify_local_media_signature,
)

router = APIRouter(tags=["media"])


@router.post("/api/v1/media/upload-url")
async def create_media_upload_url(request: Request, payload: MediaUploadUrlIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    request.app.state.billing.check_quota(ctx.workspace_id, metric="media_storage_mb", increment=payload.size_bytes)
    if payload.brand_id:
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            b_id = resolve_owned_brand_id(db, ctx.user_id, payload.brand_id, workspace_id=ctx.workspace_id)
            AuthService.assert_brand_permission(db, ctx, b_id, "edit")
    base_url = str(request.base_url).rstrip("/")
    return request.app.state.storage.create_signed_upload(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        brand_id=payload.brand_id,
        original_filename=payload.filename,
        mime_type=payload.mime_type,
        size_bytes=payload.size_bytes,
        base_url=base_url,
    )


@router.put("/api/v1/media/direct-upload/{asset_id}")
async def direct_local_upload(request: Request, asset_id: str, exp: int = 0, sig: str = ""):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    storage = request.app.state.storage
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        asset = get_owned(db, MediaAsset, asset_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not asset:
            raise HTTPException(404, "Media asset not found")
        AuthService.assert_brand_permission(db, ctx, asset.brand_id, "edit")
        if asset.status != "pending_upload":
            raise HTTPException(409, "Media asset has already been finalized")
        stored_filename = asset.stored_filename
        media_kind = asset.media_kind

    if not verify_local_media_signature(
        request.app.state.config.effective_session_secret, stored_filename, exp, sig
    ):
        raise HTTPException(403, "Invalid or expired upload signature")

    body = await request.body()
    max_allowed = (
        request.app.state.config.max_image_bytes
        if media_kind == "image"
        else request.app.state.config.max_video_bytes
    )
    if len(body) > max_allowed:
        raise HTTPException(413, "Upload exceeds maximum allowed size")
    request.app.state.billing.check_quota(ctx.workspace_id, metric="media_storage_mb", increment=len(body))
    dest = sanitize_storage_filename(stored_filename, storage.local_uploads_dir)
    dest.write_bytes(body)
    return {"status": "uploaded", "asset_id": asset_id, "bytes": len(body)}


@router.post("/api/v1/media/finalize")
async def finalize_media_upload(request: Request, payload: MediaFinalizeIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    base_url = str(request.base_url).rstrip("/")
    return await request.app.state.storage.finalize_upload(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        asset_id=payload.asset_id,
        duration_seconds=payload.duration_seconds,
        width=payload.width,
        height=payload.height,
        base_url=base_url,
    )


@router.post("/api/v1/media/upload")
async def upload_media_multipart(request: Request):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    form = await request.form()
    file = form.get("file") or form.get("asset")
    if not file:
        raise HTTPException(400, "No file uploaded")

    brand_id = form.get("brand_id") or form.get("brand") or None
    if brand_id:
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            b_id = resolve_owned_brand_id(db, ctx.user_id, str(brand_id), workspace_id=ctx.workspace_id)
            AuthService.assert_brand_permission(db, ctx, b_id, "edit")
    filename = getattr(file, "filename", "asset.bin") or "asset.bin"
    declared_mime = getattr(file, "content_type", "") or ""
    data = await file.read()
    request.app.state.billing.check_quota(ctx.workspace_id, metric="media_storage_mb", increment=len(data))
    base_url = str(request.base_url).rstrip("/")
    asset = request.app.state.storage.store_bytes_directly(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        brand_id=str(brand_id) if brand_id else None,
        original_filename=filename,
        declared_mime=declared_mime,
        data=data,
        base_url=base_url,
    )
    return {
        "status": "success",
        "id": asset["id"],
        "url": asset["url"],
        "preview_url": asset["preview_url"],
        "message": "Asset uploaded and validated successfully",
        "asset": asset,
    }


@router.get("/api/v1/media/assets")
async def list_media_assets(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        assets = list_owned(
            db,
            MediaAsset,
            ctx.user_id,
            workspace_id=ctx.workspace_id,
            allowed_brand_ids=ctx.allowed_brand_ids,
            brand_access_mode=ctx.brand_access_mode,
        )
        return [request.app.state.storage._serialize(a) for a in assets]


@router.get("/api/v1/media/assets/{asset_id}")
async def get_media_asset(request: Request, asset_id: str):
    ctx = request.app.state.auth.require_session(request, write=False)
    with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
        asset = get_owned(db, MediaAsset, asset_id, ctx.user_id, workspace_id=ctx.workspace_id)
        if not asset:
            raise HTTPException(404, "Media asset not found")
        AuthService.assert_brand_permission(db, ctx, asset.brand_id, "view")
        return request.app.state.storage._serialize(asset)


@router.get("/uploads/{filename}")
async def serve_uploaded_asset(request: Request, filename: str, exp: int = 0, sig: str = ""):
    """Hardened upload serving: rejects path traversal, raw extensions, and unauthorized reads."""
    storage = request.app.state.storage
    try:
        file_path = sanitize_storage_filename(filename, storage.local_uploads_dir)
    except MediaValidationError as exc:
        raise HTTPException(400, str(exc)) from exc

    # Authorize via either valid HMAC-signed URL token (for Meta crawler) or owning user session
    signed_ok = bool(
        exp and sig and verify_local_media_signature(request.app.state.config.effective_session_secret, filename, exp, sig)
    )
    if not signed_ok:
        ctx = request.app.state.auth.require_session(request, write=False)
        with request.app.state.db.session(ctx.user_id, workspace_id=ctx.workspace_id) as db:
            owned = (
                db.query(MediaAsset)
                .filter(
                    MediaAsset.stored_filename == filename,
                    (MediaAsset.workspace_id == ctx.workspace_id)
                    | ((MediaAsset.user_id == ctx.user_id) & (MediaAsset.workspace_id.is_(None))),
                )
                .first()
            )
            if not owned:
                raise HTTPException(404, "Uploaded asset not found")

    if not file_path.exists():
        raise HTTPException(404, "Uploaded asset not found")

    ext = filename.rsplit(".", 1)[-1].lower()
    media_types = {
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "webp": "image/webp",
        "mp4": "video/mp4",
        "mov": "video/quicktime",
    }
    return FileResponse(file_path, media_type=media_types.get(ext, "application/octet-stream"))
