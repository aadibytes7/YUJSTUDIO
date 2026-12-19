"""Comprehensive V2.0 test suite covering Security, Instagram OAuth, Media, Reels,
Photo/Carousel/Stories, Scheduling, Approval, Persistence/Migrations, Insights, and Compliance.
"""
from __future__ import annotations

import hashlib
import hmac
import io
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_BACKEND = _HERE.parent
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

import httpx
import pytest
from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from PIL import Image

from app.config.settings import Config
from app.main import create_app
from app.models.entities import InstagramAccount
from app.repositories.base import resolve_owned_brand_id
from app.security.crypto import TokenCipher, b64


def _make_jpeg_bytes(width: int = 640, height: int = 640) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color=(25, 110, 90)).save(buf, format="JPEG")
    return buf.getvalue()


def _make_mp4_bytes(size: int = 256) -> bytes:
    # Valid ISO Base Media File Format ftyp box (isom)
    header = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom"
    return header + b"\x00" * max(0, size - len(header))


def _build_test_app(tmp_path: Path, **overrides):
    key1 = Fernet.generate_key().decode()
    cfg = Config(
        env_mode=overrides.get("env_mode", "development"),
        database_url=overrides.get("database_url", f"sqlite:///{(tmp_path / 'test_v2.db').as_posix()}"),
        console_password=overrides.get("console_password", "super-strong-operator-pass-123"),
        session_secret=overrides.get("session_secret", "test-session-secret-with-at-least-32-chars"),
        token_encryption_keys=overrides.get("token_encryption_keys", key1),
        console_origin=overrides.get("console_origin", "http://testserver"),
        cookie_secure=False,
        allow_http_upstream=True,
        instagram_app_id=overrides.get("instagram_app_id", "ig_app_123"),
        instagram_app_secret=overrides.get("instagram_app_secret", "ig_secret_abc"),
        instagram_redirect_uri=overrides.get("instagram_redirect_uri", "http://testserver/api/v1/instagram/oauth/callback"),
        meta_app_secret=overrides.get("meta_app_secret", "meta_secret_xyz"),
        meta_webhook_verify_token=overrides.get("meta_webhook_verify_token", "yuj_verify_tok"),
        public_base_url="https://studio.yuj.example",
        max_image_bytes=overrides.get("max_image_bytes", 1024 * 1024),
        max_video_bytes=overrides.get("max_video_bytes", 2 * 1024 * 1024),
    )
    return create_app(cfg)


def _register_and_login(client: TestClient, email: str, password: str = "StrongPassword123!") -> str:
    res = client.post(
        "/api/auth/register",
        json={"email": email, "password": password, "full_name": email.split("@")[0], "timezone": "Asia/Kolkata"},
        headers={"Origin": "http://testserver"},
    )
    assert res.status_code == 201, res.text
    return res.json()["csrf"]


