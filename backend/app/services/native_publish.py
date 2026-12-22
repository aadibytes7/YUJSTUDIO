"""Native media uploads. Never downgrade an approved creative to a different format.

Only URLs created by the server's media storage service may be passed here.
Unknown outcomes after a publication request must be reconciled, not retried.
"""
from __future__ import annotations

from datetime import datetime, timezone
import asyncio
import json
import os
import tempfile
from contextlib import asynccontextmanager
from urllib.parse import quote, urlsplit

import httpx


class NativePublishError(Exception):
    def __init__(self, code: str, message: str, uncertain: bool = False):
        super().__init__(message)
        self.code, self.message, self.uncertain = code, message, uncertain


def _https(url: str, suffixes: tuple[str, ...] = ()) -> str:
    p = urlsplit(url)
    host = p.hostname or ""
    if p.scheme != "https" or not host or p.username or p.password:
        raise NativePublishError("INVALID_URL", "A valid HTTPS media or upload URL is required")
    if suffixes and not any(host == s or host.endswith("." + s) for s in suffixes):
        raise NativePublishError("INVALID_UPLOAD_HOST", "Unexpected provider upload host")
    return url


def _check(response, stage: str, *, final: bool = False) -> None:
    if not 200 <= response.status_code < 300:
        ambiguous = final and (response.status_code >= 500 or response.status_code in (408, 409))
        raise NativePublishError("REMOTE_HTTP_" + str(response.status_code), f"{stage}: HTTP {response.status_code}", ambiguous)


def _json(response, stage: str, *, final: bool = False) -> dict:
    _check(response, stage, final=final)
    try:
        obj = response.json()
        if not isinstance(obj, dict):
            raise ValueError()
        return obj
    except (ValueError, TypeError) as exc:
        raise NativePublishError("INVALID_PROVIDER_RESPONSE", f"{stage}: missing valid provider response", final) from exc


async def _final(client, method: str, url: str, **kwargs):
    try:
        response = await client.request(method, url, **kwargs)
    except httpx.RequestError as exc:
        raise NativePublishError("NETWORK_UNCERTAIN", "Publication request outcome unknown; reconcile before retrying", True) from exc
    _check(response, "publication", final=True)
    return response


def _receipt(platform: str, ident: str, permalink: str, **extra) -> dict:
    if not ident:
        raise NativePublishError("MISSING_REMOTE_ID", "Provider did not return a publication identifier", True)
    return {"remote_media_id": ident, "permalink": permalink,
            "receipt": {"platform": platform, "remote_id": ident, **extra}}


@asynccontextmanager
async def _media_file(client, url: str, limit: int):
    # Bounded spool; no unbounded memory allocation or automatic redirects.
    _https(url)
    with tempfile.SpooledTemporaryFile(max_size=8 * 1024 * 1024, mode="w+b") as file:
        total = 0
        async with client.stream("GET", url) as response:
            _check(response, "media download")
            mime = response.headers.get("content-type", "application/octet-stream").split(";")[0]
            async for chunk in response.aiter_bytes(1024 * 1024):
                total += len(chunk)
                if total > limit:
                    raise NativePublishError("MEDIA_TOO_LARGE", f"Media exceeds {limit // (1024 * 1024)} MiB hotfix limit")
                file.write(chunk)
        if not total:
            raise NativePublishError("EMPTY_MEDIA", "Media file is empty")
        file.seek(0)
        yield file, total, mime


