"""Subscription tier catalog, usage tracking, entitlement enforcement, and Stripe billing integration."""
from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from urllib.parse import urlsplit
import httpx
from fastapi import HTTPException

from app.config.settings import Config
from app.db.session import DatabaseManager
from app.models.entities import (
    AuditLog,
    BillingEvent,
    Brand,
    InstagramAccount,
    MediaAsset,
    UsageRecord,
    Workspace,
    WorkspaceInvitation,
    WorkspaceMember,
)

PLAN_TIERS = ("STARTER", "PRO", "AGENCY", "ENTERPRISE")


@dataclass(frozen=True)
class PlanLimits:
    tier: str
    display_name: str
    monthly_price_usd: int
    max_social_accounts: int
    max_brands: int
    max_team_members: int
    max_scheduled_posts_monthly: int
    max_ai_generations_monthly: int
    max_media_storage_mb: int
    analytics_history_days: int
    agency_features: bool
    client_review_links: bool


DEFAULT_PLAN_CATALOG: dict[str, PlanLimits] = {
    "STARTER": PlanLimits(
        tier="STARTER",
        display_name="Starter",
        monthly_price_usd=0,
        max_social_accounts=50,
        max_brands=50,
        max_team_members=50,
        max_scheduled_posts_monthly=5000,
        max_ai_generations_monthly=5000,
        max_media_storage_mb=10240,
        analytics_history_days=365,
        agency_features=False,
        client_review_links=False,
    ),
    "PRO": PlanLimits(
        tier="PRO",
        display_name="Pro",
        monthly_price_usd=49,
        max_social_accounts=5,
        max_brands=5,
        max_team_members=10,
        max_scheduled_posts_monthly=200,
        max_ai_generations_monthly=500,
        max_media_storage_mb=2048,
        analytics_history_days=90,
        agency_features=False,
        client_review_links=True,
    ),
    "AGENCY": PlanLimits(
        tier="AGENCY",
        display_name="Agency",
        monthly_price_usd=149,
        max_social_accounts=25,
        max_brands=20,
        max_team_members=30,
        max_scheduled_posts_monthly=2000,
        max_ai_generations_monthly=3000,
        max_media_storage_mb=10240,
        analytics_history_days=365,
        agency_features=True,
        client_review_links=True,
    ),
    "ENTERPRISE": PlanLimits(
        tier="ENTERPRISE",
        display_name="Enterprise",
        monthly_price_usd=499,
        max_social_accounts=250,
        max_brands=150,
        max_team_members=250,
        max_scheduled_posts_monthly=25000,
        max_ai_generations_monthly=25000,
        max_media_storage_mb=102400,
        analytics_history_days=730,
        agency_features=True,
        client_review_links=True,
    ),
}


def serialize_plan_limits(p: PlanLimits) -> dict[str, Any]:
    return {
        "tier": p.tier,
        "display_name": p.display_name,
        "monthly_price_usd": p.monthly_price_usd,
        "limits": {
            "social_accounts": p.max_social_accounts,
            "brands": p.max_brands,
            "team_members": p.max_team_members,
            "scheduled_posts_monthly": p.max_scheduled_posts_monthly,
            "ai_generations_monthly": p.max_ai_generations_monthly,
            "media_storage_mb": p.max_media_storage_mb,
            "analytics_history_days": p.analytics_history_days,
        },
        "features": {
            "agency_features": p.agency_features,
            "client_review_links": p.client_review_links,
        },
    }


def _recommended_next_tier(current: str, feature: str = "") -> str:
    if feature == "agency_features":
        return "AGENCY"
    idx = PLAN_TIERS.index(current) if current in PLAN_TIERS else 0
    return PLAN_TIERS[min(idx + 1, len(PLAN_TIERS) - 1)]


