"""Integration tests for LinkedIn native Posts API (/rest/posts, /rest/images, /rest/videos)."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from app.config.settings import Config
from app.main import create_app
from app.models.entities import InstagramAccount, PublishJob, User
from app.services.native_publish import NativePublishError, publish_linkedin
from app.services.social_platforms import MultiPlatformPublishingService


@pytest.mark.asyncio
async def test_linkedin_text_post_success():
    seen = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen["method"] = req.method
        seen["url"] = str(req.url)
        seen["headers"] = dict(req.headers)
        seen["body"] = json.loads(req.content)
        return httpx.Response(201, headers={"x-restli-id": "urn:li:share:txt_1"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        out = await publish_linkedin(client, "urn:li:person:alice", "li_tok", "text", [], "Hello LinkedIn!")

    assert seen["method"] == "POST"
    assert seen["url"] == "https://api.linkedin.com/rest/posts"
    assert seen["headers"]["authorization"] == "Bearer li_tok"
    assert seen["headers"]["x-restli-protocol-version"] == "2.0.0"
    assert "linkedin-version" in seen["headers"]
    assert seen["body"]["author"] == "urn:li:person:alice"
    assert seen["body"]["commentary"] == "Hello LinkedIn!"
    assert seen["body"]["visibility"] == "PUBLIC"
    assert seen["body"]["distribution"]["feedDistribution"] == "MAIN_FEED"
    assert seen["body"]["lifecycleState"] == "PUBLISHED"
    assert out["remote_media_id"] == "urn:li:share:txt_1"


@pytest.mark.asyncio
async def test_linkedin_image_post_success():
    img_urn = "urn:li:image:img_42"

    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.host == "media.example":
            return httpx.Response(200, content=b"jpeg-bytes", headers={"content-type": "image/jpeg"})
        if req.url.path == "/rest/images":
            assert req.url.params.get("action") == "initializeUpload"
            assert json.loads(req.content)["initializeUploadRequest"]["owner"] == "urn:li:organization:org_1"
            return httpx.Response(
                200,
                json={"value": {"uploadUrl": "https://www.linkedin.com/dms-uploads/img_42", "image": img_urn}},
            )
        if req.method == "PUT":
            assert req.content == b"jpeg-bytes"
            return httpx.Response(201)
        if req.method == "GET":
            assert quote(img_urn, safe="") in str(req.url)
            return httpx.Response(200, json={"status": "AVAILABLE"})
        if req.url.path == "/rest/posts":
            payload = json.loads(req.content)
            assert payload["content"]["media"] == {"id": img_urn, "altText": "Chart alt"}
            return httpx.Response(201, headers={"x-restli-id": "urn:li:share:img_post_1"})
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        out = await publish_linkedin(
            client,
            "urn:li:organization:org_1",
            "li_tok",
            "image",
            ["https://media.example/chart.jpg"],
            "Org image post",
            alt_text="Chart alt",
        )
    assert out["remote_media_id"] == "urn:li:share:img_post_1"
    assert out["receipt"]["author_urn"] == "urn:li:organization:org_1"


@pytest.mark.asyncio
async def test_linkedin_video_post_success():
    vid_urn = "urn:li:video:vid_99"
    video_bytes = b"0123456789abcdef"

    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.host == "media.example":
            return httpx.Response(200, content=video_bytes, headers={"content-type": "video/mp4"})
        if req.url.path == "/rest/videos" and req.url.params.get("action") == "initializeUpload":
            body = json.loads(req.content)
            assert body["initializeUploadRequest"]["fileSizeBytes"] == len(video_bytes)
            return httpx.Response(
                200,
                json={
                    "value": {
                        "video": vid_urn,
                        "uploadToken": "tok_v99",
                        "uploadInstructions": [
                            {"firstByte": 0, "lastByte": len(video_bytes) - 1, "uploadUrl": "https://www.linkedin.com/dms-uploads/v_part_1"}
                        ],
                    }
                },
            )
        if req.method == "PUT":
            assert req.content == video_bytes
            return httpx.Response(200, headers={"etag": '"etag_part_1"'})
        if req.url.path == "/rest/videos" and req.url.params.get("action") == "finalizeUpload":
            fin = json.loads(req.content)["finalizeUploadRequest"]
            assert fin["video"] == vid_urn
            assert fin["uploadedPartIds"] == ["etag_part_1"]
            return httpx.Response(200)
        if req.method == "GET" and f"/rest/videos/{quote(vid_urn, safe='')}" in str(req.url):
            return httpx.Response(200, json={"status": "AVAILABLE"})
        if req.url.path == "/rest/posts":
            payload = json.loads(req.content)
            assert payload["content"]["media"]["id"] == vid_urn
            assert payload["content"]["media"]["title"] == "Video Headline"
            return httpx.Response(201, headers={"x-restli-id": "urn:li:ugcPost:vid_post_1"})
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        out = await publish_linkedin(
            client,
            "urn:li:person:alice",
            "li_tok",
            "short_form_video",
            ["https://media.example/clip.mp4"],
            "Video Headline\nFull description",
        )
    assert out["remote_media_id"] == "urn:li:ugcPost:vid_post_1"


@pytest.mark.asyncio
async def test_linkedin_invalid_author_urn():
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(200))) as client:
        with pytest.raises(NativePublishError) as exc:
            await publish_linkedin(client, "bad_author_id", "li_tok", "text", [], "Hello")
    assert exc.value.code == "INVALID_AUTHOR"
    assert exc.value.uncertain is False


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status_code", "expected_uncertain"),
    [(401, False), (403, False), (429, False), (500, True)],
)
async def test_linkedin_http_error_statuses(status_code: int, expected_uncertain: bool):
    def handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json={"message": f"HTTP {status_code}"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(NativePublishError) as exc:
            await publish_linkedin(client, "urn:li:person:alice", "li_tok", "text", [], "Hello")
    assert exc.value.code == f"REMOTE_HTTP_{status_code}"
    assert exc.value.uncertain is expected_uncertain


@pytest.mark.asyncio
async def test_linkedin_malformed_response_and_missing_post_id_and_timeout():
    # Malformed response on initializeUpload
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _r: httpx.Response(200, content=b"not-json"))
    ) as client:
        with pytest.raises(NativePublishError) as exc1:
            await publish_linkedin(client, "urn:li:person:alice", "li_tok", "image", ["https://media.example/a.jpg"], "Hi")
        assert exc1.value.code == "INVALID_PROVIDER_RESPONSE"

    # Missing x-restli-id and empty body on /rest/posts -> MISSING_REMOTE_ID (uncertain=True)
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _r: httpx.Response(201, content=b""))
    ) as client:
        with pytest.raises(NativePublishError) as exc2:
            await publish_linkedin(client, "urn:li:person:alice", "li_tok", "text", [], "Hi")
        assert exc2.value.code == "MISSING_REMOTE_ID"
        assert exc2.value.uncertain is True

    # Network timeout -> NETWORK_UNCERTAIN (uncertain=True)
    def timeout_handler(req: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout", request=req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(timeout_handler)) as client:
        with pytest.raises(NativePublishError) as exc3:
            await publish_linkedin(client, "urn:li:person:alice", "li_tok", "text", [], "Hi")
        assert exc3.value.code == "NETWORK_UNCERTAIN"
        assert exc3.value.uncertain is True


def test_linkedin_expired_token_retry_and_duplicate_prevention(tmp_path: Path):
    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/rest/posts":
            return httpx.Response(500, json={"message": "Internal error"})
        return httpx.Response(404)

    cfg = Config(
        env_mode="development",
        database_url=f"sqlite:///{tmp_path / 'li_pub.db'}",
        console_password="admin-password-12345",
        session_secret="super-secret-session-signing-key-32-chars!!",
        token_encryption_keys=Fernet.generate_key().decode(),
        cookie_secure=False,
        allow_http_upstream=True,
    )
    app = create_app(cfg)
    transport = httpx.MockTransport(handler)
    app.state.social_publisher = MultiPlatformPublishingService(cfg, transport=transport)
    app.state.scheduler.social_publisher = app.state.social_publisher

    with TestClient(app) as client:
        csrf = client.post("/api/login", json={"password": "admin-password-12345"}).json()["csrf"]
        hdr = {"X-CSRF-Token": csrf}
        brand = client.post("/api/v1/brands", headers=hdr, json={"name": "LI Brand"}).json()
        with app.state.db.session(system_worker=True) as db:
            admin = db.query(User).first()
            acc = InstagramAccount(
                user_id=admin.id,
                brand_id=brand["id"],
                platform="linkedin",
                ig_user_id="li_alice",
                username="alice",
                display_name="Alice",
                account_type="Member",
                encrypted_access_token=app.state.cipher.encrypt("li_tok"),
                token_expires_at=datetime.now(timezone.utc) + timedelta(days=30),
                scopes=["w_member_social"],
                eligible=True,
                status="connected",
            )
            db.add(acc)
            db.flush()
            acc_id = acc.id

        draft = client.post("/api/v1/content", headers=hdr, json={"brand_id": brand["id"], "content_type": "text", "caption": "LI post"}).json()
        assert client.post(f"/api/v1/content/{draft['id']}/approve", headers=hdr).status_code == 200

        # HTTP 500 on /rest/posts marks job UNCERTAIN and retry is blocked
        pub = client.post("/api/v1/publish/now", headers=hdr, json={"content_id": draft["id"], "account_ids": [acc_id]})
        assert pub.status_code == 400
        job = pub.json()["jobs"][0]
        assert job["status"] == "UNCERTAIN"

        retry_res = client.post(f"/api/v1/jobs/{job['id']}/retry", headers=hdr)
        assert retry_res.status_code == 409

        # Duplicate publishing prevention while UNCERTAIN active job exists -> 409 Conflict
        dup_sched = client.post(
            f"/api/v1/content/{draft['id']}/schedule",
            headers=hdr,
            json={"account_ids": [acc_id], "scheduled_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()},
        )
        assert dup_sched.status_code == 409

        with app.state.db.session(system_worker=True) as db:
            rows = db.query(PublishJob).filter(PublishJob.content_id == draft["id"]).all()
            assert len(rows) == 1
            assert rows[0].status == "UNCERTAIN"
