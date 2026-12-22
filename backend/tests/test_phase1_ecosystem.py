"""Phase 1 Ecosystem tests: Event Bus (Step 6), Offers & Personas (Steps 1-2), QR Attribution (Step 3), Field Capture (Step 15)."""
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
os.environ.setdefault("YUJ_CONSOLE_PASSWORD", "eco-test-password-1234")
os.environ.setdefault("YUJ_SESSION_SECRET", "eco-test-session-secret-32-chars-min-00")

from app.config.settings import Config
from app.main import create_app


def _build_app(tmp_path: Path):
    return create_app(
        Config(
            env_mode="development",
            database_url=f"sqlite:///{(tmp_path / 'eco.db').as_posix()}",
            console_password="eco-test-password-1234",
            session_secret="eco-test-session-secret-32-chars-min-00",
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
        json={"email": email, "password": "StrongPassword123!", "full_name": "Eco Tester", "timezone": "Asia/Kolkata"},
        headers={"Origin": "http://testserver"},
    )
    assert res.status_code == 201, res.text
    return res.json()["csrf"]


def test_phase1_offers_personas_event_bus_and_field_capture(tmp_path: Path):
    app = _build_app(tmp_path)
    with TestClient(app) as client:
        csrf = _register(client, "eco@yuj.test")
        hdr = {"X-CSRF-Token": csrf, "Origin": "http://testserver"}

        # 1. Step 1 Offer creation & Configuration Validator gate
        offer = client.post(
            "/api/v1/ecosystem/offers",
            json={
                "name": "Crack Filler 1kg",
                "category": "physical_product",
                "customer_mode": "both",
                "kpi_focus": "buy_yuj",
            },
            headers=hdr,
        )
        assert offer.status_code == 201, offer.text
        offer_id = offer.json()["id"]

        # Validator rejects Offer with no linked Persona
        bad_val = client.post(f"/api/v1/ecosystem/offers/{offer_id}/validate", headers=hdr)
        assert bad_val.status_code == 400

        # 2. Step 2 Persona creation (B2C + B2B + Gurukul)
        p_b2c = client.post(
            "/api/v1/ecosystem/personas",
            json={"offer_id": offer_id, "name": "Painter / Mason", "segment_type": "b2c", "language": "hi"},
            headers=hdr,
        )
        assert p_b2c.status_code == 201, p_b2c.text
        assert p_b2c.json()["journey_stages"] == ["visitor", "lead", "qualified", "customer", "active", "retention"]

        p_gurukul = client.post(
            "/api/v1/ecosystem/personas",
            json={"name": "Gurukul Learner", "segment_type": "gurukul", "language": "en"},
            headers=hdr,
        )
        assert p_gurukul.status_code == 201
        assert p_gurukul.json()["journey_stages"] == ["learner", "student", "graduate", "alumni", "mentor"]

        # Now Offer validates and emits offer.configured
        ok_val = client.post(f"/api/v1/ecosystem/offers/{offer_id}/validate", headers=hdr)
        assert ok_val.status_code == 200, ok_val.text
        assert ok_val.json()["is_validated"] is True
        assert ok_val.json()["status"] == "active"

        # 3. Step 6 Event Bus subscription & idempotency
        sub = client.post(
            "/api/v1/ecosystem/events/subscriptions",
            json={"event_type": "field_lead.captured", "target_domain": "step_9", "handler_name": "crm_lead_upsert"},
            headers=hdr,
        )
        assert sub.status_code == 201

        ev1 = client.post(
            "/api/v1/ecosystem/events",
            json={"event_type": "lead.created", "idempotency_key": "idem-lead-1", "payload": {"source": "web"}},
            headers=hdr,
        )
        assert ev1.status_code == 201
        assert ev1.json()["deduplicated"] is False

        ev2 = client.post(
            "/api/v1/ecosystem/events",
            json={"event_type": "lead.created", "idempotency_key": "idem-lead-1", "payload": {"source": "web"}},
            headers=hdr,
        )
        assert ev2.status_code == 201
        assert ev2.json()["deduplicated"] is True
        assert ev2.json()["id"] == ev1.json()["id"]

        # 4. Step 3 Campaign Attribution Code + QR SVG
        camp = client.post(
            "/api/v1/campaigns",
            json={"name": "Mela Field Drive", "objective": "leads"},
            headers=hdr,
        )
        assert camp.status_code in (200, 201), camp.text
        camp_id = camp.json()["id"]

        attr = client.get(f"/api/v1/ecosystem/campaigns/{camp_id}/attribution")
        assert attr.status_code == 200, attr.text
        attr_code = attr.json()["attribution_code"]
        assert attr_code.startswith("YUJ-")
        assert "<svg" in attr.json()["qr_svg"]

        # 5. Step 6 + Step 15 Consent-gated Field Capture
        no_consent = client.post(
            "/api/v1/ecosystem/field-capture",
            json={
                "full_name": "Ramesh Kumar",
                "phone_or_email": "+919876543210",
                "consent_granted": False,
                "attribution_code": attr_code,
                "source_channel": "mela",
            },
            headers=hdr,
        )
        assert no_consent.status_code == 400

        with_consent = client.post(
            "/api/v1/ecosystem/field-capture",
            json={
                "full_name": "Ramesh Kumar",
                "phone_or_email": "+919876543210",
                "consent_granted": True,
                "attribution_code": attr_code,
                "offer_id": offer_id,
                "persona_id": p_b2c.json()["id"],
                "account_type": "retailer",
                "source_channel": "mela",
            },
            headers=hdr,
        )
        assert with_consent.status_code == 201, with_consent.text
        lead_data = with_consent.json()
        assert lead_data["campaign_id"] == camp_id
        assert lead_data["event_id"]

        events = client.get("/api/v1/ecosystem/events?event_type=field_lead.captured").json()
        assert len(events) == 1
        assert events[0]["status"] == "dispatched"
        assert "crm_lead_upsert" in events[0]["payload"]["routed_handlers"]

        # 6. Engineering Standard #3: Circuit Breaker + Dead Letter Queue (DLQ) Replay
        me = client.get("/api/auth/me").json()
        ev_id = events[0]["id"]
        # Trip circuit breaker after 3 failures for 'step_6'
        for _ in range(3):
            app.state.ecosystem.mark_event_dead_letter(
                user_id=me["user_id"],
                workspace_id=me.get("workspace_id"),
                event_id=ev_id,
                error_message="Upstream timeout",
            )
        dlq = client.get("/api/v1/ecosystem/dlq").json()
        assert len(dlq) == 1
        circuits = client.get("/api/v1/ecosystem/circuit-breakers").json()["circuits"]
        assert any(c["target"] == "step_6" and c["state"] == "open" for c in circuits)

        # Replay blocked while circuit is open (503)
        blocked = client.post(f"/api/v1/ecosystem/dlq/{ev_id}/replay", headers=hdr)
        assert blocked.status_code == 503

        # After cooldown / manual reset, replay succeeds and clears DLQ
        app.state.ecosystem.circuit_breakers.record_success("step_6")
        replayed = client.post(f"/api/v1/ecosystem/dlq/{ev_id}/replay", headers=hdr)
        assert replayed.status_code == 200
        assert replayed.json()["status"] == "dispatched"
        assert client.get("/api/v1/ecosystem/dlq").json() == []
