"""Instagram API with Instagram Login publishing engine (Photo, Reels, Carousel, Stories)."""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

import httpx

from app.config.settings import Config
from app.models.entities import InstagramAccount, MediaAsset
from app.services.instagram_oauth import INSTAGRAM_GRAPH_BASE


@dataclass
class PublishResult:
    success: bool
    status: str  # PUBLISHED | FAILED | UNCERTAIN
    container_id: str | None = None
    remote_media_id: str | None = None
    permalink: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    user_message: str | None = None


def translate_meta_error(payload: dict | None, http_status: int | None = None) -> tuple[str, str]:
    """Maps raw Meta Graph API error payloads to safe, actionable user-facing explanations."""
    err = (payload or {}).get("error") or {}
    code = str(err.get("code") or http_status or "unknown")
    subcode = str(err.get("error_subcode") or "")
    raw_msg = str(err.get("message") or "Instagram publishing request failed")
    low = raw_msg.lower()

    if code == "190" or "token" in low and ("expired" in low or "invalid" in low or "session" in low):
        return code, "Your Instagram connection expired or was revoked. Reconnect your account via Continue with Instagram."
    if code in ("10", "200", "230") or "permission" in low:
        return code, "Insufficient Instagram permissions. Reauthorize with publishing and insights scopes."
    if code == "9" or "limit" in low or subcode == "2207042":
        return code, "Daily Instagram API publishing limit reached (50 posts per 24h). Try again later."
    if subcode == "2207052" or "media url" in low or "download" in low or "fetch" in low:
        return code, "Instagram could not download the media from its HTTPS URL. Ensure storage signed URL is valid."
    if subcode == "2207026" or "aspect ratio" in low:
        return code, "Invalid media aspect ratio or unsupported format for this Instagram placement."
    if "duration" in low:
        return code, "Video duration exceeds Instagram requirements (Reels: 3s–15m, Stories: up to 60s)."
    if subcode == "2207027" or "not ready" in low:
        return code, "Media container is still processing or failed transcoding on Instagram."
    if code in ("4", "17", "32", "613") or "rate" in low:
        return code, "Instagram API rate limit temporarily reached. Job will retry automatically."

    return code, f"Instagram API error ({code}): {raw_msg[:240]}"


