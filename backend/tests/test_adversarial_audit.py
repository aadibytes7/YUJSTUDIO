"""Adversarial security, concurrency, IDOR, OAuth binding, and regression tests."""
from __future__ import annotations

import asyncio
import io
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock

_HERE = Path(__file__).resolve().parent
_BACKEND = _HERE.parent
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from PIL import Image

from app.config.settings import Config
from app.main import create_app
from app.models.entities import InstagramAccount


def _jpeg(w: int = 640, h: int = 640) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (w, h), color=(40, 120, 100)).save(buf, format="JPEG")
    return buf.getvalue()


def _app(tmp_path: Path, **kwargs):
    return create_app(
        Config(
            env_mode=kwargs.get("env_mode", "development"),
            database_url=f"sqlite:///{(tmp_path / 'adv.db').as_posix()}",
            redis_url=kwargs.get("redis_url", ""),
            console_password="operator-secure-pass-1234",
            session_secret="adv-test-session-secret-32-chars-minimum-000",
            token_encryption_keys=Fernet.generate_key().decode(),
            console_origin="http://testserver",
            cookie_secure=False,
            allow_http_upstream=True,
            instagram_app_id="ig_app_adv",
            instagram_app_secret="ig_sec_adv",
            instagram_redirect_uri="http://testserver/api/v1/instagram/oauth/callback",
            max_image_bytes=kwargs.get("max_image_bytes", 1024 * 1024),
            max_video_bytes=kwargs.get("max_video_bytes", 2 * 1024 * 1024),
        )
    )


def _reg(client: TestClient, email: str) -> str:
    res = client.post(
        "/api/auth/register",
        json={"email": email, "password": "StrongPassword123!", "full_name": email.split("@")[0]},
        headers={"Origin": "http://testserver"},
    )
    assert res.status_code == 201, res.text
    return res.json()["csrf"]


def test_cross_tenant_idor_on_brand_campaign_media_and_oauth(tmp_path: Path):
    app = _app(tmp_path)
    with TestClient(app) as ca, TestClient(app) as cb:
        csrf_a = _reg(ca, "a@yuj.test")
        csrf_b = _reg(cb, "b@yuj.test")

        brand_a = ca.post("/api/v1/brands", json={"name": "A Brand", "approval_required": False}, headers={"X-CSRF-Token": csrf_a}).json()
        camp_a = ca.post("/api/v1/campaigns", json={"name": "A Camp", "brand_id": brand_a["id"]}, headers={"X-CSRF-Token": csrf_a}).json()
        media_a = ca.post(
            "/api/v1/media/upload",
            files={"file": ("a.jpg", _jpeg(), "image/jpeg")},
            data={"brand_id": brand_a["id"]},
            headers={"X-CSRF-Token": csrf_a},
        ).json()

        # Tenant B referencing Tenant A's brand_id in OAuth start, media upload, campaign, or content MUST fail 404
        assert (
            cb.post(
                "/api/v1/instagram/oauth/start",
                json={"brand_id": brand_a["id"]},
                headers={"X-CSRF-Token": csrf_b},
            ).status_code
            == 404
        )
        assert (
            cb.post(
                "/api/v1/media/upload-url",
                json={"brand_id": brand_a["id"], "filename": "x.jpg", "mime_type": "image/jpeg", "size_bytes": 1000},
                headers={"X-CSRF-Token": csrf_b},
            ).status_code
            == 404
        )
        assert (
            cb.post(
                "/api/v1/campaigns",
                json={"name": "Stolen Brand Camp", "brand_id": brand_a["id"]},
                headers={"X-CSRF-Token": csrf_b},
            ).status_code
            == 404
        )
        assert (
            cb.post(
                "/api/v1/content",
                json={"brand_id": brand_a["id"], "caption": "IDOR brand"},
                headers={"X-CSRF-Token": csrf_b},
            ).status_code
            == 404
        )
        assert (
            cb.post(
                "/api/v1/content",
                json={"campaign_id": camp_a["id"], "caption": "IDOR camp"},
                headers={"X-CSRF-Token": csrf_b},
            ).status_code
            == 404
        )
        assert (
            cb.post(
                "/api/v1/content",
                json={"media_asset_id": media_a["id"], "caption": "IDOR media"},
                headers={"X-CSRF-Token": csrf_b},
            ).status_code
            == 404
        )

        # Compatibility slug like "yuj-foundation" on /api/social/v1/assets must NOT crash with FK IntegrityError
        slug_up = ca.post(
            "/api/social/v1/assets",
            files={"file": ("slug.jpg", _jpeg(), "image/jpeg")},
            data={"brand": "yuj-foundation"},
            headers={"X-CSRF-Token": csrf_a},
        )
        assert slug_up.status_code == 200


