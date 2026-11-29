"""Comprehensive automated tests for YUJ STUDIO AI Marketing Intelligence Engine."""
from __future__ import annotations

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
from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from PIL import Image

from app.config.settings import Config
from app.main import create_app
from app.models.entities import InsightsSnapshot, InstagramAccount, PublishJob


def _jpeg_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (1080, 1350), color=(35, 95, 78)).save(buf, format="JPEG")
    return buf.getvalue()


def _build_app(tmp_path: Path, **overrides):
    cfg = Config(
        env_mode="development",
        database_url=overrides.get("database_url", f"sqlite:///{(tmp_path / 'intel.db').as_posix()}"),
        console_password="strong-operator-pass-1234",
        session_secret="test-session-secret-with-at-least-32-chars",
        token_encryption_keys=Fernet.generate_key().decode(),
        console_origin="http://testserver",
        cookie_secure=False,
        allow_http_upstream=True,
        gemini_api_key=overrides.get("gemini_api_key", ""),
        max_image_bytes=2 * 1024 * 1024,
        max_video_bytes=4 * 1024 * 1024,
    )
    return create_app(cfg)


def _register(client: TestClient, email: str) -> str:
    res = client.post(
        "/api/auth/register",
        json={"email": email, "password": "StrongPassword123!", "full_name": email.split("@")[0]},
        headers={"Origin": "http://testserver"},
    )
    assert res.status_code == 201, res.text
    return res.json()["csrf"]


def test_brand_profiles_strict_isolation_and_tenant_security(tmp_path: Path):
    app = _build_app(tmp_path)
    with TestClient(app) as client_a, TestClient(app) as client_b:
        csrf_a = _register(client_a, "alpha_owner@yuj.test")
        csrf_b = _register(client_b, "beta_intruder@yuj.test")

        # Tenant B creates a media asset to verify cross-tenant logo_asset_id rejection
        up_b = client_b.post(
            "/api/v1/media/upload",
            files={"file": ("b.jpg", _jpeg_bytes(), "image/jpeg")},
            headers={"X-CSRF-Token": csrf_b},
        ).json()

        # Tenant A creates two distinct brands with non-overlapping profiles
        brand_solar = client_a.post(
            "/api/v1/brands",
            json={
                "name": "Helios Rooftop Solar",
                "description": "Commercial rooftop PV engineering.",
                "profile": {
                    "identity_summary": "Engineering-led solar microgrid specialist",
                    "target_audience": "Factory facility managers in Gujarat",
                    "industry": "Clean Energy Engineering",
                    "brand_voice": "Technical, grounded, transparent",
                    "tone_guidelines": "Cite payback realism without hype.",
                    "content_pillars": ["Rooftop Load Audits", "Monsoon Panel Resilience"],
                    "products_services": ["Helios 50kW Commercial Array"],
                    "competitors": ["OpaqueEPC Corp"],
                    "visual_identity": "High-contrast industrial rooftops in morning light",
                    "brand_colors": ["#0F4C5C", "#E36414"],
                    "content_restrictions": "free electricity forever, miracle panel",
                    "preferred_language": "hi",
                },
            },
            headers={"X-CSRF-Token": csrf_a},
        )
        assert brand_solar.status_code == 201, brand_solar.text
        solar_id = brand_solar.json()["id"]

        brand_tea = client_a.post(
            "/api/v1/brands",
            json={
                "name": "Nilgiri Peak Tea",
                "description": "Small-batch single-estate loose leaf teas.",
                "profile": {
                    "identity_summary": "Artisanal tea estates prioritizing single-origin harvest notes",
                    "target_audience": "Morning tea ritualists and specialty grocers",
                    "industry": "Specialty Beverages",
                    "brand_voice": "Sensory, calm, literary",
                    "content_pillars": ["First Flush Brewing", "Estate Soil Care"],
                    "products_services": ["Nilgiri Frost Oolong Reserve"],
                    "competitors": ["MassMarketTeaBagCo"],
                    "brand_colors": ["#2D4739", "#D4A373"],
                    "preferred_language": "en",
                },
            },
            headers={"X-CSRF-Token": csrf_a},
        ).json()

        # Tenant A cannot attach Tenant B's media asset as brand logo (404 IDOR guard)
        idor_logo = client_a.put(
            f"/api/v1/brands/{solar_id}/profile",
            json={"logo_asset_id": up_b["id"], "industry": "Solar"},
            headers={"X-CSRF-Token": csrf_a},
        )
        assert idor_logo.status_code == 404

        # Tenant B cannot view or mutate Tenant A's brand profile or generate strategy on it
        assert client_b.get(f"/api/v1/brands/{solar_id}/profile").status_code == 404
        assert (
            client_b.post(
                "/api/v1/intelligence/strategy",
                json={"brand_id": solar_id, "horizon": "weekly"},
                headers={"X-CSRF-Token": csrf_b},
            ).status_code
            == 404
        )
        assert client_b.get(f"/api/v1/intelligence/learning?brand_id={solar_id}").status_code == 404

        # Generating captions/strategy for Helios Solar MUST NEVER leak Nilgiri Tea products/competitors
        strat_res = client_a.post(
            "/api/v1/intelligence/strategy",
            json={"brand_id": solar_id, "horizon": "monthly", "sync_to_plan": True},
            headers={"X-CSRF-Token": csrf_a},
        )
        assert strat_res.status_code == 201, strat_res.text
        strat = strat_res.json()
        assert len(strat["items"]) == 12
        assert strat["editorial_plan_id"] is not None
        serialized_strat = json.dumps(strat)
        assert "Nilgiri" not in serialized_strat
        assert "Oolong" not in serialized_strat
        assert "MassMarketTeaBagCo" not in serialized_strat
        assert brand_tea["id"] != solar_id

        # Every strategy item has an explicit marketing_objective & covers all 5 categories
        cats = {item["category"] for item in strat["items"]}
        assert cats == {"educational", "promotional", "engagement", "brand_awareness", "storytelling"}
        assert all(bool(item["marketing_objective"].strip()) for item in strat["items"])


