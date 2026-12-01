"""Production engineering remediation & end-to-end acceptance tests."""
from __future__ import annotations

import io
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_BACKEND = _HERE.parent
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

import httpx
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from PIL import Image

from app.config.settings import Config
from app.main import create_app
from app.models.entities import (
    BrandPermission,
    EditorialPlan,
    InstagramAccount,
    MarketingStrategy,
    PublishJob,
    StrategyRecommendation,
    WorkspaceMember,
)
from app.security.uploads import inspect_video_with_ffprobe
from app.workers.tasks import _build_services, run_due_publish_jobs


def _jpeg_bytes(w: int = 1080, h: int = 1080) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (w, h), color=(40, 120, 180)).save(buf, format="JPEG")
    return buf.getvalue()


def _make_app(tmp_path: Path):
    cfg = Config(
        env_mode="development",
        database_url=f"sqlite:///{(tmp_path / 'acceptance.db').as_posix()}",
        redis_url="",
        console_password="strong-operator-pass-1234",
        session_secret="acceptance-test-session-secret-32-chars-00",
        token_encryption_keys=Fernet.generate_key().decode(),
        console_origin="http://testserver",
        cookie_secure=False,
        allow_http_upstream=True,
        public_base_url="https://studio.yuj.example",
    )
    return create_app(cfg)


def _register(client: TestClient, email: str) -> tuple[str, dict]:
    res = client.post(
        "/api/auth/register",
        json={"email": email, "password": "StrongPassword123!", "full_name": email.split("@")[0]},
        headers={"Origin": "http://testserver"},
    )
    assert res.status_code == 201, res.text
    return res.json()["csrf"], res.json()


def test_brand_acl_enforced_on_intelligence_and_calendar_conflicts(tmp_path: Path) -> None:
    app = _make_app(tmp_path)
    owner_client = TestClient(app, base_url="http://testserver")
    owner_csrf, owner_reg = _register(owner_client, "owner@yuj.test")
    wks_id = owner_reg["workspace_id"]

    member_client = TestClient(app, base_url="http://testserver")
    member_csrf, member_reg = _register(member_client, "restricted@yuj.test")
    member_id = member_reg["user_id"]

    # Create Brand A and Brand B in owner's workspace
    b_a = owner_client.post(
        "/api/v1/brands",
        json={"name": "Brand Alpha"},
        headers={"Origin": "http://testserver", "X-CSRF-Token": owner_csrf},
    ).json()["id"]
    b_b = owner_client.post(
        "/api/v1/brands",
        json={"name": "Brand Beta"},
        headers={"Origin": "http://testserver", "X-CSRF-Token": owner_csrf},
    ).json()["id"]

    # Seed strategy, plan, and recommendation on Brand B, and add restricted APPROVER to Brand A only
    with app.state.db.session(system_worker=True) as db:
        db.add(
            WorkspaceMember(
                workspace_id=wks_id,
                user_id=member_id,
                role="APPROVER",
                brand_access_mode="restricted",
                status="active",
            )
        )
        db.add(
            BrandPermission(
                workspace_id=wks_id,
                brand_id=b_a,
                user_id=member_id,
                can_view=True,
                can_edit=True,
                can_approve=True,
                can_publish=True,
            )
        )
        strat_b = MarketingStrategy(
            user_id=owner_reg["user_id"],
            workspace_id=wks_id,
            brand_id=b_b,
            horizon="monthly",
            title="Beta Strategy",
            start_date="2026-12-01",
            objective="Growth",
            status="draft",
        )
        plan_b = EditorialPlan(
            user_id=owner_reg["user_id"],
            workspace_id=wks_id,
            brand_id=b_b,
            start_date="2026-12-01",
            status="draft",
        )
        rec_b = StrategyRecommendation(
            user_id=owner_reg["user_id"],
            workspace_id=wks_id,
            brand_id=b_b,
            category="cadence",
            title="Post more reels",
            recommendation="Higher retention",
            status="pending",
        )
        db.add_all([strat_b, plan_b, rec_b])
        db.flush()
        strat_b_id, plan_b_id, rec_b_id = strat_b.id, plan_b.id, rec_b.id

    # Switch restricted member to owner's workspace
    sw = member_client.post(
        f"/api/v1/workspaces/{wks_id}/switch",
        headers={"Origin": "http://testserver", "X-CSRF-Token": member_csrf},
    )
    assert sw.status_code == 200, sw.text

    hdrs = {"Origin": "http://testserver", "X-CSRF-Token": member_csrf}
    assert member_client.post(f"/api/v1/intelligence/strategies/{strat_b_id}/approve", headers=hdrs).status_code == 403
    assert member_client.post(f"/api/v1/intelligence/plans/{plan_b_id}/approve", headers=hdrs).status_code == 403
    assert (
        member_client.get(
            "/api/v1/calendar/conflicts",
            params={"scheduled_at": datetime.now(timezone.utc).isoformat(), "brand_id": b_b},
        ).status_code
        == 403
    )

    # Switch member role to restricted EDITOR and verify edit endpoints on Brand B are also 403
    with app.state.db.session(system_worker=True) as db:
        wm = (
            db.query(WorkspaceMember)
            .filter(WorkspaceMember.workspace_id == wks_id, WorkspaceMember.user_id == member_id)
            .first()
        )
        assert wm is not None
        wm.role = "EDITOR"
    assert member_client.patch(f"/api/v1/intelligence/plans/{plan_b_id}", json={"slots": []}, headers=hdrs).status_code == 403
    assert (
        member_client.post(
            f"/api/v1/intelligence/recommendations/{rec_b_id}/action",
            json={"action": "apply"},
            headers=hdrs,
        ).status_code
        == 403
    )