def test_oauth_callback_samesite_binding_and_csrf_replay_protection(tmp_path: Path):
    app = _app(tmp_path)

    def ig_mock(req: httpx.Request) -> httpx.Response:
        if req.url.host == "api.instagram.com":
            return httpx.Response(200, json={"access_token": "SHORT_1", "user_id": 17841400099})
        if req.url.path == "/access_token":
            return httpx.Response(200, json={"access_token": "LONG_1", "expires_in": 5184000})
        if req.url.path.endswith("/me"):
            return httpx.Response(200, json={"user_id": "17841400099", "username": "creator_ok", "account_type": "Media_Creator"})
        return httpx.Response(404)

    app.state.oauth.transport = httpx.MockTransport(ig_mock)

    with TestClient(app) as client:
        csrf = _reg(client, "creator@yuj.test")
        start = client.post("/api/v1/instagram/oauth/start", headers={"X-CSRF-Token": csrf})
        assert start.status_code == 200
        oauth_state = start.json()["state"]
        binding_cookie = client.cookies.get("yuj_oauth_binding")
        assert binding_cookie

        # Simulate browser cross-site redirect from instagram.com where SameSite=Strict session cookie is withheld,
        # only the SameSite=Lax yuj_oauth_binding cookie is sent!
        with TestClient(app) as redirect_browser:
            redirect_browser.cookies.set("yuj_oauth_binding", binding_cookie)
            cb = redirect_browser.get(
                "/api/v1/instagram/oauth/callback",
                params={"code": "CODE_CREATOR", "state": oauth_state, "format": "json"},
            )
            assert cb.status_code == 200, cb.text
            assert cb.json()["eligible"] is True
            assert cb.json()["account_type"] == "Media_Creator"

        # Without BOTH session and binding cookie -> 401
        with TestClient(app) as attacker:
            assert (
                attacker.get(
                    "/api/v1/instagram/oauth/callback",
                    params={"code": "CODE_X", "state": oauth_state, "format": "json"},
                ).status_code
                == 401
            )


def test_login_csrf_origin_null_referer_and_email_rate_limit(tmp_path: Path):
    app = _app(tmp_path)
    with TestClient(app) as client:
        _reg(client, "victim@yuj.test")

    with TestClient(app) as attacker:
        assert attacker.post("/api/auth/login", json={"email": "victim@yuj.test", "password": "wrong"}, headers={"Origin": "null"}).status_code == 403
        assert attacker.post("/api/auth/login", json={"email": "victim@yuj.test", "password": "wrong"}, headers={"Referer": "https://evil.example/form.html"}).status_code == 403

        for _ in range(8):
            res = attacker.post("/api/auth/login", json={"email": "victim@yuj.test", "password": "wrong-password-123"}, headers={"Origin": "http://testserver"})
            assert res.status_code == 401

        blocked = attacker.post("/api/auth/login", json={"email": "victim@yuj.test", "password": "wrong-password-123"}, headers={"Origin": "http://testserver"})
        assert blocked.status_code == 429


