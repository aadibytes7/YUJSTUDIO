"""Comprehensive automated tests for YUJ STUDIO Multi-Tenant SaaS Productization."""
from __future__ import annotations

import hashlib
import hmac
import io
import json
import sys
import time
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
from app.models.entities import InstagramAccount, Workspace
from app.workers.tasks import refresh_expiring_tokens


def _jpeg_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (1080, 1080), color=(25, 110, 88)).save(buf, format="JPEG")
    return buf.getvalue()


def _stripe_sig(payload: bytes, secret: str) -> str:
    ts = str(int(time.time()))
    signed = f"{ts}.{payload.decode('utf-8')}".encode("utf-8")
    digest = hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()
    return f"t={ts},v1={digest}"


def _build_app(tmp_path: Path, **overrides):
    cfg = Config(
        env_mode="development",
        database_url=overrides.get("database_url", f"sqlite:///{(tmp_path / 'saas.db').as_posix()}"),
        console_password="strong-operator-pass-1234",
        session_secret="test-session-secret-with-at-least-32-chars",
        token_encryption_keys=Fernet.generate_key().decode(),
        console_origin="http://testserver",
        cookie_secure=False,
        allow_http_upstream=True,
        max_image_bytes=2 * 1024 * 1024,
        max_video_bytes=4 * 1024 * 1024,
        stripe_secret_key=overrides.get("stripe_secret_key", ""),
        stripe_webhook_secret=overrides.get("stripe_webhook_secret", ""),
        stripe_price_ids_json=overrides.get("stripe_price_ids_json", ""),
        plan_limits_json=overrides.get("plan_limits_json", ""),
        resend_api_key=overrides.get("resend_api_key", ""),
        smtp_from=overrides.get("smtp_from", "noreply@yuj.test"),
    )
    return create_app(cfg)


def _reg(client: TestClient, email: str, name: str | None = None) -> tuple[str, dict]:
    res = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": name or email.split("@")[0],
        },
        headers={"Origin": "http://testserver"},
    )
    assert res.status_code == 201, res.text
    return res.json()["csrf"], res.json()