def test_captions_7_styles_multilingual_creative_briefs_and_gemini_interactions(tmp_path: Path):
    captured_requests: list[httpx.Request] = []

    def gemini_handler(req: httpx.Request) -> httpx.Response:
        captured_requests.append(req)
        body = json.loads(req.content.decode("utf-8"))
        assert body["model"] == "gemini-4-hydrogen"
        assert req.headers.get("Api-Revision") == "2026-05-20"
        assert body["response_format"]["type"] == "text"
        assert body["response_format"]["mime_type"] == "application/json"

        # Distinguish caption request vs creative brief request
        if "variants" in json.dumps(body["response_format"]["schema"]):
            out_json = {
                "variants": [
                    {"style": st, "hook": f"{st} hook for Aurum", "caption": f"[{st}] Authentic Hindi Aurum craft story about {body['input'][:30]}", "cta": "Save this post"}
                    for st in ["professional", "conversational", "storytelling", "educational", "promotional", "emotional", "short_form"]
                ],
                "hashtags": ["#AurumCraft", "#SolarMicrogrid", "#CleanEnergy", "#FieldNotes"],
            }
        else:
            out_json = {
                "concept": "Visual contrast Reel showing rooftop inverter telemetry cleanly",
                "hook": "Why daytime peak shading cuts output more than dust.",
                "visual_direction": "Steady pan across rooftop panels in #0F4C5C & #E36414 color grade",
                "scene_breakdown": [
                    {"step": "0-3s Hook", "visual": "Shadow creeping on array", "audio_or_copy": "Watch what 10% shade does", "on_screen_text": "10% Shade = Big Drop"},
                    {"step": "3-15s Check", "visual": "String layout inspection", "audio_or_copy": "Check bypass zones yearly", "on_screen_text": "Inspect Strings Yearly"},
                ],
                "on_screen_text": ["10% Shade = Big Drop", "Inspect Strings Yearly"],
                "cta": "Comment AUDIT to get the rooftop inspection checklist.",
                "cover_design_guidance": "4:5 centered bold title with high-contrast #E36414 strip",
                "brand_consistency_notes": "Aligned with Aurum voice and restrictions.",
            }
        return httpx.Response(
            200,
            json={
                "id": "v1_interaction_test",
                "status": "completed",
                "steps": [{"type": "model_output", "content": [{"type": "text", "text": json.dumps(out_json)}]}],
            },
        )

    app = _build_app(tmp_path, gemini_api_key="test-gemini-secret-key")
    app.state.intelligence.transport = httpx.MockTransport(gemini_handler)

    with TestClient(app) as client:
        csrf = _register(client, "creative_pro@yuj.test")
        brand = client.post(
            "/api/v1/brands",
            json={"name": "Aurum Studio", "profile": {"industry": "Design", "content_pillars": ["Spatial Light"], "preferred_language": "hi", "content_restrictions": "magic trick"}},
            headers={"X-CSRF-Token": csrf},
        ).json()

        # 1. Gemini Interactions API v1beta call with all 7 caption styles + multilingual
        cap_res = client.post(
            "/api/v1/intelligence/captions",
            json={"brand_id": brand["id"], "topic": "Daylight in small apartments", "content_type": "carousel", "language": "es"},
            headers={"X-CSRF-Token": csrf},
        )
        assert cap_res.status_code == 200, cap_res.text
        cap_data = cap_res.json()
        assert cap_data["source"] == "gemini"
        assert len(cap_data["variants"]) == 7
        assert {v["style"] for v in cap_data["variants"]} == {
            "professional", "conversational", "storytelling", "educational", "promotional", "emotional", "short_form"
        }
        assert 3 <= len(cap_data["hashtags"]) <= 7
        assert len(captured_requests) == 1

        # 2. Creative briefs across ALL 4 Instagram formats (with offline fallback too)
        app.state.intelligence.transport = None
        app.state.intelligence.config = Config(**{**app.state.config.__dict__, "gemini_api_key": ""})
        for fmt in ("reel", "image", "carousel", "story"):
            brief_res = client.post(
                "/api/v1/intelligence/brief",
                json={
                    "brand_id": brand["id"],
                    "format_type": fmt,
                    "topic": f"Natural timber acoustics ({fmt})",
                    "caption_style": "storytelling",
                    "language": "hi",
                    "save_as_draft": fmt == "reel",
                },
                headers={"X-CSRF-Token": csrf},
            )
            assert brief_res.status_code == 201, brief_res.text
            b = brief_res.json()
            for req_field in ("concept", "hook", "visual_direction", "scene_breakdown", "on_screen_text", "caption", "cta", "cover_design_guidance"):
                assert b.get(req_field), f"Missing {req_field} for format {fmt}"
            if fmt == "reel":
                assert b["content_id"] is not None

        # Saved brief must enter DRAFT state and NEVER auto-approve
        drafts = client.get("/api/v1/content").json()
        assert len(drafts) == 1
        assert drafts[0]["status"] == "DRAFT"
        assert drafts[0]["approved_version"] is None
        assert drafts[0]["creative_brief"] is not None


