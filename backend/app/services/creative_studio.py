"""Creative production utilities: platform resizing, thumbnail generation, carousel slide rendering, and Engine15/renderer status."""
from __future__ import annotations

import io
import shutil
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from PIL import Image, ImageDraw, ImageFont, ImageOps

from app.config.settings import Config
from app.db.session import DatabaseManager
from app.models.entities import Brand, BrandProfile, MediaAsset
from app.repositories.base import get_owned, resolve_owned_brand_id
from app.security.uploads import sanitize_storage_filename
from app.services.media_storage import MediaStorageService

DIMENSION_PRESETS: dict[str, tuple[int, int]] = {
    "instagram_square": (1080, 1080),
    "instagram_portrait": (1080, 1350),
    "instagram_story": (1080, 1920),
    "facebook_feed": (1200, 630),
    "linkedin_post": (1200, 627),
    "youtube_thumbnail": (1280, 720),
}


def _hex_to_rgb(hex_color: str, fallback: tuple[int, int, int] = (255, 121, 61)) -> tuple[int, int, int]:
    c = (hex_color or "").strip().lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    if len(c) >= 6:
        try:
            return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
        except ValueError:
            pass
    return fallback


def _wrap_text(text: str, max_chars: int = 34) -> list[str]:
    words = (text or "").split()
    lines: list[str] = []
    cur: list[str] = []
    for w in words:
        if sum(len(x) for x in cur) + len(cur) + len(w) <= max_chars:
            cur.append(w)
        else:
            if cur:
                lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    return lines[:8]