def test_health_ready_honest_redis_and_supabase_range_size_validation(tmp_path: Path):
    app = _app(tmp_path, max_image_bytes=50_000, max_video_bytes=100_000)
    with TestClient(app) as client:
        hr = client.get("/health/ready")
        assert hr.status_code == 200
        assert hr.json()["redis"] == "not_configured"

        # Local direct upload cannot overwrite finalized asset
        csrf = _reg(client, "medsec@yuj.test")
        jpeg_bytes = _jpeg()
        up = client.post(
            "/api/v1/media/upload-url",
            json={"filename": "ok.jpg", "mime_type": "image/jpeg", "size_bytes": len(jpeg_bytes)},
            headers={"X-CSRF-Token": csrf},
        ).json()
        assert client.put(up["upload_url"], content=jpeg_bytes, headers={"X-CSRF-Token": csrf, "Content-Type": "image/jpeg"}).status_code == 200
        assert client.post("/api/v1/media/finalize", json={"asset_id": up["asset_id"]}, headers={"X-CSRF-Token": csrf}).status_code == 200
        assert client.put(up["upload_url"], content=jpeg_bytes, headers={"X-CSRF-Token": csrf, "Content-Type": "image/jpeg"}).status_code == 409


@pytest.mark.asyncio
async def test_supabase_content_range_size_limit_enforced(tmp_path: Path, monkeypatch):
    app = _app(tmp_path, max_image_bytes=50_000, max_video_bytes=100_000)
    fake_bucket = MagicMock()
    fake_bucket.create_signed_upload_url.return_value = {"signed_url": "https://sb.local/upload", "token": "t"}
    fake_bucket.create_signed_url.return_value = {"signedURL": "https://sb.local/read/file.jpg"}
    fake_sb = MagicMock()
    fake_sb.storage.from_.return_value = fake_bucket

    # Bypass config check to test Supabase finalize path directly
    app.state.storage._supabase = fake_sb
    object.__setattr__(app.state.config, "supabase_url", "https://sb.local")
    object.__setattr__(app.state.config, "supabase_service_key", "sb_key")

    # Mock httpx.AsyncClient used inside finalize_upload to return 206 with Content-Range total > max_image_bytes
    class FakeResp:
        status_code = 206
        content = _jpeg()[:128]
        headers = {"content-length": "128", "content-range": "bytes 0-127/250000"}

    class FakeClient:
        def __init__(self, *a, **kw):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def get(self, *a, **kw):
            return FakeResp()

    monkeypatch.setattr("app.services.media_storage.httpx.AsyncClient", FakeClient)

    with TestClient(app) as client:
        csrf = _reg(client, "sb@yuj.test")
        up = client.post(
            "/api/v1/media/upload-url",
            json={"filename": "small_claim.jpg", "mime_type": "image/jpeg", "size_bytes": 1000},
            headers={"X-CSRF-Token": csrf},
        ).json()
        res = client.post("/api/v1/media/finalize", json={"asset_id": up["asset_id"]}, headers={"X-CSRF-Token": csrf})
        assert res.status_code == 413
        fake_bucket.remove.assert_called_once()


