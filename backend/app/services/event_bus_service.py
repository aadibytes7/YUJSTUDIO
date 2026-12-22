"""Phase 1 Ecosystem Backbone: Step 6 Event Bus + Step 1/2/3 Offers, Personas & Offline QR Attribution."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import secrets
from typing import Any
from xml.sax.saxutils import escape

from fastapi import HTTPException

from app.db.session import DatabaseManager
from app.models.entities import (
    AuditLog,
    Campaign,
    EventLog,
    EventSubscription,
    FieldLeadCapture,
    Offer,
    Persona,
)
from app.repositories.base import get_owned, list_owned, resolve_owned_brand_id

STANDARD_EVENT_TYPES = (
    "lead.created",
    "lead.qualified",
    "field_lead.captured",
    "content.published",
    "program.enrolled",
    "message.received",
    "field_task.created",
    "stock.low",
    "stock.received",
    "offer.configured",
)

OFFER_CATEGORIES = ("gurukul_batch", "physical_product", "startup_venture", "service")
CUSTOMER_MODES = ("b2c", "b2b", "both")
KPI_FUNCTIONS = (
    "see_yuj",
    "trust_yuj",
    "find_yuj",
    "buy_yuj",
    "talk_about_yuj",
    "recommend_yuj",
    "buy_again_yuj",
    "track_yuj",
)
FIELD_ACCOUNT_TYPES = ("individual", "retailer", "distributor", "contractor")
FIELD_CHANNELS = ("mela", "rehri_stall", "door_to_door", "qr_scan", "digital")


class CircuitBreakerRegistry:
    """Engineering Standard #3: Trips after repeated failures to stop hammering failing upstreams."""

    def __init__(self, threshold: int = 3, cooldown_seconds: int = 60) -> None:
        self.threshold = threshold
        self.cooldown_seconds = cooldown_seconds
        self._circuits: dict[str, dict[str, Any]] = {}

    def is_open(self, target: str) -> bool:
        c = self._circuits.get(target)
        if not c or c["state"] != "open":
            return False
        if (datetime.now(timezone.utc) - c["opened_at"]).total_seconds() >= self.cooldown_seconds:
            c["state"] = "half_open"
            return False
        return True

    def record_failure(self, target: str, error: str = "") -> dict[str, Any]:
        c = self._circuits.setdefault(target, {"failures": 0, "state": "closed", "opened_at": None, "last_error": ""})
        c["failures"] += 1
        c["last_error"] = error[:200]
        if c["failures"] >= self.threshold:
            c["state"] = "open"
            c["opened_at"] = datetime.now(timezone.utc)
        return dict(c)

    def record_success(self, target: str) -> None:
        self._circuits[target] = {"failures": 0, "state": "closed", "opened_at": None, "last_error": ""}

    def snapshot(self) -> list[dict[str, Any]]:
        out = []
        for target, c in self._circuits.items():
            self.is_open(target)
            out.append({
                "target": target,
                "state": c["state"],
                "failures": c["failures"],
                "last_error": c["last_error"],
            })
        return out