# ---------------------------------------------------------------------------
# 1. SECURITY TESTS
# ---------------------------------------------------------------------------
def test_security_auth_csrf_cors_and_path_traversal(tmp_path: Path):
    app = _build_test_app(tmp_path)
    with TestClient(app) as client:
        # Missing auth -> 401
        assert client.get("/api/v1/accounts").status_code == 401
        assert client.get("/api/social/v1/accounts").status_code == 401

        # Hardcoded legacy admin key must NEVER grant access
        assert client.get(
            "/api/social/v1/accounts",
            headers={"X-YUJ-Social-Key": "yuj_admin_secret_key_1234567890_v05"},
        ).status_code == 401

        csrf = _register_and_login(client, "alice@yuj.test")

        # Missing CSRF -> 403
        assert client.post("/api/v1/brands", json={"name": "Brand A"}).status_code == 403
        # Invalid CSRF -> 403
        assert client.post(
            "/api/v1/brands",
            json={"name": "Brand A"},
            headers={"X-CSRF-Token": "invalid-csrf", "Origin": "http://testserver"},
        ).status_code == 403
        # Disallowed cross-origin -> 403 (even vercel.app!)
        assert client.post(
            "/api/v1/brands",
            json={"name": "Brand A"},
            headers={"X-CSRF-Token": csrf, "Origin": "https://evil.vercel.app"},
        ).status_code == 403

        # Valid request succeeds
        b_res = client.post(
            "/api/v1/brands",
            json={"name": "Brand A"},
            headers={"X-CSRF-Token": csrf, "Origin": "http://testserver"},
        )
        assert b_res.status_code == 201

        # Path traversal blocked on /uploads
        assert client.get("/uploads/..%2Fgateway.py").status_code in (400, 404)
        assert client.get("/uploads/nonexistent.png").status_code == 400  # rejects non-UUID format

        # Logout revokes session server-side even if old cookie is replayed
        saved_cookie = client.cookies.get("yuj_console_session")
        assert client.post("/api/logout", headers={"X-CSRF-Token": csrf}).status_code == 200
        assert client.get("/api/v1/accounts").status_code == 401
        client.cookies.set("yuj_console_session", saved_cookie)
        assert client.get("/api/v1/accounts").status_code == 401


def test_cross_tenant_isolation_and_role_authorization(tmp_path: Path):
    app = _build_test_app(tmp_path)
    with TestClient(app) as client_a, TestClient(app) as client_b:
        csrf_a = _register_and_login(client_a, "tenant_a@yuj.test")
        csrf_b = _register_and_login(client_b, "tenant_b@yuj.test")

        brand_a = client_a.post(
            "/api/v1/brands", json={"name": "Tenant A Brand"}, headers={"X-CSRF-Token": csrf_a}
        ).json()
        content_a = client_a.post(
            "/api/v1/content",
            json={"brand_id": brand_a["id"], "content_type": "image", "caption": "Tenant A Secret Draft"},
            headers={"X-CSRF-Token": csrf_a},
        ).json()

        # Tenant B cannot read or modify Tenant A's content or brand
        assert client_b.get(f"/api/v1/content/{content_a['id']}").status_code == 404
        assert (
            client_b.patch(
                f"/api/v1/content/{content_a['id']}",
                json={"caption": "Hacked"},
                headers={"X-CSRF-Token": csrf_b},
            ).status_code
            == 404
        )
        assert (
            client_b.post(
                f"/api/v1/content/{content_a['id']}/approve",
                headers={"X-CSRF-Token": csrf_b},
            ).status_code
            == 404
        )

        # Role authorization: editor cannot approve content
        editor_user = app.state.auth.register_user(
            email="editor@yuj.test", password="EditorPassword123!", full_name="Editor", role="editor"
        )
        with TestClient(app) as client_ed:
            ed_login = client_ed.post(
                "/api/auth/login",
                json={"email": editor_user.email, "password": "EditorPassword123!"},
            )
            csrf_ed = ed_login.json()["csrf"]
            ed_draft = client_ed.post(
                "/api/v1/content",
                json={"content_type": "image", "caption": "Editor draft"},
                headers={"X-CSRF-Token": csrf_ed},
            ).json()
            assert (
                client_ed.post(
                    f"/api/v1/content/{ed_draft['id']}/approve",
                    headers={"X-CSRF-Token": csrf_ed},
                ).status_code
                == 403
            )


def test_token_encryption_key_rotation(tmp_path: Path):
    k1 = Fernet.generate_key().decode()
    k2 = Fernet.generate_key().decode()
    cipher_old = TokenCipher(k1)
    encrypted = cipher_old.encrypt("IGQV_SECRET_TOKEN_XYZ")
    assert "IGQV_SECRET_TOKEN_XYZ" not in encrypted

    # New cipher has k2 primary and k1 secondary for rotation
    cipher_rotated = TokenCipher(f"{k2},{k1}")
    assert cipher_rotated.decrypt(encrypted) == "IGQV_SECRET_TOKEN_XYZ"
    rotated = cipher_rotated.rotate(encrypted)
    assert TokenCipher(k2).decrypt(rotated) == "IGQV_SECRET_TOKEN_XYZ"


