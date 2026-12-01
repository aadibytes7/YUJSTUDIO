"""Brand-aware AI Marketing Intelligence Engine for YUJ STUDIO.

Provides:
1. Strict per-brand isolated profile grounding (never mixing brand context).
2. Monthly & weekly AI content strategies with explicit marketing objectives & category balance.
3. Multi-style, multi-language, non-repetitive caption & focused hashtag generation.
4. Format-specific Creative Intelligence briefs (Reels, Single Image, Carousel, Stories).
5. 8-dimension pre-approval Content Quality Scoring (advisory only; never auto-approves).
6. Honest historical Learning System feeding observed non-causal patterns back into strategy.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from typing import Any

import httpx
from fastapi import HTTPException

from app.config.settings import Config
from app.db.session import DatabaseManager
from app.models.entities import (
    AuditLog,
    Brand,
    BrandProfile,
    Campaign,
    ContentItem,
    ContentQualityScore,
    CreativeBrief,
    EditorialPlan,
    InsightsSnapshot,
    MarketingStrategy,
    MediaAsset,
    PublishJob,
)
from app.repositories.base import assert_owned_fk, get_owned, list_owned, resolve_owned_brand_id
from app.services.approval_service import ApprovalService
from app.services.social_platforms import PLATFORM_SPECS

GEMINI_INTERACTIONS_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
GEMINI_MODEL = "gemini-4-hydrogen"

CAPTION_STYLES = (
    "professional",
    "conversational",
    "storytelling",
    "educational",
    "promotional",
    "emotional",
    "short_form",
)

STRATEGY_CATEGORIES = (
    "educational",
    "promotional",
    "engagement",
    "brand_awareness",
    "storytelling",
)

GENERIC_CLICHES = (
    "in today's fast-paced world",
    "unlock your potential",
    "elevate your game",
    "delve into",
    "game-changer",
    "revolutionize your",
    "take it to the next level",
    "tapestry of",
    "in an ever-evolving",
)

UNVERIFIED_SUPERLATIVES = (
    "100% guaranteed",
    "scientifically proven",
    "clinically proven",
    "best in the world",
    "miracle cure",
    "never fails",
    "always works",
    "guaranteed results",
)

CAUSAL_DISCLAIMER = (
    "Observed insights reflect descriptive historical correlations across available samples "
    "and do not establish causal proof."
)

LANGUAGE_PACKS: dict[str, dict[str, str]] = {
    "en": {
        "label": "English",
        "cta_save": "Save this breakdown for your next session and share what stood out in the comments.",
        "cta_reply": "Which part resonates most with your day-to-day routine? Reply below.",
        "cta_action": "Explore our latest work via the link in bio or send us a DM to get started.",
        "hook_prefix": "Quick question:",
        "story_lead": "Here is what happened when we stepped back and looked closely:",
    },
    "hi": {
        "label": "Hindi",
        "cta_save": "इसे सेव करें और नीचे कमेंट में अपना अनुभव साझा करें।",
        "cta_reply": "आपके लिए इसमें से सबसे उपयोगी बात क्या रही? कमेंट में बताएं।",
        "cta_action": "अधिक जानकारी के लिए बायो लिंक देखें या हमें डायरेक्ट मैसेज करें।",
        "hook_prefix": "ज़रा सोचिए:",
        "story_lead": "जब हमने करीब से समझा कि असल फ़र्क कैसे आता है:",
    },
    "hinglish": {
        "label": "Hinglish",
        "cta_save": "Isse save kar lijiye aur comments mein apna take zaroor share karein.",
        "cta_reply": "Aapki daily routine mein kaun sa point sabse zyada kaam aata hai? Niche likhein.",
        "cta_action": "Details ke liye bio link check karein ya seedha DM bhejein.",
        "hook_prefix": "Ek simple sawaal:",
        "story_lead": "Jab humne real community feedback ke saath is par kaam shuru kiya:",
    },
    "es": {
        "label": "Spanish",
        "cta_save": "Guarda esta publicación y cuéntanos qué te llamó más la atención.",
        "cta_reply": "¿Qué paso aplicarías hoy en tu rutina? Te leemos en los comentarios.",
        "cta_action": "Visita el enlace de la biografía o escríbenos por mensaje directo para conocer más.",
        "hook_prefix": "Pregunta rápida:",
        "story_lead": "Esto es lo que descubrimos al mirar los detalles reales:",
    },
    "fr": {
        "label": "French",
        "cta_save": "Enregistrez ce guide et partagez votre avis en commentaire.",
        "cta_reply": "Quel point vous semble le plus utile aujourd'hui ? Dites-le-nous ci-dessous.",
        "cta_action": "Découvrez les détails via le lien en bio ou envoyez-nous un message.",
        "hook_prefix": "Question directe :",
        "story_lead": "Voici ce que nous avons observé sur le terrain :",
    },
    "de": {
        "label": "German",
        "cta_save": "Beitrag speichern und eigene Erfahrungen in den Kommentaren teilen.",
        "cta_reply": "Welcher Punkt passt am besten zu eurem Alltag? Schreibt es uns unten.",
        "cta_action": "Mehr Details findet ihr über den Link in der Bio oder per Direktnachricht.",
        "hook_prefix": "Kurze Frage:",
        "story_lead": "Das hat sich in der Praxis deutlich gezeigt:",
    },
}

STOPWORDS = {
    "with", "from", "that", "this", "your", "into", "about", "what", "when", "where",
    "which", "their", "there", "these", "those", "will", "have", "been", "were",
    "they", "them", "just", "more", "most", "some", "than", "then", "also", "very",
    "using", "make", "made", "each", "only", "both", "such", "how", "why", "and",
    "the", "for", "are", "you", "our", "out", "can", "all", "not", "but", "use",
}


def _tokens(text: str) -> set[str]:
    words = re.findall(r"[a-zA-Z0-9\u0900-\u097f]{3,}", (text or "").lower())
    return {w for w in words if w not in STOPWORDS}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    union = len(a | b)
    return len(a & b) / union if union else 0.0


def _strip_cliches(text: str) -> str:
    cleaned = text
    for phrase in GENERIC_CLICHES:
        cleaned = re.sub(re.escape(phrase), "", cleaned, flags=re.IGNORECASE)
    return re.sub(r"\s{2,}", " ", cleaned).strip(" ,.-")


def _extract_restrictions(raw: str) -> list[str]:
    if not raw:
        return []
    parts = [p.strip() for p in re.split(r"[\n,;]+", raw) if p.strip()]
    terms: list[str] = []
    for p in parts:
        cleaned = re.sub(r"^(?:avoid|no|never|do not use|ban(?:ned)?|prohibit(?:ed)?:?\s*)", "", p, flags=re.IGNORECASE).strip()
        if len(cleaned) >= 3:
            terms.append(cleaned)
    return terms[:20]


def _find_restriction_hits(text: str, restrictions_raw: str) -> list[str]:
    lowered = (text or "").lower()
    hits: list[str] = []
    for term in _extract_restrictions(restrictions_raw):
        if term.lower() in lowered:
            hits.append(term)
    return hits


def _build_hashtags(brand_ctx: dict, topic: str, style: str, extra: list[str] | None = None, limit: int = 6) -> list[str]:
    candidates: list[str] = []
    if extra:
        candidates.extend(extra)

    brand_tag = "#" + ("".join(ch for ch in brand_ctx["name"].title() if ch.isalnum()) or "YujBrand")
    candidates.append(brand_tag)

    for source_list in (brand_ctx.get("content_pillars") or [], brand_ctx.get("products_services") or []):
        for item in source_list[:3]:
            slug_tag = "#" + "".join(w.capitalize() for w in re.findall(r"[a-zA-Z0-9]+", item)[:3])
            if len(slug_tag) > 2:
                candidates.append(slug_tag)

    if brand_ctx.get("industry"):
        ind_tag = "#" + "".join(w.capitalize() for w in re.findall(r"[a-zA-Z0-9]+", brand_ctx["industry"])[:2])
        if len(ind_tag) > 2:
            candidates.append(ind_tag)

    for w in re.findall(r"[a-zA-Z0-9]+", topic or ""):
        if len(w) >= 4 and w.lower() not in STOPWORDS:
            candidates.append("#" + w.capitalize())
            if len(candidates) >= limit + 4:
                break

    if style == "educational":
        candidates.append("#PracticalInsights")
    elif style == "storytelling":
        candidates.append("#BehindTheCraft")

    restricted_terms = {r.lower() for r in _extract_restrictions(brand_ctx.get("content_restrictions", ""))}
    seen: set[str] = set()
    final_tags: list[str] = []
    for raw in candidates:
        t = raw if str(raw).startswith("#") else f"#{raw}"
        norm = "#" + re.sub(r"[^a-zA-Z0-9_]", "", t.lstrip("#"))
        if len(norm) <= 2:
            continue
        low = norm.lower()
        if any(r in low for r in restricted_terms):
            continue
        if low not in seen:
            seen.add(low)
            final_tags.append(norm)
        if len(final_tags) >= max(3, min(limit, 8)):
            break
    return final_tags


class MarketingIntelligenceService:
    """Brand-isolated marketing strategy, caption, brief, quality-score & learning service."""

    def __init__(
        self,
        config: Config,
        db: DatabaseManager,
        approvals: ApprovalService | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.config = config
        self.db = db
        self.approvals = approvals or ApprovalService(db)
        self.transport = transport

    def _load_isolated_brand_context(
        self, db, user_id: str, brand_id_or_slug: str, workspace_id: str | None = None
    ) -> dict[str, Any]:
        resolved = resolve_owned_brand_id(db, user_id, brand_id_or_slug, workspace_id=workspace_id)
        brand = get_owned(db, Brand, resolved, user_id, workspace_id=workspace_id) if resolved else None
        if not brand:
            raise HTTPException(404, "Brand not found")

        profile = (
            db.query(BrandProfile)
            .filter(BrandProfile.brand_id == brand.id)
            .first()
        )
        content_filters = [ContentItem.brand_id == brand.id]
        if workspace_id:
            content_filters.append(ContentItem.workspace_id == workspace_id)
        else:
            content_filters.append(ContentItem.user_id == user_id)
        recent_content = (
            db.query(ContentItem)
            .filter(*content_filters)
            .order_by(ContentItem.created_at.desc())
            .limit(20)
            .all()
        )
        recent_captions = [c.caption for c in recent_content if c.caption]

        pillars = list(profile.content_pillars_json or []) if profile else []
        if not pillars and profile and profile.industry:
            pillars = [f"{profile.industry} Fundamentals", f"{brand.name} Craft & Process", "Community Questions"]
        elif not pillars:
            pillars = [f"{brand.name} Stories", "Audience Education", "Behind the Scenes"]

        products = list(profile.products_services_json or []) if profile else []
        return {
            "id": brand.id,
            "slug": brand.slug,
            "name": brand.name,
            "description": brand.description or "",
            "approval_required": bool(brand.approval_required),
            "timezone": brand.timezone or "Asia/Kolkata",
            "identity_summary": (profile.identity_summary if profile else "") or brand.description or brand.name,
            "target_audience": (profile.target_audience if profile else "") or "Instagram community followers",
            "industry": (profile.industry if profile else "") or "General",
            "brand_voice": (profile.brand_voice if profile else "") or "Clear, trustworthy, grounded",
            "tone_guidelines": (profile.tone_guidelines if profile else "") or "Avoid hype; stay specific and human.",
            "content_pillars": pillars,
            "products_services": products,
            "competitors": list(profile.competitors_json or []) if profile else [],
            "visual_identity": (profile.visual_identity if profile else "") or "Clean editorial framing with readable contrast",
            "brand_colors": list(profile.brand_colors_json or []) if profile else ["#F28C45", "#171A20"],
            "logo_url": profile.logo_url if profile else None,
            "logo_asset_id": profile.logo_asset_id if profile else None,
            "content_restrictions": (profile.content_restrictions if profile else "") or "",
            "preferred_language": (profile.preferred_language if profile else "") or "en",
            "unique_selling_propositions": list(profile.unique_selling_propositions_json or []) if profile else [],
            "brand_guidelines": (profile.brand_guidelines if profile else "") or "",
            "positioning": (profile.positioning if profile else "") or "",
            "customer_personas": list(profile.customer_personas_json or []) if profile else [],
            "marketing_objectives": list(profile.marketing_objectives_json or []) if profile else [],
            "geographic_market": (profile.geographic_market if profile else "") or "",
            "content_preferences": dict(profile.content_preferences_json or {}) if profile else {},
            "automation_level": int(profile.automation_level) if (profile and profile.automation_level is not None) else 2,
            "automation_policy": dict(profile.automation_policy_json or {}) if profile else {},
            "recent_captions": recent_captions,
            "profile_configured": bool(profile),
        }

    def _minimal_unregistered_brand_context(self, brand_label: str) -> dict[str, Any]:
        name = (brand_label or "Brand").strip() or "Brand"
        return {
            "id": None,
            "slug": re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "brand",
            "name": name,
            "description": "",
            "approval_required": True,
            "timezone": "Asia/Kolkata",
            "identity_summary": name,
            "target_audience": "Instagram community followers",
            "industry": "Digital Marketing",
            "brand_voice": "Clear, authentic, grounded",
            "tone_guidelines": "Avoid generic fluff.",
            "content_pillars": [f"{name} Insights", "Practical Guides", "Community Stories"],
            "products_services": [],
            "competitors": [],
            "visual_identity": "Clean editorial framing",
            "brand_colors": ["#F28C45", "#171A20"],
            "logo_url": None,
            "logo_asset_id": None,
            "content_restrictions": "",
            "preferred_language": "en",
            "unique_selling_propositions": [],
            "brand_guidelines": "",
            "positioning": "",
            "customer_personas": [],
            "marketing_objectives": [],
            "geographic_market": "",
            "content_preferences": {},
            "automation_level": 2,
            "automation_policy": {},
            "recent_captions": [],
            "profile_configured": False,
        }

    @staticmethod
    def _brand_system_prompt(brand_ctx: dict[str, Any], *, objective: str = "") -> str:
        return (
            "You are the YUJ STUDIO Marketing Intelligence Engine. "
            f"Operate EXCLUSIVELY for brand '{brand_ctx['name']}' (slug: {brand_ctx['slug']}). "
            "Never blend identities, competitors, products, or voice from any other brand.\n"
            f"- Identity: {brand_ctx['identity_summary']}\n"
            f"- Positioning: {brand_ctx.get('positioning') or 'N/A'}\n"
            f"- Industry & Geography: {brand_ctx['industry']} | {brand_ctx.get('geographic_market') or 'Global/Regional'}\n"
            f"- Target Audience & Personas: {brand_ctx['target_audience']} | Personas: {', '.join(brand_ctx.get('customer_personas') or []) or 'General'}\n"
            f"- Brand Voice & Guidelines: {brand_ctx['brand_voice']} | {brand_ctx.get('brand_guidelines') or ''}\n"
            f"- Tone Guidelines: {brand_ctx['tone_guidelines']}\n"
            f"- Content Pillars: {', '.join(brand_ctx['content_pillars'])}\n"
            f"- Products/Services: {', '.join(brand_ctx['products_services']) or 'N/A'}\n"
            f"- USPs: {', '.join(brand_ctx.get('unique_selling_propositions') or []) or 'N/A'}\n"
            f"- Competitors (differentiation context only, do not disparage): {', '.join(brand_ctx['competitors']) or 'N/A'}\n"
            f"- Visual Identity & Colors: {brand_ctx['visual_identity']} | Colors: {', '.join(brand_ctx['brand_colors'])}\n"
            f"- Preferred Language: {brand_ctx['preferred_language']}\n"
            f"- Content Restrictions (STRICTLY AVOID): {brand_ctx['content_restrictions'] or 'None specified'}\n"
            f"- Campaign Objective: {objective or 'Brand awareness & sustainable trust'}\n"
            "Rules: Never output generic AI clichés, never stuff more than 7 hashtags, "
            "never fabricate verified claims or statistics, and maintain human-review readiness."
        )

    async def _call_gemini_structured(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        schema: dict[str, Any],
    ) -> dict[str, Any] | None:
        if not self.config.gemini_api_key:
            return None

        payload = {
            "model": GEMINI_MODEL,
            "system_instruction": system_instruction,
            "input": user_prompt,
            "response_format": {
                "type": "text",
                "mime_type": "application/json",
                "schema": schema,
            },
        }
        headers = {
            "x-goog-api-key": self.config.gemini_api_key,
            "Content-Type": "application/json",
            "Api-Revision": "2026-05-20",
        }
        try:
            async with httpx.AsyncClient(
                timeout=25.0, transport=self.transport, follow_redirects=False
            ) as client:
                resp = await client.post(GEMINI_INTERACTIONS_URL, headers=headers, json=payload)
            if resp.status_code != 200:
                return None
            data = resp.json()
            text_out = data.get("output_text")
            if not text_out and isinstance(data.get("steps"), list):
                chunks: list[str] = []
                for step in data["steps"]:
                    if step.get("type") == "model_output":
                        for part in step.get("content") or []:
                            if part.get("type") == "text" and part.get("text"):
                                chunks.append(part["text"])
                text_out = "\n".join(chunks)
            if not text_out and isinstance(data.get("outputs"), list) and data["outputs"]:
                text_out = data["outputs"][-1].get("text")
            if not text_out:
                return None
            cleaned = (
                text_out.strip()
                .removeprefix("```json")
                .removeprefix("```")
                .removesuffix("```")
                .strip()
            )
            parsed = json.loads(cleaned)
            return parsed if isinstance(parsed, dict) else None
        except Exception:
            return None

    # ------------------------------------------------------------------
    # 6. LEARNING SYSTEM (Non-Causal Performance Intelligence)
    # ------------------------------------------------------------------
    def compute_learning_summary(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        brand_id: str | None = None,
        days: int = 90,
        allowed_brand_ids: tuple[str, ...] | None = None,
        brand_access_mode: str = "all",
    ) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            owned_brand_id: str | None = None
            brand_name = "All Brands (Isolated Per Brand)"
            if brand_id:
                resolved = resolve_owned_brand_id(db, user_id, brand_id, workspace_id=workspace_id)
                b_obj = get_owned(db, Brand, resolved, user_id, workspace_id=workspace_id) if resolved else None
                if not b_obj:
                    raise HTTPException(404, "Brand not found")
                if brand_access_mode == "restricted" and b_obj.id not in (allowed_brand_ids or ()):
                    raise HTTPException(403, "Access denied for this brand")
                owned_brand_id = b_obj.id
                brand_name = b_obj.name

            contents = list_owned(
                db,
                ContentItem,
                user_id,
                workspace_id=workspace_id,
                allowed_brand_ids=allowed_brand_ids,
                brand_access_mode=brand_access_mode,
                limit=250,
            )
            jobs = [
                j
                for j in list_owned(
                    db,
                    PublishJob,
                    user_id,
                    workspace_id=workspace_id,
                    allowed_brand_ids=allowed_brand_ids,
                    brand_access_mode=brand_access_mode,
                    limit=300,
                )
                if j.status == "PUBLISHED"
            ][:250]
            campaigns = list_owned(
                db,
                Campaign,
                user_id,
                workspace_id=workspace_id,
                allowed_brand_ids=allowed_brand_ids,
                brand_access_mode=brand_access_mode,
                limit=100,
            )
            snaps = [
                s
                for s in list_owned(
                    db,
                    InsightsSnapshot,
                    user_id,
                    workspace_id=workspace_id,
                    limit=400,
                )
                if s.scope == "media"
            ]

            if owned_brand_id:
                contents = [c for c in contents if c.brand_id == owned_brand_id]
                jobs = [j for j in jobs if j.brand_id == owned_brand_id]
                campaigns = [c for c in campaigns if c.brand_id == owned_brand_id]

        content_by_id = {c.id: c for c in contents}
        campaign_by_id = {c.id: c for c in campaigns}
        snap_by_media: dict[str, InsightsSnapshot] = {}
        snap_by_content: dict[str, InsightsSnapshot] = {}
        for s in snaps:
            if s.remote_media_id and s.remote_media_id not in snap_by_media:
                snap_by_media[s.remote_media_id] = s
            if s.content_id and s.content_id not in snap_by_content:
                snap_by_content[s.content_id] = s

        theme_buckets: dict[str, dict[str, Any]] = {}
        format_buckets: dict[str, dict[str, Any]] = {}
        campaign_buckets: dict[str, dict[str, Any]] = {}
        hourly_buckets: dict[str, dict[str, Any]] = {}
        observed_posts: list[dict[str, Any]] = []

        for j in jobs:
            c = content_by_id.get(j.content_id)
            if owned_brand_id and c is None and j.brand_id != owned_brand_id:
                continue
            snap = snap_by_media.get(j.remote_media_id or "") or snap_by_content.get(j.content_id)
            metrics = (snap.metrics_json if snap else {}) or {}
            reach = metrics.get("reach")
            views = metrics.get("views")
            likes = metrics.get("likes") or 0
            comments = metrics.get("comments") or 0
            saved = metrics.get("saved") or 0
            shares = metrics.get("shares") or 0
            total_int = metrics.get("total_interactions")
            if total_int is None and any(metrics.get(k) is not None for k in ("likes", "comments", "saved", "shares")):
                total_int = likes + comments + saved + shares

            fmt = (c.content_type if c else "image") or "image"
            meta = (c.intelligence_meta_json if c else {}) or {}
            brief = (c.creative_brief_json if c else {}) or {}
            theme = (
                meta.get("pillar")
                or meta.get("theme")
                or brief.get("content_pillar")
                or meta.get("category")
                or "General Brand Story"
            )
            pub_ts = j.published_at or j.created_at
            observed_posts.append({
                "job_id": j.id,
                "content_id": j.content_id,
                "theme": theme,
                "format": fmt,
                "campaign_id": c.campaign_id if c else None,
                "reach": reach,
                "views": views,
                "total_interactions": total_int,
                "saved": metrics.get("saved"),
                "shares": metrics.get("shares"),
                "published_at": pub_ts.isoformat() if pub_ts else None,
            })

            def _accum(
                bucket: dict,
                key: str,
                reach_val: Any = reach,
                views_val: Any = views,
                eng_val: Any = total_int,
                metrics_val: dict = metrics,
            ) -> None:
                rec = bucket.setdefault(
                    key,
                    {"key": key, "posts": 0, "observed_posts": 0, "reach_sum": 0, "views_sum": 0, "eng_sum": 0, "saves_sum": 0, "shares_sum": 0},
                )
                rec["posts"] += 1
                if reach_val is not None or views_val is not None or eng_val is not None:
                    rec["observed_posts"] += 1
                if isinstance(reach_val, (int, float)):
                    rec["reach_sum"] += reach_val
                if isinstance(views_val, (int, float)):
                    rec["views_sum"] += views_val
                if isinstance(eng_val, (int, float)):
                    rec["eng_sum"] += eng_val
                if isinstance(metrics_val.get("saved"), (int, float)):
                    rec["saves_sum"] += metrics_val["saved"]
                if isinstance(metrics_val.get("shares"), (int, float)):
                    rec["shares_sum"] += metrics_val["shares"]

            _accum(theme_buckets, theme)
            _accum(format_buckets, fmt)
            if c and c.campaign_id:
                _accum(campaign_buckets, c.campaign_id)
            if pub_ts:
                hour_label = f"{pub_ts.strftime('%a')} {pub_ts.hour:02d}:00 UTC"
                _accum(hourly_buckets, hour_label)

        def _finalize_bucket(bucket: dict[str, dict[str, Any]], label_field: str) -> list[dict[str, Any]]:
            rows = []
            for key, d in bucket.items():
                obs = d["observed_posts"]
                avg_reach = round(d["reach_sum"] / obs, 1) if obs else None
                avg_eng = round(d["eng_sum"] / obs, 1) if obs else None
                eng_rate = round((d["eng_sum"] / d["reach_sum"]) * 100, 2) if d["reach_sum"] > 0 else None
                rows.append({
                    label_field: key,
                    "posts": d["posts"],
                    "observed_posts": obs,
                    "avg_reach": avg_reach,
                    "avg_interactions": avg_eng,
                    "observed_engagement_rate_pct": eng_rate,
                    "saves": d["saves_sum"],
                    "shares": d["shares_sum"],
                })
            rows.sort(
                key=lambda r: (
                    r["avg_reach"] if r["avg_reach"] is not None else -1,
                    r["avg_interactions"] if r["avg_interactions"] is not None else -1,
                    r["posts"],
                ),
                reverse=True,
            )
            return rows

        theme_perf = _finalize_bucket(theme_buckets, "theme")
        format_perf = _finalize_bucket(format_buckets, "format")
        pattern_windows = _finalize_bucket(hourly_buckets, "window")[:5]

        campaign_perf = []
        for cid, d in campaign_buckets.items():
            obs = d["observed_posts"]
            camp = campaign_by_id.get(cid)
            campaign_perf.append({
                "campaign_id": cid,
                "campaign_name": camp.name if camp else cid,
                "objective": camp.objective if camp else "awareness",
                "posts": d["posts"],
                "observed_posts": obs,
                "avg_reach": round(d["reach_sum"] / obs, 1) if obs else None,
                "total_interactions": d["eng_sum"],
                "observed_engagement_rate_pct": round((d["eng_sum"] / d["reach_sum"]) * 100, 2) if d["reach_sum"] > 0 else None,
            })

        # Repetitive topic detection across recent content items (strictly within the scoped brand/query)
        repetitive_topics: list[dict[str, Any]] = []
        recent_for_dup = [c for c in contents[:25] if (c.caption or "").strip()]
        seen_pairs: set[tuple[str, str]] = set()
        for i, c1 in enumerate(recent_for_dup):
            t1 = _tokens(c1.caption)
            if len(t1) < 3:
                continue
            for c2 in recent_for_dup[i + 1 :]:
                pair = tuple(sorted((c1.id, c2.id)))
                if pair in seen_pairs:
                    continue
                sim = _jaccard(t1, _tokens(c2.caption))
                if sim >= 0.55:
                    seen_pairs.add(pair)
                    repetitive_topics.append({
                        "content_ids": [c1.id, c2.id],
                        "similarity": round(sim, 2),
                        "snippet": (c1.caption[:90] + "…") if len(c1.caption) > 90 else c1.caption,
                    })

        # Content fatigue detection: over-concentration of single format or pillar, or declining consecutive interactions
        fatigue_signals: list[dict[str, Any]] = []
        if len(contents) >= 4:
            recent_fmts = Counter((c.content_type or "image") for c in contents[:10])
            top_fmt, top_cnt = recent_fmts.most_common(1)[0]
            share = top_cnt / min(len(contents), 10)
            if share >= 0.65:
                fatigue_signals.append({
                    "kind": "format_concentration",
                    "target": top_fmt,
                    "share_pct": round(share * 100),
                    "note": f"{round(share * 100)}% of recent drafts use '{top_fmt}'. Rotate into underused formats to reduce audience fatigue.",
                })
        obs_eng_series = [p["total_interactions"] for p in observed_posts if isinstance(p.get("total_interactions"), (int, float))]
        if len(obs_eng_series) >= 3 and obs_eng_series[0] < obs_eng_series[1] < obs_eng_series[2]:
            fatigue_signals.append({
                "kind": "engagement_decline_streak",
                "target": "recent_sequence",
                "note": "Last 3 observed posts showed sequentially lower interaction counts in this sample.",
            })

        recommendations: list[str] = []
        if len(observed_posts) < 2 or not any(p["reach"] is not None for p in observed_posts):
            recommendations.append(
                "Insufficient observed Meta Insights volume to rank historical winners reliably; keep diversifying formats and pillars while data accumulates."
            )
        else:
            top_t = theme_perf[0]
            if top_t.get("avg_reach") is not None:
                recommendations.append(
                    f"Posts tagged '{top_t['theme']}' correlated with an average reach of {top_t['avg_reach']} (n={top_t['observed_posts']}) — consider scheduling an adjacent follow-up angle without assuming direct causation."
                )
            top_f = format_perf[0]
            if top_f.get("avg_reach") is not None:
                recommendations.append(
                    f"Format '{top_f['format']}' showed strong descriptive engagement in recent observations (n={top_f['observed_posts']})."
                )
        if repetitive_topics:
            recommendations.append(
                f"Detected {len(repetitive_topics)} near-duplicate topic pair(s); introduce fresh examples or formats before republishing."
            )
        if not recommendations:
            recommendations.append("Continue tracking post-level Insights after publishing to calibrate pillar and format balance.")

        obs_count = sum(1 for p in observed_posts if p["reach"] is not None or p["views"] is not None)
        confidence_level = (
            "high" if obs_count >= 12 else ("moderate" if obs_count >= 5 else ("low" if obs_count >= 2 else "insufficient"))
        )
        data_limitations = []
        if obs_count < 2:
            data_limitations.append("Too few published posts with synced platform telemetry (<2) to identify reliable format or timing winners.")
        if not any(p.get("saved") is not None for p in observed_posts):
            data_limitations.append("Save metrics unavailable or pending from platform APIs.")

        underperforming = sorted(
            [p for p in observed_posts if p["reach"] is not None or p["views"] is not None],
            key=lambda x: ((x.get("reach") or 0) + (x.get("total_interactions") or 0)),
        )[:3]
        top_format = format_perf[0]["format"] if (format_perf and obs_count >= 2) else None
        weakest_format = format_perf[-1]["format"] if (len(format_perf) >= 2 and obs_count >= 2) else None

        return {
            "brand_id": owned_brand_id,
            "brand_name": brand_name,
            "window_days": days,
            "sample_size": len(observed_posts),
            "observed_with_insights": obs_count,
            "confidence_level": confidence_level,
            "data_limitations": data_limitations,
            "top_themes": theme_perf[:6],
            "best_formats": format_perf[:4],
            "underperforming_posts": underperforming,
            "engagement_patterns": {
                "top_windows": pattern_windows,
                "save_to_like_signal": "Measured only when Meta Insights reports saved & likes metrics.",
            },
            "content_fatigue": fatigue_signals,
            "repetitive_topics": repetitive_topics[:8],
            "campaign_performance": campaign_perf[:10],
            "self_improvement": {
                "formats_to_increase": [top_format] if top_format else [],
                "formats_to_reduce": [weakest_format] if (weakest_format and weakest_format != top_format) else [],
                "topics_to_explore": [t["theme"] for t in theme_perf[:3]] if obs_count >= 2 else [],
                "posting_time_advice": pattern_windows[0]["window"] if pattern_windows and obs_count >= 2 else "Insufficient timing data",
            },
            "recommendations": recommendations,
            "causal_disclaimer": CAUSAL_DISCLAIMER,
        }

    # ------------------------------------------------------------------
    # 2. CONTENT STRATEGY ENGINE
    # ------------------------------------------------------------------
    async def generate_strategy(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        brand_id: str,
        campaign_id: str | None = None,
        horizon: str = "monthly",
        objective: str | None = None,
        focus_topic: str | None = None,
        start_date_str: str | None = None,
        count: int | None = None,
        platforms: list[str] | None = None,
        sync_to_plan: bool = False,
    ) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            brand_ctx = self._load_isolated_brand_context(db, user_id, brand_id, workspace_id=workspace_id)
            campaign = None
            if campaign_id:
                campaign = get_owned(db, Campaign, campaign_id, user_id, workspace_id=workspace_id)
                if not campaign:
                    raise HTTPException(404, "Campaign not found")
            resolved_obj = objective or (campaign.objective if campaign else "awareness")

        learning = self.compute_learning_summary(
            user_id=user_id, workspace_id=workspace_id, brand_id=brand_ctx["id"]
        )
        item_count = count or (20 if horizon == "quarterly" else (12 if horizon in ("monthly", "seasonal", "campaign") else 5))
        start_str = start_date_str or (datetime.now(timezone.utc).date() + timedelta(days=1)).isoformat()
        target_platforms = [p.lower() for p in (platforms or []) if p.lower() in PLATFORM_SPECS] or ["instagram", "linkedin"]
        try:
            start_dt = date.fromisoformat(start_str)
        except ValueError:
            raise HTTPException(400, "start_date must be YYYY-MM-DD")

        # Attempt Gemini 4 Hydrogen structured generation when configured
        schema = {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "campaign_themes": {"type": "array", "items": {"type": "string"}},
                "items": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "topic": {"type": "string"},
                            "category": {"type": "string"},
                            "pillar": {"type": "string"},
                            "marketing_objective": {"type": "string"},
                            "target_segment": {"type": "string"},
                            "recommended_format": {"type": "string"},
                            "hook_angle": {"type": "string"},
                            "rationale": {"type": "string"},
                        },
                        "required": [
                            "title",
                            "topic",
                            "category",
                            "pillar",
                            "marketing_objective",
                            "target_segment",
                            "recommended_format",
                            "hook_angle",
                            "rationale",
                        ],
                    },
                },
            },
            "required": ["title", "campaign_themes", "items"],
        }

        avoid_snippets = [r["snippet"] for r in learning.get("repetitive_topics", [])[:4]]
        prompt = (
            f"Create a {horizon} Instagram content strategy of {item_count} distinct items for {brand_ctx['name']}.\n"
            f"Focus topic: {focus_topic or 'Core brand pillars and audience priorities'}.\n"
            f"Objective: {resolved_obj}. Cover all 5 categories across the items: "
            "educational, promotional, engagement, brand_awareness, storytelling.\n"
            f"Preferred formats across mix: reel, image, carousel, story.\n"
            f"Avoid repeating recent themes/angles: {avoid_snippets or 'None'}.\n"
            f"Language: {brand_ctx['preferred_language']}."
        )
        ai_res = await self._call_gemini_structured(
            system_instruction=self._brand_system_prompt(brand_ctx, objective=resolved_obj),
            user_prompt=prompt,
            schema=schema,
        )

        pillars = brand_ctx["content_pillars"]
        products = brand_ctx["products_services"] or [f"{brand_ctx['name']} flagship offering"]
        focus = (focus_topic or "").strip()
        day_step = 2 if horizon == "monthly" else 1
        items_out: list[dict[str, Any]] = []
        source = "brand_intelligence_engine"

        if ai_res and isinstance(ai_res.get("items"), list) and len(ai_res["items"]) >= 3:
            source = "gemini"
            title = str(ai_res.get("title") or f"{brand_ctx['name']} · {horizon.title()} Content Strategy")
            themes = [str(t) for t in (ai_res.get("campaign_themes") or [])[:6]]
            raw_items = ai_res["items"][:item_count]
            for idx, raw in enumerate(raw_items):
                cat = str(raw.get("category") or STRATEGY_CATEGORIES[idx % len(STRATEGY_CATEGORIES)]).lower()
                if cat not in STRATEGY_CATEGORIES:
                    cat = STRATEGY_CATEGORIES[idx % len(STRATEGY_CATEGORIES)]
                fmt = str(raw.get("recommended_format") or "image").lower()
                if fmt not in ("reel", "image", "carousel", "story"):
                    fmt = ("carousel", "reel", "image", "story")[idx % 4]
                topic_clean = _strip_cliches(str(raw.get("topic") or raw.get("title") or "Brand story"))
                items_out.append({
                    "slot_index": idx + 1,
                    "week_number": (idx // 3) + 1 if horizon == "monthly" else 1,
                    "suggested_day": (start_dt + timedelta(days=idx * day_step)).isoformat(),
                    "category": cat,
                    "pillar": str(raw.get("pillar") or pillars[idx % len(pillars)]),
                    "title": _strip_cliches(str(raw.get("title") or topic_clean)),
                    "topic": topic_clean,
                    "marketing_objective": str(raw.get("marketing_objective") or f"Advance {resolved_obj} via {cat} framing"),
                    "target_segment": str(raw.get("target_segment") or brand_ctx["target_audience"]),
                    "recommended_format": fmt,
                    "hook_angle": _strip_cliches(str(raw.get("hook_angle") or f"Direct visual question about {topic_clean}")),
                    "rationale": _strip_cliches(str(raw.get("rationale") or f"Aligned to {brand_ctx['name']} voice.")),
                })
        else:
            # Deterministic brand-grounded strategy synthesis (zero generic filler)
            title = f"{brand_ctx['name']} · {horizon.title()} Strategy ({resolved_obj.title()})"
            themes = [
                f"{pillars[0]} in Practice" if pillars else f"{brand_ctx['name']} Purpose",
                f"Translating {products[0]} for {brand_ctx['target_audience'][:48]}",
                f"{brand_ctx['industry']} Myths vs Real Evidence",
                f"Community Stories & Real Feedback at {brand_ctx['name']}",
            ]
            recent_tok_sets = [_tokens(rc) for rc in brand_ctx["recent_captions"]]
            category_blueprints = {
                "educational": (
                    "carousel",
                    "Teach practical step-by-step clarity so the audience saves and trusts {brand}'s expertise",
                    "{pillar}: 3 practical checkpoints before choosing {product}",
                ),
                "promotional": (
                    "reel",
                    "Convert warm audience interest into direct inquiries for {product}",
                    "How {product} solves a real bottleneck for {audience}",
                ),
                "engagement": (
                    "story",
                    "Spark high-signal two-way replies and polls from {audience}",
                    "Ask {audience}: what blocks progress most in {pillar}?",
                ),
                "brand_awareness": (
                    "reel",
                    "Expand qualified reach around {brand}'s distinct point of view in {industry}",
                    "Why {brand} approaches {pillar} differently from typical {industry} playbooks",
                ),
                "storytelling": (
                    "image",
                    "Build emotional resonance and long-term trust through real process moments",
                    "Inside {brand}: what building around {pillar} actually looks like week to week",
                ),
            }
            for idx in range(item_count):
                cat = STRATEGY_CATEGORIES[idx % len(STRATEGY_CATEGORIES)]
                pillar = pillars[idx % len(pillars)]
                product = products[idx % len(products)]
                fmt, obj_tpl, topic_tpl = category_blueprints[cat]
                topic = topic_tpl.format(
                    brand=brand_ctx["name"],
                    pillar=pillar,
                    product=product,
                    industry=brand_ctx["industry"],
                    audience=brand_ctx["target_audience"][:42],
                )
                if focus:
                    topic = f"{focus}: {topic}"
                # Lightly vary phrasing if overlapping too strongly with brand's recent drafts
                t_set = _tokens(topic)
                if any(_jaccard(t_set, rt) > 0.65 for rt in recent_tok_sets):
                    topic = f"{topic} — Part {(idx // len(STRATEGY_CATEGORIES)) + 2} Deep Dive"
                # Respect brand content restrictions
                for hit in _find_restriction_hits(topic, brand_ctx["content_restrictions"]):
                    topic = re.sub(re.escape(hit), brand_ctx["name"], topic, flags=re.IGNORECASE)

                items_out.append({
                    "slot_index": idx + 1,
                    "week_number": (idx // 3) + 1 if horizon == "monthly" else 1,
                    "suggested_day": (start_dt + timedelta(days=idx * day_step)).isoformat(),
                    "category": cat,
                    "pillar": pillar,
                    "title": f"[{cat.replace('_', ' ').title()}] {pillar}",
                    "topic": topic,
                    "marketing_objective": obj_tpl.format(
                        brand=brand_ctx["name"],
                        product=product,
                        industry=brand_ctx["industry"],
                        audience=brand_ctx["target_audience"][:45],
                        pillar=pillar,
                    ),
                    "target_segment": brand_ctx["target_audience"],
                    "recommended_format": fmt,
                    "hook_angle": f"Lead with specific scenario around {pillar} instead of a broad headline.",
                    "rationale": f"Maintains {brand_ctx['brand_voice']} voice while avoiding repetitive recent topics.",
                })

        strategy_spec = {
            "marketing_objective": resolved_obj,
            "target_audience": {
                "summary": brand_ctx["target_audience"],
                "personas": brand_ctx.get("customer_personas") or [],
                "geographic_market": brand_ctx.get("geographic_market") or "Global/Regional",
            },
            "content_pillars": pillars,
            "campaign_concepts": themes,
            "recommended_platforms": target_platforms,
            "content_frequency": {
                p: ("3-4 posts/week" if p in ("instagram", "facebook") else "2 posts/week")
                for p in target_platforms
            },
            "creative_direction": f"{brand_ctx['visual_identity']} · Voice: {brand_ctx['brand_voice']} · Colors: {', '.join(brand_ctx['brand_colors'])}",
            "suggested_kpis": ["Save Rate", "Qualified Profile Visits", "Comment Depth", "Reach Consistency"],
            "expected_outcomes": {
                "non_guaranteed": True,
                "summary": f"Directional focus on {resolved_obj} by balancing {len(pillars)} brand pillars without repeating recent topics.",
            },
            "measurement_plan": "Sync post & account insights weekly via official platform APIs; track saves, shares, comments, and clicks where supported.",
        }

        editorial_plan_id: str | None = None
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            if sync_to_plan:
                slots = []
                for idx, item in enumerate(items_out):
                    dt_str = f"{item['suggested_day']}T11:00:00+00:00"
                    slots.append({
                        "id": f"slot_{idx}_{brand_ctx['slug'][:8]}_{datetime.now(timezone.utc).strftime('%H%M%S')}",
                        "campaign_id": campaign_id,
                        "brand": brand_ctx["id"],
                        "brand_slug": brand_ctx["slug"],
                        "platform": target_platforms[idx % len(target_platforms)],
                        "topic": item["topic"],
                        "category": item["category"],
                        "pillar": item["pillar"],
                        "recommended_format": item["recommended_format"],
                        "marketing_objective": item["marketing_objective"],
                        "state": "proposed",
                        "scheduled_at": dt_str,
                        "evidence": f"{item['category']}::{item['pillar']}",
                        "position": idx,
                    })
                plan = EditorialPlan(
                    user_id=user_id,
                    workspace_id=workspace_id,
                    brand_id=brand_ctx["id"],
                    campaign_id=campaign_id,
                    start_date=start_str,
                    timezone=brand_ctx["timezone"],
                    slots_json=slots,
                    status="draft",
                )
                db.add(plan)
                db.flush()
                editorial_plan_id = plan.id

            strat = MarketingStrategy(
                user_id=user_id,
                workspace_id=workspace_id,
                brand_id=brand_ctx["id"],
                campaign_id=campaign_id,
                editorial_plan_id=editorial_plan_id,
                horizon=horizon,
                title=title,
                start_date=start_str,
                objective=resolved_obj,
                pillars_json=pillars,
                themes_json=themes,
                weekly_items_json=items_out,
                learning_context_json={
                    "top_themes": learning.get("top_themes", [])[:3],
                    "repetitive_topics_avoided": avoid_snippets,
                    "causal_disclaimer": CAUSAL_DISCLAIMER,
                },
                strategy_spec_json=strategy_spec,
                generation_source=source,
                status="synced_to_plan" if editorial_plan_id else "draft",
            )
            db.add(strat)
            db.add(
                AuditLog(
                    user_id=user_id,
                    workspace_id=workspace_id,
                    action="ai_strategy_generated",
                    resource_type="marketing_strategy",
                    resource_id=strat.id,
                    metadata_json={"brand_id": brand_ctx["id"], "horizon": horizon, "items": len(items_out)},
                )
            )
            db.flush()

            return {
                "id": strat.id,
                "brand_id": brand_ctx["id"],
                "brand_name": brand_ctx["name"],
                "campaign_id": campaign_id,
                "editorial_plan_id": editorial_plan_id,
                "horizon": horizon,
                "title": title,
                "start_date": start_str,
                "objective": resolved_obj,
                "pillars": pillars,
                "campaign_themes": themes,
                "items": items_out,
                "learning_context": strat.learning_context_json,
                "strategy_spec": strategy_spec,
                "generation_source": source,
                "status": strat.status,
                "human_approval_required": True,
                "created_at": strat.created_at.isoformat() if strat.created_at else None,
            }

    # ------------------------------------------------------------------
    # 3. INTELLIGENT MULTI-STYLE, MULTI-LANGUAGE CAPTION GENERATOR
    # ------------------------------------------------------------------
    async def generate_captions(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        brand_id_or_name: str,
        topic: str,
        content_type: str = "image",
        styles: list[str] | None = None,
        language: str | None = None,
        objective: str | None = None,
        verified_facts: list[str] | None = None,
    ) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            if brand_id_or_name:
                resolved = resolve_owned_brand_id(db, user_id, brand_id_or_name, workspace_id=workspace_id)
                if resolved:
                    brand_ctx = self._load_isolated_brand_context(db, user_id, resolved, workspace_id=workspace_id)
                elif brand_id_or_name.startswith("brd_"):
                    raise HTTPException(404, "Brand not found")
                else:
                    brand_ctx = self._minimal_unregistered_brand_context(brand_id_or_name)
            else:
                brand_ctx = self._minimal_unregistered_brand_context("YUJ Studio")

        target_styles = [s for s in (styles or CAPTION_STYLES) if s in CAPTION_STYLES]
        if not target_styles:
            target_styles = list(CAPTION_STYLES)
        lang_code = (language or brand_ctx["preferred_language"] or "en").strip().lower()
        lang_pack = LANGUAGE_PACKS.get(lang_code, LANGUAGE_PACKS["en"])
        clean_topic = (topic or "").strip() or f"{brand_ctx['name']} community spotlight"
        facts = [f.strip() for f in (verified_facts or []) if f and f.strip()]

        schema = {
            "type": "object",
            "properties": {
                "variants": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "style": {"type": "string"},
                            "hook": {"type": "string"},
                            "caption": {"type": "string"},
                            "cta": {"type": "string"},
                        },
                        "required": ["style", "hook", "caption", "cta"],
                    },
                },
                "hashtags": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["variants", "hashtags"],
        }

        prompt = (
            f"Write {len(target_styles)} Instagram {content_type} caption variants for '{clean_topic}' "
            f"for {brand_ctx['name']} strictly in language code '{lang_code}' ({lang_pack['label']}).\n"
            f"Styles required (one each): {', '.join(target_styles)}.\n"
            f"Verified facts to honor: {facts or 'None supplied — do not invent statistics'}.\n"
            f"Avoid repeating recent brand lines: {brand_ctx['recent_captions'][:4] or 'None'}.\n"
            "Include 4-6 non-stuffed, specific hashtags."
        )

        ai_res = await self._call_gemini_structured(
            system_instruction=self._brand_system_prompt(brand_ctx, objective=objective or ""),
            user_prompt=prompt,
            schema=schema,
        )

        variants: list[dict[str, Any]] = []
        source = "brand_intelligence_engine"
        hashtags = _build_hashtags(brand_ctx, clean_topic, target_styles[0], limit=6)

        if ai_res and isinstance(ai_res.get("variants"), list) and ai_res["variants"]:
            source = "gemini"
            if isinstance(ai_res.get("hashtags"), list):
                hashtags = _build_hashtags(brand_ctx, clean_topic, target_styles[0], extra=ai_res["hashtags"], limit=6)
            for item in ai_res["variants"]:
                cap = _strip_cliches(str(item.get("caption") or ""))
                for hit in _find_restriction_hits(cap, brand_ctx["content_restrictions"]):
                    cap = re.sub(re.escape(hit), "[brand-aligned]", cap, flags=re.IGNORECASE)
                variants.append({
                    "style": str(item.get("style") or "educational"),
                    "hook": _strip_cliches(str(item.get("hook") or "")),
                    "caption": cap,
                    "cta": str(item.get("cta") or lang_pack["cta_reply"]),
                    "language": lang_code,
                    "hashtags": hashtags,
                })
        else:
            fact_line = f"Verified note: {facts[0]}" if facts else f"Built around {brand_ctx['identity_summary'][:110]}."
            voice_note = brand_ctx["brand_voice"]
            prod_note = brand_ctx["products_services"][0] if brand_ctx["products_services"] else brand_ctx["name"]

            style_builders = {
                "professional": (
                    f"{brand_ctx['name']} perspective on {clean_topic}",
                    f"{clean_topic} — a structured perspective from {brand_ctx['name']} ({brand_ctx['industry']}).\n"
                    f"Designed for {brand_ctx['target_audience']}. {fact_line}\n"
                    f"{lang_pack['cta_action']}",
                    lang_pack["cta_action"],
                ),
                "conversational": (
                    f"{lang_pack['hook_prefix']} {clean_topic}",
                    f"{lang_pack['hook_prefix']} how are you approaching {clean_topic.lower()} this week?\n"
                    f"With a {voice_note.lower()} lens at {brand_ctx['name']}, {fact_line}\n"
                    f"{lang_pack['cta_reply']}",
                    lang_pack["cta_reply"],
                ),
                "storytelling": (
                    lang_pack["story_lead"],
                    f"{lang_pack['story_lead']} '{clean_topic}' wasn't theoretical — it came straight from working with {brand_ctx['target_audience']}.\n"
                    f"{fact_line}\n{lang_pack['cta_save']}",
                    lang_pack["cta_save"],
                ),
                "educational": (
                    f"Practical breakdown: {clean_topic}",
                    f"3 specifics to check on {clean_topic} ({brand_ctx['name']} Field Notes):\n"
                    f"1. Match context to {brand_ctx['target_audience'][:50]}.\n"
                    f"2. Ground decisions in evidence — {fact_line}\n"
                    f"3. Review execution consistently.\n{lang_pack['cta_save']}",
                    lang_pack["cta_save"],
                ),
                "promotional": (
                    f"Introducing how {prod_note} helps with {clean_topic}",
                    f"Need a reliable path on {clean_topic}? {prod_note} from {brand_ctx['name']} focuses on clarity over noise.\n"
                    f"{fact_line}\n{lang_pack['cta_action']}",
                    lang_pack["cta_action"],
                ),
                "emotional": (
                    f"Why {clean_topic} stays close to our work",
                    f"Behind every milestone around {clean_topic} are real people in {brand_ctx['target_audience']} looking for steady clarity.\n"
                    f"{fact_line}\n{lang_pack['cta_reply']}",
                    lang_pack["cta_reply"],
                ),
                "short_form": (
                    f"{clean_topic} — minus the fluff.",
                    f"{clean_topic} for {brand_ctx['target_audience'][:40]}. {fact_line} {lang_pack['cta_save']}",
                    lang_pack["cta_save"],
                ),
            }

            if lang_code in ("hi", "hinglish", "es", "fr", "de"):
                lang_badge = f"[{lang_pack['label']}] "
            else:
                lang_badge = ""

            for st in target_styles:
                hook, body, cta = style_builders[st]
                cap = _strip_cliches(f"{lang_badge}{body}" if lang_code != "en" and lang_badge not in body else body)
                for hit in _find_restriction_hits(cap, brand_ctx["content_restrictions"]):
                    cap = re.sub(re.escape(hit), "[refined]", cap, flags=re.IGNORECASE)
                variants.append({
                    "style": st,
                    "hook": hook,
                    "caption": cap,
                    "cta": cta,
                    "language": lang_code,
                    "hashtags": hashtags,
                })

        return {
            "source": source,
            "brand_id": brand_ctx["id"],
            "brand_name": brand_ctx["name"],
            "language": lang_code,
            "content_type": content_type,
            "variants": variants,
            "captions": [v["caption"] for v in variants],
            "hashtags": hashtags,
            "human_approval_required": True,
        }

    # ------------------------------------------------------------------
    # 4. CREATIVE INTELLIGENCE (Reels / Image / Carousel / Stories Briefs)
    # ------------------------------------------------------------------
    async def generate_creative_brief(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        brand_id: str,
        campaign_id: str | None = None,
        format_type: str = "reel",
        topic: str = "",
        caption_style: str = "educational",
        language: str | None = None,
        marketing_objective: str | None = None,
        content_pillar: str | None = None,
        verified_facts: list[str] | None = None,
        save_as_draft: bool = False,
        media_asset_id: str | None = None,
        carousel_asset_ids: list[str] | None = None,
        cover_asset_id: str | None = None,
    ) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            brand_ctx = self._load_isolated_brand_context(db, user_id, brand_id, workspace_id=workspace_id)
            if campaign_id:
                assert_owned_fk(db, Campaign, campaign_id, user_id, "Campaign", workspace_id=workspace_id)

        lang_code = (language or brand_ctx["preferred_language"] or "en").strip().lower()
        clean_topic = topic.strip() or f"{brand_ctx['name']} Spotlight"
        pillar = content_pillar or (brand_ctx["content_pillars"][0] if brand_ctx["content_pillars"] else "Brand Storytelling")
        objective = marketing_objective or "Audience engagement & brand recall"
        facts = [f.strip() for f in (verified_facts or []) if f and f.strip()]

        captions_res = await self.generate_captions(
            user_id=user_id,
            workspace_id=workspace_id,
            brand_id_or_name=brand_ctx["id"],
            topic=clean_topic,
            content_type=format_type,
            styles=[caption_style] if caption_style in CAPTION_STYLES else ["educational"],
            language=lang_code,
            objective=objective,
            verified_facts=facts,
        )
        chosen_variant = captions_res["variants"][0]
        caption = chosen_variant["caption"]
        cta = chosen_variant["cta"]
        hashtags = chosen_variant["hashtags"]

        colors_desc = ", ".join(brand_ctx["brand_colors"]) or "#F28C45, #171A20"
        logo_note = f"Place logo ({brand_ctx['logo_url']})" if brand_ctx["logo_url"] else f"Place {brand_ctx['name']} wordmark"

        schema = {
            "type": "object",
            "properties": {
                "concept": {"type": "string"},
                "hook": {"type": "string"},
                "visual_direction": {"type": "string"},
                "scene_breakdown": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "step": {"type": "string"},
                            "visual": {"type": "string"},
                            "audio_or_copy": {"type": "string"},
                            "on_screen_text": {"type": "string"},
                        },
                        "required": ["step", "visual", "audio_or_copy", "on_screen_text"],
                    },
                },
                "on_screen_text": {"type": "array", "items": {"type": "string"}},
                "cta": {"type": "string"},
                "cover_design_guidance": {"type": "string"},
                "brand_consistency_notes": {"type": "string"},
            },
            "required": [
                "concept",
                "hook",
                "visual_direction",
                "scene_breakdown",
                "on_screen_text",
                "cta",
                "cover_design_guidance",
                "brand_consistency_notes",
            ],
        }
        ai_brief = await self._call_gemini_structured(
            system_instruction=self._brand_system_prompt(brand_ctx, objective=objective),
            user_prompt=(
                f"Generate an Instagram {format_type} creative brief on '{clean_topic}' "
                f"(Pillar: {pillar}, Language: {lang_code}). Verified facts: {facts or 'None'}."
            ),
            schema=schema,
        )

        source = "brand_intelligence_engine"
        if ai_brief and isinstance(ai_brief.get("scene_breakdown"), list) and ai_brief["scene_breakdown"]:
            source = "gemini"
            concept = _strip_cliches(str(ai_brief["concept"]))
            hook = _strip_cliches(str(ai_brief["hook"]))
            visual_direction = str(ai_brief["visual_direction"])
            scene_breakdown = ai_brief["scene_breakdown"][:10]
            on_screen_text = [str(x) for x in (ai_brief.get("on_screen_text") or [])[:8]]
            cta = str(ai_brief.get("cta") or cta)
            cover_design_guidance = str(ai_brief["cover_design_guidance"])
            brand_notes = str(ai_brief.get("brand_consistency_notes") or "")
        else:
            hook = chosen_variant["hook"]
            visual_direction = (
                f"{brand_ctx['visual_identity']}. Palette: {colors_desc}. "
                f"Keep typography clean inside Instagram safe margins; {logo_note} subtly in footer or corner."
            )
            if format_type == "reel":
                concept = f"20-30s vertical 9:16 Reel demonstrating '{clean_topic}' with a direct visual opening."
                scene_breakdown = [
                    {"step": "0-3s Hook", "visual": "Tight subject close-up, high-contrast movement", "audio_or_copy": hook, "on_screen_text": clean_topic[:42]},
                    {"step": "3-12s Context", "visual": f"Show real environment for {brand_ctx['target_audience'][:40]}", "audio_or_copy": facts[0] if facts else f"Break down why {pillar} matters in practice.", "on_screen_text": f"1. Key context ({pillar})"},
                    {"step": "12-22s Proof", "visual": "Side-by-side detail or hands-on demonstration clip", "audio_or_copy": "Show real outcome without exaggerated claims.", "on_screen_text": "Practical takeaway"},
                    {"step": "22-28s CTA End Card", "visual": f"Clean brand color frame ({colors_desc})", "audio_or_copy": cta, "on_screen_text": cta[:48]},
                ]
                on_screen_text = [s["on_screen_text"] for s in scene_breakdown]
                cover_design_guidance = (
                    f"9:16 Reel cover with center 1:1 profile-grid crop safety. Title <= 5 words centered cleanly over {colors_desc}; {logo_note} below fold."
                )
            elif format_type == "carousel":
                concept = f"5-slide swipeable 4:5 (1080x1350) Carousel unpacking '{clean_topic}' for {brand_ctx['target_audience']}."
                scene_breakdown = [
                    {"step": "Slide 1 · Cover Hook", "visual": f"Editorial headline card using {colors_desc}", "audio_or_copy": hook, "on_screen_text": clean_topic[:46]},
                    {"step": "Slide 2 · Problem Context", "visual": "Simple diagram or real situation snapshot", "audio_or_copy": f"Where {brand_ctx['target_audience'][:45]} usually hits friction.", "on_screen_text": "What slows things down"},
                    {"step": "Slide 3 · Core Principle", "visual": "Annotated photo or structured 2-column comparison", "audio_or_copy": facts[0] if facts else f"Applying {pillar} clearly.", "on_screen_text": "Step-by-step clarity"},
                    {"step": "Slide 4 · Practical Check", "visual": "Checklist frame with brand accent markers", "audio_or_copy": "Actionable takeaway anyone can test today.", "on_screen_text": "Quick checklist"},
                    {"step": "Slide 5 · CTA & Save", "visual": f"Clean closing frame with {logo_note}", "audio_or_copy": cta, "on_screen_text": "Save & Share →"},
                ]
                on_screen_text = [s["on_screen_text"] for s in scene_breakdown]
                cover_design_guidance = f"Slide 1 uses 1080x1350 4:5 frame, generous whitespace around centered hook, and {colors_desc} accents."
            elif format_type == "story":
                concept = f"3-frame interactive 9:16 Story arc turning '{clean_topic}' into direct replies or poll votes."
                scene_breakdown = [
                    {"step": "Frame 1 · Poll Opener", "visual": "Candid vertical frame leaving center clear for IG Poll sticker", "audio_or_copy": hook, "on_screen_text": f"Quick Poll: {clean_topic[:36]}?"},
                    {"step": "Frame 2 · Insight Frame", "visual": f"Highlighted takeaway card ({colors_desc})", "audio_or_copy": facts[0] if facts else f"Short context from {brand_ctx['name']}.", "on_screen_text": facts[0][:50] if facts else f"{pillar} Insight"},
                    {"step": "Frame 3 · Action Sticker", "visual": "Link/DM sticker positioned cleanly above bottom safe zone", "audio_or_copy": cta, "on_screen_text": "Tap Link / Reply Here"},
                ]
                on_screen_text = [s["on_screen_text"] for s in scene_breakdown]
                cover_design_guidance = "Respect top 250px & bottom 280px Story UI safe zones; keep stickers centered."
            else:
                concept = f"High-clarity 4:5 (1080x1350) single-image editorial post on '{clean_topic}'."
                scene_breakdown = [
                    {"step": "Single Frame Composition", "visual": f"Primary focal subject on left/center with clean negative space on {colors_desc} palette", "audio_or_copy": caption, "on_screen_text": clean_topic[:48]},
                ]
                on_screen_text = [clean_topic[:48], cta[:44]]
                cover_design_guidance = f"Full-bleed 4:5 portrait composition; {logo_note} anchored bottom-right with >= 4.5:1 text contrast."

            brand_notes = (
                f"Enforces {brand_ctx['name']} voice ({brand_ctx['brand_voice']}), language '{lang_code}', "
                f"and restrictions ({brand_ctx['content_restrictions'] or 'standard truth-in-marketing'})."
            )

        creative_spec = {
            "composition": f"Focused focal hierarchy framed for {format_type} safe zones",
            "color_palette": brand_ctx["brand_colors"],
            "typography_guidance": "Clean high-contrast sans-serif headline paired with concise subtitle; avoid dense text blocks",
            "image_generation_prompt": f"Editorial visual for {brand_ctx['name']} showcasing {clean_topic}; palette {colors_desc}; {brand_ctx['visual_identity']}; no text clutter.",
            "carousel_structure": [s["step"] for s in scene_breakdown] if format_type == "carousel" else [],
            "video_storyboard": scene_breakdown if format_type in ("reel", "short_form_video", "story") else [],
            "thumbnail_concept": cover_design_guidance,
            "platform_dimensions": PLATFORM_SPECS.get("instagram", {}).get("recommended_dimensions", {}),
            "guideline_evaluation": {
                "restrictions_respected": len(_find_restriction_hits(caption, brand_ctx["content_restrictions"])) == 0,
                "voice_aligned": bool(brand_ctx["brand_voice"]),
            },
        }

        with self.db.session(user_id, workspace_id=workspace_id) as db:
            brief_row = CreativeBrief(
                user_id=user_id,
                workspace_id=workspace_id,
                brand_id=brand_ctx["id"],
                campaign_id=campaign_id,
                format_type=format_type,
                topic=clean_topic,
                caption_style=caption_style,
                language=lang_code,
                concept=concept,
                hook=hook,
                visual_direction=visual_direction,
                scenes_json=scene_breakdown,
                on_screen_text_json=on_screen_text,
                caption=caption,
                hashtags_json=hashtags,
                cta=cta,
                cover_design_guidance=cover_design_guidance,
                brand_consistency_notes=brand_notes,
                creative_spec_json=creative_spec,
                generation_source=source,
            )
            db.add(brief_row)
            db.flush()
            brief_id = brief_row.id

        brief_payload = {
            "id": brief_id,
            "brand_id": brand_ctx["id"],
            "brand_name": brand_ctx["name"],
            "campaign_id": campaign_id,
            "format_type": format_type,
            "topic": clean_topic,
            "caption_style": caption_style,
            "language": lang_code,
            "content_pillar": pillar,
            "marketing_objective": objective,
            "concept": concept,
            "hook": hook,
            "visual_direction": visual_direction,
            "scene_breakdown": scene_breakdown,
            "on_screen_text": on_screen_text,
            "caption": caption,
            "hashtags": hashtags,
            "cta": cta,
            "cover_design_guidance": cover_design_guidance,
            "brand_consistency_notes": brand_notes,
            "creative_spec": creative_spec,
            "generation_source": source,
            "human_approval_required": True,
        }

        created_content_id: str | None = None
        if save_as_draft:
            item = self.approvals.create_content(
                user_id=user_id,
                workspace_id=workspace_id,
                brand_id=brand_ctx["id"],
                campaign_id=campaign_id,
                media_asset_id=media_asset_id,
                carousel_asset_ids=carousel_asset_ids or [],
                cover_asset_id=cover_asset_id,
                content_type=format_type,
                caption=caption,
                hashtags=hashtags,
                alt_text=on_screen_text[0] if on_screen_text else clean_topic,
                language=lang_code,
                creative_brief=brief_payload,
                intelligence_meta={
                    "brief_id": brief_id,
                    "pillar": pillar,
                    "marketing_objective": objective,
                    "caption_style": caption_style,
                    "generation_source": source,
                },
            )
            created_content_id = item.id
            with self.db.session(user_id, workspace_id=workspace_id) as db:
                b_obj = get_owned(db, CreativeBrief, brief_id, user_id, workspace_id=workspace_id)
                if b_obj:
                    b_obj.content_id = created_content_id
                    db.flush()

        brief_payload["content_id"] = created_content_id
        return brief_payload

    # ------------------------------------------------------------------
    # 5. CONTENT QUALITY SCORING (8 Dimensions — Advisory Gate Only)
    # ------------------------------------------------------------------
    def score_content(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        content_id: str | None = None,
        brand_id: str | None = None,
        content_type: str = "image",
        caption: str | None = None,
        hashtags: list[str] | None = None,
        creative_brief: dict[str, Any] | None = None,
        verified_facts: list[str] | None = None,
    ) -> dict[str, Any]:
        item: ContentItem | None = None
        media_asset: MediaAsset | None = None
        carousel_count = 0

        with self.db.session(user_id, workspace_id=workspace_id) as db:
            if content_id:
                item = get_owned(db, ContentItem, content_id, user_id, workspace_id=workspace_id)
                if not item:
                    raise HTTPException(404, "Content not found")
                target_brand_ref = brand_id or item.brand_id
                content_type = item.content_type
                caption = item.caption if caption is None else caption
                hashtags = item.hashtags if hashtags is None else hashtags
                creative_brief = item.creative_brief_json if creative_brief is None else creative_brief
                if item.media_asset_id:
                    media_asset = get_owned(db, MediaAsset, item.media_asset_id, user_id, workspace_id=workspace_id)
                carousel_count = len(item.carousel_asset_ids or [])
            else:
                target_brand_ref = brand_id

            if target_brand_ref:
                brand_ctx = self._load_isolated_brand_context(db, user_id, target_brand_ref, workspace_id=workspace_id)
            else:
                brand_ctx = self._minimal_unregistered_brand_context("YUJ Studio")

        cap = (caption or "").strip()
        tags = list(hashtags or [])
        brief = creative_brief or {}
        suggestions: list[str] = []

        # 1. Brand consistency (restrictions, voice alignment)
        full_text = f"{cap} {' '.join(tags)} {brief.get('concept', '')} {brief.get('cta', '')}"
        restriction_hits = _find_restriction_hits(full_text, brand_ctx["content_restrictions"])
        brand_score = 88 if brand_ctx["profile_configured"] else 74
        if restriction_hits:
            brand_score = max(15, brand_score - 45)
            suggestions.append(f"Remove restricted brand term(s): {', '.join(restriction_hits)}.")
        if brand_ctx["preferred_language"] != "en" and brand_ctx["preferred_language"] in LANGUAGE_PACKS:
            # Encourage explicit confirmation when non-English target profile uses English copy
            if brand_ctx["preferred_language"] == "hi" and not re.search(r"[\u0900-\u097f]", cap):
                brand_score = max(45, brand_score - 15)
                suggestions.append("Brand prefers Hindi — localize caption copy or review language choice.")

        # 2. Audience relevance
        aud_tokens = _tokens(
            f"{brand_ctx['target_audience']} {' '.join(brand_ctx['content_pillars'])} {' '.join(brand_ctx['products_services'])}"
        )
        cap_tokens = _tokens(full_text)
        overlap_cnt = len(aud_tokens & cap_tokens)
        aud_score = min(96, 62 + overlap_cnt * 7) if cap else 30
        if aud_score < 72:
            suggestions.append("Tie copy more explicitly to the brand's target audience or active content pillars.")

        # 3. Clarity
        clarity_score = 86 if 35 <= len(cap) <= 900 else (68 if len(cap) > 900 else 42)
        if not cap:
            clarity_score = 20
            suggestions.append("Add a clear, specific caption before requesting human approval.")
        elif len(cap.split()) < 6:
            clarity_score = min(clarity_score, 65)
            suggestions.append("Expand thin caption slightly with clear context so readers understand the takeaway.")

        # 4. Originality (anti-cliché & non-repetition against brand history)
        orig_score = 92
        cliches_found = [c for c in GENERIC_CLICHES if c in cap.lower()]
        if cliches_found:
            orig_score -= 22 * len(cliches_found)
            suggestions.append(f"Replace generic AI phrasing ({', '.join(cliches_found)}) with specific examples.")
        max_sim = max((_jaccard(_tokens(cap), _tokens(rc)) for rc in brand_ctx["recent_captions"] if rc != cap), default=0.0)
        if max_sim >= 0.55:
            orig_score -= 28
            suggestions.append(f"High similarity ({round(max_sim * 100)}%) to a recent draft in this brand; vary the angle or hook.")
        orig_score = max(20, orig_score)

        # 5. Visual quality (media resolution/aspect OR complete creative brief)
        visual_score = 55
        if media_asset and media_asset.status == "ready":
            visual_score = 90
            if media_asset.width and media_asset.width < 500:
                visual_score = 65
                suggestions.append("Uploaded visual width is below 500px; supply >= 1080px for crisp Instagram rendering.")
        elif brief.get("visual_direction") and brief.get("scene_breakdown"):
            visual_score = 80
            suggestions.append("Creative brief visual plan is complete; attach finalized media before scheduling.")
        else:
            visual_score = 45
            suggestions.append("Attach a verified photo/video asset or complete the Creative Brief visual direction.")

        # 6. CTA quality
        cta_text = f"{brief.get('cta', '')} {cap}".lower()
        strong_cta_markers = ("save", "share", "comment", "reply", "dm", "link", "download", "join", "try", "सेव", "कमेंट", "guarda", "enregistrez", "?")
        cta_score = 88 if any(m in cta_text for m in strong_cta_markers) else 54
        if cta_score < 70:
            suggestions.append("Include a concrete action cue (Save, Reply with a question, or DM prompt).")

        # 7. Platform compatibility (Instagram specs & hashtag hygiene)
        plat_score = 94
        if len(cap) > 2200:
            plat_score -= 40
            suggestions.append("Instagram captions must stay within 2,200 characters.")
        if len(tags) > 10:
            plat_score -= 25
            suggestions.append("Reduce hashtags to 3-7 focused tags to avoid keyword stuffing.")
        if content_type == "reel" and media_asset and media_asset.media_kind != "video":
            plat_score -= 40
            suggestions.append("Instagram Reels require an MP4/MOV video asset.")
        if content_type == "carousel" and media_asset is None and carousel_count < 2:
            plat_score -= 20
            suggestions.append("Carousel publishing requires 2-10 finalized assets.")
        plat_score = max(20, plat_score)

        # 8. Factual accuracy (detect ungrounded superlatives/promises)
        fact_score = 90
        flagged_claims = [c for c in UNVERIFIED_SUPERLATIVES if c in cap.lower()]
        facts_clean = [f.strip().lower() for f in (verified_facts or []) if f and f.strip()]
        unverified_found = [c for c in flagged_claims if not any(c in f for f in facts_clean)]
        if unverified_found:
            fact_score = 48
            suggestions.append(
                f"Substantiate or remove unverified claim(s): {', '.join(unverified_found)}."
            )

        dimensions = {
            "brand_consistency": {"score": brand_score, "label": "Brand Consistency"},
            "audience_relevance": {"score": aud_score, "label": "Audience Relevance"},
            "clarity": {"score": clarity_score, "label": "Clarity"},
            "originality": {"score": orig_score, "label": "Originality"},
            "visual_quality": {"score": visual_score, "label": "Visual Quality"},
            "cta_quality": {"score": cta_score, "label": "CTA Quality"},
            "platform_compatibility": {"score": plat_score, "label": "Platform Compatibility"},
            "factual_accuracy": {"score": fact_score, "label": "Factual Accuracy"},
        }
        first_line = cap.splitlines()[0] if cap else ""
        hook_score = 86 if (len(first_line) >= 12 and ("?" in first_line or any(w in first_line.lower() for w in ("how", "why", "3 ", "5 ", "stop", "check", "what")))) else (70 if first_line else 30)
        words = cap.split()
        avg_word_len = (sum(len(w) for w in words) / len(words)) if words else 0
        readability_score = 88 if (10 <= len(words) <= 180 and avg_word_len <= 7.5) else (66 if words else 25)
        engagement_potential = round((hook_score + cta_score + aud_score) / 3)
        extended_dimensions = {
            "brand_alignment": brand_score,
            "audience_relevance": aud_score,
            "clarity": clarity_score,
            "hook_strength": hook_score,
            "engagement_potential": engagement_potential,
            "content_originality": orig_score,
            "readability": readability_score,
            "cta_quality": cta_score,
            "platform_suitability": plat_score,
            "visual_consistency": visual_score,
            "factual_accuracy": fact_score,
        }
        overall = round(sum(d["score"] for d in dimensions.values()) / len(dimensions))
        if restriction_hits or plat_score < 50:
            readiness = "blocked"
        elif overall >= 78 and all(d["score"] >= 60 for d in dimensions.values()):
            readiness = "strong"
        else:
            readiness = "needs_refinement"

        score_id: str | None = None
        if item is not None:
            with self.db.session(user_id, workspace_id=workspace_id) as db:
                rec = ContentQualityScore(
                    user_id=user_id,
                    workspace_id=item.workspace_id or workspace_id,
                    brand_id=brand_ctx["id"],
                    content_id=item.id,
                    version_number=item.current_version,
                    overall_score=overall,
                    readiness_level=readiness,
                    dimensions_json=dimensions,
                    suggestions_json=suggestions,
                    restrictions_triggered_json=restriction_hits,
                    evaluation_source="brand_intelligence_engine",
                )
                db.add(rec)
                db.flush()
                score_id = rec.id

        # INVARIANT: Quality scoring NEVER auto-approves content!
        return {
            "id": score_id,
            "content_id": item.id if item else None,
            "version_number": item.current_version if item else None,
            "brand_id": brand_ctx["id"],
            "overall_score": overall,
            "readiness_level": readiness,
            "dimensions": dimensions,
            "extended_dimensions": extended_dimensions,
            "suggestions": suggestions,
            "restrictions_triggered": restriction_hits,
            "human_approval_required": True,
            "auto_approved": False,
            "score_disclaimer": "Quality score measures structural, guideline, and readability compliance only; it does not guarantee engagement or reach.",
        }
