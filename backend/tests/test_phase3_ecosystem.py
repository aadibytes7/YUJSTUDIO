"""Phase 3 tests: Step 8 Chatbot & Store Locator, Step 7 Goal Auto-Stop, Step 12 A/B & ROI, Step 13 Role Dashboards, Step 14 Retention, Cost Guardrails."""
from __future__ import annotations

import os
from pathlib import Path
import sys

_HERE = Path(__file__).resolve().parent
_BACKEND = _HERE.parent
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

os.environ.setdefault("SOCIAL_BASE_URL", "https://social.example.test")
os.environ.setdefault("SOCIAL_ADMIN_KEY", "test-admin-key-123456")
os.environ.setdefault("YUJ_CONSOLE_PASSWORD", "p3-test-password-1234")
os.environ.setdefault("YUJ_SESSION_SECRET", "p3-test-session-secret-32-chars-min-00")

from app.config.settings import Config
from app.main import create_app


def _build_app(tmp_path: Path):
    return create_app(
        Config(
            env_mode="development",
            database_url=f"sqlite:///{(tmp_path / 'p3.db').as_posix()}",
            console_password="p3-test-password-1234",
            session_secret="p3-test-session-secret-32-chars-min-00",
            token_encryption_keys=Fernet.generate_key().decode(),
            console_origin="http://testserver",
            cookie_secure=False,
            allow_http_upstream=True,
            auto_create_tables=True,
        )
    )


def _register(client: TestClient, email: str) -> str:
    res = client.post(
        "/api/auth/register",
        json={"email": email, "password": "StrongPassword123!", "full_name": "P3 Tester", "timezone": "Asia/Kolkata"},
        headers={"Origin": "http://testserver"},
    )
    assert res.status_code == 201, res.text
    return res.json()["csrf"]


def test_phase3_chatbot_locator_ab_dashboard_retention_and_cost_guardrails(tmp_path: Path):
    app = _build_app(tmp_path)
    with TestClient(app) as client:
        csrf = _register(client, "p3@yuj.test")
        hdr = {"X-CSRF-Token": csrf, "Origin": "http://testserver"}

        # Seed a B2B dealer in Jaipur for Store Locator + Retention loop
        b2b = client.post(
            "/api/v1/operations-os/crm",
            json={
                "account_type": "b2b",
                "full_name": "Jaipur Paints Hub",
                "phone_or_email": "+919811122233",
                "location_city": "Jaipur",
                "location_pincode": "302001",
                "attribution_code": "YUJ-JPR1",
            },
            headers=hdr,
        ).json()
        client.post(f"/api/v1/operations-os/crm/{b2b['id']}/stage", json={"stage": "active_partner"}, headers=hdr)

        # 1. Engineering Standard #8 Cost Guardrails: 80% soft alert -> 100% auto-fallback
        cfg = client.post(
            "/api/v1/phase3/cost-budget",
            json={"monthly_budget_inr": 100.0, "soft_threshold_pct": 80, "primary_model": "gemini-2.5-flash", "fallback_model": "gemini-2.5-flash-lite"},
            headers=hdr,
        )
        assert cfg.status_code == 200
        sp1 = client.post("/api/v1/phase3/cost-budget/spend", json={"amount_inr": 85.0}, headers=hdr).json()
        assert sp1["soft_alert_triggered"] is True
        assert sp1["hard_limit_fallback_active"] is False

        sp2 = client.post("/api/v1/phase3/cost-budget/spend", json={"amount_inr": 20.0}, headers=hdr).json()
        assert sp2["hard_limit_fallback_active"] is True
        assert sp2["active_model"] == "gemini-2.5-flash-lite"

        # 2. Step 8 Store Locator + Sensitive Topic Human Handoff (uses fallback_model due to budget!)
        loc = client.post(
            "/api/v1/phase3/chatbot/message",
            json={"message_text": "Where is your nearest dealer in Jaipur?", "channel": "whatsapp"},
            headers=hdr,
        ).json()
        assert loc["detected_intent"] == "store_locator"
        assert loc["handoff_required"] is False
        assert loc["store_results"][0]["name"] == "Jaipur Paints Hub"
        assert loc["model_used"] == "gemini-2.5-flash-lite"

        sens = client.post(
            "/api/v1/phase3/chatbot/message",
            json={"message_text": "I need admissions counselling and a refund", "channel": "whatsapp"},
            headers=hdr,
        ).json()
        assert sens["handoff_required"] is True

        # 3. Step 7 Goal Auto-Stop & Step 14 Retention Loop
        rule = client.post("/api/v1/phase3/goals/rules", json={"goal_event": "purchase"}, headers=hdr).json()
        conv = client.post(f"/api/v1/phase3/goals/rules/{rule['id']}/convert", json={"contact_identifier": "+919811122233"}, headers=hdr).json()
        assert conv["promo_stopped"] is True
        assert "+919811122233" in conv["stopped_contacts"]

        ret = client.post("/api/v1/phase3/retention/run", headers=hdr).json()
        assert ret["generated_count"] >= 1
        assert ret["actions"][0]["loop"] == "b2b_reorder_reminder"

        # 4. Step 12 A/B Significance & Step 13 Role Dashboard
        ab = client.post(
            "/api/v1/phase3/ab-experiments/evaluate",
            json={"name": "Hook Test", "variant_a_views": 1000, "variant_a_conversions": 120, "variant_b_views": 1000, "variant_b_conversions": 50},
            headers=hdr,
        ).json()
        assert ab["is_significant"] is True
        assert ab["winner"] == "A"
        assert ab["p_value"] < 0.05

        dash = client.get("/api/v1/phase3/dashboards/sales").json()
        assert dash["marketing"]["offline_qr_attributed_leads"] >= 1
        assert dash["sales"]["b2b_accounts"] == 1