# ---------------------------------------------------------------------------
# 2. INSTAGRAM OAUTH & TOKEN LIFECYCLE TESTS
# ---------------------------------------------------------------------------
def test_instagram_oauth_business_vs_personal_and_token_refresh(tmp_path: Path):
    app = _build_test_app(tmp_path)

    state_store = {"account_type": "Business", "refresh_ok": True}

    def ig_handler(req: httpx.Request) -> httpx.Response:
        if req.url.host == "api.instagram.com" and req.url.path == "/oauth/access_token":
            return httpx.Response(200, json={"access_token": "SHORT_TOK_123", "user_id": 17841400001})
        if req.url.host == "graph.instagram.com" and req.url.path == "/access_token":
            return httpx.Response(200, json={"access_token": "LONG_TOK_456", "expires_in": 5184000})
        if req.url.host == "graph.instagram.com" and req.url.path.endswith("/me"):
            return httpx.Response(
                200,
                json={
                    "user_id": "17841400001" if state_store["account_type"] == "Business" else "17841400002",
                    "username": "yuj_official" if state_store["account_type"] == "Business" else "personal_user",
                    "account_type": state_store["account_type"],
                    "name": "YUJ Official",
                },
            )
        if req.url.host == "graph.instagram.com" and req.url.path == "/refresh_access_token":
            if state_store["refresh_ok"]:
                return httpx.Response(200, json={"access_token": "REFRESHED_TOK_789", "expires_in": 5184000})
            return httpx.Response(400, json={"error": {"code": 190, "message": "Token has been revoked"}})
        return httpx.Response(404, json={"error": {"message": "Unhandled mock route"}})

    app.state.oauth.transport = httpx.MockTransport(ig_handler)

    with TestClient(app) as client:
        csrf = _register_and_login(client, "oauth@yuj.test")

        # 1. Start OAuth -> Business account connects cleanly
        start_res = client.post("/api/v1/instagram/oauth/start", headers={"X-CSRF-Token": csrf})
        assert start_res.status_code == 200
        oauth_state = start_res.json()["state"]
        assert "https://www.instagram.com/oauth/authorize" in start_res.json()["authorization_url"]

        cb_res = client.get(
            "/api/v1/instagram/oauth/callback",
            params={"code": "AUTH_CODE_1", "state": oauth_state, "format": "json"},
        )
        assert cb_res.status_code == 200
        data = cb_res.json()
        assert data["eligible"] is True
        assert data["status"] == "connected"
        assert data["username"] == "yuj_official"
        acc_id = data["account_id"]

        # Replay of same OAuth state must fail
        replay = client.get(
            "/api/v1/instagram/oauth/callback",
            params={"code": "AUTH_CODE_1", "state": oauth_state, "format": "json"},
        )
        assert replay.status_code == 400

        # Ensure raw token is encrypted in DB and never leaked to /api/v1/accounts
        accounts = client.get("/api/v1/accounts").json()
        assert len(accounts) == 1
        assert "LONG_TOK_456" not in json.dumps(accounts)
        with app.state.db.session() as db:
            db_acc = db.query(InstagramAccount).filter(InstagramAccount.id == acc_id).first()
            assert db_acc.encrypted_access_token != "LONG_TOK_456"
            # Age last_refreshed_at > 24h so refresh test executes
            db_acc.last_refreshed_at = datetime.now(timezone.utc) - timedelta(hours=30)

        # 2. Refresh token succeeds
        ref_res = client.post(
            f"/api/v1/accounts/{acc_id}/refresh-token",
            headers={"X-CSRF-Token": csrf},
        )
        assert ref_res.status_code == 200
        assert ref_res.json()["refreshed"] is True

        # 3. Revoked token marks account revoked
        with app.state.db.session() as db:
            db_acc = db.query(InstagramAccount).filter(InstagramAccount.id == acc_id).first()
            db_acc.last_refreshed_at = datetime.now(timezone.utc) - timedelta(hours=30)
        state_store["refresh_ok"] = False
        rev_res = client.post(
            f"/api/v1/accounts/{acc_id}/refresh-token",
            headers={"X-CSRF-Token": csrf},
        )
        assert rev_res.status_code == 401
        assert client.get("/api/v1/accounts").json()[0]["status"] == "revoked"

        # 4. Personal account rejection
        state_store["account_type"] = "Personal"
        start2 = client.post("/api/v1/instagram/oauth/start", headers={"X-CSRF-Token": csrf}).json()
        cb_personal = client.get(
            "/api/v1/instagram/oauth/callback",
            params={"code": "AUTH_CODE_2", "state": start2["state"], "format": "json"},
        )
        assert cb_personal.status_code == 200
        pdata = cb_personal.json()
        assert pdata["eligible"] is False
        assert pdata["status"] == "unsupported_personal"
        assert "currently Personal" in pdata["message"]
        assert len(pdata["conversion_guide"]) >= 3


