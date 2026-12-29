"""Creative production utilities: platform resizing, thumbnail generation, carousel slide rendering, and Engine15/renderer status."""
from __future__ import annotations

import base64
import io
import shutil
import subprocess
import tempfile
import urllib.parse
from pathlib import Path
from typing import Any

import httpx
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


def _scaled_font(size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    """Return a crisp scaled font for Pillow 10+ with safe fallback."""
    for candidate in ("DejaVuSans-Bold.ttf", "DejaVuSans.ttf", "arialbd.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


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
            "ffmpeg_image_to_reel_supported": ffmpeg_ok,
            "ai_image_generation_configured": bool(self.config.gemini_api_key),
            "ai_image_generation_supported": True,
            "ai_image_providers": (["gemini", "pollinations"] if self.config.gemini_api_key else ["pollinations"]),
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
                    bar_h = max(96, dims[1] // 6)
                    draw.rectangle([(0, dims[1] - bar_h), (dims[0], dims[1])], fill=(15, 22, 33))
                    font = _scaled_font(max(26, dims[0] // 28))
                    draw.text((40, dims[1] - bar_h + max(24, bar_h // 3)), headline_overlay[:90], fill=(245, 247, 250), font=font)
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
        draw.rectangle([(0, dims[1] - 240), (dims[0], dims[1])], fill=(13, 19, 29))
        eyebrow_font = _scaled_font(24)
        title_font = _scaled_font(44)
        sub_font = _scaled_font(26)
        draw.text((54, dims[1] - 216), brand_name.upper()[:40], fill=accent, font=eyebrow_font)
        y_off = dims[1] - 176
        for line in _wrap_text(title, max_chars=38)[:2]:
            draw.text((54, y_off), line, fill=(244, 246, 249), font=title_font)
            y_off += 52
        if subtitle:
            draw.text((54, dims[1] - 58), subtitle[:82], fill=(168, 179, 196), font=sub_font)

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
        eyebrow_font = _scaled_font(26)
        title_font = _scaled_font(34)
        body_font = _scaled_font(44)
        created_assets: list[dict] = []
        total = len(slides)

        for idx, slide_text in enumerate(slides, start=1):
            canvas = Image.new("RGB", dims, color=(17, 25, 39))
            draw = ImageDraw.Draw(canvas)
            draw.rectangle([(0, 0), (dims[0], 18)], fill=accent)
            draw.rectangle([(56, 72), (dims[0] - 56, dims[1] - 72)], outline=(44, 58, 79), width=3)
            draw.text((92, 108), f"{brand_name.upper()}  •  SLIDE {idx}/{total}", fill=accent, font=eyebrow_font)
            draw.text((92, 158), title[:48], fill=(182, 194, 212), font=title_font)
            y_pos = 270
            for line in _wrap_text(slide_text, max_chars=30):
                draw.text((92, y_pos), line, fill=(244, 247, 250), font=body_font)
                y_pos += 58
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

    async def _fetch_gemini_image(self, prompt: str, preset: str) -> bytes | None:
        api_key = (self.config.gemini_api_key or "").strip()
        if not api_key:
            return None
        aspect_map = {
            "instagram_square": "1:1",
            "instagram_portrait": "3:4",
            "instagram_story": "9:16",
            "facebook_feed": "16:9",
            "linkedin_post": "16:9",
            "youtube_thumbnail": "16:9",
        }
        aspect_ratio = aspect_map.get(preset, "3:4")
        async with httpx.AsyncClient(timeout=45.0) as client:
            resp = await client.post(
                "https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-002:predict",
                params={"key": api_key},
                json={
                    "instances": [{"prompt": prompt}],
                    "parameters": {"sampleCount": 1, "aspectRatio": aspect_ratio},
                },
            )
            if resp.status_code == 200:
                preds = resp.json().get("predictions") or []
                b64 = preds[0].get("bytesBase64Encoded") if preds else None
                if b64:
                    return base64.b64decode(b64)
        return None

    async def _fetch_pollinations_image(self, prompt: str, dims: tuple[int, int]) -> bytes | None:
        encoded = urllib.parse.quote(prompt, safe="")
        url = (
            f"https://image.pollinations.ai/prompt/{encoded}"
            f"?width={dims[0]}&height={dims[1]}&nologo=true&enhance=true"
        )
        async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
            resp = await client.get(url)
            if resp.status_code == 200 and resp.content and resp.headers.get("content-type", "").startswith("image/"):
                return resp.content
        return None

    async def generate_ai_image(
        self,
        *,
        user_id: str,
        workspace_id: str | None,
        prompt: str,
        preset: str = "instagram_portrait",
        style: str = "editorial",
        brand_id: str | None = None,
        provider: str = "auto",
        base_url: str = "",
    ) -> dict[str, Any]:
        """Generate an AI image for social publishing and save it to Media Library."""
        dims = DIMENSION_PRESETS.get(preset)
        if not dims:
            raise HTTPException(400, f"Unknown dimension preset '{preset}'")

        resolved_brand, brand_name, _ = self._resolve_brand_theme(user_id, workspace_id, brand_id, "#FF793D")
        style_hints = {
            "photorealistic": "photorealistic commercial photography, crisp natural lighting, high detail",
            "editorial": "modern editorial brand photography, clean composition, studio lighting",
            "minimal_product": "minimalist product showcase, soft shadows, clean modern backdrop",
            "illustration": "clean modern vector editorial illustration, bold shapes, cohesive palette",
            "cinematic": "cinematic 35mm film still, dramatic lighting, shallow depth of field",
        }
        full_prompt = f"{prompt.strip()}. Style: {style_hints.get(style, style_hints['editorial'])}. Brand context: {brand_name}. No watermarks."

        if provider == "gemini" and not (self.config.gemini_api_key or "").strip():
            raise HTTPException(400, "GEMINI_API_KEY is not configured for Gemini image generation")

        raw_bytes: bytes | None = None
        used_provider = ""
        if provider in ("auto", "gemini"):
            try:
                raw_bytes = await self._fetch_gemini_image(full_prompt, preset)
                if raw_bytes:
                    used_provider = "gemini"
            except Exception:
                raw_bytes = None
        if raw_bytes is None and provider in ("auto", "pollinations"):
            try:
                raw_bytes = await self._fetch_pollinations_image(full_prompt, dims)
                if raw_bytes:
                    used_provider = "pollinations"
            except Exception:
                raw_bytes = None

        if not raw_bytes:
            raise HTTPException(502, "AI image generation failed across available providers; please try again.")

        try:
            with Image.open(io.BytesIO(raw_bytes)) as img:
                fitted = ImageOps.fit(img.convert("RGB"), dims, method=Image.Resampling.LANCZOS)
                out_buf = io.BytesIO()
                fitted.save(out_buf, format="PNG", optimize=True)
                out_bytes = out_buf.getvalue()
        except Exception as exc:
            raise HTTPException(400, f"Generated image could not be processed: {exc}") from exc

        asset = self.storage.store_bytes_directly(
            user_id=user_id,
            workspace_id=workspace_id,
            brand_id=resolved_brand,
            original_filename=f"ai_{used_provider}_{preset}_{dims[0]}x{dims[1]}.png",
            declared_mime="image/png",
            data=out_bytes,
            base_url=base_url,
        )
        return {
            "preset": preset,
            "dimensions": f"{dims[0]}x{dims[1]}",
            "provider": used_provider,
            "style": style,
            "asset": asset,
        }

    def generate_image_to_reel(
        self,
        *,
        user_id: str,
        workspace_id: str | None,
        media_asset_id: str,
        hook_text: str = "",
        cta_text: str = "",
        duration_seconds: int = 6,
        motion: str = "zoom_in",
        brand_id: str | None = None,
        accent_hex: str = "#FF793D",
        base_url: str = "",
    ) -> dict[str, Any]:
        """Render a 9:16 vertical H.264 MP4 Reel from a static image using Pillow + ffmpeg."""
        ffmpeg_bin = shutil.which("ffmpeg")
        if not ffmpeg_bin:
            raise HTTPException(501, "ffmpeg is not available on this server to render MP4 Reels.")

        dims = (1080, 1920)
        src_asset, raw_bytes = self._load_asset_image_bytes(user_id, workspace_id, media_asset_id)
        resolved_brand, brand_name, accent = self._resolve_brand_theme(
            user_id, workspace_id, brand_id or src_asset.brand_id, accent_hex
        )

        try:
            with Image.open(io.BytesIO(raw_bytes)) as img:
                canvas = ImageOps.fit(img.convert("RGB"), dims, method=Image.Resampling.LANCZOS)
        except Exception as exc:
            raise HTTPException(400, f"Could not decode source image: {exc}") from exc

        draw = ImageDraw.Draw(canvas)
        if hook_text.strip():
            draw.rectangle([(48, 120), (dims[0] - 48, 390)], fill=(13, 19, 29))
            draw.rectangle([(48, 120), (dims[0] - 48, 132)], fill=accent)
            eyebrow_font = _scaled_font(26)
            hook_font = _scaled_font(48)
            draw.text((80, 154), brand_name.upper()[:36], fill=accent, font=eyebrow_font)
            y_pos = 204
            for line in _wrap_text(hook_text.strip(), max_chars=28)[:3]:
                draw.text((80, y_pos), line, fill=(244, 247, 250), font=hook_font)
                y_pos += 56

        if cta_text.strip():
            draw.rectangle([(48, dims[1] - 250), (dims[0] - 48, dims[1] - 110)], fill=(13, 19, 29))
            draw.rectangle([(48, dims[1] - 250), (62, dims[1] - 110)], fill=accent)
            cta_font = _scaled_font(34)
            draw.text((84, dims[1] - 200), cta_text.strip()[:54], fill=(244, 247, 250), font=cta_font)

        total_frames = max(90, int(duration_seconds) * 30)
        if motion == "zoom_out":
            zp = f"zoompan=z='if(lte(on,1),1.15,max(1.0,zoom-0.0008))':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={total_frames}:s=1080x1920:fps=30"
        elif motion == "pan_up":
            zp = f"zoompan=z='1.12':x='iw/2-(iw/zoom/2)':y='max(0,ih-ih/zoom-on*0.6)':d={total_frames}:s=1080x1920:fps=30"
        elif motion == "static":
            zp = "scale=1080:1920"
        else:
            zp = f"zoompan=z='min(zoom+0.0008,1.15)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={total_frames}:s=1080x1920:fps=30"

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            frame_path = tmp / "frame.png"
            out_path = tmp / "reel.mp4"
            canvas.save(frame_path, format="PNG")
            cmd = [
                ffmpeg_bin,
                "-y",
                "-loop",
                "1",
                "-i",
                str(frame_path),
                "-vf",
                f"scale=1200:2133,{zp}" if motion != "static" else zp,
                "-t",
                str(duration_seconds),
                "-r",
                "30",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(out_path),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)
            if proc.returncode != 0 or not out_path.is_file():
                raise HTTPException(502, f"ffmpeg failed to render Reel: {(proc.stderr or '')[-200:]}")
            mp4_bytes = out_path.read_bytes()

        asset = self.storage.store_bytes_directly(
            user_id=user_id,
            workspace_id=workspace_id,
            brand_id=resolved_brand,
            original_filename=f"reel_{motion}_{duration_seconds}s.mp4",
            declared_mime="video/mp4",
            data=mp4_bytes,
            base_url=base_url,
        )
        return {
            "dimensions": "1080x1920",
            "duration_seconds": duration_seconds,
            "motion": motion,
            "asset": asset,
        }

    def auto_fit_video_bytes(
        self,
        *,
        user_id: str,
        workspace_id: str | None,
        raw_bytes: bytes,
        original_filename: str = "video.mp4",
        max_duration: int = 90,
        brand_id: str | None = None,
        base_url: str = "",
    ) -> dict[str, Any]:
        """Transcode an incompatible video to H.264/AAC MP4 (min 720p width, capped duration) via ffmpeg."""
        ffmpeg_bin = shutil.which("ffmpeg")
        if not ffmpeg_bin:
            raise HTTPException(501, "ffmpeg is not available on this server to auto-fit videos.")
        if not raw_bytes:
            raise HTTPException(400, "Empty video file.")

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            in_path = tmp / "input.bin"
            out_path = tmp / "fitted.mp4"
            in_path.write_bytes(raw_bytes)
            cmd = [
                ffmpeg_bin,
                "-y",
                "-i",
                str(in_path),
                "-t",
                str(max_duration),
                "-vf",
                "scale='max(720,iw)':'-2'",
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "23",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-movflags",
                "+faststart",
                str(out_path),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=False)
            if proc.returncode != 0 or not out_path.is_file():
                raise HTTPException(400, f"Could not auto-fit video: {(proc.stderr or '')[-200:]}")
            fitted_bytes = out_path.read_bytes()

        stem = Path(original_filename).stem or "video"
        asset = self.storage.store_bytes_directly(
            user_id=user_id,
            workspace_id=workspace_id,
            brand_id=brand_id,
            original_filename=f"{stem}_autofit.mp4",
            declared_mime="video/mp4",
            data=fitted_bytes,
            base_url=base_url,
        )
        return {"max_duration": max_duration, "asset": asset}
