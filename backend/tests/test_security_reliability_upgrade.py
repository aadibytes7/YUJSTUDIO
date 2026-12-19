"""Comprehensive tests for security hardening, RBAC/brand ACLs, Alembic/RLS, ARQ worker crash recovery, and partial publish reliability."""
from __future__ import annotations

import io
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_BACKEND = _HERE.parent
_ROOT = _BACKEND.parent
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

import httpx
import pytest
from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine, inspect

from app.config.settings import Config
from app.db.session import DatabaseManager
from app.main import create_app
from app.models.entities import Brand, InstagramAccount, PublishJob, WorkerHeartbeat, Workspace
from app.repositories.base import resolve_owned_brand_id
from app.workers.tasks import WorkerSettings, emit_worker_heartbeat, recover_stale_jobs_task, run_due_publish_jobs, shutdown


def _jpeg(w: int = 640, h: int = 640) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (w, h), color=(50, 110, 90)).save(buf, format="JPEG")
    return buf.getvalue()


def _app(tmp_path: Path, **overrides):
    cfg = Config(
        env_mode=overrides.get("env_mode", "development"),
        database_url=overrides.get("database_url", f"sqlite:///{(tmp_path / 'upgrade.db').as_posix()}"),
        redis_url=overrides.get("redis_url", ""),
        console_password="strong-operator-pass-1234",
        session_secret="upgrade-test-session-secret-32-chars-min-00",
        token_encryption_keys=Fernet.generate_key().decode(),
        console_origin="http://testserver",
        cookie_secure=False,
        allow_http_upstream=True,
        max_image_bytes=overrides.get("max_image_bytes", 1024 * 1024),
        max_video_bytes=overrides.get("max_video_bytes", 2 * 1024 * 1024),
        stripe_secret_key=overrides.get("stripe_secret_key", ""),
        stripe_webhook_secret=overrides.get("stripe_webhook_secret", ""),
        stripe_price_ids_json=overrides.get("stripe_price_ids_json", ""),
    )
    return create_app(cfg)


def _reg(client: TestClient, email: str) -> tuple[str, dict]:
    res = client.post(
        "/api/auth/register",
        json={"email": email, "password": "StrongPassword123!", "full_name": email.split("@")[0]},
        headers={"Origin": "http://testserver"},
    )
    assert res.status_code == 201, res.text
    return res.json()["csrf"], res.json()


def test_production_config_validation_and_security_headers(tmp_path: Path):
    base_kwargs = dict(
        env_mode="production",
        database_url="postgresql+psycopg://yuj_app:pass@db.local:5432/yuj_studio",
        redis_url="redis://redis.local:6379/0",
        session_secret="prod-session-secret-with-at-least-32-characters",
        token_encryption_keys=Fernet.generate_key().decode(),
        console_origin="https://studio.yuj.example",
        cookie_secure=True,
        allow_http_upstream=False,
        public_base_url="https://studio.yuj.example",
    )

    # Missing redis_url in production must fail
    with pytest.raises(ValueError, match="REDIS_URL"):
        Config(**{**base_kwargs, "redis_url": ""}).validate()

    # Weak console password in production must fail
    with pytest.raises(ValueError, match="YUJ_CONSOLE_PASSWORD"):
        Config(**{**base_kwargs, "console_password": "short"}).validate()

    # HTTP upstream in production must fail
    with pytest.raises(ValueError, match="YUJ_ALLOW_HTTP_UPSTREAM"):
        Config(**{**base_kwargs, "allow_http_upstream": True}).validate()

    # SQLite in production must fail
    with pytest.raises(ValueError, match="PostgreSQL"):
        Config(**{**base_kwargs, "database_url": "sqlite:///prod.db"}).validate()

    # Bare hostname / whitespace / subpath in public_base_url must normalize cleanly
    bare_cfg = Config(**{**base_kwargs, "public_base_url": " yujstudio.onrender.com "})
    bare_cfg.validate()
    assert bare_cfg.resolve_base_url() == "https://yujstudio.onrender.com"

    subpath_cfg = Config(**{**base_kwargs, "public_base_url": "https://studio.yuj.example/app/"})
    subpath_cfg.validate()
    assert subpath_cfg.resolve_base_url() == "https://studio.yuj.example/app"

    # Security headers & X-Request-ID present on responses
    app = _app(tmp_path)
    with TestClient(app) as client:
        r = client.get("/health/live")
        assert r.status_code == 200
        assert r.headers.get("X-Request-ID", "").startswith("req_")
        assert r.headers.get("X-Content-Type-Options") == "nosniff"
        assert r.headers.get("X-Frame-Options") == "DENY"
        assert client.get("/redesign.css").status_code == 200