async def publish_facebook(client, version, page_id, token, kind, urls, caption):
    root = f"https://graph.facebook.com/{version}/{page_id}"
    headers = {"Authorization": f"Bearer {token}"}
    if kind == "text":
        res = await _final(client, "POST", root + "/feed", data={"message": caption}, headers=headers)
    elif kind == "carousel":
        if not 2 <= len(urls) <= 10:
            raise NativePublishError("INVALID_CAROUSEL", "Facebook multi-photo posts require 2–10 photos in this integration")
        ids = []
        for url in urls:
            _https(url)
            data = _json(await client.post(root + "/photos", data={"url": url, "published": "false"}, headers=headers), "photo staging")
            if not data.get("id"):
                raise NativePublishError("PHOTO_STAGE_FAILED", "Unpublished photo identifier missing")
            ids.append(str(data["id"]))
        body = {"message": caption, **{f"attached_media[{i}]": json.dumps({"media_fbid": ident}) for i, ident in enumerate(ids)}}
        res = await _final(client, "POST", root + "/feed", data=body, headers=headers)
    elif kind == "image" and len(urls) == 1:
        res = await _final(client, "POST", root + "/photos", data={"url": _https(urls[0]), "caption": caption}, headers=headers)
    elif kind in {"reel", "short_form_video"} and len(urls) == 1:
        # Explicit native reel workflow, not a generic video post.
        init = _json(await client.post(root + "/video_reels", data={"upload_phase": "start"}, headers=headers), "reel initialize")
        video_id = str(init.get("video_id") or "")
        if not video_id or not init.get("upload_url"):
            raise NativePublishError("REEL_INIT_FAILED", "Missing Facebook reel upload session")
        upload = _https(init["upload_url"], ("facebook.com", "fbcdn.net"))
        _check(await client.post(upload, headers={"Authorization": f"OAuth {token}", "file_url": _https(urls[0])}), "reel upload")
        res = await _final(client, "POST", root + "/video_reels", data={"upload_phase": "finish", "video_id": video_id, "video_state": "PUBLISHED", "description": caption}, headers=headers)
        finish = _json(res, "reel finalize", final=True)
        if not finish.get("success"):
            raise NativePublishError("REEL_UNCONFIRMED", "Facebook reel finalize not confirmed", True)
        # A successful finish can mean processing has started, not public publication.
        check = await client.get(f"https://graph.facebook.com/{version}/{video_id}", params={"fields": "status,permalink_url"}, headers=headers)
        status = _json(check, "reel status", final=True)
        state = status.get("status") or {}
        phase = state.get("publishing_phase") or {}
        if not status.get("permalink_url") or phase.get("status") not in {"complete", "completed"}:
            raise NativePublishError("REEL_PROCESSING", "Reel accepted but public publication is unconfirmed; reconcile manually", True)
        return _receipt("facebook", video_id, status["permalink_url"], page_id=page_id)
    else:
        raise NativePublishError("INVALID_MEDIA", "Unsupported or missing Facebook media")
    data = _json(res, "Facebook publication", final=True)
    ident = str(data.get("post_id") or data.get("id") or "")
    return _receipt("facebook", ident, f"https://www.facebook.com/{ident}", page_id=page_id)


async def _linkedin_wait(client, path, ident, headers):
    for _ in range(8):
        data = _json(await client.get(f"https://api.linkedin.com/rest/{path}/{quote(ident, safe='')}", headers=headers), "LinkedIn media status")
        if data.get("status") == "AVAILABLE":
            return
        if data.get("status") in {"PROCESSING_FAILED", "ERROR"}:
            raise NativePublishError("MEDIA_PROCESSING_FAILED", "LinkedIn media processing failed")
        await asyncio.sleep(2)
    raise NativePublishError("MEDIA_PROCESSING_PENDING", "LinkedIn media is not ready; no post was dispatched")


