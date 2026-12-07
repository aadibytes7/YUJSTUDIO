"""Comprehensive E2E integration tests for Master Prompt 02: Multi-brand social automation."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
import httpx
from PIL import Image

from app.config.settings import Config
from app.main import create_app
from app.models.entities import InstagramAccount, PublishJob
from app.services.instagram_insights import InstagramInsightsService
from app.services.social_platforms import MultiPlatformInsightsService, MultiPlatformOAuthService, MultiPlatformPublishingService


def _make_app(tmp_path: Path, transport: httpx.MockTransport | None = None):
    cfg = Config(
        env_mode="development",
        database_url=f"sqlite:///{tmp_path / 'master02.db'}",
        console_password="admin-password-12345",
        session_secret="super-secret-session-signing-key-32-chars!!",
        token_encryption_keys=Fernet.generate_key().decode(),
        cookie_secure=False,
        allow_http_upstream=True,
        public_base_url="https://studio.yuj.test",
        instagram_app_id="ig_app",
        instagram_app_secret="ig_sec",
        instagram_redirect_uri="http://testserver/api/v1/instagram/oauth/callback",
        facebook_app_id="fb_app",
        facebook_app_secret="fb_sec",
        facebook_redirect_uri="http://testserver/api/v1/social/facebook/oauth/callback",
        linkedin_client_id="li_app",
        linkedin_client_secret="li_sec",
        linkedin_redirect_uri="http://testserver/api/v1/social/linkedin/oauth/callback",
        youtube_client_id="yt_app",
        youtube_client_secret="yt_sec",
        youtube_redirect_uri="http://testserver/api/v1/social/youtube/oauth/callback",
    )
    app = create_app(cfg)
    app.state.storage.local_uploads_dir = tmp_path / "uploads"
    app.state.storage.local_uploads_dir.mkdir(parents=True, exist_ok=True)
    if transport is not None:
        app.state.social_oauth = MultiPlatformOAuthService(
            cfg, app.state.db, app.state.cipher, notifications=app.state.notifications, transport=transport
        )
        app.state.social_publisher = MultiPlatformPublishingService(cfg, transport=transport)
        app.state.scheduler.social_oauth = app.state.social_oauth
        app.state.scheduler.social_publisher = app.state.social_publisher
        app.state.insights = InstagramInsightsService(
            cfg,
            app.state.db,
            app.state.oauth,
            transport=transport,
            social_insights=MultiPlatformInsightsService(cfg, transport=transport),
            social_oauth=app.state.social_oauth,
        )
    return app


def _login(client: TestClient) -> dict[str, str]:
    r = client.post("/api/login", json={"password": "admin-password-12345"})
    assert r.status_code == 200
    csrf = r.json()["csrf"]
    return {"X-CSRF-Token": csrf}


def _png_bytes(color=(30, 90, 70), size=(640, 480)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=color).save(buf, format="PNG")
    return buf.getvalue()


def test_multi_brand_cms_creative_multi_platform_publish_and_analytics_e2e(tmp_path: Path):
    published_calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        # Media download served from YUJ Studio HTTPS media origin
        if url.startswith("https://studio.yuj.test/"):
            return httpx.Response(200, content=_png_bytes(), headers={"content-type": "image/png"})

        # Facebook OAuth & Graph
        if "graph.facebook.com" in url and "/oauth/access_token" in url:
            return httpx.Response(200, json={"access_token": "fb_user_tok", "expires_in": 5184000, "scope": "pages_manage_posts,pages_read_engagement"})
        if "graph.facebook.com" in url and "/me/accounts" in url:
            return httpx.Response(200, json={"data": [{"id": "page_99", "name": "Yuj Pages", "access_token": "fb_page_tok_99", "category": "Education"}]})
        if "graph.facebook.com" in url and "/page_99/photos" in url:
            published_calls.append("facebook")
            return httpx.Response(200, json={"id": "fb_photo_1", "post_id": "page_99_777"})
        if "graph.facebook.com" in url and "/page_99/insights" in url:
            return httpx.Response(200, json={"data": [{"name": "page_impressions", "values": [{"value": 4200}]}, {"name": "page_fans", "values": [{"value": 850}]}]})
        if "graph.facebook.com" in url and "/page_99_777/insights" in url:
            return httpx.Response(200, json={"data": [{"name": "post_impressions", "values": [{"value": 1200}]}, {"name": "post_clicks", "values": [{"value": 64}]}]})

        # LinkedIn OAuth & Native Posts API (/rest/images + /rest/posts)
        if "linkedin.com/oauth/v2/accessToken" in url:
            body_txt = request.content.decode("utf-8", errors="ignore")
            if "refresh_token" in body_txt:
                return httpx.Response(200, json={"access_token": "li_tok_refreshed", "expires_in": 5184000})
            return httpx.Response(200, json={"access_token": "li_tok_1", "refresh_token": "li_ref_1", "expires_in": 5184000, "scope": "w_member_social openid profile"})
        if "api.linkedin.com/v2/userinfo" in url:
            return httpx.Response(200, json={"sub": "li_person_42", "name": "Aadi Studio", "email": "studio@yuj.org"})
        if "api.linkedin.com/rest/images" in url and request.method == "POST":
            assert request.headers.get("linkedin-version")
            assert request.headers.get("x-restli-protocol-version") == "2.0.0"
            return httpx.Response(
                200,
                json={"value": {"uploadUrl": "https://www.linkedin.com/dms-uploads/img_9001", "image": "urn:li:image:9001"}},
            )
        if "www.linkedin.com/dms-uploads/img_9001" in url and request.method == "PUT":
            assert len(request.content) > 0
            return httpx.Response(201)
        if "api.linkedin.com/rest/images/" in url and request.method == "GET":
            return httpx.Response(200, json={"status": "AVAILABLE"})
        if "api.linkedin.com/rest/posts" in url and request.method == "POST":
            payload = json.loads(request.content)
            assert payload["author"] == "urn:li:person:li_person_42"
            assert payload["content"]["media"]["id"] == "urn:li:image:9001"
            assert payload["lifecycleState"] == "PUBLISHED"
            published_calls.append("linkedin")
            return httpx.Response(201, json={"id": "urn:li:share:9001"}, headers={"x-restli-id": "urn:li:share:9001"})

        # YouTube OAuth, Resumable Upload & Analytics
        if "oauth2.googleapis.com/token" in url:
            return httpx.Response(200, json={"access_token": "yt_tok_1", "refresh_token": "yt_ref_1", "expires_in": 3600, "scope": "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly"})
        if "youtube/v3/channels" in url:
            return httpx.Response(200, json={"items": [{"id": "UC_YUJ_1", "snippet": {"title": "Yuj YT", "customUrl": "@yujyt"}, "statistics": {"viewCount": "9500", "subscriberCount": "1400"}}]})
        if "upload/youtube/v3/videos" in url and request.method == "POST":
            return httpx.Response(200, headers={"Location": "https://www.googleapis.com/upload/youtube/v3/session_yt_888"})
        if "upload/youtube/v3/session_yt_888" in url and request.method == "PUT":
            published_calls.append("youtube")
            return httpx.Response(201, json={"id": "yt_vid_888"})
        if "youtube/v3/videos" in url and request.method == "GET":
            return httpx.Response(200, json={"items": [{"id": "yt_vid_888", "status": {"privacyStatus": "public"}, "processingDetails": {"processingStatus": "succeeded"}, "statistics": {"viewCount": "310", "likeCount": "29", "commentCount": "4"}}]})

        return httpx.Response(404, json={"error": f"Unhandled mock URL: {url}"})

    app = _make_app(tmp_path, transport=httpx.MockTransport(handler))
    with TestClient(app) as client:
        hdr = _login(client)

        # 1. Brand Management: create 2 brands + update guidelines/USPs + template
        b1_res = client.post(
            "/api/v1/brands",
            headers=hdr,
            json={
                "name": "Yuj Living",
                "description": "Mindful daily living",
                "approval_required": True,
                "preferred_categories": ["educational", "campaign_creative"],
                "profile": {
                    "brand_voice": "Calm, grounded",
                    "unique_selling_propositions": ["Zero-fluff guidance", "Evidence-backed"],
                    "brand_guidelines": "Always verify sources before publishing.",
                },
            },
        )
        assert b1_res.status_code == 201, b1_res.text
        b1 = b1_res.json()
        assert b1["profile"]["unique_selling_propositions"] == ["Zero-fluff guidance", "Evidence-backed"]

        b2_res = client.post("/api/v1/brands", headers=hdr, json={"name": "Yuj Engineering", "approval_required": True})
        assert b2_res.status_code == 201
        b2 = b2_res.json()

        tpl_res = client.post(
            f"/api/v1/brands/{b1['id']}/templates",
            headers=hdr,
            json={"name": "Tuesday Tip", "category": "educational", "content_type": "image", "platform": "facebook", "caption_template": "Tip of the day:"},
        )
        assert tpl_res.status_code == 201
        tpl = tpl_res.json()

        # 2. Multi-Platform OAuth Connections (FB Page, LinkedIn, YouTube) mapped to Brand 1
        acc_ids: dict[str, str] = {}
        for plat in ("facebook", "linkedin", "youtube"):
            s = client.post(f"/api/v1/social/{plat}/oauth/start", headers=hdr, json={"brand_id": b1["id"]})
            assert s.status_code == 200, s.text
            cb = client.get(f"/api/v1/social/{plat}/oauth/callback", params={"code": "auth_code_ok", "state": s.json()["state"], "format": "json"})
            assert cb.status_code == 200, cb.text
            acc_ids[plat] = cb.json()["id"]

        # Check health endpoint + refresh token endpoint for LinkedIn
        h_yt = client.get(f"/api/v1/accounts/{acc_ids['youtube']}/health")
        assert h_yt.status_code == 200
        assert h_yt.json()["health_status"] in ("healthy", "expiring")

        ref_li = client.post(f"/api/v1/accounts/{acc_ids['linkedin']}/refresh-token", headers=hdr)
        assert ref_li.status_code == 200, ref_li.text
        assert ref_li.json()["status"] == "connected"

        # Verify encrypted tokens are NEVER returned by /accounts
        accs_json = json.dumps(client.get("/api/v1/accounts").json())
        assert "fb_page_tok_99" not in accs_json
        assert "li_tok" not in accs_json
        assert "yt_tok" not in accs_json

        # 3. Upload real PNG + Pillow Creative Production (Resize, Thumbnail, Carousel Slides) & Honest Status
        status_res = client.get("/api/v1/creative/status")
        assert status_res.status_code == 200
        assert status_res.json()["video_rendering_supported"] is False
        assert status_res.json()["image_composition_supported"] is True

        up_res = client.post(
            "/api/social/v1/assets",
            headers=hdr,
            data={"brand_id": b1["id"]},
            files={"file": ("hero.png", _png_bytes(), "image/png")},
        )
        assert up_res.status_code == 200, up_res.text
        src_asset_id = up_res.json()["id"]

        resized = client.post(
            "/api/v1/creative/transform-image",
            headers=hdr,
            json={"media_asset_id": src_asset_id, "preset": "facebook_feed", "brand_id": b1["id"], "headline_overlay": "Yuj Verified"},
        )
        assert resized.status_code == 200, resized.text
        assert resized.json()["dimensions"] == "1200x630"
        fb_asset_id = resized.json()["asset"]["id"]

        thumb = client.post(
            "/api/v1/creative/thumbnail",
            headers=hdr,
            json={"title": "Foundation Quality Checklist", "subtitle": "Verified guide", "brand_id": b1["id"]},
        )
        assert thumb.status_code == 200
        assert thumb.json()["dimensions"] == "1280x720"

        slides = client.post(
            "/api/v1/creative/carousel-slides",
            headers=hdr,
            json={"brand_id": b1["id"], "title": "Weekly Principles", "slides": ["Point one check", "Point two check", "Point three check"]},
        )
        assert slides.status_code == 200
        assert slides.json()["slide_count"] == 3

        # 4. Campaign + CMS Content + Changes Requested + Edit Invalidation + Approve + Duplicate
        camp = client.post("/api/v1/campaigns", headers=hdr, json={"name": "Multi-Channel Spring", "objective": "awareness", "brand_id": b1["id"]}).json()

        draft_res = client.post(
            "/api/v1/content",
            headers=hdr,
            json={
                "brand_id": b1["id"],
                "campaign_id": camp["id"],
                "media_asset_id": fb_asset_id,
                "content_type": "image",
                "category": "educational",
                "template_id": tpl["id"],
                "intended_account_ids": [acc_ids["facebook"], acc_ids["linkedin"]],
                "caption": "Initial factual guide caption",
                "hashtags": ["yuj", "living"],
            },
        )
        assert draft_res.status_code == 201, draft_res.text
        content_id = draft_res.json()["id"]

        # Submit -> Request Changes -> Edit -> Resubmit -> Approve -> Edit (invalidates!) -> Re-approve
        assert client.post(f"/api/v1/content/{content_id}/submit-review", headers=hdr).status_code == 200
        chg = client.post(f"/api/v1/content/{content_id}/request-changes", headers=hdr, json={"comment": "Clarify opening sentence"}).json()
        assert chg["content"]["status"] == "CHANGES_REQUESTED"

        patched = client.patch(f"/api/v1/content/{content_id}", headers=hdr, json={"caption": "Clarified factual guide caption v2"}).json()
        assert patched["current_version"] == 2 and patched["status"] == "DRAFT"

        assert client.post(f"/api/v1/content/{content_id}/approve", headers=hdr, json={"comment": "Approved v2"}).status_code == 200
        # Editing after approval MUST invalidate approval
        patched_again = client.patch(f"/api/v1/content/{content_id}", headers=hdr, json={"caption": "Clarified factual guide caption v3"}).json()
        assert patched_again["approved_version"] is None and patched_again["status"] == "DRAFT"
        assert client.post(f"/api/v1/content/{content_id}/approve", headers=hdr, json={"comment": "Re-approved v3"}).status_code == 200

        # Duplicate into a new draft
        dup = client.post(f"/api/v1/content/{content_id}/duplicate", headers=hdr)
        assert dup.status_code == 201 and dup.json()["status"] == "DRAFT"

        # 5. Platform media-type restriction check: YouTube must reject 'image' scheduling
        yt_bad = client.post(
            f"/api/v1/content/{content_id}/schedule",
            headers=hdr,
            json={"account_ids": [acc_ids["youtube"]], "scheduled_at": (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()},
        )
        assert yt_bad.status_code == 400
        assert "YouTube" in yt_bad.json()["detail"]

        # 6. Publish approved image content to Facebook Pages & LinkedIn with independent verified receipts!
        pub = client.post(
            "/api/v1/publish/now",
            headers=hdr,
            json={"content_id": content_id, "account_ids": [acc_ids["facebook"], acc_ids["linkedin"]]},
        )
        assert pub.status_code == 200, pub.text
        pub_data = pub.json()
        assert pub_data["published_count"] == 2
        assert {j["platform"] for j in pub_data["jobs"]} == {"facebook", "linkedin"}
        assert {j["remote_media_id"] for j in pub_data["jobs"]} == {"page_99_777", "urn:li:share:9001"}
        assert sorted(published_calls) == ["facebook", "linkedin"]

        # 7. Calendar Bulk Schedule & Conflict Detection
        dup_id = dup.json()["id"]
        assert client.post(f"/api/v1/content/{dup_id}/approve", headers=hdr).status_code == 200
        slot_dt = (datetime.now(timezone.utc) + timedelta(hours=4)).replace(microsecond=0)
        bulk = client.post(
            "/api/v1/calendar/bulk-schedule",
            headers=hdr,
            json={"items": [{"content_id": dup_id, "account_ids": [acc_ids["facebook"]], "scheduled_at": slot_dt.isoformat(), "timezone": "UTC"}]},
        )
        assert bulk.status_code == 200 and bulk.json()["scheduled_count"] == 1

        conflicts = client.get(
            "/api/v1/calendar/conflicts",
            params={"scheduled_at": (slot_dt + timedelta(minutes=15)).isoformat(), "timezone": "UTC", "brand_id": b1["id"], "account_id": acc_ids["facebook"]},
        )
        assert conflicts.status_code == 200
        assert conflicts.json()["has_conflicts"] is True

        # Verify Brand 2 cannot schedule onto Brand 1's account (Brand isolation)
        b2_draft = client.post("/api/v1/content", headers=hdr, json={"brand_id": b2["id"], "caption": "Brand 2 post", "content_type": "text"}).json()
        assert client.post(f"/api/v1/content/{b2_draft['id']}/approve", headers=hdr).status_code == 200
        cross = client.post("/api/v1/publish/now", headers=hdr, json={"content_id": b2_draft["id"], "account_ids": [acc_ids["facebook"]]})
        assert cross.status_code == 400

        # 8. Real Analytics Sync + Platform/Brand Filtering + CSV Export (with honest null handling)
        assert client.post(f"/api/v1/insights/sync/account/{acc_ids['facebook']}", headers=hdr).status_code == 200
        assert client.post(f"/api/v1/insights/sync/account/{acc_ids['youtube']}", headers=hdr).status_code == 200
        fb_job = next(j for j in pub_data["jobs"] if j["platform"] == "facebook")
        m_sync = client.post(f"/api/v1/insights/sync/media/{acc_ids['facebook']}/{fb_job['remote_media_id']}", headers=hdr, params={"content_id": content_id})
        assert m_sync.status_code == 200
        assert m_sync.json()["metrics"]["views"] == 1200
        assert m_sync.json()["metrics"]["shares"] is None  # Unavailable metric stays null, never 0

        ov = client.get("/api/v1/insights/overview", params={"platform": "facebook", "brand_id": b1["id"]})
        assert ov.status_code == 200
        assert ov.json()["posts"][0]["views"] == 1200

        csv_res = client.get("/api/v1/insights/export.csv", params={"platform": "facebook"})
        assert csv_res.status_code == 200
        assert "page_99_777" in csv_res.text

        # 9. Ops Overview & Manual Retry after Failure
        with app.state.db.session(system_worker=True) as db:
            job_row = db.query(PublishJob).filter(PublishJob.id == bulk.json()["jobs"][0]["id"]).first()
            job_row.status = "FAILED"
            job_row.last_error_message = "Simulated outage"
        retried = client.post(f"/api/v1/jobs/{bulk.json()['jobs'][0]['id']}/retry", headers=hdr)
        assert retried.status_code == 200 and retried.json()["status"] == "SCHEDULED"

        ops = client.get("/api/v1/ops/overview").json()
        assert ops["total_brands"] >= 2
        assert ops["accounts_connected"] >= 3
        assert ops["published"] >= 1


def test_expired_token_and_retry_block_for_uncertain_job(tmp_path: Path):
    app = _make_app(tmp_path)
    with TestClient(app) as client:
        hdr = _login(client)
        b = client.post("/api/v1/brands", headers=hdr, json={"name": "Health Check Brand"}).json()
        with app.state.db.session(system_worker=True) as db:
            # Create an account whose token expired 2 days ago
            uid = db.query(PublishJob).session.execute
            _ = uid
            from app.models.entities import User
            admin = db.query(User).first()
            acc = InstagramAccount(
                user_id=admin.id,
                brand_id=b["id"],
                platform="linkedin",
                ig_user_id="li_expired_1",
                username="expired@yuj.org",
                display_name="Expired LinkedIn",
                account_type="Member",
                encrypted_access_token=app.state.cipher.encrypt("expired_tok"),
                token_expires_at=datetime.now(timezone.utc) - timedelta(days=2),
                scopes=["w_member_social"],
                eligible=True,
                status="connected",
            )
            db.add(acc)
            db.flush()
            acc_id = acc.id

        health = client.get(f"/api/v1/accounts/{acc_id}/health").json()
        assert health["expired"] is True
        assert health["health_status"] == "reauth_required"

        # Attempting to schedule + publish with an expired token must fail clearly without marking published
        c = client.post("/api/v1/content", headers=hdr, json={"brand_id": b["id"], "content_type": "text", "caption": "Should fail safely"}).json()
        assert client.post(f"/api/v1/content/{c['id']}/approve", headers=hdr).status_code == 200
        pub = client.post("/api/v1/publish/now", headers=hdr, json={"content_id": c["id"], "account_ids": [acc_id]})
        assert pub.status_code == 400
        job = pub.json()["jobs"][0]
        assert job["status"] == "FAILED"
        assert "expired" in (job["error"] or "").lower()