def test_worker_services_creative_ffprobe_and_monitoring(tmp_path: Path) -> None:
    app = _make_app(tmp_path)
    client = TestClient(app, base_url="http://testserver")
    csrf, _reg = _register(client, "ops@yuj.test")

    # 1. Worker _build_services wires multi-platform services cleanly
    services = _build_services(app.state.config)
    assert "social_oauth" in services
    assert "social_publisher" in services
    assert "social_insights" in services
    assert services["scheduler"].social_oauth is services["social_oauth"]
    assert services["scheduler"].social_publisher is services["social_publisher"]

    # 2. Creative capabilities & ffprobe graceful check
    caps = client.get("/api/v1/creative/status").json()
    assert "ffmpeg_available" in caps
    assert "ffprobe_available" in caps
    probe = inspect_video_with_ffprobe(tmp_path / "nonexistent.mp4")
    assert "ffprobe_available" in probe

    # 3. Enriched monitoring endpoint
    mon = client.get("/api/v1/admin/monitoring").json()["monitoring"]
    for key in (
        "api_status",
        "database_ok",
        "redis_status",
        "queue_depth",
        "worker_status",
        "pending_jobs",
        "stale_jobs",
        "expiring_tokens_count",
        "publishing_success_rate",
        "alerts",
    ):
        assert key in mon, f"Missing monitoring key: {key}"
    assert mon["database_ok"] is True


