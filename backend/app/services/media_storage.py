"""Supabase Storage signed upload & Meta-fetchable HTTPS URL management service."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
from fastapi import HTTPException

from app.config.settings import Config
from app.db.session import DatabaseManager
from app.models.entities import MediaAsset
from app.repositories.base import get_owned, resolve_owned_brand_id
from app.security.uploads import (
    ALLOWED_IMAGE_TYPES,
    ALLOWED_VIDEO_TYPES,
    MediaValidationError,
    generate_object_key,
    inspect_video_with_ffprobe,
    sanitize_storage_filename,
    sign_local_media_url,
    validate_media_bytes,
)


def _validate_video_probe(probe: dict, dest: Path) -> None:
    """Reject videos that violate platform sharing constraints before they enter the pipeline."""
    codec = (probe.get("codec") or "").lower()
    if codec and codec not in {"h264", "hevc", "vp9", "av1", "mpeg4"}:
        dest.unlink(missing_ok=True)
        raise HTTPException(400, f"Incompatible video codec '{codec}'. Use H.264/MP4 for social publishing.")
    dur = probe.get("duration_seconds")
    if dur is not None and (dur < 1.0 or dur > 180.0):
        dest.unlink(missing_ok=True)
        raise HTTPException(400, f"Video duration ({dur}s) must be between 1s and 180s for Reels/Shorts.")
    w, h = probe.get("width"), probe.get("height")
    if w is not None and h is not None and (w < 320 or h < 320):
        dest.unlink(missing_ok=True)
        raise HTTPException(400, f"Video resolution ({w}x{h}) is too small; minimum 320x320 required.")


class MediaStorageService:
    def __init__(
        self,
        config: Config,
        db: DatabaseManager,
        local_uploads_dir: Path,
        supabase_client: Any = None,
    ) -> None:
        self.config = config
        self.db = db
        self.local_uploads_dir = local_uploads_dir
        self.local_uploads_dir.mkdir(parents=True, exist_ok=True)
        self._supabase = supabase_client

    def _get_supabase(self):
        if self._supabase is not None:
            return self._supabase
        if self.config.supabase_url and self.config.supabase_service_key:
            from supabase import create_client

            self._supabase = create_client(self.config.supabase_url, self.config.supabase_service_key)
            return self._supabase
        return None

    def _validate_request_mime_and_size(self, mime_type: str, size_bytes: int) -> tuple[str, str]:
        clean_mime = (mime_type or "").split(";")[0].strip().lower()
        if clean_mime == "image/jpg":
            clean_mime = "image/jpeg"
        if clean_mime in ALLOWED_IMAGE_TYPES:
            if size_bytes > self.config.max_image_bytes:
                raise HTTPException(
                    413,
                    f"Image exceeds max size of {self.config.max_image_bytes // (1024 * 1024)} MB",
                )
            return "image", ALLOWED_IMAGE_TYPES[clean_mime]
        if clean_mime in ALLOWED_VIDEO_TYPES:
            if size_bytes > self.config.max_video_bytes:
                raise HTTPException(
                    413,
                    f"Video exceeds max size of {self.config.max_video_bytes // (1024 * 1024)} MB",
                )
            return "video", ALLOWED_VIDEO_TYPES[clean_mime]
        raise HTTPException(400, f"Unsupported MIME type: {mime_type}")

    def create_signed_upload(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        brand_id: str | None,
        original_filename: str,
        mime_type: str,
        size_bytes: int,
        base_url: str = "",
    ) -> dict:
        media_kind, ext = self._validate_request_mime_and_size(mime_type, size_bytes)
        brand_folder = brand_id or "default"
        stored_filename, object_key = generate_object_key(user_id, brand_folder, ext)
        provider = "supabase" if (self.config.supabase_url and self.config.supabase_service_key) else "local"

        with self.db.session(user_id, workspace_id=workspace_id) as db:
            owned_brand_id = resolve_owned_brand_id(db, user_id, brand_id, workspace_id=workspace_id)
            asset = MediaAsset(
                user_id=user_id,
                workspace_id=workspace_id,
                brand_id=owned_brand_id,
                storage_provider=provider,
                bucket=self.config.supabase_storage_bucket,
                object_key=object_key,
                stored_filename=stored_filename,
                original_filename=original_filename[:255],
                mime_type=mime_type,
                media_kind=media_kind,
                size_bytes=size_bytes,
                status="pending_upload",
            )
            db.add(asset)
            db.flush()
            asset_id = asset.id

        if provider == "supabase":
            sb = self._get_supabase()
            signed = sb.storage.from_(self.config.supabase_storage_bucket).create_signed_upload_url(object_key)
            upload_url = signed.get("signed_url") or signed.get("signedURL") or signed.get("url")
            token = signed.get("token")
            if not upload_url:
                raise HTTPException(502, "Failed to generate Supabase signed upload URL")
            return {
                "asset_id": asset_id,
                "storage_provider": "supabase",
                "upload_url": upload_url,
                "upload_token": token,
                "object_key": object_key,
                "method": "PUT",
                "headers": {"Content-Type": mime_type},
            }

        # Development / test fallback: signed direct upload endpoint on backend
        exp, sig = sign_local_media_url(self.config.effective_session_secret, stored_filename, ttl_seconds=900)
        prefix = base_url.rstrip("/") if base_url else ""
        return {
            "asset_id": asset_id,
            "storage_provider": "local",
            "upload_url": f"{prefix}/api/v1/media/direct-upload/{asset_id}?exp={exp}&sig={sig}",
            "upload_token": sig,
            "object_key": object_key,
            "method": "PUT",
            "headers": {"Content-Type": mime_type},
        }

    def store_bytes_directly(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        brand_id: str | None,
        original_filename: str,
        declared_mime: str,
        data: bytes,
        base_url: str = "",
    ) -> dict:
        try:
            meta = validate_media_bytes(
                data,
                declared_mime,
                max_image_bytes=self.config.max_image_bytes,
                max_video_bytes=self.config.max_video_bytes,
            )
        except MediaValidationError as exc:
            raise HTTPException(400, str(exc)) from exc

        brand_folder = brand_id or "default"
        stored_filename, object_key = generate_object_key(user_id, brand_folder, meta["ext"])
        provider = "supabase" if (self.config.supabase_url and self.config.supabase_service_key) else "local"

        public_url = ""
        url_expires_at = datetime.now(timezone.utc) + timedelta(seconds=self.config.signed_url_ttl_seconds)

        if provider == "supabase":
            sb = self._get_supabase()
            sb.storage.from_(self.config.supabase_storage_bucket).upload(
                path=object_key,
                file=data,
                file_options={"content-type": meta["mime_type"], "upsert": "true"},
            )
            signed_read = sb.storage.from_(self.config.supabase_storage_bucket).create_signed_url(
                object_key, self.config.signed_url_ttl_seconds
            )
            public_url = (
                signed_read.get("signedURL")
                or signed_read.get("signed_url")
                or sb.storage.from_(self.config.supabase_storage_bucket).get_public_url(object_key)
            )
        else:
            dest = sanitize_storage_filename(stored_filename, self.local_uploads_dir)
            dest.write_bytes(data)
            if meta.get("media_kind") == "video":
                probe = inspect_video_with_ffprobe(dest)
                if probe.get("ffprobe_available") and not probe.get("error"):
                    _validate_video_probe(probe, dest)
                    meta["width"] = meta.get("width") or probe.get("width")
                    meta["height"] = meta.get("height") or probe.get("height")
                    meta["duration_seconds"] = probe.get("duration_seconds")
            exp, sig = sign_local_media_url(
                self.config.effective_session_secret,
                stored_filename,
                ttl_seconds=self.config.signed_url_ttl_seconds,
            )
            prefix = base_url.rstrip("/") if base_url else (self.config.public_base_url.rstrip("/") if self.config.public_base_url else "")
            public_url = f"{prefix}/uploads/{stored_filename}?exp={exp}&sig={sig}"

        with self.db.session(user_id, workspace_id=workspace_id) as db:
            owned_brand_id = resolve_owned_brand_id(db, user_id, brand_id, workspace_id=workspace_id)
            asset = MediaAsset(
                user_id=user_id,
                workspace_id=workspace_id,
                brand_id=owned_brand_id,
                storage_provider=provider,
                bucket=self.config.supabase_storage_bucket,
                object_key=object_key,
                stored_filename=stored_filename,
                original_filename=original_filename[:255],
                mime_type=meta["mime_type"],
                media_kind=meta["media_kind"],
                size_bytes=meta["size_bytes"],
                width=meta.get("width"),
                height=meta.get("height"),
                duration_seconds=meta.get("duration_seconds"),
                sha256=meta["sha256"],
                status="ready",
                public_url=public_url,
                url_expires_at=url_expires_at,
            )
            db.add(asset)
            db.flush()
            return self._serialize(asset)

    async def finalize_upload(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        asset_id: str,
        duration_seconds: float | None = None,
        width: int | None = None,
        height: int | None = None,
        base_url: str = "",
    ) -> dict:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            asset = get_owned(db, MediaAsset, asset_id, user_id, workspace_id=workspace_id)
            if not asset:
                raise HTTPException(404, "Media asset not found")
            provider = asset.storage_provider
            object_key = asset.object_key
            stored_filename = asset.stored_filename
            declared_mime = asset.mime_type

        if provider == "supabase":
            sb = self._get_supabase()
            signed_read = await asyncio.to_thread(
                lambda: sb.storage.from_(self.config.supabase_storage_bucket).create_signed_url(
                    object_key, self.config.signed_url_ttl_seconds
                )
            )
            signed_url = (
                signed_read.get("signedURL")
                or signed_read.get("signed_url")
                or sb.storage.from_(self.config.supabase_storage_bucket).get_public_url(object_key)
            )
            # Download magic header bytes to verify file signature and parse total object size from Content-Range
            async with httpx.AsyncClient(timeout=15.0) as client:
                head_resp = await client.get(signed_url, headers={"Range": "bytes=0-65535"})
                if head_resp.status_code not in (200, 206):
                    raise HTTPException(400, "Uploaded object could not be verified in Supabase Storage")
                sample_bytes = head_resp.content
                content_range = head_resp.headers.get("content-range", "")
                if "/" in content_range and content_range.rsplit("/", 1)[-1].isdigit():
                    content_len = int(content_range.rsplit("/", 1)[-1])
                else:
                    content_len = int(head_resp.headers.get("content-length") or len(sample_bytes))
            from app.security.uploads import _detect_magic_mime

            detected = _detect_magic_mime(sample_bytes)
            if not detected:
                raise HTTPException(400, "Uploaded file failed magic-byte signature validation")
            norm_declared = (declared_mime or "").split(";")[0].strip().lower()
            if norm_declared == "image/jpg":
                norm_declared = "image/jpeg"
            if norm_declared and norm_declared != detected and not ({norm_declared, detected} <= {"video/mp4", "video/quicktime"}):
                await asyncio.to_thread(
                    lambda: sb.storage.from_(self.config.supabase_storage_bucket).remove([object_key])
                )
                raise HTTPException(400, f"Uploaded signature ({detected}) does not match declared MIME ({norm_declared})")
            max_allowed = (
                self.config.max_image_bytes if detected in ALLOWED_IMAGE_TYPES else self.config.max_video_bytes
            )
            if content_len > max_allowed:
                await asyncio.to_thread(
                    lambda: sb.storage.from_(self.config.supabase_storage_bucket).remove([object_key])
                )
                raise HTTPException(413, "Uploaded object exceeds allowed size limit")
            public_url = signed_url
        else:
            dest = sanitize_storage_filename(stored_filename, self.local_uploads_dir)
            if not dest.exists():
                raise HTTPException(400, "Media bytes have not been uploaded yet")
            raw_bytes = dest.read_bytes()
            try:
                meta = validate_media_bytes(
                    raw_bytes,
                    declared_mime,
                    max_image_bytes=self.config.max_image_bytes,
                    max_video_bytes=self.config.max_video_bytes,
                )
            except MediaValidationError as exc:
                dest.unlink(missing_ok=True)
                raise HTTPException(400, str(exc)) from exc
            content_len = meta["size_bytes"]
            width = width or meta.get("width")
            height = height or meta.get("height")
            if meta.get("media_kind") == "video":
                probe = inspect_video_with_ffprobe(dest)
                if probe.get("ffprobe_available") and not probe.get("error"):
                    _validate_video_probe(probe, dest)
                    width = width or probe.get("width")
                    height = height or probe.get("height")
                    duration_seconds = duration_seconds or probe.get("duration_seconds")
            exp, sig = sign_local_media_url(
                self.config.effective_session_secret,
                stored_filename,
                ttl_seconds=self.config.signed_url_ttl_seconds,
            )
            prefix = base_url.rstrip("/") if base_url else (self.config.public_base_url.rstrip("/") if self.config.public_base_url else "")
            public_url = f"{prefix}/uploads/{stored_filename}?exp={exp}&sig={sig}"

        expires_at = datetime.now(timezone.utc) + timedelta(seconds=self.config.signed_url_ttl_seconds)
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            asset = get_owned(db, MediaAsset, asset_id, user_id, workspace_id=workspace_id)
            assert asset is not None
            asset.size_bytes = content_len
            asset.width = width
            asset.height = height
            asset.duration_seconds = duration_seconds
            asset.status = "ready"
            asset.public_url = public_url
            asset.url_expires_at = expires_at
            db.flush()
            return self._serialize(asset)

    def get_meta_fetchable_url(
        self, *, user_id: str, asset_id: str, base_url: str = "", workspace_id: str | None = None
    ) -> tuple[MediaAsset, str]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            asset = get_owned(db, MediaAsset, asset_id, user_id, workspace_id=workspace_id)
            if not asset or asset.status != "ready":
                raise HTTPException(404, "Ready media asset not found")

            now = datetime.now(timezone.utc)
            exp = asset.url_expires_at
            if exp and exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)

            if asset.public_url and exp and exp > now + timedelta(minutes=5):
                return asset, asset.public_url

            if asset.storage_provider == "supabase":
                sb = self._get_supabase()
                signed_read = sb.storage.from_(asset.bucket).create_signed_url(
                    asset.object_key, self.config.signed_url_ttl_seconds
                )
                fresh_url = (
                    signed_read.get("signedURL")
                    or signed_read.get("signed_url")
                    or sb.storage.from_(asset.bucket).get_public_url(asset.object_key)
                )
            else:
                new_exp, sig = sign_local_media_url(
                    self.config.effective_session_secret,
                    asset.stored_filename,
                    ttl_seconds=self.config.signed_url_ttl_seconds,
                )
                prefix = base_url.rstrip("/") if base_url else (self.config.public_base_url.rstrip("/") if self.config.public_base_url else "")
                fresh_url = f"{prefix}/uploads/{asset.stored_filename}?exp={new_exp}&sig={sig}"

            asset.public_url = fresh_url
            asset.url_expires_at = now + timedelta(seconds=self.config.signed_url_ttl_seconds)
            db.flush()
            return asset, fresh_url

    def cleanup_abandoned_uploads(self, max_age_hours: int = 24) -> int:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=max_age_hours)
        cleaned = 0
        with self.db.session(system_worker=True) as db:
            stale = (
                db.query(MediaAsset)
                .filter(MediaAsset.status == "pending_upload", MediaAsset.created_at < cutoff)
                .all()
            )
            for asset in stale:
                if asset.storage_provider == "local":
                    try:
                        p = sanitize_storage_filename(asset.stored_filename, self.local_uploads_dir)
                        p.unlink(missing_ok=True)
                    except MediaValidationError:
                        pass
                elif asset.storage_provider == "supabase" and self._get_supabase():
                    try:
                        self._get_supabase().storage.from_(asset.bucket).remove([asset.object_key])
                    except Exception:
                        pass
                asset.status = "abandoned"
                cleaned += 1
        return cleaned

    @staticmethod
    def _serialize(asset: MediaAsset) -> dict:
        return {
            "id": asset.id,
            "brand_id": asset.brand_id,
            "storage_provider": asset.storage_provider,
            "object_key": asset.object_key,
            "title": asset.original_filename,
            "filename": asset.original_filename,
            "mime_type": asset.mime_type,
            "media_kind": asset.media_kind,
            "size": asset.size_bytes,
            "size_bytes": asset.size_bytes,
            "width": asset.width,
            "height": asset.height,
            "duration_seconds": asset.duration_seconds,
            "status": asset.status,
            "url": asset.public_url or "",
            "preview_url": asset.public_url or "",
            "created_at": asset.created_at.isoformat() if asset.created_at else None,
        }