async def publish_linkedin(client, author, token, kind, urls, caption, alt_text=None):
    if not author.startswith(("urn:li:person:", "urn:li:organization:")):
        raise NativePublishError("INVALID_AUTHOR", "Select a verified LinkedIn person or organization")
    version = os.getenv("LINKEDIN_API_VERSION", "202609")
    headers = {"Authorization": f"Bearer {token}", "Linkedin-Version": version, "X-Restli-Protocol-Version": "2.0.0"}
    payload = {"author": author, "commentary": caption, "visibility": "PUBLIC", "distribution": {"feedDistribution": "MAIN_FEED", "targetEntities": [], "thirdPartyDistributionChannels": []}, "lifecycleState": "PUBLISHED", "isReshareDisabledByAuthor": False}
    if kind in {"image", "carousel"}:
        if (kind == "image" and len(urls) != 1) or (kind == "carousel" and not 2 <= len(urls) <= 20):
            raise NativePublishError("INVALID_MEDIA", "LinkedIn image count does not match the chosen format")
        images = []
        for url in urls:
            init = _json(await client.post("https://api.linkedin.com/rest/images?action=initializeUpload", json={"initializeUploadRequest": {"owner": author}}, headers=headers), "image initialize")["value"]
            upload = _https(init["uploadUrl"], ("linkedin.com", "licdn.com"))
            async with _media_file(client, url, 20 * 1024**2) as (file, size, mime):
                _check(await client.put(upload, content=file.read(), headers={"Authorization": f"Bearer {token}", "Content-Type": mime, "Content-Length": str(size)}), "image upload")
            await _linkedin_wait(client, "images", init["image"], headers)
            images.append({"id": init["image"], **({"altText": alt_text[:120]} if alt_text else {})})
        payload["content"] = {"media": images[0]} if kind == "image" else {"multiImage": {"images": images}}
    elif kind == "short_form_video" and len(urls) == 1:
        async with _media_file(client, urls[0], 200 * 1024**2) as (file, size, _):
            init = _json(await client.post("https://api.linkedin.com/rest/videos?action=initializeUpload", headers=headers, json={"initializeUploadRequest": {"owner": author, "fileSizeBytes": size, "uploadCaptions": False, "uploadThumbnail": False}}), "video initialize")["value"]
            etags = []
            offset = 0
            for part in init["uploadInstructions"]:
                first, last = int(part["firstByte"]), min(int(part["lastByte"]), size - 1)
                if first != offset or last < first or last-first+1 > 16*1024**2:
                    raise NativePublishError("INVALID_UPLOAD_RANGE", "Unexpected LinkedIn upload range")
                file.seek(first)
                upload = _https(part["uploadUrl"], ("linkedin.com", "licdn.com"))
                r = await client.put(upload, content=file.read(last-first+1), headers={"Content-Type": "application/octet-stream"})
                _check(r, "video part upload")
                etag = r.headers.get("etag")
                if not etag:
                    raise NativePublishError("MISSING_ETAG", "LinkedIn upload part receipt missing")
                etags.append(etag.strip('"'))
                offset = last + 1
            if offset != size:
                raise NativePublishError("INCOMPLETE_UPLOAD", "LinkedIn video was not fully uploaded")
            _check(await client.post("https://api.linkedin.com/rest/videos?action=finalizeUpload", headers=headers, json={"finalizeUploadRequest": {"video": init["video"], "uploadToken": init.get("uploadToken", ""), "uploadedPartIds": etags}}), "video finalize")
        await _linkedin_wait(client, "videos", init["video"], headers)
        payload["content"] = {"media": {"id": init["video"], "title": (caption.splitlines() or ["Video"])[0][:100]}}
    elif kind != "text":
        raise NativePublishError("INVALID_MEDIA", "Unsupported or missing LinkedIn media")
    res = await _final(client, "POST", "https://api.linkedin.com/rest/posts", headers=headers, json=payload)
    ident = res.headers.get("x-restli-id", "")
    if not ident and res.content:
        ident = str(_json(res, "LinkedIn post receipt", final=True).get("id") or "")
    return _receipt("linkedin", ident, f"https://www.linkedin.com/feed/update/{ident}/", author_urn=author)


