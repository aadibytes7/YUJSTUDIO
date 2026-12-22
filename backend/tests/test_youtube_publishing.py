"""Integration tests for YouTube Data API resumable video uploads."""
from __future__ import annotations

import json

import httpx
import pytest

from app.services.native_publish import (
    NativePublishError,
    fetch_youtube_analytics,
    fetch_youtube_channel_outliers,
    list_youtube_comments,
    publish_youtube,
    reply_youtube_comment,
)


@pytest.mark.asyncio
async def test_youtube_resumable_upload_full_flow_and_chunk_boundaries(monkeypatch):
    # Use a 10-byte video with 4-byte chunks? native_publish uses min(8 MiB, size - offset),
    # so test both single-chunk and multi-chunk by simulating 308 -> 201 on a 10 MiB+ or mocking chunking?
    # Actually let's test a 9 MiB video so native_publish naturally splits into 2 chunks (8 MiB + 1 MiB)!
    video = b"v" * (9 * 1024 * 1024)
    ranges: list[str] = []

    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.host == "media.example":
            return httpx.Response(200, content=video, headers={"content-type": "video/mp4"})
        if req.method == "POST":
            assert req.url.path == "/upload/youtube/v3/videos"
            assert req.url.params["uploadType"] == "resumable"
            assert req.url.params["part"] == "snippet,status"
            assert req.headers["x-upload-content-length"] == str(len(video))
            assert req.headers["x-upload-content-type"] == "video/mp4"
            meta = json.loads(req.content)
            assert meta["snippet"]["title"] == "My Video Title"
            assert meta["status"]["privacyStatus"] == "public"
            return httpx.Response(200, headers={"Location": "https://www.googleapis.com/upload/session_multi"})
        if req.method == "PUT":
            ranges.append(req.headers["content-range"])
            if len(ranges) == 1:
                assert req.headers["content-range"] == f"bytes 0-{8 * 1024 * 1024 - 1}/{len(video)}"
                return httpx.Response(308, headers={"Range": f"bytes=0-{8 * 1024 * 1024 - 1}"})
            assert req.headers["content-range"] == f"bytes {8 * 1024 * 1024}-{len(video) - 1}/{len(video)}"
            return httpx.Response(201, json={"id": "yt_multi_1"})
        if req.method == "GET":
            assert req.url.params["id"] == "yt_multi_1"
            return httpx.Response(
                200,
                json={"items": [{"status": {"privacyStatus": "public"}, "processingDetails": {"processingStatus": "succeeded"}}]},
            )
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        out = await publish_youtube(client, "yt_tok", ["https://media.example/video.mp4"], "My Video Title\nDescription")

    assert len(ranges) == 2
    assert out["remote_media_id"] == "yt_multi_1"
    assert out["permalink"] == "https://www.youtube.com/watch?v=yt_multi_1"


@pytest.mark.asyncio
async def test_youtube_missing_session_location_and_init_failures():
    video = b"video-bytes"

    # Missing Location header -> INVALID_URL
    def missing_loc(req: httpx.Request) -> httpx.Response:
        if req.url.host == "media.example":
            return httpx.Response(200, content=video, headers={"content-type": "video/mp4"})
        return httpx.Response(200, headers={})

    async with httpx.AsyncClient(transport=httpx.MockTransport(missing_loc)) as client:
        with pytest.raises(NativePublishError) as exc:
            await publish_youtube(client, "yt_tok", ["https://media.example/v.mp4"], "Title")
        assert exc.value.code == "INVALID_URL"

    # Init HTTP 401 / 403 / 429 / 500
    for code in (401, 403, 429, 500):
        def init_fail(req: httpx.Request, status=code) -> httpx.Response:
            if req.url.host == "media.example":
                return httpx.Response(200, content=video, headers={"content-type": "video/mp4"})
            return httpx.Response(status, json={"error": "init failed"})

        async with httpx.AsyncClient(transport=httpx.MockTransport(init_fail)) as client:
            with pytest.raises(NativePublishError) as exc_http:
                await publish_youtube(client, "yt_tok", ["https://media.example/v.mp4"], "Title")
            assert exc_http.value.code == f"REMOTE_HTTP_{code}"
            assert exc_http.value.uncertain is False


