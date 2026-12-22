"""Phase 1 Ecosystem API: Step 6 Event Bus, Step 1/2 Offers & Personas, Step 3 QR Attribution, Field Capture."""
from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from app.services.event_bus_service import STANDARD_EVENT_TYPES

router = APIRouter(prefix="/api/v1/ecosystem", tags=["ecosystem"])


class OfferCreateIn(BaseModel):
    brand_id: str | None = None
    name: str = Field(..., min_length=1, max_length=180)
    category: str = "physical_product"
    customer_mode: str = "both"
    kpi_focus: str = "see_yuj"
    config: dict[str, Any] = Field(default_factory=dict)


class PersonaCreateIn(BaseModel):
    brand_id: str | None = None
    offer_id: str | None = None
    name: str = Field(..., min_length=1, max_length=120)
    segment_type: str = "b2c"
    language: str = "en"
    rules: dict[str, Any] = Field(default_factory=dict)


class EventPublishIn(BaseModel):
    event_type: str
    idempotency_key: str | None = None
    source_domain: str = "step_6"
    entity_type: str | None = None
    entity_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class EventSubscriptionIn(BaseModel):
    event_type: str
    target_domain: str
    handler_name: str


class FieldLeadCaptureIn(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=160)
    phone_or_email: str = Field(..., min_length=3, max_length=180)
    consent_granted: bool
    consent_text: str = "User consented to YUJ outreach"
    attribution_code: str | None = None
    campaign_id: str | None = None
    offer_id: str | None = None
    persona_id: str | None = None
    account_type: str = "individual"
    source_channel: str = "qr_scan"


@router.get("/event-registry")
async def get_event_registry(request: Request):
    request.app.state.auth.require_session(request, write=False)
    return {"event_types": list(STANDARD_EVENT_TYPES)}


@router.post("/offers", status_code=201)
async def create_offer(request: Request, payload: OfferCreateIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.ecosystem.create_offer(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        brand_id=payload.brand_id,
        name=payload.name,
        category=payload.category,
        customer_mode=payload.customer_mode,
        kpi_focus=payload.kpi_focus,
        config=payload.config,
    )


@router.get("/offers")
async def list_offers(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    return request.app.state.ecosystem.list_offers(user_id=ctx.user_id, workspace_id=ctx.workspace_id)


@router.post("/offers/{offer_id}/validate")
async def validate_offer(request: Request, offer_id: str):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.ecosystem.validate_offer(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, offer_id=offer_id
    )


@router.post("/personas", status_code=201)
async def create_persona(request: Request, payload: PersonaCreateIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.ecosystem.create_persona(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        brand_id=payload.brand_id,
        offer_id=payload.offer_id,
        name=payload.name,
        segment_type=payload.segment_type,
        language=payload.language,
        rules=payload.rules,
    )


@router.get("/personas")
async def list_personas(request: Request, offer_id: str | None = None):
    ctx = request.app.state.auth.require_session(request, write=False)
    return request.app.state.ecosystem.list_personas(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, offer_id=offer_id
    )


@router.get("/campaigns/{campaign_id}/attribution")
async def get_campaign_attribution(request: Request, campaign_id: str):
    ctx = request.app.state.auth.require_session(request, write=False)
    base_url = request.app.state.config.resolve_base_url(str(request.base_url))
    return request.app.state.ecosystem.get_campaign_attribution(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, campaign_id=campaign_id, base_url=base_url
    )


@router.post("/events", status_code=201)
async def publish_event(request: Request, payload: EventPublishIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.ecosystem.publish_event(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        event_type=payload.event_type,
        idempotency_key=payload.idempotency_key,
        source_domain=payload.source_domain,
        entity_type=payload.entity_type,
        entity_id=payload.entity_id,
        payload=payload.payload,
    )


@router.get("/events")
async def list_events(request: Request, event_type: str | None = None, limit: int = 100):
    ctx = request.app.state.auth.require_session(request, write=False)
    return request.app.state.ecosystem.list_events(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, event_type=event_type, limit=limit
    )


@router.post("/events/subscriptions", status_code=201)
async def create_subscription(request: Request, payload: EventSubscriptionIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.ecosystem.create_subscription(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        event_type=payload.event_type,
        target_domain=payload.target_domain,
        handler_name=payload.handler_name,
    )


@router.post("/field-capture", status_code=201)
async def capture_field_lead(request: Request, payload: FieldLeadCaptureIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.ecosystem.capture_field_lead(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        full_name=payload.full_name,
        phone_or_email=payload.phone_or_email,
        consent_granted=payload.consent_granted,
        consent_text=payload.consent_text,
        attribution_code=payload.attribution_code,
        campaign_id=payload.campaign_id,
        offer_id=payload.offer_id,
        persona_id=payload.persona_id,
        account_type=payload.account_type,
        source_channel=payload.source_channel,
    )


@router.get("/field-capture")
async def list_field_leads(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    return request.app.state.ecosystem.list_field_leads(user_id=ctx.user_id, workspace_id=ctx.workspace_id)


@router.get("/dlq")
async def list_dlq_events(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    return request.app.state.ecosystem.list_dead_letter_events(user_id=ctx.user_id, workspace_id=ctx.workspace_id)


@router.post("/dlq/{event_id}/replay")
async def replay_dlq_event(request: Request, event_id: str):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.ecosystem.replay_dead_letter_event(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, event_id=event_id
    )


@router.get("/circuit-breakers")
async def get_circuit_breakers(request: Request):
    request.app.state.auth.require_session(request, write=False)
    return {"circuits": request.app.state.ecosystem.circuit_breakers.snapshot()}