class InstagramPublishingService:
    def __init__(
        self,
        config: Config,
        transport: httpx.AsyncBaseTransport | None = None,
        *,
        poll_initial_delay: float = 2.0,
        poll_max_delay: float = 20.0,
        poll_max_attempts: int = 18,
    ) -> None:
        self.config = config
        self.transport = transport
        self.poll_initial_delay = poll_initial_delay
        self.poll_max_delay = poll_max_delay
        self.poll_max_attempts = poll_max_attempts

    def _base(self) -> str:
        return f"{INSTAGRAM_GRAPH_BASE}/{self.config.meta_graph_api_version}"

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=45.0, transport=self.transport, follow_redirects=False)

    @staticmethod
    def validate_reel_asset(asset: MediaAsset) -> None:
        if asset.media_kind != "video" or asset.mime_type not in ("video/mp4", "video/quicktime"):
            raise ValueError("Instagram Reels require an MP4 or MOV video asset.")
        if asset.duration_seconds is not None:
            if asset.duration_seconds < 3.0:
                raise ValueError("Instagram Reels must be at least 3 seconds long.")
            if asset.duration_seconds > 900.0:
                raise ValueError("Instagram Reels cannot exceed 15 minutes (900 seconds).")
        if asset.width and asset.height:
            ratio = asset.width / asset.height
            if ratio < 0.4 or ratio > 1.91:
                raise ValueError("Instagram Reels aspect ratio must be between 9:16 and 1.91:1.")

    @staticmethod
    def validate_story_asset(account: InstagramAccount, asset: MediaAsset) -> None:
        acct_type = (account.account_type or "").strip().lower()
        if acct_type not in ("business", "media_creator", "creator"):
            raise ValueError("Instagram Stories publishing requires a Business or Creator account.")
        if asset.media_kind == "video" and asset.duration_seconds is not None and asset.duration_seconds > 60.0:
            raise ValueError("Instagram Stories video cannot exceed 60 seconds.")

    async def check_publishing_limit(self, ig_user_id: str, access_token: str) -> dict:
        async with self._client() as client:
            resp = await client.get(
                f"{self._base()}/{ig_user_id}/content_publishing_limit",
                params={"fields": "config,quota_usage", "access_token": access_token},
            )
            if resp.status_code != 200:
                return {"available": True, "quota_usage": None}
            data = resp.json().get("data", [])
            entry = data[0] if data else {}
            usage = entry.get("quota_usage")
            quota_total = (entry.get("config") or {}).get("quota_total", 50)
            return {
                "available": True if usage is None else int(usage) < int(quota_total),
                "quota_usage": usage,
                "quota_total": quota_total,
            }

    async def create_container(self, ig_user_id: str, access_token: str, params: dict[str, Any]) -> tuple[str | None, dict | None, int]:
        payload = {k: v for k, v in params.items() if v is not None and v != ""}
        payload["access_token"] = access_token
        async with self._client() as client:
            resp = await client.post(f"{self._base()}/{ig_user_id}/media", data=payload)
            try:
                data = resp.json()
            except Exception:
                data = {}
            if resp.status_code == 200 and "id" in data:
                return str(data["id"]), data, resp.status_code
            return None, data, resp.status_code

    async def get_container_status(self, container_id: str, access_token: str) -> tuple[str, dict]:
        async with self._client() as client:
            resp = await client.get(
                f"{self._base()}/{container_id}",
                params={"fields": "status_code,status", "access_token": access_token},
            )
            try:
                data = resp.json()
            except Exception:
                data = {}
            if resp.status_code != 200:
                return "HTTP_ERROR", data
            return str(data.get("status_code") or "UNKNOWN").upper(), data

    async def poll_container_until_ready(self, container_id: str, access_token: str) -> PublishResult | None:
        """Polls container status with exponential backoff. Returns None when FINISHED, else failure PublishResult."""
        delay = self.poll_initial_delay
        for attempt in range(1, self.poll_max_attempts + 1):
            status_code, payload = await self.get_container_status(container_id, access_token)
            if status_code == "FINISHED":
                return None
            if status_code == "PUBLISHED":
                return PublishResult(
                    success=True,
                    status="PUBLISHED",
                    container_id=container_id,
                )
            if status_code == "ERROR":
                code, msg = translate_meta_error(payload)
                return PublishResult(
                    success=False,
                    status="FAILED",
                    container_id=container_id,
                    error_code=code,
                    error_message=str(payload.get("status") or "Media processing failed"),
                    user_message=msg,
                )
            if status_code == "EXPIRED":
                return PublishResult(
                    success=False,
                    status="FAILED",
                    container_id=container_id,
                    error_code="CONTAINER_EXPIRED",
                    error_message="Media container expired before publishing",
                    user_message="Media container expired (24h window exceeded). Please retry publishing.",
                )
            if status_code in ("IN_PROGRESS", "UNKNOWN", "HTTP_ERROR"):
                if attempt == self.poll_max_attempts:
                    return PublishResult(
                        success=False,
                        status="FAILED",
                        container_id=container_id,
                        error_code="PROCESSING_TIMEOUT",
                        error_message=f"Container {container_id} timed out in state {status_code}",
                        user_message="Instagram media processing timed out. Please retry or check video encoding.",
                    )
                await asyncio.sleep(delay)
                delay = min(self.poll_max_delay, delay * 1.8)
        return PublishResult(
            success=False,
            status="FAILED",
            container_id=container_id,
            error_code="PROCESSING_TIMEOUT",
            error_message="Container polling exceeded max attempts",
            user_message="Instagram media processing timed out.",
        )

    async def publish_container_and_verify(
        self,
        ig_user_id: str,
        access_token: str,
        container_id: str,
    ) -> PublishResult:
        try:
            async with self._client() as client:
                pub_resp = await client.post(
                    f"{self._base()}/{ig_user_id}/media_publish",
                    data={"creation_id": container_id, "access_token": access_token},
                )
                try:
                    pub_json = pub_resp.json()
                except Exception:
                    pub_json = {}

                if pub_resp.status_code != 200 or "id" not in pub_json:
                    code, msg = translate_meta_error(pub_json, pub_resp.status_code)
                    return PublishResult(
                        success=False,
                        status="FAILED",
                        container_id=container_id,
                        error_code=code,
                        error_message=str((pub_json.get("error") or {}).get("message") or f"HTTP {pub_resp.status_code}"),
                        user_message=msg,
                    )

                remote_media_id = str(pub_json["id"])
                permalink = None
                verify_resp = await client.get(
                    f"{self._base()}/{remote_media_id}",
                    params={"fields": "id,permalink,media_type,timestamp", "access_token": access_token},
                )
                if verify_resp.status_code == 200:
                    v_json = verify_resp.json()
                    permalink = v_json.get("permalink")

                return PublishResult(
                    success=True,
                    status="PUBLISHED",
                    container_id=container_id,
                    remote_media_id=remote_media_id,
                    permalink=permalink,
                )
        except (httpx.TimeoutException, httpx.RequestError) as exc:
            # Uncertain outcome: request may have completed on Meta side before timeout
            return PublishResult(
                success=False,
                status="UNCERTAIN",
                container_id=container_id,
                error_code="NETWORK_UNCERTAIN",
                error_message=str(exc),
                user_message="Network timeout during Instagram publish; reconciliation required before retrying.",
            )

    async def reconcile_container_and_media(
        self,
        ig_user_id: str,
        access_token: str,
        container_id: str,
    ) -> dict[str, str | None]:
        """Checks container status and recent published media to verify external post ID & permalink."""
        status_code, payload = await self.get_container_status(container_id, access_token)
        remote_media_id = payload.get("id") if status_code == "PUBLISHED" and payload.get("id") != container_id else None
        permalink = None
        if status_code == "PUBLISHED":
            try:
                async with self._client() as client:
                    media_resp = await client.get(
                        f"{self._base()}/{ig_user_id}/media",
                        params={"fields": "id,permalink,timestamp", "limit": 10, "access_token": access_token},
                    )
                    if media_resp.status_code == 200:
                        items = media_resp.json().get("data") or []
                        if items:
                            remote_media_id = str(items[0].get("id") or "") or remote_media_id
                            permalink = items[0].get("permalink")
            except Exception:
                pass
        return {
            "status_code": status_code,
            "remote_media_id": remote_media_id,
            "permalink": permalink,
        }

    async def publish_photo(
        self,
        *,
        account: InstagramAccount,
        access_token: str,
        image_url: str,
        caption: str,
        alt_text: str | None = None,
        on_container_created: Callable[[str], Awaitable[None]] | None = None,
    ) -> PublishResult:
        if not image_url.startswith("https://") and not (self.config.allow_http_upstream and image_url.startswith("http://")):
            return PublishResult(
                success=False,
                status="FAILED",
                error_code="INVALID_MEDIA_URL",
                error_message="Public HTTPS media URL required for Instagram publishing",
                user_message="Invalid media URL: Instagram requires a publicly accessible HTTPS URL.",
            )
        container_id, err_data, status_code = await self.create_container(
            account.ig_user_id,
            access_token,
            {"image_url": image_url, "caption": caption, "alt_text": alt_text},
        )
        if not container_id:
            code, msg = translate_meta_error(err_data, status_code)
            return PublishResult(
                success=False,
                status="FAILED",
                error_code=code,
                error_message=str(((err_data or {}).get("error") or {}).get("message") or "Container creation failed"),
                user_message=msg,
            )
        if on_container_created:
            await on_container_created(container_id)
        return await self.publish_container_and_verify(account.ig_user_id, access_token, container_id)

    async def publish_reel(
        self,
        *,
        account: InstagramAccount,
        access_token: str,
        asset: MediaAsset,
        video_url: str,
        caption: str,
        cover_url: str | None = None,
        share_to_feed: bool = True,
        on_container_created: Callable[[str], Awaitable[None]] | None = None,
    ) -> PublishResult:
        try:
            self.validate_reel_asset(asset)
        except ValueError as exc:
            return PublishResult(
                success=False,
                status="FAILED",
                error_code="INVALID_REEL_SPECS",
                error_message=str(exc),
                user_message=str(exc),
            )
        if not video_url.startswith("https://") and not (self.config.allow_http_upstream and video_url.startswith("http://")):
            return PublishResult(
                success=False,
                status="FAILED",
                error_code="INVALID_MEDIA_URL",
                error_message="Public HTTPS video URL required for Instagram Reels",
                user_message="Invalid media URL: Instagram requires a publicly accessible HTTPS video URL.",
            )

        container_id, err_data, status_code = await self.create_container(
            account.ig_user_id,
            access_token,
            {
                "media_type": "REELS",
                "video_url": video_url,
                "caption": caption,
                "cover_url": cover_url,
                "share_to_feed": "true" if share_to_feed else "false",
            },
        )
        if not container_id:
            code, msg = translate_meta_error(err_data, status_code)
            return PublishResult(
                success=False,
                status="FAILED",
                error_code=code,
                error_message=str(((err_data or {}).get("error") or {}).get("message") or "Reels container creation failed"),
                user_message=msg,
            )
        if on_container_created:
            await on_container_created(container_id)

        poll_err = await self.poll_container_until_ready(container_id, access_token)
        if poll_err is not None:
            return poll_err

        return await self.publish_container_and_verify(account.ig_user_id, access_token, container_id)

    async def publish_carousel(
        self,
        *,
        account: InstagramAccount,
        access_token: str,
        items: list[tuple[MediaAsset, str]],
        caption: str,
        on_container_created: Callable[[str], Awaitable[None]] | None = None,
    ) -> PublishResult:
        if len(items) < 2 or len(items) > 10:
            return PublishResult(
                success=False,
                status="FAILED",
                error_code="INVALID_CAROUSEL_COUNT",
                error_message="Instagram Carousel requires between 2 and 10 media items",
                user_message="Carousels must contain 2 to 10 photos or videos.",
            )

        child_ids: list[str] = []
        for asset, url in items:
            params: dict[str, Any] = {"is_carousel_item": "true"}
            if asset.media_kind == "video":
                params["media_type"] = "VIDEO"
                params["video_url"] = url
            else:
                params["image_url"] = url
            cid, err_data, status_code = await self.create_container(account.ig_user_id, access_token, params)
            if not cid:
                code, msg = translate_meta_error(err_data, status_code)
                return PublishResult(
                    success=False,
                    status="FAILED",
                    error_code=code,
                    error_message=str(((err_data or {}).get("error") or {}).get("message") or "Carousel item failed"),
                    user_message=msg,
                )
            if asset.media_kind == "video":
                poll_err = await self.poll_container_until_ready(cid, access_token)
                if poll_err is not None:
                    return poll_err
            child_ids.append(cid)

        parent_id, err_data, status_code = await self.create_container(
            account.ig_user_id,
            access_token,
            {
                "media_type": "CAROUSEL",
                "children": ",".join(child_ids),
                "caption": caption,
            },
        )
        if not parent_id:
            code, msg = translate_meta_error(err_data, status_code)
            return PublishResult(
                success=False,
                status="FAILED",
                error_code=code,
                error_message=str(((err_data or {}).get("error") or {}).get("message") or "Carousel parent container failed"),
                user_message=msg,
            )
        if on_container_created:
            await on_container_created(parent_id)

        poll_err = await self.poll_container_until_ready(parent_id, access_token)
        if poll_err is not None:
            return poll_err

        return await self.publish_container_and_verify(account.ig_user_id, access_token, parent_id)

    async def publish_story(
        self,
        *,
        account: InstagramAccount,
        access_token: str,
        asset: MediaAsset,
        media_url: str,
        on_container_created: Callable[[str], Awaitable[None]] | None = None,
    ) -> PublishResult:
        try:
            self.validate_story_asset(account, asset)
        except ValueError as exc:
            return PublishResult(
                success=False,
                status="FAILED",
                error_code="STORY_UNSUPPORTED",
                error_message=str(exc),
                user_message=str(exc),
            )

        params: dict[str, Any] = {"media_type": "STORIES"}
        if asset.media_kind == "video":
            params["video_url"] = media_url
        else:
            params["image_url"] = media_url

        container_id, err_data, status_code = await self.create_container(account.ig_user_id, access_token, params)
        if not container_id:
            code, msg = translate_meta_error(err_data, status_code)
            return PublishResult(
                success=False,
                status="FAILED",
                error_code=code,
                error_message=str(((err_data or {}).get("error") or {}).get("message") or "Story container creation failed"),
                user_message=msg,
            )
        if on_container_created:
            await on_container_created(container_id)
        if asset.media_kind == "video":
            poll_err = await self.poll_container_until_ready(container_id, access_token)
            if poll_err is not None:
                return poll_err

        return await self.publish_container_and_verify(account.ig_user_id, access_token, container_id)