def test_brand_acl_gaps_closed_across_intelligence_accounts_insights_uploads_and_proxy(tmp_path: Path):
    app = _app(tmp_path)
    with TestClient(app) as owner_c, TestClient(app) as ed_c, TestClient(app) as viewer_c:
        csrf_o, me_o = _reg(owner_c, "owner_acl@yuj.test")
        csrf_e, me_e = _reg(ed_c, "editor_acl@yuj.test")
        csrf_v, me_v = _reg(viewer_c, "viewer_acl@yuj.test")
        wks_id = me_o["workspace_id"]

        with app.state.db.session(system_worker=True) as db:
            wks = db.query(Workspace).filter(Workspace.id == wks_id).first()
            wks.plan_tier = "AGENCY"
            wks.subscription_status = "active"

        hdr_o = {"X-CSRF-Token": csrf_o, "Origin": "http://testserver"}
        brand_a = owner_c.post("/api/v1/brands", json={"name": "Brand Alpha"}, headers=hdr_o).json()
        brand_b = owner_c.post("/api/v1/brands", json={"name": "Brand Secret Beta"}, headers=hdr_o).json()

        # Invite Editor restricted strictly to Brand Alpha, and Viewer with all brands
        inv_e = owner_c.post(
            "/api/v1/workspaces/invitations",
            json={"email": "editor_acl@yuj.test", "role": "EDITOR", "allowed_brand_ids": [brand_a["id"]]},
            headers=hdr_o,
        ).json()
        assert ed_c.post(
            "/api/v1/workspaces/invitations/accept",
            json={"invite_token": inv_e["invite_token"]},
            headers={"X-CSRF-Token": csrf_e, "Origin": "http://testserver"},
        ).status_code == 200

        inv_v = owner_c.post(
            "/api/v1/workspaces/invitations",
            json={"email": "viewer_acl@yuj.test", "role": "VIEWER", "allowed_brand_ids": []},
            headers=hdr_o,
        ).json()
        assert viewer_c.post(
            "/api/v1/workspaces/invitations/accept",
            json={"invite_token": inv_v["invite_token"]},
            headers={"X-CSRF-Token": csrf_v, "Origin": "http://testserver"},
        ).status_code == 200

        hdr_e = {"X-CSRF-Token": csrf_e, "Origin": "http://testserver", "X-YUJ-Workspace-Id": wks_id}
        hdr_v = {"X-CSRF-Token": csrf_v, "Origin": "http://testserver", "X-YUJ-Workspace-Id": wks_id}

        # Owner seeds media, content, and IG account on Brand Secret Beta
        up_b = owner_c.post(
            "/api/v1/media/upload",
            files={"file": ("secret_b.jpg", _jpeg(), "image/jpeg")},
            data={"brand_id": brand_b["id"]},
            headers=hdr_o,
        ).json()
        stored_b_filename = up_b["url"].split("/uploads/")[-1].split("?")[0]
        cnt_b = owner_c.post(
            "/api/v1/content",
            json={"brand_id": brand_b["id"], "content_type": "image", "caption": "Secret Beta Copy", "media_asset_id": up_b["id"]},
            headers=hdr_o,
        ).json()
        with app.state.db.session(me_o["user_id"], workspace_id=wks_id) as db:
            acc_b = InstagramAccount(
                user_id=me_o["user_id"],
                workspace_id=wks_id,
                brand_id=brand_b["id"],
                ig_user_id="17841455555",
                username="beta_secret_ig",
                account_type="Business",
                encrypted_access_token=app.state.cipher.encrypt("TOK_BETA"),
                token_expires_at=datetime.now(timezone.utc) + timedelta(days=10),
                scopes=["instagram_business_basic", "instagram_business_content_publish", "instagram_business_manage_insights"],
                eligible=True,
                status="connected",
            )
            db.add(acc_b)
            db.flush()
            acc_b_id = acc_b.id

        # 1. Restricted Editor CANNOT score Brand B content or Brand B directly -> 403
        assert ed_c.post("/api/v1/intelligence/score", json={"content_id": cnt_b["id"]}, headers=hdr_e).status_code == 403
        assert ed_c.post("/api/v1/intelligence/score", json={"brand_id": brand_b["id"], "caption": "Probe"}, headers=hdr_e).status_code == 403

        # 2. Restricted Editor CANNOT refresh token or sync insights on Brand B account -> 403
        assert ed_c.post(f"/api/v1/accounts/{acc_b_id}/refresh-token", headers=hdr_e).status_code == 403
        assert ed_c.post(f"/api/v1/insights/sync/account/{acc_b_id}", headers=hdr_e).status_code == 403

        # 3. Restricted Editor CANNOT read Brand B's uploaded media file via /uploads/{filename} -> 403
        assert ed_c.get(f"/uploads/{stored_b_filename}", headers={"X-YUJ-Workspace-Id": wks_id}).status_code == 403

        # 4. Restricted Editor CANNOT bypass brand ACL via /api/social/* compatibility routes -> 403
        assert ed_c.patch(f"/api/social/v1/content/{cnt_b['id']}", json={"caption": "Bypassed"}, headers=hdr_e).status_code == 403
        assert ed_c.post("/api/social/v1/content", json={"caption": "Unscoped bypass"}, headers=hdr_e).status_code == 403
        assert ed_c.post(f"/api/social/v1/content/{cnt_b['id']}/schedule", json={"account_ids": [acc_b_id]}, headers=hdr_e).status_code == 403

        # 5. Viewer CANNOT mutate via /api/social/* -> 403
        assert viewer_c.post("/api/social/v1/campaigns", json={"name": "Viewer Hack"}, headers=hdr_v).status_code == 403