# ---------------------------------------------------------------------------
# 3. MEDIA STORAGE & VALIDATION TESTS
# ---------------------------------------------------------------------------
def test_media_signed_upload_validation_and_limits(tmp_path: Path):
    app = _build_test_app(tmp_path, max_image_bytes=50_000, max_video_bytes=100_000)
    with TestClient(app) as client:
        csrf = _register_and_login(client, "media@yuj.test")

        # 1. Oversized request rejected before upload
        over = client.post(
            "/api/v1/media/upload-url",
            json={"filename": "big.jpg", "mime_type": "image/jpeg", "size_bytes": 99_999},
            headers={"X-CSRF-Token": csrf},
        )
        assert over.status_code == 413

        # 2. Invalid MIME rejected
        bad_mime = client.post(
            "/api/v1/media/upload-url",
            json={"filename": "script.html", "mime_type": "text/html", "size_bytes": 500},
            headers={"X-CSRF-Token": csrf},
        )
        assert bad_mime.status_code == 400

        # 3. Spoofed magic bytes rejected on finalize
        up_info = client.post(
            "/api/v1/media/upload-url",
            json={"filename": "fake.jpg", "mime_type": "image/jpeg", "size_bytes": 500},
            headers={"X-CSRF-Token": csrf},
        ).json()
        put_res = client.put(
            up_info["upload_url"],
            content=b"<html>not a jpeg</html>",
            headers={"X-CSRF-Token": csrf, "Content-Type": "image/jpeg"},
        )
        assert put_res.status_code == 200
        fin_bad = client.post(
            "/api/v1/media/finalize",
            json={"asset_id": up_info["asset_id"]},
            headers={"X-CSRF-Token": csrf},
        )
        assert fin_bad.status_code == 400

        # 4. Valid JPEG upload & signed fetchable URL
        jpeg_bytes = _make_jpeg_bytes(640, 640)
        up_ok = client.post(
            "/api/v1/media/upload-url",
            json={"filename": "valid.jpg", "mime_type": "image/jpeg", "size_bytes": len(jpeg_bytes)},
            headers={"X-CSRF-Token": csrf},
        ).json()
        assert client.put(
            up_ok["upload_url"],
            content=jpeg_bytes,
            headers={"X-CSRF-Token": csrf, "Content-Type": "image/jpeg"},
        ).status_code == 200
        fin_ok = client.post(
            "/api/v1/media/finalize",
            json={"asset_id": up_ok["asset_id"]},
            headers={"X-CSRF-Token": csrf},
        )
        assert fin_ok.status_code == 200
        asset = fin_ok.json()
        assert asset["status"] == "ready"
        assert asset["width"] == 640
        assert "?exp=" in asset["url"] and "&sig=" in asset["url"]


