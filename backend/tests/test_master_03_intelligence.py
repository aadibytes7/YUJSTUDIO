"""Master Prompt 03 Integration Tests: Brand Knowledge, 10-Part Strategy, Content Planner, Quality Gate, Competitor Intel, Feedback Loop, Assistant & Level 1-4 Automation."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from app.config.settings import Config
from app.main import create_app
from app.models.entities import InsightsSnapshot, InstagramAccount, PublishJob


def _make_app(tmp_path: Path, *, gemini_key: str = ""):
    cfg = Config(
        env_mode="development",
        database_url=f"sqlite:///{tmp_path / 'master03.db'}",
        console_password="admin-password-12345",
        session_secret="super-secret-session-signing-key-32-chars!!",
        token_encryption_keys=Fernet.generate_key().decode(),
        cookie_secure=False,
        allow_http_upstream=True,
        gemini_api_key=gemini_key,
    )
    return create_app(cfg)


def _login(client: TestClient) -> dict[str, str]:
    r = client.post("/api/login", json={"password": "admin-password-12345"})
    assert r.status_code == 200
    return {"X-CSRF-Token": r.json()["csrf"]}


def test_master_03_full_intelligence_and_automation_pipeline(tmp_path: Path):
    app = _make_app(tmp_path, gemini_key="invalid-or-offline-key")
    with TestClient(app) as client:
        hdr = _login(client)

        # 1. Phase 1 — Brand Knowledge Isolation & Personas/Positioning/Geography
        b1 = client.post(
            "/api/v1/brands",
            headers=hdr,
            json={
                "name": "Prakriti Soil Labs",
                "approval_required": True,
                "profile": {
                    "identity_summary": "Regenerative agronomy testing",
                    "positioning": "Science-first soil diagnostics for smallholders",
                    "geographic_market": "Maharashtra & Karnataka",
                    "industry": "Agronomy",
                    "target_audience": "Progressive orchard farmers",
                    "customer_personas": ["Orchard Owner", "Agri Cooperative Lead"],
                    "marketing_objectives": ["Educate on NPK soil tests", "Drive kit orders"],
                    "brand_voice": "Clear, pragmatic, grounded",
                    "content_pillars": ["Microbiome Health", "Monsoon Moisture Retention"],
                    "content_restrictions": "miracle harvest, instant yield",
                    "preferred_language": "en",
                    "automation_level": 2,
                },
            },
        ).json()
        assert b1["profile"]["positioning"] == "Science-first soil diagnostics for smallholders"
        assert "Orchard Owner" in b1["profile"]["customer_personas"]

        b2 = client.post(
            "/api/v1/brands",
            headers=hdr,
            json={"name": "Kala Architecture", "profile": {"industry": "Bamboo Architecture", "content_restrictions": "soil testing"}},
        ).json()

        # 2. Phase 2 — 10-Part Strategy & Human Approval (Gemini invalid key falls back gracefully without crashing!)
        strat_res = client.post(
            "/api/v1/intelligence/strategy",
            headers=hdr,
            json={
                "brand_id": b1["id"],
                "horizon": "quarterly",
                "objective": "lead_generation",
                "platforms": ["instagram", "linkedin"],
                "sync_to_plan": True,
            },
        )
        assert strat_res.status_code == 201, strat_res.text
        strat = strat_res.json()
        spec = strat["strategy_spec"]
        for key in (
            "marketing_objective",
            "target_audience",
            "content_pillars",
            "campaign_concepts",
            "recommended_platforms",
            "content_frequency",
            "creative_direction",
            "suggested_kpis",
            "expected_outcomes",
            "measurement_plan",
        ):
            assert key in spec
        assert spec["expected_outcomes"]["non_guaranteed"] is True
        assert b2["name"] not in str(strat)  # Strict brand isolation

        app_strat = client.post(f"/api/v1/intelligence/strategies/{strat['id']}/approve", headers=hdr)
        assert app_strat.status_code == 200 and app_strat.json()["status"] == "approved"

        # 3. Phase 3 — AI Content Planner (Generate, Edit, Approve)
        plan_res = client.post(
            "/api/v1/intelligence/plans/generate",
            headers=hdr,
            json={"brand_id": b1["id"], "strategy_id": strat["id"], "horizon": "weekly", "platforms": ["instagram", "linkedin"]},
        )
        assert plan_res.status_code == 201
        plan = plan_res.json()
        assert len(plan["slots"]) == 5
        edited_slots = plan["slots"]
        edited_slots[0]["topic"] = "Verified Monsoon Moisture Check"
        upd_plan = client.patch(f"/api/v1/intelligence/plans/{plan['id']}", headers=hdr, json={"slots": edited_slots})
        assert upd_plan.status_code == 200 and upd_plan.json()["slots"][0]["topic"] == "Verified Monsoon Moisture Check"
        app_plan = client.post(f"/api/v1/intelligence/plans/{plan['id']}/approve", headers=hdr)
        assert app_plan.status_code == 200 and app_plan.json()["status"] == "approved"

        # 4. Phase 5 — Creative Intelligence Spec & Guideline Verification
        brief = client.post(
            "/api/v1/intelligence/brief",
            headers=hdr,
            json={"brand_id": b1["id"], "format_type": "carousel", "topic": "Microbiome Soil Sampling", "save_as_draft": True},
        ).json()
        assert brief["creative_spec"]["image_generation_prompt"]
        assert brief["creative_spec"]["guideline_evaluation"]["restrictions_respected"] is True

        # 5. Phase 6 & 11 — Quality Scoring (11 extended dimensions) & Threshold Gate + Level 1-4 Controls
        pol = client.put(
            f"/api/v1/intelligence/automation/{b1['id']}",
            headers=hdr,
            json={"automation_level": 2, "min_quality_score": 85, "daily_post_cap": 3},
        )
        assert pol.status_code == 200

        # Weak draft below min_quality_score=85 must be blocked from submit-review!
        weak = client.post("/api/v1/content", headers=hdr, json={"brand_id": b1["id"], "caption": "Short", "content_type": "text"}).json()
        sc_weak = client.post("/api/v1/intelligence/score", headers=hdr, json={"content_id": weak["id"]}).json()
        assert len(sc_weak["extended_dimensions"]) == 11
        assert "score_disclaimer" in sc_weak
        sub_blocked = client.post(f"/api/v1/content/{weak['id']}/submit-review", headers=hdr)
        assert sub_blocked.status_code == 422

        # Level 2 brand must forbid /automation/run
        run_l2 = client.post("/api/v1/intelligence/automation/run", headers=hdr, json={"brand_id": b1["id"], "account_ids": ["acc_missing"]})
        assert run_l2.status_code == 403

        # 6. Phase 7 — Competitor & Market Intelligence
        cmp_res = client.post(
            "/api/v1/intelligence/competitors",
            headers=hdr,
            json={
                "brand_id": b1["id"],
                "competitor_name": "AgriSense Co",
                "platform": "instagram",
                "handle": "@agrisense",
                "posting_frequency_per_week": 4.0,
                "content_themes": ["Foliar Spray Guides", "Microbiome Health"],
                "trending_hashtags": ["#SoilHealth", "#OrchardCare"],
            },
        )
        assert cmp_res.status_code == 201
        cmp_intel = client.get("/api/v1/intelligence/competitors", params={"brand_id": b1["id"]}).json()
        assert any(o["topic"] == "Foliar Spray Guides" for o in cmp_intel["content_opportunities"])

        # 7. Phase 8 & 9 — Performance Ingestion -> Self-Improving Feedback Recommendations
        with app.state.db.session(system_worker=True) as db:
            uid = app.state.db.session
            _ = uid
            from app.models.entities import User
            admin = db.query(User).first()
            acc = InstagramAccount(
                user_id=admin.id,
                brand_id=b1["id"],
                platform="linkedin",
                ig_user_id="li_prakriti_1",
                username="prakriti@soil.org",
                display_name="Prakriti LinkedIn",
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
            for idx, (cid_ref, reach_val) in enumerate([(brief["content_id"], 3200), (weak["id"], 900)]):
                job = PublishJob(
                    user_id=admin.id,
                    brand_id=b1["id"],
                    platform="linkedin",
                    instagram_account_id=acc_id,
                    content_id=cid_ref,
                    idempotency_key=f"m03_{idx}",
                    scheduled_at=datetime.now(timezone.utc) - timedelta(days=2 - idx),
                    status="PUBLISHED",
                    remote_media_id=f"urn:li:share:{100 + idx}",
                    published_at=datetime.now(timezone.utc) - timedelta(days=2 - idx),
                )
                db.add(job)
                db.add(
                    InsightsSnapshot(
                        user_id=admin.id,
                        instagram_account_id=acc_id,
                        brand_id=b1["id"],
                        platform="linkedin",
                        content_id=cid_ref,
                        remote_media_id=f"urn:li:share:{100 + idx}",
                        scope="media",
                        metric_date=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                        metrics_json={"reach": reach_val, "views": reach_val + 400, "likes": 40, "total_interactions": 55},
                        metric_statuses_json={"reach": "ok"},
                    )
                )

        recs_res = client.post("/api/v1/intelligence/recommendations/generate", headers=hdr, params={"brand_id": b1["id"]})
        assert recs_res.status_code == 201
        recs = recs_res.json()
        assert len(recs) >= 1 and recs[0]["confidence_level"] == "low"
        applied = client.post(f"/api/v1/intelligence/recommendations/{recs[0]['id']}/action", headers=hdr, json={"action": "apply"})
        assert applied.status_code == 200 and applied.json()["status"] == "applied"

        # Upgrade brand to Level 3 Approved Automation -> approves good post -> automation schedules ONLY approved post
        client.put(f"/api/v1/intelligence/automation/{b1['id']}", headers=hdr, json={"automation_level": 3, "min_quality_score": 50, "daily_post_cap": 2})
        # Create & approve an eligible text post for LinkedIn (below cap, passes quality >= 50)
        good_post = client.post(
            "/api/v1/content",
            headers=hdr,
            json={
                "brand_id": b1["id"],
                "content_type": "text",
                "caption": "How orchard farmers check soil microbiome moisture before monsoon. Save this checklist and share your question below!",
            },
        ).json()
        assert client.post("/api/v1/intelligence/score", headers=hdr, json={"content_id": good_post["id"]}).status_code == 200
        assert client.post(f"/api/v1/content/{good_post['id']}/approve", headers=hdr).status_code == 200

        auto_run = client.post("/api/v1/intelligence/automation/run", headers=hdr, json={"brand_id": b1["id"], "account_ids": [acc_id]})
        assert auto_run.status_code == 200, auto_run.text
        assert auto_run.json()["scheduled_count"] == 1

        # 8. Phase 10 & 12 — Centralized AI Assistant & Intelligence Dashboard
        a1 = client.post(
            "/api/v1/intelligence/assistant",
            headers=hdr,
            json={"brand_id": b1["id"], "prompt": "Analyze previous month performance and identify underperforming content"},
        )
        assert a1.status_code == 200 and a1.json()["detected_intent"] == "analyze_performance"
        assert a1.json()["estimated_tokens"] > 0

        a2 = client.post(
            "/api/v1/intelligence/assistant",
            headers=hdr,
            json={"prompt": "Compare brand performance across workspace"},
        )
        assert a2.status_code == 200 and len(a2.json()["payload"]["brand_comparisons"]) == 2

        dash = client.get("/api/v1/intelligence/dashboard", params={"brand_id": b1["id"]})
        assert dash.status_code == 200
        djson = dash.json()
        assert djson["brand_summary"]["automation_level"] == 3
        assert len(djson["recommended_next_actions"]) >= 0
