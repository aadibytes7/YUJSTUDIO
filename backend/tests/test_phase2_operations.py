"""Phase 2 Operations tests: Step 9 CRM/Field Tasks, Step 10 Sales Pro Handoff & D2C Orders, Step 11 3-Template Lifecycle."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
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
os.environ.setdefault("YUJ_CONSOLE_PASSWORD", "p2-test-password-1234")
os.environ.setdefault("YUJ_SESSION_SECRET", "p2-test-session-secret-32-chars-min-00")

from app.config.settings import Config
from app.main import create_app


def _build_app(tmp_path: Path):
    return create_app(
        Config(
            env_mode="development",
            database_url=f"sqlite:///{(tmp_path / 'p2.db').as_posix()}",
            console_password="p2-test-password-1234",
            session_secret="p2-test-session-secret-32-chars-min-00",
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
        json={"email": email, "password": "StrongPassword123!", "full_name": "P2 Tester", "timezone": "Asia/Kolkata"},
        headers={"Origin": "http://testserver"},
    )
    assert res.status_code == 201, res.text
    return res.json()["csrf"]


def test_phase2_crm_handoff_d2c_and_lifecycle(tmp_path: Path):
    app = _build_app(tmp_path)
    with TestClient(app) as client:
        csrf = _register(client, "p2@yuj.test")
        hdr = {"X-CSRF-Token": csrf, "Origin": "http://testserver"}

        # 1. Step 9 CRM: B2B partner + Founder + Mentor matching
        b2b = client.post(
            "/api/v1/operations-os/crm",
            json={
                "account_type": "b2b",
                "full_name": "Sharma Hardware Store",
                "phone_or_email": "+919800011122",
                "attribution_code": "YUJ-MELA01",
                "lead_score": 88,
            },
            headers=hdr,
        )
        assert b2b.status_code == 201, b2b.text
        b2b_id = b2b.json()["id"]

        founder = client.post(
            "/api/v1/operations-os/crm",
            json={"account_type": "startup_mentor", "full_name": "Asha Founder", "phone_or_email": "asha@startup.in"},
            headers=hdr,
        ).json()
        mentor = client.post(
            "/api/v1/operations-os/crm",
            json={
                "account_type": "startup_mentor",
                "full_name": "Vikram Mentor",
                "phone_or_email": "vikram@mentor.in",
                "mentor_skills": ["distribution", "retail"],
            },
            headers=hdr,
        ).json()
        matched = client.post(
            "/api/v1/operations-os/crm/match-mentor",
            json={"founder_id": founder["id"], "required_skills": ["distribution"]},
            headers=hdr,
        )
        assert matched.status_code == 200
        assert matched.json()["matched_mentor"]["id"] == mentor["id"]

        # 2. Step 9 Field Task + Overdue Escalation
        overdue_due = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
        ft = client.post(
            "/api/v1/operations-os/field-tasks",
            json={"crm_record_id": b2b_id, "assigned_to": "ravi.field", "title": "Visit Sharma Hardware", "due_at": overdue_due},
            headers=hdr,
        )
        assert ft.status_code == 201
        esc = client.post("/api/v1/operations-os/field-tasks/escalate-overdue", headers=hdr)
        assert esc.status_code == 200
        assert esc.json()["escalated_count"] == 1
        assert esc.json()["tasks"][0]["status"] == "escalated"

        # 3. Step 10 Sales Pro Handoff (Appendix Export Schema + Idempotency)
        h1 = client.post(
            "/api/v1/operations-os/handoffs/sales-pro",
            json={"crm_record_id": b2b_id, "delivery_mode": "realtime", "idempotency_key": "sph-1"},
            headers=hdr,
        )
        assert h1.status_code == 201, h1.text
        payload = h1.json()["payload"]
        for key in ("unique_lead_id", "name_contact", "account_type", "persona", "source_utm", "offer_interest", "lead_score_stage", "consent_status", "timestamp"):
            assert key in payload
        assert h1.json()["deduplicated"] is False

        h2 = client.post(
            "/api/v1/operations-os/handoffs/sales-pro",
            json={"crm_record_id": b2b_id, "delivery_mode": "realtime", "idempotency_key": "sph-1"},
            headers=hdr,
        )
        assert h2.json()["deduplicated"] is True

        # 4. Step 11 Product Stock Ledger + Step 10 Idempotent D2C Order
        stock = client.post(
            "/api/v1/operations-os/lifecycle",
            json={"template_type": "product_stock", "name": "Methi Masala 500g", "current_count": 10, "low_threshold": 5},
            headers=hdr,
        ).json()
        ord1 = client.post(
            "/api/v1/operations-os/orders/d2c",
            json={"lifecycle_entity_id": stock["id"], "quantity": 6, "amount_inr": 1200, "idempotency_key": "ord-idem-1"},
            headers=hdr,
        )
        assert ord1.status_code == 201, ord1.text
        assert ord1.json()["stock_deducted"] is True

        # Replaying same idempotency_key must NOT deduct stock again
        ord2 = client.post(
            "/api/v1/operations-os/orders/d2c",
            json={"lifecycle_entity_id": stock["id"], "quantity": 6, "amount_inr": 1200, "idempotency_key": "ord-idem-1"},
            headers=hdr,
        )
        assert ord2.json()["deduplicated"] is True
        stock_after = client.get("/api/v1/operations-os/lifecycle?template_type=product_stock").json()[0]
        assert stock_after["current_count"] == 4
        assert stock_after["stage"] == "low_stock"

        # 5. Step 11 Gurukul Batch (Auto-pause ads at seats_full) & Startup Venture (Human-gated)
        batch = client.post(
            "/api/v1/operations-os/lifecycle",
            json={"template_type": "gurukul_batch", "name": "Gurukul Batch Jan", "capacity_limit": 2, "current_count": 0},
            headers=hdr,
        ).json()
        client.post(f"/api/v1/operations-os/lifecycle/{batch['id']}/transition", json={"count_delta": 1}, headers=hdr)
        full = client.post(f"/api/v1/operations-os/lifecycle/{batch['id']}/transition", json={"count_delta": 1}, headers=hdr).json()
        assert full["stage"] == "seats_full"
        assert full["ads_paused"] is True

        startup = client.post(
            "/api/v1/operations-os/lifecycle",
            json={"template_type": "startup_venture", "name": "EcoPack Venture"},
            headers=hdr,
        ).json()
        no_human = client.post(
            f"/api/v1/operations-os/lifecycle/{startup['id']}/transition",
            json={"stage": "screening", "human_approved": False},
            headers=hdr,
        )
        assert no_human.status_code == 400
        yes_human = client.post(
            f"/api/v1/operations-os/lifecycle/{startup['id']}/transition",
            json={"stage": "screening", "human_approved": True, "milestone_note": "Passed committee review"},
            headers=hdr,
        )
        assert yes_human.status_code == 200
        assert yes_human.json()["stage"] == "screening"