# ---------------------------------------------------------------------------
# 4. APPROVAL, SCHEDULING, REELS, CAROUSEL, STORIES & RECONCILIATION TESTS
# ---------------------------------------------------------------------------
def _seed_connected_account(app, user_id: str, account_type: str = "Business") -> InstagramAccount:
    with app.state.db.session(user_id) as db:
        default_brand_id = resolve_owned_brand_id(db, user_id, None)
        acc = InstagramAccount(
            user_id=user_id,
            brand_id=default_brand_id,
            ig_user_id="17841499999",
            username="yuj_brand",
            display_name="YUJ Brand",
            account_type=account_type,
            encrypted_access_token=app.state.cipher.encrypt("IG_VALID_TOKEN"),
            token_expires_at=datetime.now(timezone.utc) + timedelta(days=30),
            scopes=["instagram_business_basic", "instagram_business_content_publish", "instagram_business_manage_insights"],
            eligible=True,
            status="connected",
        )
        db.add(acc)
        db.flush()
        return acc


@pytest.mark.asyncio
async def test_reels_polling_photo_carousel_stories_and_reconciliation(tmp_path: Path):
    app = _build_test_app(tmp_path)
    app.state.publisher.poll_initial_delay = 0.01
    app.state.publisher.poll_max_delay = 0.02
    app.state.publisher.poll_max_attempts = 3

    calls = []
    poll_mode = {"sequence": ["IN_PROGRESS", "FINISHED"], "publish_timeout": False}

    def meta_handler(req: httpx.Request) -> httpx.Response:
        calls.append((req.method, req.url.path))
        if req.method == "POST" and req.url.path.endswith("/media"):
            return httpx.Response(200, json={"id": f"CONT_{len(calls)}"})
        if req.method == "GET" and req.url.path.startswith("/v22.0/CONT_"):
            nxt = poll_mode["sequence"].pop(0) if poll_mode["sequence"] else "FINISHED"
            if nxt == "ERROR":
                return httpx.Response(200, json={"status_code": "ERROR", "status": "Invalid codec"})
            if nxt == "PUBLISHED":
                return httpx.Response(200, json={"status_code": "PUBLISHED", "media_id": "IG_MEDIA_RECONCILED"})
            return httpx.Response(200, json={"status_code": nxt})
        if req.method == "POST" and req.url.path.endswith("/media_publish"):
            if poll_mode["publish_timeout"]:
                raise httpx.ReadTimeout("Timed out awaiting Meta media_publish")
            return httpx.Response(200, json={"id": "IG_MEDIA_9001"})
        if req.method == "GET" and req.url.path == "/v22.0/IG_MEDIA_9001":
            return httpx.Response(200, json={"id": "IG_MEDIA_9001", "permalink": "https://www.instagram.com/reel/ABC/"})
        return httpx.Response(404, json={"error": {"message": "Not found"}})

    app.state.publisher.transport = httpx.MockTransport(meta_handler)

    with TestClient(app) as client:
        csrf = _register_and_login(client, "pub@yuj.test")
        me = client.get("/api/auth/me").json()
        acc = _seed_connected_account(app, me["user_id"])

        # Upload image & video assets
        img_up = client.post(
            "/api/v1/media/upload",
            files={"file": ("photo.jpg", _make_jpeg_bytes(640, 640), "image/jpeg")},
            headers={"X-CSRF-Token": csrf},
        ).json()
        vid_up = client.post(
            "/api/v1/media/upload",
            files={"file": ("reel.mp4", _make_mp4_bytes(1024), "video/mp4")},
            headers={"X-CSRF-Token": csrf},
        ).json()

        # Create Reel draft -> unapproved cannot schedule/publish
        reel_draft = client.post(
            "/api/v1/content",
            json={"content_type": "reel", "caption": "My first Reel", "media_asset_id": vid_up["id"]},
            headers={"X-CSRF-Token": csrf},
        ).json()
        assert (
            client.post(
                "/api/v1/publish/now",
                json={"content_id": reel_draft["id"], "account_ids": [acc.id]},
                headers={"X-CSRF-Token": csrf},
            ).status_code
            == 409
        )

        # Approve, then edit -> approval MUST invalidate!
        assert (
            client.post(f"/api/v1/content/{reel_draft['id']}/approve", headers={"X-CSRF-Token": csrf}).status_code
            == 200
        )
        edited = client.patch(
            f"/api/v1/content/{reel_draft['id']}",
            json={"caption": "Edited Reel Caption"},
            headers={"X-CSRF-Token": csrf},
        ).json()
        assert edited["status"] == "DRAFT"
        assert edited["approved_version"] is None

        # Re-approve & publish Reel (polls IN_PROGRESS -> FINISHED -> PUBLISHED)
        client.post(f"/api/v1/content/{reel_draft['id']}/approve", headers={"X-CSRF-Token": csrf})
        pub_res = client.post(
            "/api/v1/publish/now",
            json={"content_id": reel_draft["id"], "account_ids": [acc.id]},
            headers={"X-CSRF-Token": csrf},
        )
        assert pub_res.status_code == 200, pub_res.text
        job = pub_res.json()["jobs"][0]
        assert job["status"] == "PUBLISHED"
        assert job["remote_media_id"] == "IG_MEDIA_9001"
        assert job["permalink"] == "https://www.instagram.com/reel/ABC/"

        # Duplicate prevention: executing same job again must NOT call media_publish again
        before_count = len(calls)
        await app.state.scheduler.execute_publish_job(job["id"])
        assert len(calls) == before_count

        # Carousel (2 items)
        car_draft = client.post(
            "/api/v1/content",
            json={
                "content_type": "carousel",
                "caption": "Carousel post",
                "carousel_asset_ids": [img_up["id"], img_up["id"]],
            },
            headers={"X-CSRF-Token": csrf},
        ).json()
        client.post(f"/api/v1/content/{car_draft['id']}/approve", headers={"X-CSRF-Token": csrf})
        car_pub = client.post(
            "/api/v1/publish/now",
            json={"content_id": car_draft["id"], "account_ids": [acc.id]},
            headers={"X-CSRF-Token": csrf},
        )
        assert car_pub.status_code == 200
        assert car_pub.json()["jobs"][0]["status"] == "PUBLISHED"

        # Story
        st_draft = client.post(
            "/api/v1/content",
            json={"content_type": "story", "caption": "", "media_asset_id": img_up["id"]},
            headers={"X-CSRF-Token": csrf},
        ).json()
        client.post(f"/api/v1/content/{st_draft['id']}/approve", headers={"X-CSRF-Token": csrf})
        st_pub = client.post(
            "/api/v1/publish/now",
            json={"content_id": st_draft["id"], "account_ids": [acc.id]},
            headers={"X-CSRF-Token": csrf},
        )
        assert st_pub.status_code == 200

        # Uncertain outcome on timeout -> reconcile via container status PUBLISHED
        poll_mode["publish_timeout"] = True
        unc_draft = client.post(
            "/api/v1/content",
            json={"content_type": "image", "caption": "Timeout test", "media_asset_id": img_up["id"]},
            headers={"X-CSRF-Token": csrf},
        ).json()
        client.post(f"/api/v1/content/{unc_draft['id']}/approve", headers={"X-CSRF-Token": csrf})
        unc_pub = client.post(
            "/api/v1/publish/now",
            json={"content_id": unc_draft["id"], "account_ids": [acc.id]},
            headers={"X-CSRF-Token": csrf},
        )
        assert unc_pub.status_code == 400
        unc_job_id = unc_pub.json()["jobs"][0]["id"]
        assert unc_pub.json()["jobs"][0]["status"] == "UNCERTAIN"

        poll_mode["sequence"] = ["PUBLISHED"]
        rec_res = client.post(f"/api/v1/jobs/{unc_job_id}/reconcile", headers={"X-CSRF-Token": csrf})
        assert rec_res.status_code == 200
        assert rec_res.json()["status"] == "PUBLISHED"