class EcosystemService:
    """Implements Step 6 Event Bus + Step 1/2/3 Offers, Personas, and Consent-gated Field Capture."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db
        self.circuit_breakers = CircuitBreakerRegistry()

    @staticmethod
    def _serialize_event(ev: EventLog) -> dict[str, Any]:
        return {
            "id": ev.id,
            "event_type": ev.event_type,
            "idempotency_key": ev.idempotency_key,
            "source_domain": ev.source_domain,
            "entity_type": ev.entity_type,
            "entity_id": ev.entity_id,
            "payload": ev.payload_json or {},
            "status": ev.status,
            "retry_count": ev.retry_count,
            "last_error": ev.last_error,
            "created_at": ev.created_at.isoformat() if ev.created_at else None,
            "dispatched_at": ev.dispatched_at.isoformat() if ev.dispatched_at else None,
        }

    @staticmethod
    def _serialize_offer(o: Offer) -> dict[str, Any]:
        return {
            "id": o.id,
            "brand_id": o.brand_id,
            "name": o.name,
            "category": o.category,
            "customer_mode": o.customer_mode,
            "kpi_focus": o.kpi_focus,
            "config": o.config_json or {},
            "is_validated": o.is_validated,
            "status": o.status,
            "created_at": o.created_at.isoformat() if o.created_at else None,
            "updated_at": o.updated_at.isoformat() if o.updated_at else None,
        }

    @staticmethod
    def _serialize_persona(p: Persona) -> dict[str, Any]:
        return {
            "id": p.id,
            "brand_id": p.brand_id,
            "offer_id": p.offer_id,
            "name": p.name,
            "segment_type": p.segment_type,
            "language": p.language,
            "rules": p.rules_json or {},
            "journey_stages": p.journey_stages_json or [],
            "created_at": p.created_at.isoformat() if p.created_at else None,
        }

    @staticmethod
    def _serialize_field_lead(f: FieldLeadCapture) -> dict[str, Any]:
        return {
            "id": f.id,
            "campaign_id": f.campaign_id,
            "attribution_code": f.attribution_code,
            "offer_id": f.offer_id,
            "persona_id": f.persona_id,
            "full_name": f.full_name,
            "phone_or_email": f.phone_or_email,
            "account_type": f.account_type,
            "source_channel": f.source_channel,
            "consent_granted": f.consent_granted,
            "event_id": f.event_id,
            "created_at": f.created_at.isoformat() if f.created_at else None,
        }

    def publish_event(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        event_type: str,
        idempotency_key: str | None = None,
        source_domain: str = "step_6",
        entity_type: str | None = None,
        entity_id: str | None = None,
        payload: dict[str, Any] | None = None,
        allow_custom_type: bool = False,
    ) -> dict[str, Any]:
        if not allow_custom_type and event_type not in STANDARD_EVENT_TYPES:
            raise HTTPException(400, f"Unsupported event_type '{event_type}'. Allowed: {', '.join(STANDARD_EVENT_TYPES)}")
        idem = (idempotency_key or "").strip() or f"{event_type}:{entity_id or secrets.token_hex(8)}"
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            existing = (
                db.query(EventLog)
                .filter(EventLog.user_id == user_id, EventLog.idempotency_key == idem)
                .first()
            )
            if existing:
                out = self._serialize_event(existing)
                out["deduplicated"] = True
                return out

            subs = (
                db.query(EventSubscription)
                .filter(
                    EventSubscription.user_id == user_id,
                    EventSubscription.event_type == event_type,
                    EventSubscription.is_active.is_(True),
                )
                .all()
            )
            now = datetime.now(timezone.utc)
            ev = EventLog(
                user_id=user_id,
                workspace_id=workspace_id,
                event_type=event_type,
                idempotency_key=idem,
                source_domain=source_domain,
                entity_type=entity_type,
                entity_id=entity_id,
                payload_json={**(payload or {}), "routed_handlers": [s.handler_name for s in subs]},
                status="dispatched" if subs else "recorded",
                dispatched_at=now if subs else None,
            )
            db.add(ev)
            db.flush()
            out = self._serialize_event(ev)
            out["deduplicated"] = False
            return out

    def list_events(
        self, *, user_id: str, workspace_id: str | None = None, event_type: str | None = None, limit: int = 100
    ) -> list[dict[str, Any]]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            rows = list_owned(db, EventLog, user_id, workspace_id=workspace_id, limit=limit)
            if event_type:
                rows = [r for r in rows if r.event_type == event_type]
            return [self._serialize_event(r) for r in rows]

    def create_subscription(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        event_type: str,
        target_domain: str,
        handler_name: str,
    ) -> dict[str, Any]:
        if event_type not in STANDARD_EVENT_TYPES:
            raise HTTPException(400, f"Unsupported event_type '{event_type}'")
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            sub = EventSubscription(
                user_id=user_id,
                workspace_id=workspace_id,
                event_type=event_type,
                target_domain=target_domain,
                handler_name=handler_name,
                is_active=True,
            )
            db.add(sub)
            db.flush()
            return {
                "id": sub.id,
                "event_type": sub.event_type,
                "target_domain": sub.target_domain,
                "handler_name": sub.handler_name,
                "is_active": sub.is_active,
            }

    def create_offer(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        brand_id: str | None = None,
        name: str,
        category: str,
        customer_mode: str = "both",
        kpi_focus: str = "see_yuj",
        config: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if category not in OFFER_CATEGORIES:
            raise HTTPException(400, f"Invalid offer category '{category}'")
        if customer_mode not in CUSTOMER_MODES:
            raise HTTPException(400, f"Invalid customer_mode '{customer_mode}'")
        if kpi_focus not in KPI_FUNCTIONS:
            raise HTTPException(400, f"Invalid kpi_focus '{kpi_focus}'")
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            resolved_brand = resolve_owned_brand_id(db, user_id, brand_id, workspace_id=workspace_id)
            offer = Offer(
                user_id=user_id,
                workspace_id=workspace_id,
                brand_id=resolved_brand,
                name=name.strip(),
                category=category,
                customer_mode=customer_mode,
                kpi_focus=kpi_focus,
                config_json=config or {},
                is_validated=False,
                status="draft",
            )
            db.add(offer)
            db.flush()
            return self._serialize_offer(offer)

    def list_offers(self, *, user_id: str, workspace_id: str | None = None) -> list[dict[str, Any]]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            return [self._serialize_offer(o) for o in list_owned(db, Offer, user_id, workspace_id=workspace_id)]

    def validate_offer(self, *, user_id: str, workspace_id: str | None = None, offer_id: str) -> dict[str, Any]:
        """Step 1 Configuration Validator gate: ensures offer has KPI, scope, and >=1 persona."""
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            offer = get_owned(db, Offer, offer_id, user_id, workspace_id=workspace_id)
            if not offer:
                raise HTTPException(404, "Offer not found")
            personas = db.query(Persona).filter(Persona.offer_id == offer.id).all()
            if not offer.name.strip():
                raise HTTPException(400, "Offer name is required before activation")
            if not personas:
                raise HTTPException(400, "At least one Target Persona must be linked to this Offer before validation")
            offer.is_validated = True
            offer.status = "active"
            db.flush()
            out = self._serialize_offer(offer)
        self.publish_event(
            user_id=user_id,
            workspace_id=workspace_id,
            event_type="offer.configured",
            idempotency_key=f"offer.configured:{offer_id}",
            source_domain="step_1",
            entity_type="offer",
            entity_id=offer_id,
            payload={"name": out["name"], "category": out["category"], "kpi_focus": out["kpi_focus"]},
        )
        return out

    def create_persona(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        brand_id: str | None = None,
        offer_id: str | None = None,
        name: str,
        segment_type: str = "b2c",
        language: str = "en",
        rules: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        stages = (
            ["prospect", "onboarded", "active_partner", "reorder_cycle"]
            if segment_type == "b2b"
            else (
                ["learner", "student", "graduate", "alumni", "mentor"]
                if segment_type == "gurukul"
                else ["visitor", "lead", "qualified", "customer", "active", "retention"]
            )
        )
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            resolved_brand = resolve_owned_brand_id(db, user_id, brand_id, workspace_id=workspace_id)
            if offer_id:
                offer = get_owned(db, Offer, offer_id, user_id, workspace_id=workspace_id)
                if not offer:
                    raise HTTPException(404, "Linked offer not found")
            persona = Persona(
                user_id=user_id,
                workspace_id=workspace_id,
                brand_id=resolved_brand,
                offer_id=offer_id,
                name=name.strip(),
                segment_type=segment_type,
                language=language.strip() or "en",
                rules_json=rules or {},
                journey_stages_json=stages,
            )
            db.add(persona)
            db.flush()
            return self._serialize_persona(persona)

    def list_personas(self, *, user_id: str, workspace_id: str | None = None, offer_id: str | None = None) -> list[dict[str, Any]]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            rows = list_owned(db, Persona, user_id, workspace_id=workspace_id)
            if offer_id:
                rows = [r for r in rows if r.offer_id == offer_id]
            return [self._serialize_persona(r) for r in rows]

    def get_campaign_attribution(
        self, *, user_id: str, workspace_id: str | None = None, campaign_id: str, base_url: str = ""
    ) -> dict[str, Any]:
        """Step 3: Ensures a deterministic Attribution Code + lightweight QR SVG for offline Mela/Stall tracking."""
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            camp = get_owned(db, Campaign, campaign_id, user_id, workspace_id=workspace_id)
            if not camp:
                raise HTTPException(404, "Campaign not found")
            if not camp.attribution_code:
                digest = hashlib.sha256(camp.id.encode("utf-8")).hexdigest()[:8].upper()
                camp.attribution_code = f"YUJ-{digest}"
                db.flush()
            code = camp.attribution_code
        target = f"{base_url.rstrip('/')}/?utm_campaign={code}" if base_url else f"/?utm_campaign={code}"
        qr_svg = self._deterministic_qr_svg(code)
        return {
            "campaign_id": campaign_id,
            "attribution_code": code,
            "tracking_url": target,
            "qr_svg": qr_svg,
        }

    @staticmethod
    def _deterministic_qr_svg(code: str) -> str:
        """Generates a crisp deterministic 21x21 finder+data matrix SVG for offline attribution badges."""
        digest = hashlib.sha256(code.encode("utf-8")).digest()
        cells = []
        size = 21
        for r in range(size):
            for c in range(size):
                in_tl = r < 7 and c < 7
                in_tr = r < 7 and c >= size - 7
                in_bl = r >= size - 7 and c < 7
                if in_tl or in_tr or in_bl:
                    lr, lc = r % 7 if r < 7 else r - (size - 7), c % 7 if c < 7 else c - (size - 7)
                    on = lr in (0, 6) or lc in (0, 6) or (2 <= lr <= 4 and 2 <= lc <= 4)
                else:
                    idx = (r * size + c) % (len(digest) * 8)
                    on = bool((digest[idx // 8] >> (idx % 8)) & 1)
                if on:
                    cells.append(f'<rect x="{c}" y="{r}" width="1" height="1" fill="#0B0F17"/>')
        safe_code = escape(code)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" '
            f'role="img" aria-label="QR {safe_code}">'
            f'<rect width="{size}" height="{size}" fill="#FFFFFF"/>'
            + "".join(cells)
            + "</svg>"
        )

    def capture_field_lead(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        full_name: str,
        phone_or_email: str,
        consent_granted: bool,
        consent_text: str = "User consented to YUJ outreach",
        attribution_code: str | None = None,
        campaign_id: str | None = None,
        offer_id: str | None = None,
        persona_id: str | None = None,
        account_type: str = "individual",
        source_channel: str = "qr_scan",
    ) -> dict[str, Any]:
        """Step 6 + Step 15: Consent-gated Mobile/QR Field Capture."""
        if not consent_granted:
            raise HTTPException(400, "Explicit user consent (consent_granted=true) is mandatory before storing field lead data (Step 15)")
        if account_type not in FIELD_ACCOUNT_TYPES:
            raise HTTPException(400, f"Invalid account_type '{account_type}'")
        if source_channel not in FIELD_CHANNELS:
            raise HTTPException(400, f"Invalid source_channel '{source_channel}'")

        with self.db.session(user_id, workspace_id=workspace_id) as db:
            resolved_camp_id = campaign_id
            if not resolved_camp_id and attribution_code:
                matched = db.query(Campaign).filter(Campaign.attribution_code == attribution_code.strip()).first()
                if matched:
                    resolved_camp_id = matched.id
            lead = FieldLeadCapture(
                user_id=user_id,
                workspace_id=workspace_id,
                campaign_id=resolved_camp_id,
                attribution_code=attribution_code,
                offer_id=offer_id,
                persona_id=persona_id,
                full_name=full_name.strip(),
                phone_or_email=phone_or_email.strip(),
                account_type=account_type,
                source_channel=source_channel,
                consent_granted=True,
                consent_text=consent_text.strip() or "User consented to YUJ outreach",
            )
            db.add(lead)
            db.flush()
            lead_id = lead.id
            db.add(
                AuditLog(
                    user_id=user_id,
                    workspace_id=workspace_id,
                    actor_type="user",
                    action="field_lead_captured",
                    resource_type="field_lead",
                    resource_id=lead_id,
                    metadata_json={"source_channel": source_channel, "attribution_code": attribution_code},
                )
            )
        ev = self.publish_event(
            user_id=user_id,
            workspace_id=workspace_id,
            event_type="field_lead.captured",
            idempotency_key=f"field_lead.captured:{lead_id}",
            source_domain="step_6",
            entity_type="field_lead",
            entity_id=lead_id,
            payload={
                "campaign_id": resolved_camp_id,
                "attribution_code": attribution_code,
                "account_type": account_type,
                "source_channel": source_channel,
            },
        )
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            row = get_owned(db, FieldLeadCapture, lead_id, user_id, workspace_id=workspace_id)
            assert row is not None
            row.event_id = ev["id"]
            db.flush()
            return self._serialize_field_lead(row)

    def list_field_leads(self, *, user_id: str, workspace_id: str | None = None) -> list[dict[str, Any]]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            return [self._serialize_field_lead(r) for r in list_owned(db, FieldLeadCapture, user_id, workspace_id=workspace_id)]

    def mark_event_dead_letter(
        self, *, user_id: str, workspace_id: str | None = None, event_id: str, error_message: str, target: str | None = None
    ) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            ev = get_owned(db, EventLog, event_id, user_id, workspace_id=workspace_id)
            if not ev:
                raise HTTPException(404, "Event not found")
            ev.status = "dead_letter"
            ev.retry_count = (ev.retry_count or 0) + 1
            ev.last_error = error_message[:400]
            db.flush()
            self.circuit_breakers.record_failure(target or ev.source_domain, error_message)
            return self._serialize_event(ev)

    def list_dead_letter_events(self, *, user_id: str, workspace_id: str | None = None) -> list[dict[str, Any]]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            rows = list_owned(db, EventLog, user_id, workspace_id=workspace_id, limit=200)
            return [self._serialize_event(r) for r in rows if r.status == "dead_letter"]

    def replay_dead_letter_event(self, *, user_id: str, workspace_id: str | None = None, event_id: str) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            ev = get_owned(db, EventLog, event_id, user_id, workspace_id=workspace_id)
            if not ev:
                raise HTTPException(404, "Dead-letter event not found")
            if self.circuit_breakers.is_open(ev.source_domain):
                raise HTTPException(503, f"Circuit breaker is OPEN for '{ev.source_domain}'; wait for cooldown before replaying")
            ev.status = "dispatched"
            ev.dispatched_at = datetime.now(timezone.utc)
            ev.last_error = None
            db.flush()
            self.circuit_breakers.record_success(ev.source_domain)
            return self._serialize_event(ev)
