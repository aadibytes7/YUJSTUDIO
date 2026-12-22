"""Phase 2 Operations API: Step 9 CRM & Field Tasks, Step 10 Sales Pro Handoff & D2C Orders, Step 11 Lifecycle Engine."""
from __future__ import annotations

from datetime import datetime
from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1/operations-os", tags=["operations-os"])


class CRMCreateIn(BaseModel):
    account_type: str = "b2c"
    full_name: str = Field(..., min_length=1, max_length=160)
    phone_or_email: str = Field(..., min_length=3, max_length=180)
    persona_id: str | None = None
    offer_id: str | None = None
    attribution_code: str | None = None
    lead_score: int = 50
    consent_granted: bool = True
    location_city: str | None = None
    location_pincode: str | None = None
    mentor_skills: list[str] = Field(default_factory=list)


class CRMStageIn(BaseModel):
    stage: str
    lead_score: int | None = None


class MentorMatchIn(BaseModel):
    founder_id: str
    required_skills: list[str] = Field(default_factory=list)


class FieldTaskCreateIn(BaseModel):
    crm_record_id: str | None = None
    assigned_to: str = "field-team"
    title: str = Field(..., min_length=1, max_length=200)
    notes: str = ""
    due_at: datetime | None = None


class FieldTaskTransitionIn(BaseModel):
    status: str
    outcome: str | None = None


class SalesProHandoffIn(BaseModel):
    crm_record_id: str
    delivery_mode: str = "realtime"
    idempotency_key: str | None = None


class D2COrderIn(BaseModel):
    crm_record_id: str | None = None
    lifecycle_entity_id: str | None = None
    quantity: int = 1
    amount_inr: int = 0
    idempotency_key: str | None = None


class LifecycleCreateIn(BaseModel):
    offer_id: str | None = None
    template_type: str
    name: str = Field(..., min_length=1, max_length=180)
    capacity_limit: int | None = None
    current_count: int = 0
    low_threshold: int = 5


class LifecycleTransitionIn(BaseModel):
    stage: str | None = None
    count_delta: int = 0
    human_approved: bool = False
    milestone_note: str | None = None


@router.post("/crm", status_code=201)
async def create_crm_record(request: Request, payload: CRMCreateIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.phase2_ops.create_crm_record(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        account_type=payload.account_type,
        full_name=payload.full_name,
        phone_or_email=payload.phone_or_email,
        persona_id=payload.persona_id,
        offer_id=payload.offer_id,
        attribution_code=payload.attribution_code,
        lead_score=payload.lead_score,
        consent_granted=payload.consent_granted,
        location_city=payload.location_city,
        location_pincode=payload.location_pincode,
        mentor_skills=payload.mentor_skills,
    )


@router.get("/crm")
async def list_crm_records(request: Request, account_type: str | None = None):
    ctx = request.app.state.auth.require_session(request, write=False)
    return request.app.state.phase2_ops.list_crm_records(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, account_type=account_type
    )


@router.post("/crm/{record_id}/stage")
async def advance_crm_stage(request: Request, record_id: str, payload: CRMStageIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.phase2_ops.advance_crm_stage(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        record_id=record_id,
        stage=payload.stage,
        lead_score=payload.lead_score,
    )


@router.post("/crm/match-mentor")
async def match_mentor(request: Request, payload: MentorMatchIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.phase2_ops.match_mentor(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        founder_id=payload.founder_id,
        required_skills=payload.required_skills,
    )


@router.post("/field-tasks", status_code=201)
async def create_field_task(request: Request, payload: FieldTaskCreateIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.phase2_ops.create_field_task(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        crm_record_id=payload.crm_record_id,
        assigned_to=payload.assigned_to,
        title=payload.title,
        notes=payload.notes,
        due_at=payload.due_at,
    )


@router.get("/field-tasks")
async def list_field_tasks(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    return request.app.state.phase2_ops.list_field_tasks(user_id=ctx.user_id, workspace_id=ctx.workspace_id)


@router.post("/field-tasks/{task_id}/transition")
async def transition_field_task(request: Request, task_id: str, payload: FieldTaskTransitionIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.phase2_ops.transition_field_task(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        task_id=task_id,
        status=payload.status,
        outcome=payload.outcome,
    )


@router.post("/field-tasks/escalate-overdue")
async def escalate_overdue_tasks(request: Request):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    escalated = request.app.state.phase2_ops.escalate_overdue_tasks(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id
    )
    return {"escalated_count": len(escalated), "tasks": escalated}


@router.post("/handoffs/sales-pro", status_code=201)
async def handoff_to_sales_pro(request: Request, payload: SalesProHandoffIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.phase2_ops.handoff_to_sales_pro(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        crm_record_id=payload.crm_record_id,
        delivery_mode=payload.delivery_mode,
        idempotency_key=payload.idempotency_key,
    )


@router.get("/handoffs/sales-pro")
async def list_handoffs(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    return request.app.state.phase2_ops.list_handoffs(user_id=ctx.user_id, workspace_id=ctx.workspace_id)


@router.post("/orders/d2c", status_code=201)
async def create_d2c_order(request: Request, payload: D2COrderIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.phase2_ops.create_d2c_order(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        crm_record_id=payload.crm_record_id,
        lifecycle_entity_id=payload.lifecycle_entity_id,
        quantity=payload.quantity,
        amount_inr=payload.amount_inr,
        idempotency_key=payload.idempotency_key,
    )


@router.post("/lifecycle", status_code=201)
async def create_lifecycle_entity(request: Request, payload: LifecycleCreateIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.phase2_ops.create_lifecycle_entity(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        offer_id=payload.offer_id,
        template_type=payload.template_type,
        name=payload.name,
        capacity_limit=payload.capacity_limit,
        current_count=payload.current_count,
        low_threshold=payload.low_threshold,
    )


@router.get("/lifecycle")
async def list_lifecycle_entities(request: Request, template_type: str | None = None):
    ctx = request.app.state.auth.require_session(request, write=False)
    return request.app.state.phase2_ops.list_lifecycle_entities(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, template_type=template_type
    )


@router.post("/lifecycle/{entity_id}/transition")
async def transition_lifecycle_entity(request: Request, entity_id: str, payload: LifecycleTransitionIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.phase2_ops.transition_lifecycle_entity(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        entity_id=entity_id,
        stage=payload.stage,
        count_delta=payload.count_delta,
        human_approved=payload.human_approved,
        milestone_note=payload.milestone_note,
    )