@pytest.mark.asyncio
async def test_scheduling_future_timezone_cancel_reschedule_and_persistence(tmp_path: Path):
    db_file = tmp_path / "persist.db"
    app1 = _build_test_app(tmp_path, database_url=f"sqlite:///{db_file.as_posix()}")

    with TestClient(app1) as client:
        csrf = _register_and_login(client, "sched@yuj.test")
        me = client.get("/api/auth/me").json()
        acc = _seed_connected_account(app1, me["user_id"])
        img = client.post(
            "/api/v1/media/upload",
            files={"file": ("p.jpg", _make_jpeg_bytes(640, 640), "image/jpeg")},
            headers={"X-CSRF-Token": csrf},
        ).json()
        draft = client.post(
            "/api/v1/content",
            json={"content_type": "image", "caption": "Scheduled post", "media_asset_id": img["id"]},
            headers={"X-CSRF-Token": csrf},
        ).json()
        client.post(f"/api/v1/content/{draft['id']}/approve", headers={"X-CSRF-Token": csrf})

        # Future schedule in Asia/Kolkata naive string -> stored in UTC, NOT published immediately
        future_ist = (datetime.now(timezone(timedelta(hours=5, minutes=30))) + timedelta(hours=3)).replace(tzinfo=None)
        sched_res = client.post(
            f"/api/v1/content/{draft['id']}/schedule",
            json={
                "account_ids": [acc.id],
                "scheduled_at": future_ist.isoformat(),
                "timezone": "Asia/Kolkata",
                "idempotency_key": "idem-future-1",
            },
            headers={"X-CSRF-Token": csrf},
        )
        assert sched_res.status_code == 200
        job = sched_res.json()[0]
        assert job["status"] == "SCHEDULED"

        # Worker poll must NOT execute future job early
        assert app1.state.scheduler.get_due_job_ids() == []

        # Reschedule and cancel
        new_future = (datetime.now(timezone.utc) + timedelta(hours=5)).isoformat()
        resched = client.post(
            f"/api/v1/jobs/{job['id']}/reschedule",
            json={"scheduled_at": new_future, "timezone": "UTC"},
            headers={"X-CSRF-Token": csrf},
        )
        assert resched.status_code == 200

    # Simulate application restart on same database file
    app2 = _build_test_app(tmp_path, database_url=f"sqlite:///{db_file.as_posix()}")
    with TestClient(app2) as client2:
        login = client2.post(
            "/api/auth/login", json={"email": "sched@yuj.test", "password": "StrongPassword123!"}
        )
        csrf2 = login.json()["csrf"]
        jobs = client2.get("/api/v1/jobs").json()
        assert len(jobs) == 1
        assert jobs[0]["id"] == job["id"]
        cancel_res = client2.post(f"/api/v1/jobs/{job['id']}/cancel", headers={"X-CSRF-Token": csrf2})
        assert cancel_res.status_code == 200
        assert cancel_res.json()["status"] == "CANCELLED"