@pytest.mark.asyncio
async def test_concurrent_worker_atomic_lock_and_expired_token_and_missing_scope(tmp_path: Path):
    app = _app(tmp_path)
    publish_calls = 0

    def slow_meta(req: httpx.Request) -> httpx.Response:
        nonlocal publish_calls
        if req.url.path.endswith("/media"):
            return httpx.Response(200, json={"id": "C_1"})
        if req.url.path.endswith("/media_publish"):
            publish_calls += 1
            return httpx.Response(200, json={"id": "M_1"})
        if req.url.path.endswith("/M_1"):
            return httpx.Response(200, json={"id": "M_1", "permalink": "https://instagram.com/p/M_1/"})
        return httpx.Response(404)

    app.state.publisher.transport = httpx.MockTransport(slow_meta)

    with TestClient(app) as client:
        csrf = _reg(client, "conc@yuj.test")
        uid = client.get("/api/auth/me").json()["user_id"]

        with app.state.db.session(uid) as db:
            acc = InstagramAccount(
                user_id=uid,
                ig_user_id="17841411111",
                username="conc_acc",
                account_type="Business",
                encrypted_access_token=app.state.cipher.encrypt("TOK"),
                token_expires_at=datetime.now(timezone.utc) + timedelta(days=10),
                scopes=["instagram_business_basic", "instagram_business_content_publish"],
                eligible=True,
                status="connected",
            )
            db.add(acc)
            db.flush()
            acc_id = acc.id

        img = client.post(
            "/api/v1/media/upload",
            files={"file": ("c.jpg", _jpeg(), "image/jpeg")},
            headers={"X-CSRF-Token": csrf},
        ).json()
        draft = client.post(
            "/api/v1/content",
            json={"content_type": "image", "caption": "Atomic lock test", "media_asset_id": img["id"]},
            headers={"X-CSRF-Token": csrf},
        ).json()
        client.post(f"/api/v1/content/{draft['id']}/approve", headers={"X-CSRF-Token": csrf})
        job = client.post(
            f"/api/v1/content/{draft['id']}/schedule",
            json={"account_ids": [acc_id], "scheduled_at": (datetime.now(timezone.utc) + timedelta(seconds=1)).isoformat()},
            headers={"X-CSRF-Token": csrf},
        ).json()[0]

        # Backdate scheduled_at so job is due, then fire two concurrent worker executions
        with app.state.db.session(system_worker=True) as db:
            from app.models.entities import PublishJob

            jrow = db.query(PublishJob).filter(PublishJob.id == job["id"]).first()
            jrow.scheduled_at = datetime.now(timezone.utc) - timedelta(seconds=5)

        await asyncio.gather(
            app.state.scheduler.execute_publish_job(job["id"], worker_id="w1"),
            app.state.scheduler.execute_publish_job(job["id"], worker_id="w2"),
        )
        assert publish_calls == 1

        # Missing insights scope -> 403
        assert client.post(f"/api/v1/insights/sync/account/{acc_id}", headers={"X-CSRF-Token": csrf}).status_code == 403

        # Expired token -> rejected 401 before calling Meta & account flagged reauth_required
        with app.state.db.session(uid) as db:
            arow = db.query(InstagramAccount).filter(InstagramAccount.id == acc_id).first()
            arow.token_expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
            arow.scopes = ["instagram_business_basic", "instagram_business_content_publish", "instagram_business_manage_insights"]

        assert client.post(f"/api/v1/insights/sync/account/{acc_id}", headers={"X-CSRF-Token": csrf}).status_code == 401
        assert client.get("/api/v1/accounts").json()[0]["status"] == "reauth_required"


def test_social_planner_and_reject_compatibility_routes(tmp_path: Path):
    app = _app(tmp_path)
    with TestClient(app) as client:
        csrf = _reg(client, "planner@yuj.test")
        camp = client.post(
            "/api/social/v1/campaigns",
            json={"name": "Q4 Launch", "objective": "awareness", "brands": ["default"]},
            headers={"X-CSRF-Token": csrf},
        ).json()
        suggest = client.post(
            "/api/social/v1/planning/objective-preview",
            json={"campaign_id": camp["id"], "seed_topic": "Clean Design", "count": 3},
            headers={"X-CSRF-Token": csrf},
        )
        assert suggest.status_code == 200
        assert len(suggest.json()["suggested_topics"]) == 3

        plan = client.post(
            "/api/social/v1/plans/weekly",
            json={
                "campaign_id": camp["id"],
                "week_start": "2026-12-07",
                "timezone": "Asia/Kolkata",
                "lines": [{"brand": "default", "platform": "instagram", "topics": suggest.json()["suggested_topics"]}],
            },
            headers={"X-CSRF-Token": csrf},
        )
        assert plan.status_code == 201
        assert len(plan.json()["slots"]) == 3
        assert len(client.get("/api/social/v1/plans").json()) == 1

        cnt = client.post(
            "/api/social/v1/content",
            json={"campaign_id": camp["id"], "content_type": "image", "caption": "Draft to reject"},
            headers={"X-CSRF-Token": csrf},
        ).json()
        rej = client.post(
            f"/api/social/v1/content/{cnt['id']}/reject",
            json={"comment": "Needs better hook"},
            headers={"X-CSRF-Token": csrf},
        )
        assert rej.status_code == 200
        assert rej.json()["content"]["status"] == "REJECTED"