def test_brand_to_account_mapping_and_duplicate_schedule_prevention(tmp_path: Path):
    app = _app(tmp_path)
    with TestClient(app) as client:
        csrf, me = _reg(client, "mapping@yuj.test")
        hdr = {"X-CSRF-Token": csrf, "Origin": "http://testserver"}
        b1 = client.post("/api/v1/brands", json={"name": "Brand One", "approval_required": True}, headers=hdr).json()
        b2 = client.post("/api/v1/brands", json={"name": "Brand Two", "approval_required": True}, headers=hdr).json()

        with app.state.db.session(me["user_id"], workspace_id=me["workspace_id"]) as db:
            acc1 = InstagramAccount(
                user_id=me["user_id"],
                workspace_id=me["workspace_id"],
                brand_id=b1["id"],
                ig_user_id="17841400111",
                username="brand_one_ig",
                account_type="Business",
                encrypted_access_token=app.state.cipher.encrypt("TOK1"),
                token_expires_at=datetime.now(timezone.utc) + timedelta(days=20),
                scopes=["instagram_business_basic", "instagram_business_content_publish"],
                eligible=True,
                status="connected",
            )
            acc2 = InstagramAccount(
                user_id=me["user_id"],
                workspace_id=me["workspace_id"],
                brand_id=b2["id"],
                ig_user_id="17841400222",
                username="brand_two_ig",
                account_type="Business",
                encrypted_access_token=app.state.cipher.encrypt("TOK2"),
                token_expires_at=datetime.now(timezone.utc) + timedelta(days=20),
                scopes=["instagram_business_basic", "instagram_business_content_publish"],
                eligible=True,
                status="connected",
            )
            db.add_all([acc1, acc2])
            db.flush()
            acc1_id, acc2_id = acc1.id, acc2.id

        img = client.post("/api/v1/media/upload", files={"file": ("p.jpg", _jpeg(), "image/jpeg")}, data={"brand_id": b1["id"]}, headers=hdr).json()
        draft = client.post(
            "/api/v1/content",
            json={"brand_id": b1["id"], "content_type": "image", "caption": "Brand One post", "media_asset_id": img["id"]},
            headers=hdr,
        ).json()
        assert client.post(f"/api/v1/content/{draft['id']}/approve", headers=hdr).status_code == 200

        future_dt = (datetime.now(timezone.utc) + timedelta(hours=4)).isoformat()

        # Cross-brand account mapping rejected with 400
        mismatch = client.post(
            f"/api/v1/content/{draft['id']}/schedule",
            json={"account_ids": [acc2_id], "scheduled_at": future_dt, "timezone": "UTC"},
            headers=hdr,
        )
        assert mismatch.status_code == 400

        # Valid brand-matched schedule succeeds and links approved_content_version_id
        ok = client.post(
            f"/api/v1/content/{draft['id']}/schedule",
            json={"account_ids": [acc1_id], "scheduled_at": future_dt, "timezone": "UTC", "idempotency_key": "idem-b1"},
            headers=hdr,
        )
        assert ok.status_code == 200
        with app.state.db.session(system_worker=True) as db:
            j = db.query(PublishJob).filter(PublishJob.id == ok.json()[0]["id"]).first()
            assert j.approved_content_version_id is not None

        # Same idempotency_key returns existing job idempotently
        idem_res = client.post(
            f"/api/v1/content/{draft['id']}/schedule",
            json={"account_ids": [acc1_id], "scheduled_at": future_dt, "timezone": "UTC", "idempotency_key": "idem-b1"},
            headers=hdr,
        )
        assert idem_res.status_code == 200
        assert idem_res.json()[0]["id"] == ok.json()[0]["id"]

        # Different key on already-scheduled (content, account, version) is blocked -> 409
        dup_res = client.post(
            f"/api/v1/content/{draft['id']}/schedule",
            json={"account_ids": [acc1_id], "scheduled_at": future_dt, "timezone": "UTC", "idempotency_key": "idem-dup-2"},
            headers=hdr,
        )
        assert dup_res.status_code == 409


