"""SaaS Subscription Catalog, Usage Entitlements & Stripe Webhook Endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.schemas.api import CheckoutSessionIn
from app.services.billing_service import PLAN_TIERS, serialize_plan_limits

router = APIRouter(tags=["billing-entitlements"])


@router.get("/api/v1/billing/plans")
async def list_subscription_plans(request: Request):
    request.app.state.auth.require_session(request, write=False)
    catalog = request.app.state.billing.get_catalog()
    return {
        "plans": [serialize_plan_limits(catalog[t]) for t in PLAN_TIERS],
        "stripe_configured": bool(request.app.state.config.stripe_secret_key),
    }


@router.get("/api/v1/billing/entitlements")
async def workspace_entitlements(request: Request):
    ctx = request.app.state.auth.require_session(request, write=False)
    if not ctx.workspace_id:
        raise HTTPException(400, "No active workspace")
    return request.app.state.billing.get_workspace_usage(ctx.workspace_id)


@router.post("/api/v1/billing/checkout-session")
async def create_stripe_checkout(request: Request, payload: CheckoutSessionIn):
    ctx = request.app.state.auth.require_session(request, write=True, capability="manage_billing")
    if not ctx.workspace_id:
        raise HTTPException(400, "No active workspace")
    return await request.app.state.billing.create_checkout_session(
        workspace_id=ctx.workspace_id,
        user_id=ctx.user_id,
        target_tier=payload.target_tier,
        success_url=payload.success_url,
        cancel_url=payload.cancel_url,
    )


@router.post("/api/v1/webhooks/stripe")
async def stripe_webhook(request: Request):
    raw_body = await request.body()
    sig = request.headers.get("Stripe-Signature", "")
    return request.app.state.billing.handle_stripe_webhook(raw_body, sig)
