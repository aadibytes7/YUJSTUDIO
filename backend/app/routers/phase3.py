"""Phase 3 API: Step 8 Chatbot/Store Locator, Step 7 Goal Auto-Stop, Step 12 A/B & ROI, Step 13 Role Dashboards, Step 14 Retention, Cost Guardrails."""
from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1/phase3", tags=["phase3-intelligence"])


class ChatbotMessageIn(BaseModel):
    message_text: str = Field(..., min_length=1, max_length=2000)
    channel: str = "whatsapp"
    crm_record_id: str | None = None
    city_hint: str | None = None
    pincode_hint: str | None = None


class GoalRuleIn(BaseModel):
    campaign_id: str | None = None
    goal_event: str = "purchase"


class GoalConversionIn(BaseModel):
    contact_identifier: str


class ABExperimentIn(BaseModel):
    campaign_id: str | None = None
    name: str = Field(..., min_length=1, max_length=160)
    variant_a_views: int
    variant_a_conversions: int
    variant_b_views: int
    variant_b_conversions: int


class CostBudgetIn(BaseModel):
    monthly_budget_inr: float
    soft_threshold_pct: int = 80
    primary_model: str = "gemini-2.5-flash"
    fallback_model: str = "gemini-2.5-flash-lite"


class SpendIn(BaseModel):
    amount_inr: float


@router.post("/chatbot/message")
async def chatbot_message(request: Request, payload: ChatbotMessageIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.phase3.handle_chatbot_message(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        message_text=payload.message_text,
        channel=payload.channel,
        crm_record_id=payload.crm_record_id,
        city_hint=payload.city_hint,
        pincode_hint=payload.pincode_hint,
    )


@router.get("/chatbot/conversations")
async def list_chatbot_conversations(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    return request.app.state.phase3.list_chatbot_conversations(user_id=ctx.user_id, workspace_id=ctx.workspace_id)


@router.post("/goals/rules", status_code=201)
async def create_goal_rule(request: Request, payload: GoalRuleIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.phase3.create_goal_rule(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, campaign_id=payload.campaign_id, goal_event=payload.goal_event
    )


@router.post("/goals/rules/{rule_id}/convert")
async def record_goal_conversion(request: Request, rule_id: str, payload: GoalConversionIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.phase3.record_goal_conversion(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, rule_id=rule_id, contact_identifier=payload.contact_identifier
    )


@router.post("/retention/run")
async def run_retention_loop(request: Request):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.phase3.run_retention_loop(user_id=ctx.user_id, workspace_id=ctx.workspace_id)


@router.post("/ab-experiments/evaluate", status_code=201)
async def evaluate_ab(request: Request, payload: ABExperimentIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.phase3.evaluate_ab_experiment(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        campaign_id=payload.campaign_id,
        name=payload.name,
        variant_a_views=payload.variant_a_views,
        variant_a_conversions=payload.variant_a_conversions,
        variant_b_views=payload.variant_b_views,
        variant_b_conversions=payload.variant_b_conversions,
    )


@router.get("/dashboards/{role_view}")
async def get_role_dashboard(request: Request, role_view: str = "marketing"):
    ctx = request.app.state.auth.require_session(request, write=False)
    return request.app.state.phase3.get_role_dashboard(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, role_view=role_view
    )


@router.get("/cost-budget")
async def get_cost_budget(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    return request.app.state.phase3.get_cost_budget(user_id=ctx.user_id, workspace_id=ctx.workspace_id)


@router.post("/cost-budget")
async def configure_cost_budget(request: Request, payload: CostBudgetIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.phase3.configure_cost_budget(
        user_id=ctx.user_id,
        workspace_id=ctx.workspace_id,
        monthly_budget_inr=payload.monthly_budget_inr,
        soft_threshold_pct=payload.soft_threshold_pct,
        primary_model=payload.primary_model,
        fallback_model=payload.fallback_model,
    )


@router.post("/cost-budget/spend")
async def record_api_spend(request: Request, payload: SpendIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="create_edit")
    return request.app.state.phase3.record_api_spend(
        user_id=ctx.user_id, workspace_id=ctx.workspace_id, amount_inr=payload.amount_inr
    )