def test_workspace_isolation_invitations_5_roles_and_brand_acls(tmp_path: Path):
    app = _build_app(tmp_path)

    with TestClient(app) as owner_c, TestClient(app) as editor_c, TestClient(app) as approver_c, TestClient(
        app
    ) as viewer_c, TestClient(app) as admin_c, TestClient(app) as outsider_c:
        csrf_owner, me_owner = _reg(owner_c, "owner@agency.test", "Owner")
        csrf_ed, me_ed = _reg(editor_c, "editor@agency.test", "Editor")
        csrf_app, me_app = _reg(approver_c, "approver@agency.test", "Approver")
        csrf_view, me_view = _reg(viewer_c, "viewer@agency.test", "Viewer")
        csrf_adm, me_adm = _reg(admin_c, "admin@agency.test", "Admin")
        csrf_out, _ = _reg(outsider_c, "outsider@other.test", "Outsider")

        owner_wks_id = me_owner["workspace_id"]
        assert me_owner["role"] == "OWNER"

        # Upgrade owner's workspace to AGENCY directly via verified Stripe webhook test helper in DB for team seats >= 5
        with app.state.db.session(system_worker=True) as db:
            w = db.query(Workspace).filter(Workspace.id == owner_wks_id).first()
            w.plan_tier = "AGENCY"
            w.subscription_status = "active"

        # Owner creates Brand A and Brand B
        b_a = owner_c.post(
            "/api/v1/brands",
            json={"name": "Alpha Brand"},
            headers={"X-CSRF-Token": csrf_owner, "Origin": "http://testserver"},
        ).json()
        b_b = owner_c.post(
            "/api/v1/brands",
            json={"name": "Beta Secret Brand"},
            headers={"X-CSRF-Token": csrf_owner, "Origin": "http://testserver"},
        ).json()

        # Outsider tries X-YUJ-Workspace-Id header spoofing -> 403
        spoof = outsider_c.get("/api/v1/brands", headers={"X-YUJ-Workspace-Id": owner_wks_id})
        assert spoof.status_code == 403

        # Invite all 4 teammates (EDITOR restricted to Brand A, APPROVER restricted to Brand A, VIEWER all, ADMIN all)
        inv_ed = owner_c.post(
            "/api/v1/workspaces/invitations",
            json={"email": "editor@agency.test", "role": "EDITOR", "allowed_brand_ids": [b_a["id"]]},
            headers={"X-CSRF-Token": csrf_owner, "Origin": "http://testserver"},
        )
        assert inv_ed.status_code == 201, inv_ed.text

        # Outsider with wrong email cannot hijack Editor's invite token
        bad_accept = outsider_c.post(
            "/api/v1/workspaces/invitations/accept",
            json={"invite_token": inv_ed.json()["invite_token"]},
            headers={"X-CSRF-Token": csrf_out, "Origin": "http://testserver"},
        )
        assert bad_accept.status_code == 403

        # Editor accepts invite and switches workspace
        assert (
            editor_c.post(
                "/api/v1/workspaces/invitations/accept",
                json={"invite_token": inv_ed.json()["invite_token"]},
                headers={"X-CSRF-Token": csrf_ed, "Origin": "http://testserver"},
            ).status_code
            == 200
        )

        for target_c, target_csrf, email, role, brands in [
            (approver_c, csrf_app, "approver@agency.test", "APPROVER", [b_a["id"]]),
            (viewer_c, csrf_view, "viewer@agency.test", "VIEWER", []),
            (admin_c, csrf_adm, "admin@agency.test", "ADMIN", []),
        ]:
            inv = owner_c.post(
                "/api/v1/workspaces/invitations",
                json={"email": email, "role": role, "allowed_brand_ids": brands},
                headers={"X-CSRF-Token": csrf_owner, "Origin": "http://testserver"},
            )
            assert inv.status_code == 201, inv.text
            acc = target_c.post(
                "/api/v1/workspaces/invitations/accept",
                json={"invite_token": inv.json()["invite_token"]},
                headers={"X-CSRF-Token": target_csrf, "Origin": "http://testserver"},
            )
            assert acc.status_code == 200

        hdr_ed = {"X-CSRF-Token": csrf_ed, "Origin": "http://testserver", "X-YUJ-Workspace-Id": owner_wks_id}
        hdr_app = {"X-CSRF-Token": csrf_app, "Origin": "http://testserver", "X-YUJ-Workspace-Id": owner_wks_id}
        hdr_view = {"X-CSRF-Token": csrf_view, "Origin": "http://testserver", "X-YUJ-Workspace-Id": owner_wks_id}
        hdr_adm = {"X-CSRF-Token": csrf_adm, "Origin": "http://testserver", "X-YUJ-Workspace-Id": owner_wks_id}

        # Owner creates content on Beta Brand (restricted from Editor & Approver)
        img_res = owner_c.post(
            "/api/v1/media/upload",
            files={"file": ("b.jpg", _jpeg_bytes(), "image/jpeg")},
            data={"brand_id": b_b["id"]},
            headers={"X-CSRF-Token": csrf_owner, "Origin": "http://testserver"},
        )
        assert img_res.status_code == 200
        beta_draft = owner_c.post(
            "/api/v1/content",
            json={"brand_id": b_b["id"], "content_type": "image", "caption": "Beta only", "media_asset_id": img_res.json()["id"]},
            headers={"X-CSRF-Token": csrf_owner, "Origin": "http://testserver"},
        ).json()

        # Brand ACL isolation: Editor sees ONLY Alpha Brand, blocked from viewing/editing Beta Brand & Beta Draft
        ed_brands = editor_c.get("/api/v1/brands", headers=hdr_ed).json()
        assert [b["id"] for b in ed_brands] == [b_a["id"]]
        assert editor_c.get(f"/api/v1/brands/{b_b['id']}", headers=hdr_ed).status_code == 403
        assert editor_c.get(f"/api/v1/content/{beta_draft['id']}", headers=hdr_ed).status_code == 403
        assert (
            editor_c.post(
                "/api/v1/content",
                json={"brand_id": b_b["id"], "content_type": "image", "caption": "Forbidden"},
                headers=hdr_ed,
            ).status_code
            == 403
        )

        # VIEWER: can read workspace brands, blocked from all mutations
        assert viewer_c.get("/api/v1/brands", headers=hdr_view).status_code == 200
        assert (
            viewer_c.post("/api/v1/brands", json={"name": "Nope"}, headers=hdr_view).status_code == 403
        )
        assert viewer_c.get("/api/v1/admin/audit-logs", headers=hdr_view).status_code == 403

        # EDITOR: creates Alpha draft, submits for review, CANNOT approve (separation of duties!) or view audit or manage billing
        img_a = editor_c.post(
            "/api/v1/media/upload",
            files={"file": ("a.jpg", _jpeg_bytes(), "image/jpeg")},
            data={"brand_id": b_a["id"]},
            headers=hdr_ed,
        )
        assert img_a.status_code == 200
        alpha_draft = editor_c.post(
            "/api/v1/content",
            json={"brand_id": b_a["id"], "content_type": "image", "caption": "Alpha campaign copy", "media_asset_id": img_a.json()["id"]},
            headers=hdr_ed,
        )
        assert alpha_draft.status_code == 201
        alpha_id = alpha_draft.json()["id"]
        assert editor_c.post(f"/api/v1/content/{alpha_id}/submit-review", headers=hdr_ed).status_code == 200
        assert editor_c.post(f"/api/v1/content/{alpha_id}/approve", headers=hdr_ed).status_code == 403
        assert editor_c.get("/api/v1/admin/audit-logs", headers=hdr_ed).status_code == 403
        assert (
            editor_c.post(
                "/api/v1/billing/checkout-session",
                json={"target_tier": "PRO", "success_url": "http://testserver/ok", "cancel_url": "http://testserver/no"},
                headers=hdr_ed,
            ).status_code
            == 403
        )

        # APPROVER: cannot edit content or schedule, CAN approve Alpha draft, CANNOT approve Beta draft
        assert (
            approver_c.patch(f"/api/v1/content/{alpha_id}", json={"caption": "Hacked"}, headers=hdr_app).status_code == 403
        )
        assert (
            approver_c.post(f"/api/v1/content/{beta_draft['id']}/approve", headers=hdr_app).status_code == 403
        )
        # Note: invited APPROVER with allowed_brand_ids receives view+edit+approve on those brands; test explicit approve revoke via BrandPermission
        assert (
            approver_c.post(f"/api/v1/content/{alpha_id}/approve", headers=hdr_app).status_code == 200
        )
        assert (
            approver_c.post(
                "/api/v1/publish/now",
                json={"content_id": alpha_id, "account_ids": ["acc_fake"]},
                headers=hdr_app,
            ).status_code
            == 403
        )

        # ADMIN: can view audit logs and manage team, CANNOT access billing checkout or delete workspace or demote OWNER
        assert admin_c.get("/api/v1/admin/audit-logs", headers=hdr_adm).status_code == 200
        assert (
            admin_c.post(
                "/api/v1/billing/checkout-session",
                json={"target_tier": "PRO", "success_url": "http://testserver/ok", "cancel_url": "http://testserver/no"},
                headers=hdr_adm,
            ).status_code
            == 403
        )
        assert admin_c.delete(f"/api/v1/workspaces/{owner_wks_id}", headers=hdr_adm).status_code == 403
        assert (
            admin_c.patch(
                f"/api/v1/workspaces/members/{me_owner['user_id']}",
                json={"role": "VIEWER"},
                headers=hdr_adm,
            ).status_code
            == 403
        )

        # BrandPermission granular revoke: revoke approver's approve bit on Brand A -> next draft approval returns 403
        assert (
            admin_c.patch(
                f"/api/v1/workspaces/members/{me_app['user_id']}",
                json={
                    "brand_access_mode": "restricted",
                    "brand_permissions": [
                        {"brand_id": b_a["id"], "can_view": True, "can_edit": False, "can_approve": False, "can_publish": False}
                    ],
                },
                headers=hdr_adm,
            ).status_code
            == 200
        )
        alpha_draft2 = editor_c.post(
            "/api/v1/content",
            json={"brand_id": b_a["id"], "content_type": "image", "caption": "Alpha v2"},
            headers=hdr_ed,
        ).json()
        assert approver_c.post(f"/api/v1/content/{alpha_draft2['id']}/approve", headers=hdr_app).status_code == 403


