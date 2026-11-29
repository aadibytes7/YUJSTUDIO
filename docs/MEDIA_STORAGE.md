# Media Storage Architecture

## 1. Direct-to-Cloud Signed Upload Flow
1. Browser requests `POST /api/v1/media/upload-url` with `filename`, `mime_type`, `size_bytes`, and optional `brand_id`.
2. Backend validates MIME allowlist (`image/jpeg`, `image/png`, `image/webp`, `video/mp4`, `video/quicktime`) and size limits (`MAX_IMAGE_BYTES`, `MAX_VIDEO_BYTES`, supporting large Reels videos without buffering them through FastAPI).
3. Backend creates a `MediaAsset` (`status="pending_upload"`) with tenant-isolated key `tenants/{user_id}/brands/{brand_id}/{random_hex}.{ext}` and returns a signed upload URL (Supabase Storage `create_signed_upload_url` in production, or HMAC-signed local upload URL in dev/test).
4. Browser `PUT`s media bytes directly to storage with real `XHR` upload progress.
5. Browser calls `POST /api/v1/media/finalize`. Backend validates magic-byte signatures, image dimensions (`>= 320px`), and generates a bounded-TTL HTTPS signed URL (`MEDIA_SIGNED_URL_TTL`, default 3600s) for Meta's media crawler.

## 2. Cleanup
- Background task `cleanup_abandoned_media` marks `pending_upload` records older than 24 hours as `abandoned` and removes orphaned objects.
