"""Integration tests for Facebook Graph API native publishing (text, photo, carousel, reel)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from app.config.settings import Config
from app.main import create_app
from app.models.entities import InstagramAccount, User
from app.services.native_publish import NativePublishError, publish_facebook


@pytest.mark.asyncio
async def test_facebook_text_post_success():
    seen = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen["method"] = req.method
        seen["url"] = str(req.url)
        seen["auth"] = req.headers.get("authorization")
        seen["body"] = parse_qs(req.content.decode())
        return httpx.Response(200, json={"id": "page_1_post_10"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        out = await publish_facebook(client, "v23.0", "page_1", "fb_tok", "text", [], "Hello Facebook!")

    assert seen["method"] == "POST"
    assert seen["url"] == "https://graph.facebook.com/v23.0/page_1/feed"
    assert seen["auth"] == "Bearer fb_tok"
    assert seen["body"]["message"] == ["Hello Facebook!"]
    assert out["remote_media_id"] == "page_1_post_10"


@pytest.mark.asyncio
async def test_facebook_single_image_post_success():
    def handler(req: httpx.Request) -> httpx.Response:
        assert req.url.path == "/v23.0/page_1/photos"
        body = parse_qs(req.content.decode())
        assert body["url"] == ["https://media.example/photo.jpg"]
        assert body["caption"] == ["Photo caption"]
        return httpx.Response(200, json={"id": "photo_1", "post_id": "page_1_photo_1"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        out = await publish_facebook(client, "v23.0", "page_1", "fb_tok", "image", ["https://media.example/photo.jpg"], "Photo caption")
    assert out["remote_media_id"] == "page_1_photo_1"


@pytest.mark.asyncio
async def test_facebook_reel_video_workflow_success():
    stages = []

    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/v23.0/page_1/video_reels":
            body = parse_qs(req.content.decode())
            phase = body["upload_phase"][0]
            stages.append(phase)
            if phase == "start":
                return httpx.Response(200, json={"video_id": "fb_vid_77", "upload_url": "https://rupload.facebook.com/video-upload/v23.0/fb_vid_77"})
            assert phase == "finish"
            assert body["video_id"] == ["fb_vid_77"]
            assert body["video_state"] == ["PUBLISHED"]
            assert body["description"] == ["Reel caption"]
            return httpx.Response(200, json={"success": True})
        if req.url.host == "rupload.facebook.com":
            stages.append("upload")
            assert req.headers.get("authorization") == "OAuth fb_tok"
            assert req.headers.get("file_url") == "https://media.example/reel.mp4"
            return httpx.Response(200, json={"success": True})
        if req.method == "GET" and req.url.path == "/v23.0/fb_vid_77":
            stages.append("verify")
            return httpx.Response(
                200,
                json={
                    "permalink_url": "https://www.facebook.com/reel/fb_vid_77",
                    "status": {"publishing_phase": {"status": "complete"}},
                },
            )
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        out = await publish_facebook(client, "v23.0", "page_1", "fb_tok", "reel", ["https://media.example/reel.mp4"], "Reel caption")

    assert stages == ["start", "upload", "finish", "verify"]
    assert out["remote_media_id"] == "fb_vid_77"
    assert out["permalink"] == "https://www.facebook.com/reel/fb_vid_77"


@pytest.mark.asyncio
async def test_facebook_reel_unconfirmed_processing_is_uncertain():
    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/v23.0/page_1/video_reels":
            body = parse_qs(req.content.decode())
            if body["upload_phase"][0] == "start":
                return httpx.Response(200, json={"video_id": "fb_vid_88", "upload_url": "https://rupload.facebook.com/video-upload/v23.0/fb_vid_88"})
            return httpx.Response(200, json={"success": True})
        if req.url.host == "rupload.facebook.com":
            return httpx.Response(200, json={"success": True})
        return httpx.Response(200, json={"status": {"publishing_phase": {"status": "in_progress"}}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(NativePublishError) as exc:
            await publish_facebook(client, "v23.0", "page_1", "fb_tok", "reel", ["https://media.example/reel.mp4"], "Reel caption")
    assert exc.value.code == "REEL_PROCESSING"
    assert exc.value.uncertain is True


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status_code", "expected_uncertain"),
    [(400, False), (401, False), (403, False), (429, False), (500, True)],
)
async def test_facebook_http_error_statuses(status_code: int, expected_uncertain: bool):
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _r: httpx.Response(status_code, json={"error": {"message": "Graph error"}}))
    ) as client:
        with pytest.raises(NativePublishError) as exc:
            await publish_facebook(client, "v23.0", "page_1", "fb_tok", "text", [], "Hello")
    assert exc.value.code == f"REMOTE_HTTP_{status_code}"
    assert exc.value.uncertain is expected_uncertain


@pytest.mark.asyncio
async def test_facebook_invalid_url_unsupported_media_and_partial_carousel_failure():
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda _r: httpx.Response(200))) as client:
        with pytest.raises(NativePublishError) as exc_url:
            await publish_facebook(client, "v23.0", "page_1", "fb_tok", "image", ["http://insecure.example/a.jpg"], "Hi")
        assert exc_url.value.code == "INVALID_URL"

        with pytest.raises(NativePublishError) as exc_media:
            await publish_facebook(client, "v23.0", "page_1", "fb_tok", "audio", [], "Hi")
        assert exc_media.value.code == "INVALID_MEDIA"

    # Partial carousel failure: 2nd /photos call fails -> /feed is never called
    calls = []

    def carousel_handler(req: httpx.Request) -> httpx.Response:
        calls.append(req.url.path)
        if len(calls) == 1:
            return httpx.Response(200, json={"id": "p1"})
        return httpx.Response(500, json={"error": "stage failed"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(carousel_handler)) as client:
        with pytest.raises(NativePublishError) as exc_part:
            await publish_facebook(
                client,
                "v23.0",
                "page_1",
                "fb_tok",
                "carousel",
                ["https://media.example/a.jpg", "https://media.example/b.jpg"],
                "Carousel",
            )
    assert exc_part.value.code == "REMOTE_HTTP_500"
    assert not any(p.endswith("/feed") for p in calls)


def test_facebook_duplicate_publishing_prevention(tmp_path: Path):
    cfg = Config(
        env_mode="development",
        database_url=f"sqlite:///{tmp_path / 'fb_dup.db'}",
        console_password="admin-password-12345",
        session_secret="super-secret-session-signing-key-32-chars!!",
        token_encryption_keys=Fernet.generate_key().decode(),
        cookie_secure=False,
    )
    app = create_app(cfg)
    with TestClient(app) as client:
        csrf = client.post("/api/login", json={"password": "admin-password-12345"}).json()["csrf"]
        hdr = {"X-CSRF-Token": csrf}
        brand = client.post("/api/v1/brands", headers=hdr, json={"name": "FB Brand"}).json()
        with app.state.db.session(system_worker=True) as db:
            admin = db.query(User).first()
            acc = InstagramAccount(
                user_id=admin.id,
                brand_id=brand["id"],
                platform="facebook",
                ig_user_id="fb_page_1",
                username="fb_page",
                display_name="FB Page",
                account_type="Page",
                encrypted_access_token=app.state.cipher.encrypt("fb_tok"),
                token_expires_at=datetime.now(timezone.utc) + timedelta(days=30),
                scopes=["pages_manage_posts"],
                eligible=True,
                status="connected",
            )
            db.add(acc)
            db.flush()
            acc_id = acc.id

        draft = client.post("/api/v1/content", headers=hdr, json={"brand_id": brand["id"], "content_type": "text", "caption": "FB post"}).json()
        assert client.post(f"/api/v1/content/{draft['id']}/approve", headers=hdr).status_code == 200

        when = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
        s1 = client.post(f"/api/v1/content/{draft['id']}/schedule", headers=hdr, json={"account_ids": [acc_id], "scheduled_at": when})
        assert s1.status_code == 200
        s2 = client.post(f"/api/v1/content/{draft['id']}/schedule", headers=hdr, json={"account_ids": [acc_id], "scheduled_at": when})
        assert s2.status_code == 200
        assert s2.json()[0]["id"] == s1.json()[0]["id"]