# ---------------------------------------------------------------------------
# 5. ANALYTICS & COMPLIANCE TESTS
# ---------------------------------------------------------------------------
def test_insights_sync_and_compliance_webhooks(tmp_path: Path):
    app = _build_test_app(tmp_path)

    def insights_handler(req: httpx.Request) -> httpx.Response:
        if req.url.path.endswith("/insights") and "17841499999" in req.url.path:
            return httpx.Response(
                200,
                json={
                    "data": [
                        {"name": "reach", "values": [{"value": 1240}]},
                        {"name": "views", "values": [{"value": 1850}]},
                        # total_interactions omitted -> should be marked unavailable, NOT zero!
                    ]
                },
            )
        return httpx.Response(404, json={})

    app.state.insights.transport = httpx.MockTransport(insights_handler)

    with TestClient(app) as client:
        csrf = _register_and_login(client, "ins@yuj.test")
        me = client.get("/api/auth/me").json()
        acc = _seed_connected_account(app, me["user_id"])

        sync_res = client.post(f"/api/v1/insights/sync/account/{acc.id}", headers={"X-CSRF-Token": csrf})
        assert sync_res.status_code == 200
        sdata = sync_res.json()
        assert sdata["metrics"]["reach"] == 1240
        assert sdata["metrics"]["views"] == 1850
        assert sdata["metrics"]["total_interactions"] is None
        assert sdata["metric_statuses"]["total_interactions"] == "unavailable"

        # Privacy Policy & Webhook Challenge
        assert client.get("/privacy-policy").status_code == 200
        ch = client.get(
            "/api/v1/webhooks/meta",
            params={"hub.mode": "subscribe", "hub.verify_token": "yuj_verify_tok", "hub.challenge": "CHALLENGE_OK"},
        )
        assert ch.status_code == 200 and ch.text == "CHALLENGE_OK"

        # Signed Data Deletion Callback
        payload_bytes = json.dumps({"user_id": "17841499999"}).encode("utf-8")
        encoded_payload = b64(payload_bytes)
        sig = hmac.new(b"meta_secret_xyz", encoded_payload.encode("utf-8"), hashlib.sha256).digest()
        signed_req = f"{b64(sig)}.{encoded_payload}"

        del_res = client.post("/data-deletion-callback", data={"signed_request": signed_req})
        assert del_res.status_code == 200
        code = del_res.json()["confirmation_code"]
        st_res = client.get("/deletion-status", params={"code": code})
        assert st_res.status_code == 200 and st_res.json()["status"] == "completed"
        # Account credentials wiped!
        assert client.get("/api/v1/accounts").json()[0]["status"] == "deleted_by_user_request"