class BillingService:
    """Enforces workspace entitlements, tracks usage, and integrates Stripe billing honestly."""

    def __init__(
        self,
        config: Config,
        db: DatabaseManager,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.config = config
        self.db = db
        self.transport = transport

    def get_catalog(self) -> dict[str, PlanLimits]:
        catalog = dict(DEFAULT_PLAN_CATALOG)
        if self.config.plan_limits_json:
            try:
                overrides = json.loads(self.config.plan_limits_json)
                if isinstance(overrides, dict):
                    for tier, patch in overrides.items():
                        t_up = tier.upper()
                        if t_up in catalog and isinstance(patch, dict):
                            cur = catalog[t_up]
                            catalog[t_up] = PlanLimits(
                                tier=t_up,
                                display_name=str(patch.get("display_name", cur.display_name)),
                                monthly_price_usd=int(patch.get("monthly_price_usd", cur.monthly_price_usd)),
                                max_social_accounts=int(patch.get("max_social_accounts", cur.max_social_accounts)),
                                max_brands=int(patch.get("max_brands", cur.max_brands)),
                                max_team_members=int(patch.get("max_team_members", cur.max_team_members)),
                                max_scheduled_posts_monthly=int(patch.get("max_scheduled_posts_monthly", cur.max_scheduled_posts_monthly)),
                                max_ai_generations_monthly=int(patch.get("max_ai_generations_monthly", cur.max_ai_generations_monthly)),
                                max_media_storage_mb=int(patch.get("max_media_storage_mb", cur.max_media_storage_mb)),
                                analytics_history_days=int(patch.get("analytics_history_days", cur.analytics_history_days)),
                                agency_features=bool(patch.get("agency_features", cur.agency_features)),
                                client_review_links=bool(patch.get("client_review_links", cur.client_review_links)),
                            )
            except Exception:
                pass
        return catalog

    def get_effective_limits(self, workspace: Workspace) -> PlanLimits:
        catalog = self.get_catalog()
        tier = workspace.plan_tier if workspace.plan_tier in catalog else "STARTER"
        base = catalog[tier]
        custom = workspace.billing_limits_json or {}
        if not custom:
            return base
        return PlanLimits(
            tier=tier,
            display_name=base.display_name,
            monthly_price_usd=base.monthly_price_usd,
            max_social_accounts=int(custom.get("max_social_accounts", base.max_social_accounts)),
            max_brands=int(custom.get("max_brands", base.max_brands)),
            max_team_members=int(custom.get("max_team_members", base.max_team_members)),
            max_scheduled_posts_monthly=int(custom.get("max_scheduled_posts_monthly", base.max_scheduled_posts_monthly)),
            max_ai_generations_monthly=int(custom.get("max_ai_generations_monthly", base.max_ai_generations_monthly)),
            max_media_storage_mb=int(custom.get("max_media_storage_mb", base.max_media_storage_mb)),
            analytics_history_days=int(custom.get("analytics_history_days", base.analytics_history_days)),
            agency_features=bool(custom.get("agency_features", base.agency_features)),
            client_review_links=bool(custom.get("client_review_links", base.client_review_links)),
        )

    def get_workspace_usage(self, workspace_id: str) -> dict[str, Any]:
        month_key = datetime.now(timezone.utc).strftime("%Y-%m")
        with self.db.session(workspace_id=workspace_id) as db:
            wks = db.query(Workspace).filter(Workspace.id == workspace_id).first()
            if not wks:
                raise HTTPException(404, "Workspace not found")
            limits = self.get_effective_limits(wks)

            brands_count = db.query(Brand).filter(Brand.workspace_id == workspace_id).count()
            accounts_count = (
                db.query(InstagramAccount)
                .filter(
                    InstagramAccount.workspace_id == workspace_id,
                    InstagramAccount.eligible.is_(True),
                    InstagramAccount.status == "connected",
                )
                .count()
            )
            members_count = (
                db.query(WorkspaceMember)
                .filter(WorkspaceMember.workspace_id == workspace_id, WorkspaceMember.status == "active")
                .count()
            )
            pending_invites = (
                db.query(WorkspaceInvitation)
                .filter(WorkspaceInvitation.workspace_id == workspace_id, WorkspaceInvitation.status == "pending")
                .count()
            )
            media_bytes = sum(
                int(a.size_bytes or 0)
                for a in db.query(MediaAsset.size_bytes)
                .filter(MediaAsset.workspace_id == workspace_id, MediaAsset.status != "deleted")
                .all()
            )
            ai_used = sum(
                int(u.quantity or 0)
                for u in db.query(UsageRecord.quantity)
                .filter(
                    UsageRecord.workspace_id == workspace_id,
                    UsageRecord.metric == "ai_generations",
                    UsageRecord.period_month == month_key,
                )
                .all()
            )
            sched_used = sum(
                int(u.quantity or 0)
                for u in db.query(UsageRecord.quantity)
                .filter(
                    UsageRecord.workspace_id == workspace_id,
                    UsageRecord.metric == "scheduled_posts",
                    UsageRecord.period_month == month_key,
                )
                .all()
            )

            return {
                "workspace_id": wks.id,
                "plan_tier": wks.plan_tier,
                "subscription_status": wks.subscription_status,
                "stripe_configured": bool(self.config.stripe_secret_key),
                "period_month": month_key,
                "limits": serialize_plan_limits(limits)["limits"],
                "features": serialize_plan_limits(limits)["features"],
                "usage": {
                    "brands": brands_count,
                    "social_accounts": accounts_count,
                    "team_members": members_count + pending_invites,
                    "active_members": members_count,
                    "pending_invitations": pending_invites,
                    "scheduled_posts_monthly": sched_used,
                    "ai_generations_monthly": ai_used,
                    "media_storage_mb": round(media_bytes / (1024 * 1024), 2),
                },
            }

    def check_quota(
        self,
        workspace_id: str | None,
        *,
        metric: str,
        increment: int = 1,
        feature: str | None = None,
    ) -> None:
        """Enforces workspace plan entitlements. Raises HTTP 402 with structured upgrade prompt on exceed."""
        if not workspace_id:
            return
        info = self.get_workspace_usage(workspace_id)
        tier = info["plan_tier"]
        limits = info["limits"]
        features = info["features"]
        usage = info["usage"]

        if feature and not features.get(feature, False):
            rec_tier = _recommended_next_tier(tier, feature=feature)
            raise HTTPException(
                402,
                detail={
                    "code": "FEATURE_UPGRADE_REQUIRED",
                    "feature": feature,
                    "plan_tier": tier,
                    "recommended_tier": rec_tier,
                    "upgrade_required": True,
                    "message": f"Feature '{feature}' requires {rec_tier} plan or higher (current plan: {tier}).",
                },
            )

        if metric == "media_storage_mb":
            projected = usage["media_storage_mb"] + (increment / (1024 * 1024))
            cap = limits["media_storage_mb"]
            if projected > cap:
                rec_tier = _recommended_next_tier(tier)
                raise HTTPException(
                    402,
                    detail={
                        "code": "QUOTA_EXCEEDED",
                        "metric": "media_storage_mb",
                        "limit": cap,
                        "current": usage["media_storage_mb"],
                        "plan_tier": tier,
                        "recommended_tier": rec_tier,
                        "upgrade_required": True,
                        "message": f"Media storage quota exceeded ({usage['media_storage_mb']}/{cap} MB on {tier}). Upgrade to {rec_tier}.",
                    },
                )
            return

        if metric in limits and metric in usage:
            cur_val = usage[metric]
            cap_val = limits[metric]
            if cur_val + increment > cap_val:
                rec_tier = _recommended_next_tier(tier)
                raise HTTPException(
                    402,
                    detail={
                        "code": "QUOTA_EXCEEDED",
                        "metric": metric,
                        "limit": cap_val,
                        "current": cur_val,
                        "plan_tier": tier,
                        "recommended_tier": rec_tier,
                        "upgrade_required": True,
                        "message": f"{metric.replace('_', ' ').title()} limit reached ({cur_val}/{cap_val} on {tier}). Upgrade to {rec_tier}.",
                    },
                )

    def record_usage(
        self,
        workspace_id: str | None,
        *,
        user_id: str | None,
        metric: str,
        quantity: int = 1,
        metadata: dict | None = None,
    ) -> None:
        if not workspace_id:
            return
        month_key = datetime.now(timezone.utc).strftime("%Y-%m")
        with self.db.session(workspace_id=workspace_id) as db:
            db.add(
                UsageRecord(
                    workspace_id=workspace_id,
                    user_id=user_id,
                    metric=metric,
                    quantity=quantity,
                    period_month=month_key,
                    metadata_json=metadata or {},
                )
            )

    def _stripe_price_id(self, target_tier: str) -> str:
        raw = self.config.stripe_price_ids_json
        if not raw:
            return ""
        try:
            mapping = json.loads(raw)
            return str(mapping.get(target_tier.upper()) or "")
        except Exception:
            return ""

    async def create_checkout_session(
        self,
        *,
        workspace_id: str,
        user_id: str,
        target_tier: str,
        success_url: str,
        cancel_url: str,
    ) -> dict[str, Any]:
        tier = target_tier.strip().upper()
        if tier not in PLAN_TIERS or tier == "STARTER":
            raise HTTPException(400, "Choose a paid subscription tier: PRO, AGENCY, or ENTERPRISE")

        for label, u in (("success_url", success_url), ("cancel_url", cancel_url)):
            parsed = urlsplit((u or "").strip())
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                raise HTTPException(400, f"{label} must be a valid http(s) URL")

        if not self.config.stripe_secret_key:
            raise HTTPException(
                503,
                "Stripe billing is not configured on this server (missing STRIPE_SECRET_KEY). "
                "Paid subscriptions cannot be activated without payment provider confirmation.",
            )

        price_id = self._stripe_price_id(tier)
        if not price_id:
            raise HTTPException(
                503,
                f"Stripe Price ID is not configured for {tier} tier (STRIPE_PRICE_IDS_JSON).",
            )

        with self.db.session(workspace_id=workspace_id) as db:
            wks = db.query(Workspace).filter(Workspace.id == workspace_id).first()
            if not wks:
                raise HTTPException(404, "Workspace not found")
            cust_id = wks.stripe_customer_id

        form_data = {
            "mode": "subscription",
            "success_url": success_url,
            "cancel_url": cancel_url,
            "line_items[0][price]": price_id,
            "line_items[0][quantity]": "1",
            "metadata[workspace_id]": workspace_id,
            "metadata[target_tier]": tier,
            "metadata[initiated_by_user_id]": user_id,
        }
        if cust_id:
            form_data["customer"] = cust_id

        async with httpx.AsyncClient(
            timeout=20.0, transport=self.transport, follow_redirects=False
        ) as client:
            resp = await client.post(
                "https://api.stripe.com/v1/checkout/sessions",
                headers={"Authorization": f"Bearer {self.config.stripe_secret_key}"},
                data=form_data,
            )

        data = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
        if resp.status_code not in (200, 201) or not data.get("url"):
            msg = data.get("error", {}).get("message", "Stripe Checkout session creation failed")
            raise HTTPException(502, f"Payment provider error: {msg}")

        return {
            "session_id": data.get("id"),
            "checkout_url": data.get("url"),
            "target_tier": tier,
            "status": "pending_payment",
        }

    def verify_stripe_signature(self, payload: bytes, sig_header: str) -> None:
        secret = self.config.stripe_webhook_secret
        if not secret:
            raise HTTPException(503, "STRIPE_WEBHOOK_SECRET is not configured")
        if not sig_header:
            raise HTTPException(403, "Missing Stripe-Signature header")

        parts = dict(item.split("=", 1) for item in sig_header.split(",") if "=" in item)
        timestamp = parts.get("t", "")
        v1 = parts.get("v1", "")
        if not timestamp or not v1:
            raise HTTPException(403, "Malformed Stripe-Signature header")

        signed_payload = f"{timestamp}.{payload.decode('utf-8')}".encode("utf-8")
        expected = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, v1):
            raise HTTPException(403, "Invalid Stripe webhook signature")

    def handle_stripe_webhook(self, raw_body: bytes, sig_header: str) -> dict[str, Any]:
        self.verify_stripe_signature(raw_body, sig_header)
        try:
            event = json.loads(raw_body.decode("utf-8"))
        except Exception as exc:
            raise HTTPException(400, "Invalid webhook JSON payload") from exc

        evt_id = str(event.get("id") or hashlib.sha256(raw_body).hexdigest())
        evt_type = str(event.get("type") or "")
        obj = (event.get("data") or {}).get("object") or {}
        metadata = obj.get("metadata") or {}
        wks_id = metadata.get("workspace_id")

        with self.db.session(system_worker=True) as db:
            dup = db.query(BillingEvent).filter(BillingEvent.provider_event_id == evt_id).first()
            if dup:
                return {"status": "duplicate_ignored", "event_id": evt_id}

            wks = None
            if wks_id:
                wks = db.query(Workspace).filter(Workspace.id == wks_id).first()
            elif obj.get("subscription"):
                wks = db.query(Workspace).filter(Workspace.stripe_subscription_id == str(obj["subscription"])).first()
            elif obj.get("customer"):
                wks = db.query(Workspace).filter(Workspace.stripe_customer_id == str(obj["customer"])).first()

            if wks:
                if evt_type == "checkout.session.completed":
                    target_tier = str(metadata.get("target_tier") or "").upper()
                    if target_tier in PLAN_TIERS:
                        wks.plan_tier = target_tier
                    wks.subscription_status = "active"
                    if obj.get("customer"):
                        wks.stripe_customer_id = str(obj["customer"])
                    if obj.get("subscription"):
                        wks.stripe_subscription_id = str(obj["subscription"])
                elif evt_type == "customer.subscription.updated":
                    st = str(obj.get("status") or wks.subscription_status)
                    wks.subscription_status = st
                    target_tier = str(metadata.get("target_tier") or "").upper()
                    if target_tier in PLAN_TIERS:
                        wks.plan_tier = target_tier
                elif evt_type == "customer.subscription.deleted":
                    wks.plan_tier = "STARTER"
                    wks.subscription_status = "canceled"
                elif evt_type == "invoice.payment_failed":
                    wks.subscription_status = "past_due"

                db.add(
                    AuditLog(
                        workspace_id=wks.id,
                        actor_type="stripe_webhook",
                        action=f"billing_{evt_type.replace('.', '_')}",
                        resource_type="workspace",
                        resource_id=wks.id,
                        metadata_json={"plan_tier": wks.plan_tier, "subscription_status": wks.subscription_status},
                    )
                )

            db.add(
                BillingEvent(
                    workspace_id=wks.id if wks else None,
                    provider="stripe",
                    provider_event_id=evt_id,
                    event_type=evt_type,
                    payload_json=event,
                    status="processed",
                )
            )
            db.flush()
            return {"status": "processed", "event_id": evt_id, "workspace_id": wks.id if wks else None}