class CreativeStudioService:
    def __init__(self, config: Config, db: DatabaseManager, storage: MediaStorageService) -> None:
        self.config = config
        self.db = db
        self.storage = storage

    def get_capabilities(self) -> dict[str, Any]:
        ffmpeg_ok = bool(shutil.which("ffmpeg"))
        ffprobe_ok = bool(shutil.which("ffprobe"))
        return {
            "image_composition_supported": True,
            "resizing_presets": {k: {"width": v[0], "height": v[1]} for k, v in DIMENSION_PRESETS.items()},
            "carousel_slide_generator": True,
            "thumbnail_generator": True,
            "ffmpeg_available": ffmpeg_ok,
            "ffprobe_available": ffprobe_ok,
            "ai_image_generation_configured": bool(self.config.gemini_api_key),
            "engine15_renderer_configured": bool(self.config.renderer_base_url),
            "video_rendering_supported": bool(self.config.renderer_base_url),
            "video_renderer_notice": (
                "Connected to external Engine15 video renderer."
                if self.config.renderer_base_url
                else "External video rendering service (RENDERER_BASE_URL) is not configured; image composition, resizing, carousels, and thumbnails remain active."
            ),
        }

    def _load_asset_image_bytes(self, user_id: str, workspace_id: str | None, asset_id: str) -> tuple[MediaAsset, bytes]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            asset = get_owned(db, MediaAsset, asset_id, user_id, workspace_id=workspace_id)
            if not asset:
                raise HTTPException(404, "Source media asset not found")
            if asset.media_kind != "image":
                raise HTTPException(400, "Pillow image transform requires an image asset")
            stored_filename = asset.stored_filename
        path: Path = sanitize_storage_filename(stored_filename, self.storage.local_uploads_dir)
        if not path.is_file():
            raise HTTPException(404, "Source media file not available on disk for transformation")
        return asset, path.read_bytes()

    def _resolve_brand_theme(self, user_id: str, workspace_id: str | None, brand_id: str | None, fallback_hex: str) -> tuple[str | None, str, tuple[int, int, int]]:
        if not brand_id:
            return None, "YUJ STUDIO", _hex_to_rgb(fallback_hex)
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            resolved = resolve_owned_brand_id(db, user_id, brand_id, workspace_id=workspace_id)
            brand = get_owned(db, Brand, resolved, user_id, workspace_id=workspace_id) if resolved else None
            prof = db.query(BrandProfile).filter(BrandProfile.brand_id == resolved).first() if resolved else None
            brand_name = brand.name if brand else "YUJ STUDIO"
            accent = _hex_to_rgb((prof.brand_colors_json or [fallback_hex])[0] if prof else fallback_hex)
            return resolved, brand_name, accent

    def transform_image(
        self,
        *,
        user_id: str,
        workspace_id: str | None,
        media_asset_id: str,
        preset: str,
        brand_id: str | None = None,
        headline_overlay: str | None = None,
        base_url: str = "",
    ) -> dict[str, Any]:
        dims = DIMENSION_PRESETS.get(preset)
        if not dims:
            raise HTTPException(400, f"Unknown dimension preset '{preset}'")
        src_asset, raw_bytes = self._load_asset_image_bytes(user_id, workspace_id, media_asset_id)
        try:
            with Image.open(io.BytesIO(raw_bytes)) as img:
                rgb = img.convert("RGB")
                resized = ImageOps.fit(rgb, dims, method=Image.Resampling.LANCZOS)
                if headline_overlay:
                    draw = ImageDraw.Draw(resized)
                    bar_h = max(72, dims[1] // 6)
                    draw.rectangle([(0, dims[1] - bar_h), (dims[0], dims[1])], fill=(15, 22, 33))
                    font = ImageFont.load_default()
                    draw.text((36, dims[1] - bar_h + 24), headline_overlay[:90], fill=(245, 247, 250), font=font)
                out_buf = io.BytesIO()
                resized.save(out_buf, format="PNG", optimize=True)
                out_bytes = out_buf.getvalue()
        except Exception as exc:
            raise HTTPException(400, f"Failed to transform image: {exc}") from exc

        target_brand = brand_id or src_asset.brand_id
        asset = self.storage.store_bytes_directly(
            user_id=user_id,
            workspace_id=workspace_id,
            brand_id=target_brand,
            original_filename=f"{preset}_{dims[0]}x{dims[1]}.png",
            declared_mime="image/png",
            data=out_bytes,
            base_url=base_url,
        )
        return {"preset": preset, "dimensions": f"{dims[0]}x{dims[1]}", "asset": asset}

    def generate_thumbnail(
        self,
        *,
        user_id: str,
        workspace_id: str | None,
        title: str,
        subtitle: str = "",
        media_asset_id: str | None = None,
        brand_id: str | None = None,
        accent_hex: str = "#FF793D",
        base_url: str = "",
    ) -> dict[str, Any]:
        dims = (1280, 720)
        resolved_brand, brand_name, accent = self._resolve_brand_theme(user_id, workspace_id, brand_id, accent_hex)
        if media_asset_id:
            src_asset, raw_bytes = self._load_asset_image_bytes(user_id, workspace_id, media_asset_id)
            if not resolved_brand:
                resolved_brand = src_asset.brand_id
            with Image.open(io.BytesIO(raw_bytes)) as img:
                canvas = ImageOps.fit(img.convert("RGB"), dims, method=Image.Resampling.LANCZOS)
        else:
            canvas = Image.new("RGB", dims, color=(15, 23, 36))

        draw = ImageDraw.Draw(canvas)
        draw.rectangle([(0, 0), (dims[0], 14)], fill=accent)
        draw.rectangle([(0, dims[1] - 210), (dims[0], dims[1])], fill=(13, 19, 29))
        font = ImageFont.load_default()
        draw.text((54, dims[1] - 185), brand_name.upper()[:40], fill=accent, font=font)
        y_off = dims[1] - 150
        for line in _wrap_text(title, max_chars=52)[:3]:
            draw.text((54, y_off), line, fill=(244, 246, 249), font=font)
            y_off += 28
        if subtitle:
            draw.text((54, dims[1] - 54), subtitle[:95], fill=(168, 179, 196), font=font)

        out_buf = io.BytesIO()
        canvas.save(out_buf, format="PNG", optimize=True)
        asset = self.storage.store_bytes_directly(
            user_id=user_id,
            workspace_id=workspace_id,
            brand_id=resolved_brand,
            original_filename="thumbnail_1280x720.png",
            declared_mime="image/png",
            data=out_buf.getvalue(),
            base_url=base_url,
        )
        return {"dimensions": "1280x720", "asset": asset}

    def generate_carousel_slides(
        self,
        *,
        user_id: str,
        workspace_id: str | None,
        title: str,
        slides: list[str],
        preset: str = "instagram_portrait",
        brand_id: str | None = None,
        accent_hex: str = "#FF793D",
        base_url: str = "",
    ) -> dict[str, Any]:
        dims = DIMENSION_PRESETS.get(preset, (1080, 1350))
        resolved_brand, brand_name, accent = self._resolve_brand_theme(user_id, workspace_id, brand_id, accent_hex)
        font = ImageFont.load_default()
        created_assets: list[dict] = []
        total = len(slides)

        for idx, slide_text in enumerate(slides, start=1):
            canvas = Image.new("RGB", dims, color=(17, 25, 39))
            draw = ImageDraw.Draw(canvas)
            draw.rectangle([(0, 0), (dims[0], 18)], fill=accent)
            draw.rectangle([(56, 72), (dims[0] - 56, dims[1] - 72)], outline=(44, 58, 79), width=3)
            draw.text((92, 108), f"{brand_name.upper()}  •  SLIDE {idx}/{total}", fill=accent, font=font)
            draw.text((92, 152), title[:72], fill=(182, 194, 212), font=font)
            y_pos = 240
            for line in _wrap_text(slide_text, max_chars=44):
                draw.text((92, y_pos), line, fill=(244, 247, 250), font=font)
                y_pos += 36
            out_buf = io.BytesIO()
            canvas.save(out_buf, format="PNG", optimize=True)
            asset = self.storage.store_bytes_directly(
                user_id=user_id,
                workspace_id=workspace_id,
                brand_id=resolved_brand,
                original_filename=f"carousel_slide_{idx}.png",
                declared_mime="image/png",
                data=out_buf.getvalue(),
                base_url=base_url,
            )
            created_assets.append(asset)

        return {
            "preset": preset,
            "dimensions": f"{dims[0]}x{dims[1]}",
            "slide_count": len(created_assets),
            "asset_ids": [a["id"] for a in created_assets],
            "assets": created_assets,
        }