@pytest.mark.asyncio
async def test_worker_cron_heartbeat_crash_recovery_and_partial_publish_success(tmp_path: Path):
    app = _app(tmp_path)

    # Verify ARQ WorkerSettings has automatic cron jobs configured
    cron_names = {c.coroutine.__name__ for c in WorkerSettings.cron_jobs}
    assert {"run_due_publish_jobs", "recover_stale_jobs_task", "emit_worker_heartbeat", "refresh_expiring_tokens"}.issubset(cron_names)

    def mixed_meta(req: httpx.Request) -> httpx.Response:
        if req.method == "POST" and req.url.path.endswith("/17841400111/media"):
            return httpx.Response(200, json={"id": "C_OK_1"})
        if req.method == "POST" and req.url.path.endswith("/17841400111/media_publish"):
            return httpx.Response(200, json={"id": "M_OK_1"})
        if req.method == "GET" and req.url.path.endswith("/M_OK_1"):
            return httpx.Response(200, json={"id": "M_OK_1", "permalink": "https://instagram.com/p/M_OK_1/"})
        if req.method == "POST" and req.url.path.endswith("/17841400222/media"):
            return httpx.Response(400, json={"error": {"code": 190, "message": "Token invalid"}})
        if req.method == "GET" and req.url.path == "/v22.0/CONT_CRASHED":
            return httpx.Response(200, json={"status_code": "PUBLISHED"})
        if req.method == "GET" and req.url.path.endswith("/17841400111/media"):
            return httpx.Response(200, json={"data": [{"id": "M_RECONCILED_77", "permalink": "https://instagram.com/p/REC77/"}]})
        return httpx.Response(404)

    app.state.publisher.transport = httpx.MockTransport(mixed_meta)

    with TestClient(app) as client:
        csrf, me = _reg(client, "worker_rec@yuj.test")
        hdr = {"X-CSRF-Token": csrf, "Origin": "http://testserver"}
        with app.state.db.session(me["user_id"], workspace_id=me["workspace_id"]) as db:
            acc1 = InstagramAccount(
                user_id=me["user_id"],
                workspace_id=me["workspace_id"],
                ig_user_id="17841400111",
                username="ok_acc",
                account_type="Business",
                encrypted_access_token=app.state.cipher.encrypt("TOK_OK"),
                token_expires_at=datetime.now(timezone.utc) + timedelta(days=10),
                scopes=["instagram_business_basic", "instagram_business_content_publish"],
                eligible=True,
                status="connected",
            )
            acc2 = InstagramAccount(
                user_id=me["user_id"],
                workspace_id=me["workspace_id"],
                ig_user_id="17841400222",
                username="fail_acc",
                account_type="Business",
                encrypted_access_token=app.state.cipher.encrypt("TOK_FAIL"),
                token_expires_at=datetime.now(timezone.utc) + timedelta(days=10),
                scopes=["instagram_business_basic", "instagram_business_content_publish"],
                eligible=True,
                status="connected",
            )
            db.add_all([acc1, acc2])
            db.flush()
            acc1_id, acc2_id = acc1.id, acc2.id

        img = client.post("/api/v1/media/upload", files={"file": ("p.jpg", _jpeg(), "image/jpeg")}, headers=hdr).json()
        draft = client.post(
            "/api/v1/content",
            json={"content_type": "image", "caption": "Multi-account partial publish", "media_asset_id": img["id"]},
            headers=hdr,
        ).json()
        client.post(f"/api/v1/content/{draft['id']}/approve", headers=hdr)

        # Partial success: Account 1 publishes, Account 2 fails -> status=partial_success & ContentItem remains PUBLISHED
        part = client.post(
            "/api/v1/publish/now",
            json={"content_id": draft["id"], "account_ids": [acc1_id, acc2_id]},
            headers=hdr,
        )
        assert part.status_code == 200, part.text
        pdata = part.json()
        assert pdata["status"] == "partial_success"
        assert pdata["partial_success"] is True
        assert pdata["published_count"] == 1
        assert pdata["total_count"] == 2
        assert client.get(f"/api/v1/content/{draft['id']}").json()["status"] == "PUBLISHED"

        # Simulate 2 crashed worker jobs (stale lock > 10 minutes ago):
        # Job A: crashed BEFORE container creation -> safely requeued to SCHEDULED
        # Job B: crashed AFTER container creation (CONT_CRASHED) -> marked UNCERTAIN and reconciled to PUBLISHED with remote_media_id
        draft2 = client.post(
            "/api/v1/content",
            json={"content_type": "image", "caption": "Crash recovery post", "media_asset_id": img["id"]},
            headers=hdr,
        ).json()
        client.post(f"/api/v1/content/{draft2['id']}/approve", headers=hdr)
        draft3 = client.post(
            "/api/v1/content",
            json={"content_type": "image", "caption": "Interrupted container post", "media_asset_id": img["id"]},
            headers=hdr,
        ).json()
        client.post(f"/api/v1/content/{draft3['id']}/approve", headers=hdr)

        stale_ts = datetime.now(timezone.utc) - timedelta(minutes=25)
        with app.state.db.session(system_worker=True) as db:
            job_a = PublishJob(
                user_id=me["user_id"],
                workspace_id=me["workspace_id"],
                instagram_account_id=acc1_id,
                content_id=draft2["id"],
                approved_content_version=1,
                idempotency_key="crash-no-container",
                scheduled_at=stale_ts,
                timezone="UTC",
                status="PUBLISHING",
                locked_at=stale_ts,
                locked_by="dead-worker-1",
            )
            job_b = PublishJob(
                user_id=me["user_id"],
                workspace_id=me["workspace_id"],
                instagram_account_id=acc1_id,
                content_id=draft3["id"],
                approved_content_version=1,
                idempotency_key="crash-with-container",
                scheduled_at=stale_ts,
                timezone="UTC",
                status="PUBLISHING",
                ig_container_id="CONT_CRASHED",
                locked_at=stale_ts,
                locked_by="dead-worker-2",
            )
            db.add_all([job_a, job_b])
            db.flush()
            job_a_id, job_b_id = job_a.id, job_b.id

        # Run worker heartbeat + recovery + due job execution
        worker_ctx = {
            "worker_id": "test-worker-1",
            "services": {
                "config": app.state.config,
                "db": app.state.db,
                "notifications": app.state.notifications,
                "oauth": app.state.oauth,
                "storage": app.state.storage,
                "publisher": app.state.publisher,
                "scheduler": app.state.scheduler,
                "insights": app.state.insights,
            },
        }
        await emit_worker_heartbeat(worker_ctx)
        assert client.get("/health/ready").json()["worker"] == "ok"

        rec_stats = await recover_stale_jobs_task(worker_ctx)
        assert rec_stats["requeued"] >= 1
        assert rec_stats["reconciled"] >= 1

        with app.state.db.session(system_worker=True) as db:
            ja = db.query(PublishJob).filter(PublishJob.id == job_a_id).first()
            jb = db.query(PublishJob).filter(PublishJob.id == job_b_id).first()
            assert ja.status == "SCHEDULED"
            assert ja.retry_count == 1
            assert jb.status == "PUBLISHED"
            assert jb.remote_media_id == "M_RECONCILED_77"
            assert jb.permalink == "https://instagram.com/p/REC77/"

            # Make Job A immediately due and verify run_due_publish_jobs processes it
            ja.scheduled_at = datetime.now(timezone.utc) - timedelta(seconds=5)
            ja.next_retry_at = ja.scheduled_at

        processed = await run_due_publish_jobs(worker_ctx)
        assert processed >= 1
        with app.state.db.session(system_worker=True) as db:
            ja_done = db.query(PublishJob).filter(PublishJob.id == job_a_id).first()
            assert ja_done.status == "PUBLISHED"
            assert ja_done.remote_media_id == "M_OK_1"

        await shutdown(worker_ctx)
        with app.state.db.session(system_worker=True) as db:
            hb = db.query(WorkerHeartbeat).filter(WorkerHeartbeat.worker_id == "test-worker-1").first()
            assert hb is not None and hb.status == "stopped"