async def publish_youtube(
    client,
    token,
    urls,
    caption,
    *,
    tags: list[str] | None = None,
    publish_at: str | None = None,
    made_for_kids: bool = False,
    category_id: str = "22",
    thumbnail_url: str | None = None,
):
    if len(urls) != 1:
        raise NativePublishError("INVALID_VIDEO", "YouTube requires exactly one approved video")
    headers = {"Authorization": f"Bearer {token}"}
    title = (caption.splitlines() or ["YUJ Studio Video"])[0][:95]
    snippet: dict = {"title": title, "description": caption[:4900], "categoryId": category_id}
    if tags:
        snippet["tags"] = tags
    status_payload: dict = {"privacyStatus": "private" if publish_at else "public"}
    if publish_at:
        status_payload["publishAt"] = publish_at
    if made_for_kids or publish_at:
        status_payload["selfDeclaredMadeForKids"] = made_for_kids
    async with _media_file(client, urls[0], 200 * 1024**2) as (file, size, mime):
        if mime not in {"video/mp4", "video/quicktime", "application/octet-stream"}:
            raise NativePublishError("INVALID_VIDEO", "Unsupported video MIME type")
        mime = "video/mp4" if mime == "application/octet-stream" else mime
        init = await client.post("https://www.googleapis.com/upload/youtube/v3/videos", params={"part": "snippet,status", "uploadType": "resumable"}, headers={**headers, "X-Upload-Content-Length": str(size), "X-Upload-Content-Type": mime}, json={"snippet": snippet, "status": status_payload})
        _check(init, "YouTube upload initialization")
        upload = _https(init.headers.get("location", ""), ("googleapis.com", "youtube.com"))
        offset = 0
        data = None
        while offset < size:
            chunk = file.read(min(8 * 1024**2, size-offset))
            end = offset + len(chunk) - 1
            try:
                r = await client.put(upload, content=chunk, headers={**headers, "Content-Type": mime, "Content-Length": str(len(chunk)), "Content-Range": f"bytes {offset}-{end}/{size}"})
            except httpx.RequestError as exc:
                raise NativePublishError("YOUTUBE_UPLOAD_UNCERTAIN", "Video upload outcome unknown; reconcile session before retrying", True) from exc
            if r.status_code == 308:
                expected = f"bytes=0-{end}"
                if r.headers.get("range", "") != expected or end == size-1:
                    raise NativePublishError("YOUTUBE_RESUME_REQUIRED", "Provider has a partial upload; reconcile before retrying", True)
                offset = end+1
                continue
            data = _json(r, "YouTube media upload", final=True)
            if end != size-1:
                raise NativePublishError("YOUTUBE_UPLOAD_UNCERTAIN", "Unexpected early final response", True)
            break
    ident = str((data or {}).get("id") or "")
    if not ident:
        raise NativePublishError("MISSING_REMOTE_ID", "YouTube upload not confirmed", True)
    # The server may make new uploads private or require processing. Never call unscheduled private uploads published.
    status = _json(await client.get("https://www.googleapis.com/youtube/v3/videos", params={"part": "status,processingDetails", "id": ident}, headers=headers), "YouTube verification", final=True)
    item = (status.get("items") or [{}])[0]
    privacy_ok = (item.get("status") or {}).get("privacyStatus") == ("private" if publish_at else "public")
    if not privacy_ok or (item.get("processingDetails") or {}).get("processingStatus") != "succeeded":
        raise NativePublishError("YOUTUBE_PROCESSING", f"Video {ident} uploaded; public publication not yet verified. Do not re-upload.", True)
    thumbnail_set = False
    if thumbnail_url:
        thumbnail_set = await set_youtube_thumbnail(client, token, ident, thumbnail_url)
    return _receipt("youtube", ident, f"https://www.youtube.com/watch?v={ident}", title=title, scheduled_publish_at=publish_at, thumbnail_set=thumbnail_set)