@pytest.mark.asyncio
async def test_youtube_timeout_interrupted_308_and_missing_video_id_are_uncertain():
    video = b"video-bytes"

    # Network timeout during PUT -> YOUTUBE_UPLOAD_UNCERTAIN
    def put_timeout(req: httpx.Request) -> httpx.Response:
        if req.url.host == "media.example":
            return httpx.Response(200, content=video, headers={"content-type": "video/mp4"})
        if req.method == "POST":
            return httpx.Response(200, headers={"Location": "https://www.googleapis.com/upload/s1"})
        raise httpx.ReadTimeout("upload dropped", request=req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(put_timeout)) as client:
        with pytest.raises(NativePublishError) as exc1:
            await publish_youtube(client, "yt_tok", ["https://media.example/v.mp4"], "Title")
        assert exc1.value.code == "YOUTUBE_UPLOAD_UNCERTAIN"
        assert exc1.value.uncertain is True

    # Unexpected 308 on final byte -> YOUTUBE_RESUME_REQUIRED
    def bad_308(req: httpx.Request) -> httpx.Response:
        if req.url.host == "media.example":
            return httpx.Response(200, content=video, headers={"content-type": "video/mp4"})
        if req.method == "POST":
            return httpx.Response(200, headers={"Location": "https://www.googleapis.com/upload/s2"})
        return httpx.Response(308, headers={"Range": f"bytes=0-{len(video) - 1}"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(bad_308)) as client:
        with pytest.raises(NativePublishError) as exc2:
            await publish_youtube(client, "yt_tok", ["https://media.example/v.mp4"], "Title")
        assert exc2.value.code == "YOUTUBE_RESUME_REQUIRED"
        assert exc2.value.uncertain is True

    # Missing video ID in final JSON -> MISSING_REMOTE_ID
    def missing_id(req: httpx.Request) -> httpx.Response:
        if req.url.host == "media.example":
            return httpx.Response(200, content=video, headers={"content-type": "video/mp4"})
        if req.method == "POST":
            return httpx.Response(200, headers={"Location": "https://www.googleapis.com/upload/s3"})
        return httpx.Response(201, json={})

    async with httpx.AsyncClient(transport=httpx.MockTransport(missing_id)) as client:
        with pytest.raises(NativePublishError) as exc3:
            await publish_youtube(client, "yt_tok", ["https://media.example/v.mp4"], "Title")
        assert exc3.value.code == "MISSING_REMOTE_ID"
        assert exc3.value.uncertain is True


@pytest.mark.asyncio
async def test_youtube_unconfirmed_processing_and_invalid_mime():
    video = b"video-bytes"

    def processing_pending(req: httpx.Request) -> httpx.Response:
        if req.url.host == "media.example":
            return httpx.Response(200, content=video, headers={"content-type": "video/mp4"})
        if req.method == "POST":
            return httpx.Response(200, headers={"Location": "https://www.googleapis.com/upload/s4"})
        if req.method == "PUT":
            return httpx.Response(201, json={"id": "yt_pending_1"})
        return httpx.Response(
            200,
            json={"items": [{"status": {"privacyStatus": "private"}, "processingDetails": {"processingStatus": "processing"}}]},
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(processing_pending)) as client:
        with pytest.raises(NativePublishError) as exc1:
            await publish_youtube(client, "yt_tok", ["https://media.example/v.mp4"], "Title")
        assert exc1.value.code == "YOUTUBE_PROCESSING"
        assert exc1.value.uncertain is True

    def bad_mime(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=video, headers={"content-type": "image/png"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(bad_mime)) as client:
        with pytest.raises(NativePublishError) as exc2:
            await publish_youtube(client, "yt_tok", ["https://media.example/not_a_video.png"], "Title")
        assert exc2.value.code == "INVALID_VIDEO"


@pytest.mark.asyncio
async def test_youtube_scheduled_publish_with_tags_and_thumbnail():
    video = b"video-bytes"
    thumb = b"jpeg-bytes"

    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.host == "media.example" and req.url.path == "/v.mp4":
            return httpx.Response(200, content=video, headers={"content-type": "video/mp4"})
        if req.url.host == "media.example" and req.url.path == "/thumb.jpg":
            return httpx.Response(200, content=thumb, headers={"content-type": "image/jpeg"})
        if req.method == "POST" and req.url.path == "/upload/youtube/v3/videos":
            meta = json.loads(req.content)
            assert meta["snippet"]["tags"] == ["shorts", "ai"]
            assert meta["status"]["privacyStatus"] == "private"
            assert meta["status"]["publishAt"] == "2026-12-20T12:00:00Z"
            return httpx.Response(200, headers={"Location": "https://www.googleapis.com/upload/sched_1"})
        if req.method == "PUT":
            return httpx.Response(201, json={"id": "yt_sched_1"})
        if req.method == "GET" and req.url.path == "/youtube/v3/videos":
            return httpx.Response(
                200,
                json={"items": [{"status": {"privacyStatus": "private"}, "processingDetails": {"processingStatus": "succeeded"}}]},
            )
        if req.method == "POST" and req.url.path == "/upload/youtube/v3/thumbnails/set":
            assert req.url.params["videoId"] == "yt_sched_1"
            assert req.content == thumb
            return httpx.Response(200, json={"items": [{}]})
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        out = await publish_youtube(
            client,
            "yt_tok",
            ["https://media.example/v.mp4"],
            "Scheduled Short\nBody",
            tags=["shorts", "ai"],
            publish_at="2026-12-20T12:00:00Z",
            thumbnail_url="https://media.example/thumb.jpg",
        )
    assert out["remote_media_id"] == "yt_sched_1"
    assert out["receipt"]["scheduled_publish_at"] == "2026-12-20T12:00:00Z"
    assert out["receipt"]["thumbnail_set"] is True


@pytest.mark.asyncio
async def test_youtube_comments_reply_and_analytics():
    def handler(req: httpx.Request) -> httpx.Response:
        if req.method == "GET" and req.url.path == "/youtube/v3/commentThreads":
            return httpx.Response(
                200,
                json={
                    "items": [
                        {
                            "id": "th_1",
                            "snippet": {
                                "channelId": "ch_1",
                                "totalReplyCount": 1,
                                "topLevelComment": {"snippet": {"textOriginal": "Great video!", "authorDisplayName": "Alice"}},
                            },
                            "replies": {"comments": [{"snippet": {"authorChannelId": {"value": "ch_1"}}}]},
                        }
                    ]
                },
            )
        if req.method == "POST" and req.url.path == "/youtube/v3/comments":
            body = json.loads(req.content)
            assert body["snippet"]["parentId"] == "th_1"
            assert body["snippet"]["textOriginal"] == "Thanks!"
            return httpx.Response(200, json={"id": "rep_1"})
        if req.method == "GET" and req.url.host == "youtubeanalytics.googleapis.com":
            return httpx.Response(
                200,
                json={
                    "columnHeaders": [
                        {"name": "views"},
                        {"name": "shares"},
                        {"name": "likes"},
                        {"name": "comments"},
                        {"name": "subscribersGained"},
                        {"name": "averageViewPercentage"},
                    ],
                    "rows": [[1200, 15, 90, 8, 12, 84.5]],
                },
            )
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        comments = await list_youtube_comments(client, "yt_tok", "yt_1")
        assert comments == [{"id": "th_1", "text": "Great video!", "author": "Alice", "replies": 1, "my_reply": True}]
        rep = await reply_youtube_comment(client, "yt_tok", "th_1", "Thanks!")
        assert rep["id"] == "rep_1"
        stats = await fetch_youtube_analytics(client, "yt_tok", "yt_1", "2026-12-01")
        assert stats["shares"] == 15
        assert stats["subscribersGained"] == 12
        assert stats["averageViewPercentage"] == 84.5


@pytest.mark.asyncio
async def test_youtube_channel_outliers_and_hooks():
    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/youtube/v3/channels":
            return httpx.Response(200, json={"items": [{"id": "ch_9", "snippet": {"title": "Test Creator"}, "contentDetails": {"relatedPlaylists": {"uploads": "UU_9"}}, "statistics": {"subscriberCount": "5000"}}]})
        if req.url.path == "/youtube/v3/playlistItems":
            return httpx.Response(200, json={"items": [{"contentDetails": {"videoId": "v1"}}, {"contentDetails": {"videoId": "v2"}}, {"contentDetails": {"videoId": "v3"}}]})
        if req.url.path == "/youtube/v3/videos":
            return httpx.Response(200, json={"items": [
                {"id": "v1", "snippet": {"title": "Normal Video", "publishedAt": "2026-12-01T00:00:00Z"}, "statistics": {"viewCount": "1000", "likeCount": "40", "commentCount": "5"}, "contentDetails": {"duration": "PT45S"}},
                {"id": "v2", "snippet": {"title": "Another Normal", "publishedAt": "2026-12-02T00:00:00Z"}, "statistics": {"viewCount": "1200", "likeCount": "50", "commentCount": "6"}, "contentDetails": {"duration": "PT40S"}},
                {"id": "v3", "snippet": {"title": "Viral Hook Short!", "publishedAt": "2026-12-03T00:00:00Z"}, "statistics": {"viewCount": "6000", "likeCount": "400", "commentCount": "30"}, "contentDetails": {"duration": "PT35S"}},
            ]})
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        res = await fetch_youtube_channel_outliers(client, "@testcreator", api_key="yt_key")
        assert res["median_views"] == 1200
        assert res["outliers"][0]["id"] == "v3"
        assert res["outliers"][0]["multiplier"] == 5.0
        assert "Viral Hook Short!" in res["hooks"]