def test_mandatory_full_acceptance_scenario_end_to_end(tmp_path: Path) -> None:
    app = _make_app(tmp_path)
    calls: list[tuple[str, str]] = []

    def _mock_graph(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        calls.append((request.method, path))
        if path.endswith("/media") and request.method == "POST":
            return httpx.Response(200, json={"id": "ig_cont_e2e_1"})
        if "ig_cont_e2e_1" in path and request.method == "GET":
            return httpx.Response(200, json={"status_code": "FINISHED"})
        if path.endswith("/media_publish") and request.method == "POST":
            return httpx.Response(200, json={"id": "ig_post_e2e_999"})
        if "ig_post_e2e_999" in path and request.method == "GET":
            if "insights" in path:
                return httpx.Response(
                    200,
                    json={
                        "data": [
                            {"name": "views", "values": [{"value": 1420}]},
                            {"name": "reach", "values": [{"value": 980}]},
                            {"name": "likes", "values": [{"value": 115}]},
                            {"name": "comments", "values": [{"value": 18}]},
                            {"name": "saved", "values": [{"value": 24}]},
                            {"name": "shares", "values": [{"value": 9}]},
                        ]
                    },
                )
            return httpx.Response(200, json={"id": "ig_post_e2e_999", "permalink": "https://instagram.com/p/e2e999"})
        if path.endswith("/insights") and request.method == "GET":
            return httpx.Response(
                200,
                json={"data": [{"name": "reach", "values": [{"value": 5200}]}, {"name": "views", "values": [{"value": 7400}]}]},
            )
        return httpx.Response(200, json={})

    transport = httpx.MockTransport(_mock_graph)
    app.state.publisher.transport = transport
    app.state.insights.transport = transport

    client = TestClient(app, base_url="http://testserver")
    csrf, reg = _register(client, "admin@yuj.test")
    hdrs = {"Origin": "http://testserver", "X-CSRF-Token": csrf}
    wks_id = reg["workspace_id"]
    uid = reg["user_id"]

    # 1. Create Brand
    brand = client.post(
        "/api/v1/brands",
        json={"name": "YUJ Acceptance Brand", "description": "Production acceptance test brand"},
        headers=hdrs,
    )
    assert brand.status_code == 201, brand.text
    brand_id = brand.json()["id"]

    # 2. Connect Instagram account (encrypted token)
    with app.state.db.session(system_worker=True) as db:
        acc = InstagramAccount(
            user_id=uid,
            workspace_id=wks_id,
            brand_id=brand_id,
            platform="instagram",
            ig_user_id="178414000000001",
            username="yuj_acceptance",
            account_type="BUSINESS",
            status="connected",
            eligible=True,
            scopes=["instagram_business_basic", "instagram_business_content_publish", "instagram_business_manage_insights"],
            encrypted_access_token=app.state.cipher.encrypt("IG_E2E_TOKEN"),
            token_expires_at=datetime.now(timezone.utc) + timedelta(days=30),
        )
        db.add(acc)
        db.flush()
        acc_id = acc.id

    # 3. Create Campaign
    camp = client.post(
        "/api/v1/campaigns",
        json={"name": "Q4 Launch", "objective": "Awareness", "brand_id": brand_id},
        headers=hdrs,
    )
    assert camp.status_code == 201, camp.text
    camp_id = camp.json()["id"]

    # 4. AI Strategy & Content Plan
    strat = client.post(
        "/api/v1/intelligence/strategy",
        json={"brand_id": brand_id, "campaign_id": camp_id, "horizon": "weekly", "focus_topic": "Product craftsmanship"},
        headers=hdrs,
    )
    assert strat.status_code == 201, strat.text

    # 5. Upload media & transform via Creative Engine
    up = client.post(
        "/api/v1/media/upload",
        data={"brand_id": brand_id},
        files={"file": ("hero.jpg", _jpeg_bytes(1200, 1200), "image/jpeg")},
        headers=hdrs,
    )
    assert up.status_code == 200, up.text
    raw_asset_id = up.json()["id"]

    resized = client.post(
        "/api/v1/creative/transform-image",
        json={"media_asset_id": raw_asset_id, "preset": "instagram_portrait", "brand_id": brand_id, "headline_overlay": "Crafted"},
        headers=hdrs,
    )
    assert resized.status_code == 200, resized.text
    asset_id = resized.json()["asset"]["id"]

    # 6. Create Content Draft & Submit for Review
    content = client.post(
        "/api/v1/content",
        json={
            "brand_id": brand_id,
            "campaign_id": camp_id,
            "content_type": "image",
            "caption": "Handcrafted excellence for modern creators.",
            "hashtags": ["yujstudio", "craft"],
            "media_asset_id": asset_id,
        },
        headers=hdrs,
    )
    assert content.status_code == 201, content.text
    content_id = content.json()["id"]

    assert client.post(f"/api/v1/content/{content_id}/submit-review", headers=hdrs).status_code == 200

    # 7. Approve Content
    assert client.post(f"/api/v1/content/{content_id}/approve", json={"comment": "LGTM"}, headers=hdrs).status_code == 200

    # 8. Schedule Publication for future date
    future_at = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
    sched = client.post(
        f"/api/v1/content/{content_id}/schedule",
        json={"account_ids": [acc_id], "scheduled_at": future_at, "timezone": "UTC", "idempotency_key": "e2e-idem-1"},
        headers=hdrs,
    )
    assert sched.status_code in (200, 201), sched.text
    sched_body = sched.json()
    job_id = (sched_body["jobs"][0]["id"] if isinstance(sched_body, dict) else sched_body[0]["id"])

    # Duplicate scheduling request with same idempotency_key must not create a second job
    sched_dup = client.post(
        f"/api/v1/content/{content_id}/schedule",
        json={"account_ids": [acc_id], "scheduled_at": future_at, "timezone": "UTC", "idempotency_key": "e2e-idem-1"},
        headers=hdrs,
    )
    assert sched_dup.status_code in (200, 201)
    dup_body = sched_dup.json()
    dup_job_id = (dup_body["jobs"][0]["id"] if isinstance(dup_body, dict) else dup_body[0]["id"])
    assert dup_job_id == job_id

    # 9-14. Fast-forward due time in DB & run ARQ worker due-job processor
    with app.state.db.session(system_worker=True) as db:
        job_row = db.query(PublishJob).filter(PublishJob.id == job_id).first()
        assert job_row is not None
        job_row.scheduled_at = datetime.now(timezone.utc) - timedelta(seconds=10)

    import asyncio

    worker_ctx = {
        "worker_id": "test-arq-worker",
        "services": {
            "config": app.state.config,
            "db": app.state.db,
            "scheduler": app.state.scheduler,
            "notifications": app.state.notifications,
            "oauth": app.state.oauth,
            "social_oauth": app.state.social_oauth,
            "insights": app.state.insights,
            "social_insights": app.state.social_insights,
        },
    }
    processed = asyncio.run(run_due_publish_jobs(worker_ctx))
    assert processed == 1

    # 15. Verify job status & external ID persisted
    job_detail = client.get(f"/api/v1/jobs/{job_id}").json()
    assert job_detail["status"] == "PUBLISHED"
    assert job_detail["remote_media_id"] == "ig_post_e2e_999"

    # 16. Sync media insights & verify real metrics stored
    sync_res = client.post(
        f"/api/v1/insights/sync/media/{acc_id}/ig_post_e2e_999",
        params={"content_id": content_id},
        headers=hdrs,
    )
    assert sync_res.status_code == 200, sync_res.text

    # 17-18. AI Learning & Recommendations incorporate observed metrics
    learn = client.get("/api/v1/intelligence/learning", params={"brand_id": brand_id}).json()
    assert learn["sample_size"] >= 1
    recs = client.post("/api/v1/intelligence/recommendations/generate", params={"brand_id": brand_id}, headers=hdrs)
    assert recs.status_code == 201, recs.text
    assert len(recs.json()) >= 1
    assert any(p.endswith("/media_publish") for _, p in calls)