async def set_youtube_thumbnail(client, token: str, video_id: str, thumbnail_url: str) -> bool:
    """Upload a custom JPEG/PNG thumbnail for an uploaded YouTube video."""
    headers = {"Authorization": f"Bearer {token}"}
    async with _media_file(client, thumbnail_url, 2 * 1024**2) as (file, _size, mime):
        if mime not in {"image/jpeg", "image/png", "application/octet-stream"}:
            raise NativePublishError("INVALID_THUMBNAIL", "YouTube thumbnails must be JPEG or PNG")
        content_type = "image/jpeg" if mime == "application/octet-stream" else mime
        resp = await client.post(
            "https://www.googleapis.com/upload/youtube/v3/thumbnails/set",
            params={"videoId": video_id},
            headers={**headers, "Content-Type": content_type},
            content=file.read(),
        )
        _check(resp, "YouTube thumbnail upload")
    return True


async def list_youtube_comments(client, token: str, video_id: str, max_results: int = 50) -> list[dict]:
    """List top-level YouTube comment threads and whether the channel owner already replied."""
    headers = {"Authorization": f"Bearer {token}"}
    resp = await client.get(
        "https://www.googleapis.com/youtube/v3/commentThreads",
        params={"part": "snippet,replies", "videoId": video_id, "maxResults": min(max(1, max_results), 100), "order": "time"},
        headers=headers,
    )
    data = _json(resp, "YouTube comment threads")
    out = []
    for thread in data.get("items") or []:
        snip = thread.get("snippet") or {}
        top = (snip.get("topLevelComment") or {}).get("snippet") or {}
        channel_id = snip.get("channelId")
        replies = (thread.get("replies") or {}).get("comments") or []
        out.append({
            "id": thread.get("id"),
            "text": top.get("textOriginal", ""),
            "author": top.get("authorDisplayName", ""),
            "replies": int(snip.get("totalReplyCount") or 0),
            "my_reply": any(((c.get("snippet") or {}).get("authorChannelId") or {}).get("value") == channel_id for c in replies),
        })
    return out


async def reply_youtube_comment(client, token: str, parent_id: str, text: str) -> dict:
    """Post a reply to a YouTube comment thread."""
    if not text.strip():
        raise NativePublishError("EMPTY_REPLY", "Reply text cannot be empty")
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    resp = await client.post(
        "https://www.googleapis.com/youtube/v3/comments",
        params={"part": "snippet"},
        headers=headers,
        json={"snippet": {"parentId": parent_id, "textOriginal": text.strip()}},
    )
    return _json(resp, "YouTube comment reply", final=True)