def test_alembic_migration_and_approval_disabled_brand(tmp_path: Path, monkeypatch):
    migrated_db = tmp_path / "alembic_migrated.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{migrated_db.as_posix()}")
    alembic_cfg = AlembicConfig(str(_BACKEND / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(_BACKEND / "alembic"))
    alembic_command.upgrade(alembic_cfg, "head")
    assert migrated_db.exists()

    app = _build_test_app(tmp_path, database_url=f"sqlite:///{migrated_db.as_posix()}")
    with TestClient(app) as client:
        csrf = _register_and_login(client, "noapr@yuj.test")
        me = client.get("/api/auth/me").json()
        acc = _seed_connected_account(app, me["user_id"])
        brand = client.post(
            "/api/v1/brands",
            json={"name": "Auto Brand", "approval_required": False},
            headers={"X-CSRF-Token": csrf},
        ).json()
        client.post(
            f"/api/v1/accounts/{acc.id}/assign-brand",
            json={"brand_id": brand["id"]},
            headers={"X-CSRF-Token": csrf},
        )
        img = client.post(
            "/api/v1/media/upload",
            files={"file": ("a.jpg", _make_jpeg_bytes(640, 640), "image/jpeg")},
            headers={"X-CSRF-Token": csrf},
        ).json()
        draft = client.post(
            "/api/v1/content",
            json={"brand_id": brand["id"], "content_type": "image", "caption": "No approval brand", "media_asset_id": img["id"]},
            headers={"X-CSRF-Token": csrf},
        ).json()
        future_utc = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
        sched = client.post(
            f"/api/v1/content/{draft['id']}/schedule",
            json={"account_ids": [acc.id], "scheduled_at": future_utc, "timezone": "UTC"},
            headers={"X-CSRF-Token": csrf},
        )
        assert sched.status_code == 200
        assert sched.json()[0]["status"] == "SCHEDULED"