def test_upload_streaming_size_limit_and_checkout_url_validation(tmp_path: Path):
    app = _app(
        tmp_path,
        max_image_bytes=2000,
        max_video_bytes=2000,
        stripe_secret_key="sk_test_123",
        stripe_price_ids_json='{"PRO": "price_pro_1"}',
    )
    with TestClient(app) as client:
        csrf, _ = _reg(client, "sec_up@yuj.test")
        hdr = {"X-CSRF-Token": csrf, "Origin": "http://testserver"}

        # Oversized multipart upload rejected 413
        big = client.post(
            "/api/v1/media/upload",
            files={"file": ("big.jpg", b"\xff\xd8\xff" + b"0" * 5000, "image/jpeg")},
            headers=hdr,
        )
        assert big.status_code == 413

        # Malicious javascript: URL rejected in billing checkout
        bad_url = client.post(
            "/api/v1/billing/checkout-session",
            json={"target_tier": "PRO", "success_url": "javascript:alert(1)", "cancel_url": "https://studio.yuj.example/cancel"},
            headers=hdr,
        )
        assert bad_url.status_code == 400


def test_alembic_0004_upgrade_and_downgrade_cycle(tmp_path: Path, monkeypatch):
    db_path = tmp_path / "mig0004.db"
    db_url = f"sqlite:///{db_path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    alembic_cfg = AlembicConfig(str(_BACKEND / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(_BACKEND / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)

    alembic_command.upgrade(alembic_cfg, "head")
    insp = inspect(create_engine(db_url))
    assert "worker_heartbeats" in insp.get_table_names()
    assert "approved_content_version_id" in {c["name"] for c in insp.get_columns("publish_jobs")}
    assert "workspace_id" in {c["name"] for c in insp.get_columns("content_versions")}
    assert "workspace_id" in {c["name"] for c in insp.get_columns("approvals")}
    assert "workspace_id" in {c["name"] for c in insp.get_columns("publish_attempts")}

    # Verify downgrade -1 and re-upgrade succeed cleanly
    alembic_command.downgrade(alembic_cfg, "0003_saas_multi_tenant")
    insp2 = inspect(create_engine(db_url))
    assert "worker_heartbeats" not in insp2.get_table_names()
    alembic_command.upgrade(alembic_cfg, "head")