def test_subscription_quotas_honest_stripe_and_webhook_lifecycle(tmp_path: Path):
    limits_override = json.dumps(
        {
            "STARTER": {
                "max_brands": 2,
                "max_social_accounts": 1,
                "max_team_members": 2,
                "max_scheduled_posts_monthly": 1,
                "max_ai_generations_monthly": 1,
                "max_media_storage_mb": 1,
                "analytics_history_days": 30,
                "agency_features": False,
                "client_review_links": False,
            }
        }
    )

    # First check unconfigured Stripe honestly returns 503 and never upgrades tier
    app_no_stripe = _build_app(tmp_path, database_url=f"sqlite:///{(tmp_path / 'nostripe.db').as_posix()}", plan_limits_json=limits_override)
    with TestClient(app_no_stripe) as c:
        csrf, me = _reg(c, "starter@yuj.test")
        hdr = {"X-CSRF-Token": csrf, "Origin": "http://testserver"}
        no_pay = c.post(
            "/api/v1/billing/checkout-session",
            json={"target_tier": "AGENCY", "success_url": "http://testserver/s", "cancel_url": "http://testserver/c"},
            headers=hdr,
        )
        assert no_pay.status_code == 503
        assert c.get("/api/v1/billing/entitlements").json()["plan_tier"] == "STARTER"

        # Enforce brand limit (2 allowed -> 3rd returns 402 structured upgrade prompt)
        b1 = c.post("/api/v1/brands", json={"name": "B1"}, headers=hdr)
        b2 = c.post("/api/v1/brands", json={"name": "B2"}, headers=hdr)
        b3 = c.post("/api/v1/brands", json={"name": "B3"}, headers=hdr)
        assert b1.status_code == 201 and b2.status_code == 201
        assert b3.status_code == 402
        assert b3.json()["detail"]["upgrade_required"] is True

        # Enforce team seat quota (1 owner active + 1 invite = 2 -> next invite returns 402)
        i1 = c.post("/api/v1/workspaces/invitations", json={"email": "t1@yuj.test", "role": "EDITOR"}, headers=hdr)
        i2 = c.post("/api/v1/workspaces/invitations", json={"email": "t2@yuj.test", "role": "VIEWER"}, headers=hdr)
        assert i1.status_code == 201
        assert i2.status_code == 402

        # Enforce client workspace & client review links gating on STARTER -> 402
        cw = c.post("/api/v1/workspaces", json={"name": "Client X", "kind": "client"}, headers=hdr)
        assert cw.status_code == 402
        rl = c.post("/api/v1/agency/review-links", json={"title": "Rev", "content_ids": []}, headers=hdr)
        assert rl.status_code == 402

        # Enforce AI generation monthly limit (1 allowed -> 2nd returns 402)
        ai1 = c.post(
            "/api/v1/intelligence/captions",
            json={"brand_id": b1.json()["id"], "topic": "Coffee"},
            headers=hdr,
        )
        ai2 = c.post(
            "/api/v1/intelligence/captions",
            json={"brand_id": b1.json()["id"], "topic": "Tea"},
            headers=hdr,
        )
        assert ai1.status_code == 200
        assert ai2.status_code == 402

        # Analytics history days limit on STARTER (90d requested -> clamped to 30d)
        ov = c.get("/api/v1/insights/overview?days=90").json()
        assert ov["days"] == 30
        assert ov["retention_days_limit"] == 30

    # Now test full Stripe Checkout + signed HMAC webhook upgrade & cancellation
    wh_secret = "whsec_test_secret_12345"
    app_stripe = _build_app(
        tmp_path,
        database_url=f"sqlite:///{(tmp_path / 'stripe.db').as_posix()}",
        stripe_secret_key="sk_test_mock_1234",
        stripe_webhook_secret=wh_secret,
        stripe_price_ids_json=json.dumps({"PRO": "price_pro_1", "AGENCY": "price_ag_1"}),
        plan_limits_json=limits_override,
    )

    def fake_stripe(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/v1/checkout/sessions":
            return httpx.Response(200, json={"id": "cs_test_123", "url": "https://checkout.stripe.com/pay/cs_test_123"})
        return httpx.Response(404)

    app_stripe.state.billing.transport = httpx.MockTransport(fake_stripe)

    with TestClient(app_stripe) as c:
        csrf, me = _reg(c, "billing@agency.test")
        wks_id = me["workspace_id"]
        hdr = {"X-CSRF-Token": csrf, "Origin": "http://testserver"}

        co = c.post(
            "/api/v1/billing/checkout-session",
            json={"target_tier": "AGENCY", "success_url": "http://testserver/ok", "cancel_url": "http://testserver/no"},
            headers=hdr,
        )
        assert co.status_code == 200
        assert co.json()["status"] == "pending_payment"
        assert "checkout.stripe.com" in co.json()["checkout_url"]
        # Tier must NOT upgrade before verified webhook!
        assert c.get("/api/v1/billing/entitlements").json()["plan_tier"] == "STARTER"

        # Forged webhook signature rejected -> 403
        evt_payload = json.dumps(
            {
                "id": "evt_upgrade_1",
                "type": "checkout.session.completed",
                "data": {
                    "object": {
                        "customer": "cus_123",
                        "subscription": "sub_123",
                        "metadata": {"workspace_id": wks_id, "target_tier": "AGENCY"},
                    }
                },
            }
        ).encode("utf-8")
        assert c.post("/api/v1/webhooks/stripe", content=evt_payload, headers={"Stripe-Signature": "t=1,v1=deadbeef"}).status_code == 403

        # Valid signed webhook activates AGENCY tier
        wh_res = c.post(
            "/api/v1/webhooks/stripe",
            content=evt_payload,
            headers={"Stripe-Signature": _stripe_sig(evt_payload, wh_secret)},
        )
        assert wh_res.status_code == 200
        assert c.get("/api/v1/billing/entitlements").json()["plan_tier"] == "AGENCY"

        # Duplicate webhook event is idempotent
        dup_res = c.post(
            "/api/v1/webhooks/stripe",
            content=evt_payload,
            headers={"Stripe-Signature": _stripe_sig(evt_payload, wh_secret)},
        )
        assert dup_res.json()["status"] == "duplicate_ignored"

        # AGENCY unlocks client workspace creation and higher quotas immediately
        cw_ok = c.post("/api/v1/workspaces", json={"name": "Client Brand Co", "kind": "client", "client_name": "Brand Co"}, headers=hdr)
        assert cw_ok.status_code == 201

        # Cancellation webhook returns workspace back to STARTER
        cancel_payload = json.dumps(
            {
                "id": "evt_cancel_1",
                "type": "customer.subscription.deleted",
                "data": {"object": {"id": "sub_123", "customer": "cus_123"}},
            }
        ).encode("utf-8")
        assert (
            c.post(
                "/api/v1/webhooks/stripe",
                content=cancel_payload,
                headers={"Stripe-Signature": _stripe_sig(cancel_payload, wh_secret)},
            ).status_code
            == 200
        )
        # Switch back to agency owner's primary workspace
        c.post(f"/api/v1/workspaces/{wks_id}/switch", headers=hdr)
        ent_after = c.get("/api/v1/billing/entitlements").json()
        assert ent_after["plan_tier"] == "STARTER"
        assert ent_after["subscription_status"] == "canceled"


@pytest.mark.asyncio
async def test_agency_review_links_notifications_audit_export_and_deletion(tmp_path: Path):
    email_requests = []

    def fake_resend(req: httpx.Request) -> httpx.Response:
        email_requests.append(json.loads(req.content.decode("utf-8")))
        return httpx.Response(200, json={"id": "msg_resend_1"})

    app = _build_app(tmp_path, resend_api_key="re_test_key_123", smtp_from="alerts@yuj.test")
    app.state.notifications.transport = httpx.MockTransport(fake_resend)

    with TestClient(app) as c:
        csrf, me = _reg(c, "agency_lead@yuj.test")
        wks_id = me["workspace_id"]
        hdr = {"X-CSRF-Token": csrf, "Origin": "http://testserver"}

        # Enable AGENCY tier so client review links & client workspaces are entitled
        with app.state.db.session(system_worker=True) as db:
            w = db.query(Workspace).filter(Workspace.id == wks_id).first()
            w.plan_tier = "AGENCY"
            w.subscription_status = "active"

        # Configure email notifications + Resend delivery
        pref = c.put(
            "/api/v1/notifications/preferences",
            json={
                "in_app_enabled": True,
                "email_enabled": True,
                "email_address": "lead-alerts@yuj.test",
                "events": {
                    "content_awaiting_approval": True,
                    "content_approved": True,
                    "content_rejected": True,
                    "post_published": True,
                    "publishing_failed": True,
                    "instagram_token_expiring": True,
                    "account_disconnected": True,
                    "scheduled_job_failed": True,
                },
            },
            headers=hdr,
        )
        assert pref.status_code == 200

        brand = c.post("/api/v1/brands", json={"name": "Client Aura"}, headers=hdr).json()
        img = c.post(
            "/api/v1/media/upload",
            files={"file": ("c.jpg", _jpeg_bytes(), "image/jpeg")},
            data={"brand_id": brand["id"]},
            headers=hdr,
        ).json()
        draft = c.post(
            "/api/v1/content",
            json={"brand_id": brand["id"], "content_type": "image", "caption": "Client batch 1", "media_asset_id": img["id"]},
            headers=hdr,
        ).json()

        # Submit for review -> emits content_awaiting_approval (in-app + Resend email)
        assert c.post(f"/api/v1/content/{draft['id']}/submit-review", headers=hdr).status_code == 200

        # Create tokenized client review link & exercise public review portal without auth
        link_res = c.post(
            "/api/v1/agency/review-links",
            json={"title": "Client Batch #1", "brand_id": brand["id"], "content_ids": [draft["id"]], "allow_decision": True},
            headers=hdr,
        )
        assert link_res.status_code == 201
        raw_token = link_res.json()["token"]

        with TestClient(app) as pub_c:
            portal = pub_c.get(f"/api/v1/review-links/{raw_token}")
            assert portal.status_code == 200
            assert portal.json()["items"][0]["id"] == draft["id"]
            # Client rejects via public link -> emits content_rejected
            dec = pub_c.post(
                f"/api/v1/review-links/{raw_token}/decision",
                json={"content_id": draft["id"], "decision": "rejected", "comment": "Tighten CTA", "reviewer_name": "Client CM"},
            )
            assert dec.status_code == 200
            assert dec.json()["status"] == "success"
            assert dec.json()["decision"] == "rejected"
            assert c.get(f"/api/v1/content/{draft['id']}").json()["status"] == "REJECTED"

        # Revoke review link -> public access refused
        assert c.delete(f"/api/v1/agency/review-links/{link_res.json()['id']}", headers=hdr).status_code == 200
        assert c.get(f"/api/v1/review-links/{raw_token}").status_code == 404

        # Resubmit & approve internally -> emits content_approved
        assert c.post(f"/api/v1/content/{draft['id']}/submit-review", headers=hdr).status_code == 200
        assert c.post(f"/api/v1/content/{draft['id']}/approve", headers=hdr).status_code == 200

        # Seed IG account -> publish failure (scheduled_job_failed) + disconnect (account_disconnected) + expiring token worker
        with app.state.db.session(me["user_id"], workspace_id=wks_id) as db:
            acc = InstagramAccount(
                user_id=me["user_id"],
                workspace_id=wks_id,
                brand_id=brand["id"],
                ig_user_id="17841488888",
                username="client_aura_ig",
                account_type="Business",
                encrypted_access_token=app.state.cipher.encrypt("SUPER_SECRET_RAW_IG_TOKEN_999"),
                token_expires_at=datetime.now(timezone.utc) + timedelta(days=3),
                last_refreshed_at=datetime.now(timezone.utc) - timedelta(days=2),
                scopes=["instagram_business_basic", "instagram_business_content_publish", "instagram_business_manage_insights"],
                eligible=True,
                status="connected",
            )
            db.add(acc)
            db.flush()
            acc_id = acc.id

        # Failing Meta refresh triggers instagram_token_expiring notification
        app.state.oauth.transport = httpx.MockTransport(
            lambda _r: httpx.Response(400, json={"error": {"code": 190, "message": "Token expired"}})
        )
        await refresh_expiring_tokens({"services": {
            "config": app.state.config,
            "db": app.state.db,
            "oauth": app.state.oauth,
            "notifications": app.state.notifications,
            "storage": app.state.storage,
            "publisher": app.state.publisher,
            "scheduler": app.state.scheduler,
            "insights": app.state.insights,
        }})

        # Disconnect triggers account_disconnected notification
        assert c.delete(f"/api/v1/accounts/{acc_id}", headers=hdr).status_code == 200

        notifs = c.get("/api/v1/notifications").json()
        event_types = {n["event_type"] for n in notifs["notifications"]}
        assert {
            "content_awaiting_approval",
            "content_rejected",
            "content_approved",
            "instagram_token_expiring",
            "account_disconnected",
        }.issubset(event_types)
        assert len(email_requests) >= 5
        assert email_requests[0]["to"] == ["lead-alerts@yuj.test"]
        assert c.post("/api/v1/notifications/read-all", headers=hdr).status_code == 200
        assert c.get("/api/v1/notifications").json()["unread_count"] == 0

        # Agency report, shared calendar, admin monitoring, audit logs
        rep = c.get("/api/v1/agency/report").json()
        assert rep["total_workspaces"] >= 1
        assert rep["workspaces"][0]["brands"] >= 1
        assert "items" in c.get("/api/v1/agency/shared-calendar").json()
        mon = c.get("/api/v1/admin/monitoring").json()
        assert len(mon["recent_activity"]) >= 3
        assert len(mon["account_history"]) >= 1

        # Data Export redacts secrets strictly
        export = c.get("/api/v1/privacy/export").json()
        export_str = json.dumps(export)
        assert "SUPER_SECRET_RAW_IG_TOKEN_999" not in export_str
        assert "encrypted_access_token" not in export_str
        assert "password_hash" not in export_str

        # Privacy settings update + Workspace & Account Deletion
        assert (
            c.put(
                "/api/v1/privacy/settings",
                json={"retention_days": 180, "allow_client_review_links": True, "redact_emails_in_exports": True},
                headers=hdr,
            ).status_code
            == 200
        )

        # Wrong confirm phrase -> 400
        bad_del = c.request(
            "DELETE",
            "/api/v1/account",
            json={"password": "StrongPassword123!", "confirm_phrase": "NOPE"},
            headers=hdr,
        )
        assert bad_del.status_code == 400

        # Correct confirm phrase + password -> deletes user, wipes sessions
        ok_del = c.request(
            "DELETE",
            "/api/v1/account",
            json={"password": "StrongPassword123!", "confirm_phrase": "DELETE MY ACCOUNT"},
            headers=hdr,
        )
        assert ok_del.status_code == 200
        assert c.get("/api/session").json()["authenticated"] is False


def test_alembic_0003_saas_migration_from_clean_db(tmp_path: Path, monkeypatch):
    db_path = tmp_path / "alembic_saas.db"
    db_url = f"sqlite:///{db_path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    alembic_cfg = AlembicConfig(str(_BACKEND / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(_BACKEND / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    alembic_command.upgrade(alembic_cfg, "head")

    from sqlalchemy import create_engine, inspect

    insp = inspect(create_engine(db_url))
    tables = set(insp.get_table_names())
    assert {
        "workspaces",
        "workspace_members",
        "workspace_invitations",
        "brand_permissions",
        "client_review_links",
        "notifications",
        "notification_preferences",
        "usage_records",
        "billing_events",
    }.issubset(tables)


def test_session_bootstrap_ignores_stale_workspace_header(tmp_path: Path):
    app = _build_app(tmp_path)
    with TestClient(app) as client:
        res = client.post(
            "/api/login",
            json={"password": "strong-operator-pass-1234"},
            headers={"Origin": "http://testserver"},
        )
        assert res.status_code == 200
        real_wks = res.json()["workspace_id"]
        assert real_wks

        # Stale/demo header must not break bootstrap session or workspace listing endpoints
        ses = client.get("/api/session", headers={"X-YUJ-Workspace-Id": "wks-demo-agency"})
        assert ses.status_code == 200
        assert ses.json()["workspace_id"] == real_wks
        assert client.get("/api/auth/me", headers={"X-YUJ-Workspace-Id": "wks-demo-agency"}).status_code == 200
        assert client.get("/api/v1/workspaces", headers={"X-YUJ-Workspace-Id": "wks-demo-agency"}).status_code == 200

        # Domain endpoints must STILL strictly deny foreign/invalid workspace headers -> 403
        assert client.get("/api/v1/brands", headers={"X-YUJ-Workspace-Id": "wks-demo-agency"}).status_code == 403

        csrf = ses.json()["csrf"]
        first_brand = client.post(
            "/api/v1/brands",
            json={"name": "Workspace Brand", "description": "Default workspace brand"},
            headers={"Origin": "http://testserver", "X-CSRF-Token": csrf, "X-YUJ-Workspace-Id": real_wks},
        )
        assert first_brand.status_code == 201
        dup_brand = client.post(
            "/api/v1/brands",
            json={"name": "Workspace Brand", "description": "Duplicate attempt"},
            headers={"Origin": "http://testserver", "X-CSRF-Token": csrf, "X-YUJ-Workspace-Id": real_wks},
        )
        assert dup_brand.status_code == 409

        # Logout must also succeed despite stale header, and revoke the session cleanly
        out = client.post(
            "/api/logout",
            headers={"Origin": "http://testserver", "X-CSRF-Token": csrf, "X-YUJ-Workspace-Id": "wks-demo-agency"},
        )
        assert out.status_code == 200
        assert client.get("/api/session").json()["authenticated"] is False