async def fetch_youtube_analytics(client, token: str, video_id: str, since_date: str, until_date: str | None = None) -> dict:
    """Fetch per-video YouTube Analytics v2 metrics (views, shares, likes, comments, subscribersGained, averageViewPercentage)."""
    end_date = until_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    resp = await client.get(
        "https://youtubeanalytics.googleapis.com/v2/reports",
        params={
            "ids": "channel==MINE",
            "startDate": since_date,
            "endDate": end_date,
            "metrics": "views,shares,likes,comments,subscribersGained,averageViewPercentage",
            "filters": f"video=={video_id}",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    data = _json(resp, "YouTube Analytics v2 report")
    headers_list = data.get("columnHeaders") or []
    rows = data.get("rows") or []
    row = rows[0] if rows else []
    return {h.get("name"): (row[i] if i < len(row) else 0) for i, h in enumerate(headers_list) if h.get("name")}


def _parse_iso_duration_seconds(iso: str) -> int:
    import re
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)


async def fetch_youtube_channel_outliers(
    client,
    handle: str,
    *,
    token: str | None = None,
    api_key: str | None = None,
    max_videos: int = 30,
) -> dict:
    """Scan a YouTube @handle's recent uploads, compute median views, and extract >=3x viral outliers + hooks."""
    if not token and not api_key:
        raise NativePublishError("MISSING_YT_AUTH", "Connect a YouTube account or set YT_API_KEY to scan channels")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    auth_params = {} if token else {"key": api_key}

    clean_handle = handle.strip().lstrip("@")
    ch_resp = await client.get(
        "https://www.googleapis.com/youtube/v3/channels",
        params={"part": "snippet,contentDetails,statistics", "forHandle": clean_handle, **auth_params},
        headers=headers,
    )
    ch_data = _json(ch_resp, "YouTube channel lookup")
    items = ch_data.get("items") or []
    if not items:
        raise NativePublishError("CHANNEL_NOT_FOUND", f"YouTube channel '@{clean_handle}' not found")
    ch = items[0]
    uploads_id = ((ch.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
    if not uploads_id:
        raise NativePublishError("NO_UPLOADS_PLAYLIST", f"Channel '@{clean_handle}' has no uploads playlist")

    pl_resp = await client.get(
        "https://www.googleapis.com/youtube/v3/playlistItems",
        params={"part": "contentDetails", "playlistId": uploads_id, "maxResults": min(max(1, max_videos), 50), **auth_params},
        headers=headers,
    )
    pl_data = _json(pl_resp, "YouTube playlist lookup")
    video_ids = [
        (it.get("contentDetails") or {}).get("videoId")
        for it in (pl_data.get("items") or [])
        if (it.get("contentDetails") or {}).get("videoId")
    ]
    if not video_ids:
        return {"channel": {"id": ch.get("id"), "title": (ch.get("snippet") or {}).get("title"), "handle": f"@{clean_handle}"}, "median_views": 0, "outliers": [], "hooks": []}

    v_resp = await client.get(
        "https://www.googleapis.com/youtube/v3/videos",
        params={"part": "snippet,statistics,contentDetails", "id": ",".join(video_ids[:50]), **auth_params},
        headers=headers,
    )
    v_data = _json(v_resp, "YouTube video stats lookup")
    videos = []
    for v in (v_data.get("items") or []):
        snip = v.get("snippet") or {}
        st = v.get("statistics") or {}
        dur = _parse_iso_duration_seconds((v.get("contentDetails") or {}).get("duration", ""))
        views = int(st.get("viewCount") or 0)
        likes = int(st.get("likeCount") or 0)
        comments = int(st.get("commentCount") or 0)
        title = snip.get("title", "")
        desc_first = (snip.get("description") or "").splitlines()[0][:140] if snip.get("description") else ""
        videos.append({
            "id": v.get("id"),
            "title": title,
            "hook": title or desc_first,
            "published_at": snip.get("publishedAt"),
            "seconds": dur,
            "views": views,
            "likes": likes,
            "comments": comments,
            "url": f"https://www.youtube.com/watch?v={v.get('id')}",
        })

    sorted_views = sorted(v["views"] for v in videos)
    mid = len(sorted_views) // 2
    median = sorted_views[mid] if sorted_views else 0
    outliers = []
    for v in videos:
        mult = round(v["views"] / median, 2) if median > 0 else (1.0 if v["views"] > 0 else 0.0)
        if median > 0 and mult >= 3.0:
            outliers.append({**v, "multiplier": mult})
    if not outliers:
        outliers = [{**v, "multiplier": (round(v["views"] / median, 2) if median > 0 else 1.0)} for v in sorted(videos, key=lambda x: x["views"], reverse=True)[:3]]
    else:
        outliers.sort(key=lambda x: x["multiplier"], reverse=True)

    hooks = [o["hook"] for o in outliers if o.get("hook")][:10]
    return {
        "channel": {
            "id": ch.get("id"),
            "title": (ch.get("snippet") or {}).get("title"),
            "handle": f"@{clean_handle}",
            "subscribers": int((ch.get("statistics") or {}).get("subscriberCount") or 0),
        },
        "videos_scanned": len(videos),
        "median_views": median,
        "outliers": outliers[:10],
        "hooks": hooks,
    }