def test_quality_scoring_version_invalidation_and_noncausal_learning_system(tmp_path: Path):
    app = _build_app(tmp_path)
    with TestClient(app) as client:
        csrf = _register(client, "quality@yuj.test")
        me = client.get("/api/auth/me").json()

        brand = client.post(
            "/api/v1/brands",
            json={
                "name": "Prana Foods",
                "profile": {
                    "target_audience": "Home cooks looking for cold-pressed oils",
                    "industry": "Cold-Pressed Pantry Goods",
                    "brand_voice": "Honest, culinary, direct",
                    "content_pillars": ["Smoke Point Science", "Single Farm Sourcing"],
                    "products_services": ["Cold-Pressed Mustard Oil"],
                    "content_restrictions": "miracle cure, 100% fat loss",
                    "preferred_language": "en",
                },
            },
            headers={"X-CSRF-Token": csrf},
        ).json()

        # Upload real asset
        up = client.post(
            "/api/v1/media/upload",
            files={"file": ("oil.jpg", _jpeg_bytes(), "image/jpeg")},
            headers={"X-CSRF-Token": csrf},
        ).json()

        # Draft with banned restriction + cliché + unverified guarantee + excessive hashtags
        bad_draft = client.post(
            "/api/v1/content",
            json={
                "brand_id": brand["id"],
                "content_type": "image",
                "media_asset_id": up["id"],
                "caption": "In today's fast-paced world, our oil is 100% guaranteed as a miracle cure!",
                "hashtags": [f"#tag{i}" for i in range(12)],
            },
            headers={"X-CSRF-Token": csrf},
        ).json()

        bad_score = client.post(
            "/api/v1/intelligence/score",
            json={"content_id": bad_draft["id"]},
            headers={"X-CSRF-Token": csrf},
        ).json()
        assert bad_score["readiness_level"] == "blocked"
        assert "miracle cure" in bad_score["restrictions_triggered"]
        assert bad_score["auto_approved"] is False
        assert bad_score["human_approval_required"] is True
        assert set(bad_score["dimensions"].keys()) == {
            "brand_consistency",
            "audience_relevance",
            "clarity",
            "originality",
            "visual_quality",
            "cta_quality",
            "platform_compatibility",
            "factual_accuracy",
        }
        assert len(bad_score["suggestions"]) >= 3
        # Must remain DRAFT (never auto-approved)
        assert client.get(f"/api/v1/content/{bad_draft['id']}").json()["status"] == "DRAFT"

        # Clean brief-backed draft -> edit invalidates approval and creates v2
        brief_draft = client.post(
            "/api/v1/intelligence/brief",
            json={
                "brand_id": brand["id"],
                "format_type": "image",
                "topic": "Mustard oil smoking point for tempering",
                "media_asset_id": up["id"],
                "save_as_draft": True,
            },
            headers={"X-CSRF-Token": csrf},
        ).json()
        cid = brief_draft["content_id"]

        good_score = client.post(
            "/api/v1/intelligence/score",
            json={"content_id": cid},
            headers={"X-CSRF-Token": csrf},
        ).json()
        assert good_score["overall_score"] >= 75
        assert good_score["auto_approved"] is False

        # Approve v1, then edit creative brief -> approval MUST reset to DRAFT v2
        assert client.post(f"/api/v1/content/{cid}/approve", headers={"X-CSRF-Token": csrf}).status_code == 200
        patched = client.patch(
            f"/api/v1/content/{cid}",
            json={"caption": "Updated tempering guide for home cooks — save this chart!", "creative_brief": {**brief_draft, "cta": "Save chart"}},
            headers={"X-CSRF-Token": csrf},
        ).json()
        assert patched["current_version"] == 2
        assert patched["status"] == "DRAFT"
        assert patched["approved_version"] is None

        versions_data = client.get(f"/api/v1/content/{cid}/versions").json()
        assert len(versions_data["versions"]) == 2
        assert len(versions_data["quality_scores"]) >= 1

        # Seed insights + repetitive caption pairs -> verify non-causal Learning System
        with app.state.db.session(me["user_id"]) as db:
            acc = InstagramAccount(
                user_id=me["user_id"],
                brand_id=brand["id"],
                ig_user_id="17841400777",
                username="pranafoods",
                account_type="Business",
                eligible=True,
                status="connected",
            )
            db.add(acc)
            db.flush()
            job = PublishJob(
                user_id=me["user_id"],
                brand_id=brand["id"],
                instagram_account_id=acc.id,
                content_id=cid,
                approved_content_version=1,
                idempotency_key="learn-job-1",
                scheduled_at=datetime.now(timezone.utc) - timedelta(days=2),
                published_at=datetime.now(timezone.utc) - timedelta(days=2),
                status="PUBLISHED",
                remote_media_id="IG_POST_LEARN_1",
            )
            db.add(job)
            db.add(
                InsightsSnapshot(
                    user_id=me["user_id"],
                    instagram_account_id=acc.id,
                    content_id=cid,
                    remote_media_id="IG_POST_LEARN_1",
                    scope="media",
                    metric_date="2026-11-27",
                    metrics_json={"reach": 2400, "views": 3100, "likes": 180, "comments": 24, "saved": 65, "shares": 19, "total_interactions": 288},
                )
            )
            db.flush()

        # Add repetitive topic draft on same brand
        client.post(
            "/api/v1/content",
            json={"brand_id": brand["id"], "content_type": "image", "caption": "Updated tempering guide for home cooks — save this chart!"},
            headers={"X-CSRF-Token": csrf},
        )

        learn_res = client.get(f"/api/v1/intelligence/learning?brand_id={brand['id']}")
        assert learn_res.status_code == 200
        learn = learn_res.json()
        assert learn["brand_id"] == brand["id"]
        assert "causal" in learn["causal_disclaimer"].lower()
        assert len(learn["top_themes"]) >= 1
        assert len(learn["best_formats"]) >= 1
        assert len(learn["repetitive_topics"]) >= 1


def test_alembic_0002_migration_creates_intelligence_tables(tmp_path: Path, monkeypatch):
    migrated_db = tmp_path / "alembic_intel.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{migrated_db.as_posix()}")
    alembic_cfg = AlembicConfig(str(_BACKEND / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(_BACKEND / "alembic"))
    alembic_command.upgrade(alembic_cfg, "head")

    import sqlite3
    conn = sqlite3.connect(str(migrated_db))
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    conn.close()
    assert {"brand_profiles", "marketing_strategies", "creative_briefs", "content_quality_scores"}.issubset(tables)
