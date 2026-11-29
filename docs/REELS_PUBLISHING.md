# Instagram Publishing Engine (Reels, Photo, Carousel, Stories)

All publishing calls use `https://graph.instagram.com/{META_GRAPH_API_VERSION}/` with the decrypted Instagram Business/Creator token (`InstagramPublishingService`).

## 1. Reels Workflow (`media_type=REELS`)
1. **Validate Specs:** MP4/MOV video, duration `3s–900s` (when duration metadata is present), aspect ratio `0.4–1.91`.
2. **Create Container:** `POST /{ig_user_id}/media` with `media_type=REELS`, `video_url` (public HTTPS signed URL), `caption`, optional `cover_url`, `share_to_feed=true`.
3. **Async Polling:** Poll `GET /{container_id}?fields=status_code,status` using non-blocking `asyncio.sleep` with exponential backoff (`factor=1.8`):
   - `FINISHED` -> proceed to publish.
   - `IN_PROGRESS` / `UNKNOWN` -> continue bounded polling up to `poll_max_attempts`, else fail with `PROCESSING_TIMEOUT`.
   - `ERROR` / `EXPIRED` -> mark `FAILED` with translated user-facing error message.
   - `PUBLISHED` -> treat as already published.
4. **Publish & Verify:** `POST /{ig_user_id}/media_publish?creation_id={container_id}`, then `GET /{remote_media_id}?fields=id,permalink,media_type,timestamp` to confirm and persist `remote_media_id` and `permalink`.

## 2. Photo, Carousel & Stories
- **Photo:** `POST /{ig_user_id}/media` (`image_url`, `caption`, optional `alt_text`) -> `media_publish` -> verify.
- **Carousel:** 2–10 items (`is_carousel_item=true`, polling any video children) -> parent `media_type=CAROUSEL` (`children=...`) -> poll parent -> `media_publish` -> verify.
- **Stories:** `media_type=STORIES` for eligible Business/Creator accounts (max 60s video). Interactive stickers are not supported via basic containers.
