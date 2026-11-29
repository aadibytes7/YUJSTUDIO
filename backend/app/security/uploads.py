"""Media upload validation, path traversal prevention, and signed local URL helpers."""
from __future__ import annotations

import hashlib
import hmac
import io
import re
import secrets
import time
from pathlib import Path
from PIL import Image

ALLOWED_IMAGE_TYPES: dict[str, str] = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}

ALLOWED_VIDEO_TYPES: dict[str, str] = {
    "video/mp4": "mp4",
    "video/quicktime": "mov",
}

SAFE_STORED_FILENAME = re.compile(r"^[a-f0-9]{16,64}\.(jpg|jpeg|png|webp|mp4|mov)$")


class MediaValidationError(ValueError):
    """Raised when uploaded media fails MIME, signature, size, or dimension checks."""


def sanitize_storage_filename(filename: str, base_dir: Path) -> Path:
    if not filename or "/" in filename or "\\" in filename or ".." in filename:
        raise MediaValidationError("Invalid filename")
    if not SAFE_STORED_FILENAME.fullmatch(filename):
        raise MediaValidationError("Disallowed or malformed storage identifier")
    resolved_base = base_dir.resolve()
    candidate = (resolved_base / filename).resolve()
    if not candidate.is_relative_to(resolved_base):
        raise MediaValidationError("Path traversal blocked")
    return candidate


def generate_object_key(user_id: str, brand_id: str, ext: str) -> tuple[str, str]:
    clean_ext = ext.lower().lstrip(".")
    if clean_ext not in ("jpg", "png", "webp", "mp4", "mov"):
        raise MediaValidationError(f"Unsupported extension: {ext}")
    file_id = secrets.token_hex(16)
    stored_name = f"{file_id}.{clean_ext}"
    object_key = f"tenants/{user_id}/brands/{brand_id}/{stored_name}"
    return stored_name, object_key


def _detect_magic_mime(data: bytes) -> str | None:
    if len(data) < 12:
        return None
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[4:8] == b"ftyp":
        brand = data[8:12]
        if brand in (b"qt  ", b"moov"):
            return "video/quicktime"
        return "video/mp4"
    return None


def validate_media_bytes(
    data: bytes,
    declared_mime: str,
    *,
    max_image_bytes: int = 8 * 1024 * 1024,
    max_video_bytes: int = 300 * 1024 * 1024,
) -> dict:
    if not data:
        raise MediaValidationError("Uploaded media file is empty")

    normalized_declared = (declared_mime or "").split(";")[0].strip().lower()
    if normalized_declared == "image/jpg":
        normalized_declared = "image/jpeg"

    detected_mime = _detect_magic_mime(data)
    if not detected_mime:
        raise MediaValidationError("Unsupported or unrecognized file signature")

    if normalized_declared and normalized_declared != detected_mime:
        # Allow mp4/quicktime interchange only between MP4/MOV
        if not ({normalized_declared, detected_mime} <= {"video/mp4", "video/quicktime"}):
            raise MediaValidationError(
                f"File signature ({detected_mime}) does not match declared MIME ({normalized_declared})"
            )

    sha256 = hashlib.sha256(data).hexdigest()

    if detected_mime in ALLOWED_IMAGE_TYPES:
        if len(data) > max_image_bytes:
            raise MediaValidationError(f"Image exceeds max size limit ({max_image_bytes // (1024 * 1024)} MB)")
        try:
            with Image.open(io.BytesIO(data)) as img:
                img.verify()
            with Image.open(io.BytesIO(data)) as img2:
                width, height = img2.size
        except Exception as exc:
            raise MediaValidationError("Corrupted or invalid image file") from exc

        if width < 320 or height < 320:
            raise MediaValidationError("Instagram requires image width and height >= 320px")
        aspect = width / height
        if aspect < 0.75 or aspect > 2.0:
            # 4:5 (0.8) to 1.91:1; allow tiny margin, Stories can be 9:16 (0.5625)
            if aspect < 0.5 or aspect > 2.0:
                raise MediaValidationError("Unsupported image aspect ratio for Instagram publishing")
        return {
            "media_kind": "image",
            "mime_type": detected_mime,
            "ext": ALLOWED_IMAGE_TYPES[detected_mime],
            "size_bytes": len(data),
            "width": width,
            "height": height,
            "sha256": sha256,
        }

    if detected_mime in ALLOWED_VIDEO_TYPES:
        if len(data) > max_video_bytes:
            raise MediaValidationError(f"Video exceeds max size limit ({max_video_bytes // (1024 * 1024)} MB)")
        return {
            "media_kind": "video",
            "mime_type": detected_mime,
            "ext": ALLOWED_VIDEO_TYPES[detected_mime],
            "size_bytes": len(data),
            "width": None,
            "height": None,
            "sha256": sha256,
        }

    raise MediaValidationError(f"Unsupported MIME type: {detected_mime}")


def sign_local_media_url(secret: str, filename: str, ttl_seconds: int = 3600) -> tuple[int, str]:
    exp = int(time.time()) + ttl_seconds
    payload = f"{filename}:{exp}".encode("utf-8")
    sig = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    return exp, sig


def verify_local_media_signature(secret: str, filename: str, exp: int, sig: str) -> bool:
    if exp < int(time.time()):
        return False
    expected = hmac.new(secret.encode("utf-8"), f"{filename}:{exp}".encode("utf-8"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, sig or "")