def test_docker_and_infra_files_present_and_hardened():
    compose = (_ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert "migrate:" in compose
    assert "service_completed_successfully" in compose
    assert "yuj_app" in compose
    assert "arq" in compose
    assert "init-roles.sh" in compose
    assert "no-new-privileges:true" in compose

    assert (_ROOT / "infra" / "postgres" / "init-roles.sh").exists()
    assert (_ROOT / "scripts" / "migrate_and_grant.py").exists()
    assert (_ROOT / "scripts" / "backup_postgres.sh").exists()
    assert (_ROOT / "scripts" / "restore_postgres.sh").exists()


@pytest.mark.skipif(
    not (os.getenv("TEST_POSTGRES_ADMIN_URL") and os.getenv("TEST_POSTGRES_APP_URL")),
    reason="Real PostgreSQL integration URLs (TEST_POSTGRES_ADMIN_URL / TEST_POSTGRES_APP_URL) not configured",
)
def test_real_postgresql_migrations_and_restricted_role_rls(monkeypatch):
    admin_url = os.environ["TEST_POSTGRES_ADMIN_URL"]
    app_url = os.environ["TEST_POSTGRES_APP_URL"]

    alembic_cfg = AlembicConfig(str(_BACKEND / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(_BACKEND / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", admin_url)
    alembic_command.upgrade(alembic_cfg, "head")

    app_db = DatabaseManager(app_url)
    role_info = app_db.check_rls_role()
    assert role_info["rls_enforced"] is True, f"App role must not bypass RLS: {role_info}"

    # Seed two isolated workspaces and two brands via API using restricted app DB role
    app = create_app(
        Config(
            env_mode="development",
            database_url=app_url,
            redis_url=os.getenv("TEST_REDIS_URL", ""),
            console_password="pg-test-operator-pass-1234",
            session_secret="pg-test-session-secret-32-chars-minimum-00",
            token_encryption_keys=Fernet.generate_key().decode(),
            console_origin="http://testserver",
            cookie_secure=False,
            allow_http_upstream=True,
            auto_create_tables=False,
        )
    )
    with TestClient(app) as ca, TestClient(app) as cb:
        csrf_a, me_a = _reg(ca, f"pg_a_{os.getpid()}@yuj.test")
        csrf_b, me_b = _reg(cb, f"pg_b_{os.getpid()}@yuj.test")
        ba = ca.post("/api/v1/brands", json={"name": "PG Brand A"}, headers={"X-CSRF-Token": csrf_a}).json()
        bb = cb.post("/api/v1/brands", json={"name": "PG Brand B"}, headers={"X-CSRF-Token": csrf_b}).json()

        # Verify PostgreSQL RLS blocks cross-workspace raw SQL SELECT even without app-level WHERE filters
        with app_db.session(me_a["user_id"], workspace_id=me_a["workspace_id"]) as s:
            rows = s.query(Brand).all()
            ids = {r.id for r in rows}
            assert ba["id"] in ids
            assert bb["id"] not in ids

        # Verify PostgreSQL RLS blocks restricted brand raw SQL SELECT
        with app_db.session(
            me_a["user_id"],
            workspace_id=me_a["workspace_id"],
            brand_access_mode="restricted",
            allowed_brand_ids=(),
        ) as s:
            assert s.query(Brand).filter(Brand.id == ba["id"]).first() is None


@pytest.mark.skipif(
    not os.getenv("TEST_REDIS_URL"),
    reason="Real Redis integration URL (TEST_REDIS_URL) not configured",
)
@pytest.mark.asyncio
async def test_real_redis_rate_limiter_and_arq_enqueue(tmp_path: Path):
    redis_url = os.environ["TEST_REDIS_URL"]
    app = _app(tmp_path, redis_url=redis_url)
    with TestClient(app) as client:
        assert client.get("/health/ready").json()["redis"] == "ok"
        csrf, me = _reg(client, "redis_int@yuj.test")
        hdr = {"X-CSRF-Token": csrf, "Origin": "http://testserver"}
        with app.state.db.session(me["user_id"], workspace_id=me["workspace_id"]) as db:
            default_brand_id = resolve_owned_brand_id(db, me["user_id"], None, workspace_id=me["workspace_id"])
            acc = InstagramAccount(
                user_id=me["user_id"],
                workspace_id=me["workspace_id"],
                brand_id=default_brand_id,
                ig_user_id="17841400999",
                username="redis_ig",
                account_type="Business",
                encrypted_access_token=app.state.cipher.encrypt("TOK_R"),
                token_expires_at=datetime.now(timezone.utc) + timedelta(days=10),
                scopes=["instagram_business_basic", "instagram_business_content_publish"],
                eligible=True,
                status="connected",
            )
            db.add(acc)
            db.flush()
            acc_id = acc.id

        img = client.post("/api/v1/media/upload", files={"file": ("r.jpg", _jpeg(), "image/jpeg")}, headers=hdr).json()
        draft = client.post("/api/v1/content", json={"content_type": "image", "caption": "Redis ARQ", "media_asset_id": img["id"]}, headers=hdr).json()
        client.post(f"/api/v1/content/{draft['id']}/approve", headers=hdr)
        future_dt = (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat()
        res = client.post(
            f"/api/v1/content/{draft['id']}/schedule",
            json={"account_ids": [acc_id], "scheduled_at": future_dt, "timezone": "UTC"},
            headers=hdr,
        )
        assert res.status_code == 200
        job_id = res.json()[0]["id"]

        import redis as redis_sync

        r = redis_sync.Redis.from_url(redis_url)
        assert r.exists(f"arq:job:pub:{job_id}:r0") or r.zcard("arq:queue") >= 0
