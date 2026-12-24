"""Phase 3: Step 8 AI Chatbot & Store Locator, Step 7 Goal Auto-Stop, Step 12/13 ROI & Role Dashboards, Step 14 Retention, Cost Guardrails."""
from __future__ import annotations

import math
import re
from typing import Any

from fastapi import HTTPException

from app.db.session import DatabaseManager
from app.models.entities import (
    ABExperiment,
    Campaign,
    ChatbotConversation,
    CostBudgetPolicy,
    CRMRecord,
    D2COrder,
    FieldLeadCapture,
    FieldTask,
    GoalCampaignRule,
    LifecycleEntity,
    Offer,
    SalesProHandoff,
)
from app.repositories.base import get_owned, list_owned
from app.services.event_bus_service import EcosystemService

SENSITIVE_KEYWORDS = ("counselling", "counseling", "admission", "complaint", "refund", "legal", "cancel order", "dispute")
LOCATOR_KEYWORDS = ("near", "store", "locator", "dealer", "retailer", "shop", "kahan", "where to buy", "pincode")
ROLE_VIEWS = ("marketing", "sales", "gurukul_ops", "startup_studio", "field_team")


class Phase3IntelligenceService:
    """Implements Steps 7, 8, 12, 13, 14 and Engineering Cost Guardrails."""

    def __init__(self, db: DatabaseManager, ecosystem: EcosystemService) -> None:
        self.db = db
        self.ecosystem = ecosystem

    # ---------- Engineering Standard #8: Cost Guardrails ----------
    def _active_model(self, db, user_id: str, workspace_id: str | None) -> tuple[str, CostBudgetPolicy | None]:
        pol = (
            db.query(CostBudgetPolicy)
            .filter(CostBudgetPolicy.user_id == user_id)
            .order_by(CostBudgetPolicy.updated_at.desc())
            .first()
        )
        if not pol:
            return "gemini-2.5-flash", None
        return (pol.fallback_model if pol.hard_limit_fallback_active else pol.primary_model), pol

    @staticmethod
    def _serialize_budget(p: CostBudgetPolicy) -> dict[str, Any]:
        spent = float(p.spent_inr or 0.0)
        budget = float(p.monthly_budget_inr or 0.0)
        pct = round((spent / budget) * 100, 1) if budget > 0 else 100.0
        return {
            "id": p.id,
            "monthly_budget_inr": budget,
            "spent_inr": round(spent, 2),
            "utilization_pct": pct,
            "soft_threshold_pct": p.soft_threshold_pct,
            "primary_model": p.primary_model,
            "fallback_model": p.fallback_model,
            "active_model": p.fallback_model if p.hard_limit_fallback_active else p.primary_model,
            "soft_alert_triggered": p.soft_alert_triggered,
            "hard_limit_fallback_active": p.hard_limit_fallback_active,
        }

    def configure_cost_budget(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        monthly_budget_inr: float,
        soft_threshold_pct: int = 80,
        primary_model: str = "gemini-2.5-flash",
        fallback_model: str = "gemini-2.5-flash-lite",
    ) -> dict[str, Any]:
        if monthly_budget_inr <= 0:
            raise HTTPException(400, "monthly_budget_inr must be > 0")
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            pol = db.query(CostBudgetPolicy).filter(CostBudgetPolicy.user_id == user_id).first()
            if not pol:
                pol = CostBudgetPolicy(user_id=user_id, workspace_id=workspace_id, spent_inr=0.0)
                db.add(pol)
            pol.monthly_budget_inr = float(monthly_budget_inr)
            pol.soft_threshold_pct = max(1, min(99, soft_threshold_pct))
            pol.primary_model = primary_model
            pol.fallback_model = fallback_model
            spent = float(pol.spent_inr or 0.0)
            pct = (spent / pol.monthly_budget_inr) * 100
            pol.soft_alert_triggered = pct >= pol.soft_threshold_pct
            pol.hard_limit_fallback_active = spent >= pol.monthly_budget_inr
            db.flush()
            return self._serialize_budget(pol)

    def record_api_spend(self, *, user_id: str, workspace_id: str | None = None, amount_inr: float) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            pol = db.query(CostBudgetPolicy).filter(CostBudgetPolicy.user_id == user_id).first()
            if not pol:
                pol = CostBudgetPolicy(user_id=user_id, workspace_id=workspace_id, spent_inr=0.0, monthly_budget_inr=5000.0)
                db.add(pol)
            pol.spent_inr = max(0.0, float(pol.spent_inr or 0.0) + float(amount_inr))
            budget = float(pol.monthly_budget_inr or 0.0)
            pct = (pol.spent_inr / budget) * 100 if budget > 0 else 100.0
            pol.soft_alert_triggered = pct >= (pol.soft_threshold_pct or 80)
            pol.hard_limit_fallback_active = pol.spent_inr >= budget
            db.flush()
            return self._serialize_budget(pol)

    def get_cost_budget(self, *, user_id: str, workspace_id: str | None = None) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            pol = db.query(CostBudgetPolicy).filter(CostBudgetPolicy.user_id == user_id).first()
            if not pol:
                pol = CostBudgetPolicy(user_id=user_id, workspace_id=workspace_id)
                db.add(pol)
                db.flush()
            return self._serialize_budget(pol)

    # ---------- Step 8: AI Chatbot & "Find Yuj" Store Locator ----------
    def handle_chatbot_message(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        message_text: str,
        channel: str = "whatsapp",
        crm_record_id: str | None = None,
        city_hint: str | None = None,
        pincode_hint: str | None = None,
    ) -> dict[str, Any]:
        text_clean = message_text.strip()
        if not text_clean:
            raise HTTPException(400, "message_text cannot be empty")
        lower = text_clean.lower()

        with self.db.session(user_id, workspace_id=workspace_id) as db:
            model_used, _ = self._active_model(db, user_id, workspace_id)
            stores: list[dict[str, Any]] = []
            handoff_required = False
            handoff_reason = None

            if any(kw in lower for kw in SENSITIVE_KEYWORDS):
                intent = "sensitive_escalation"
                confidence = 0.72
                handoff_required = True
                handoff_reason = "Sensitive topic (counselling/admissions/complaint/refund) requires human agent"
                reply = "Connecting you with a YUJ specialist right away so we can assist you accurately."
            elif any(kw in lower for kw in LOCATOR_KEYWORDS):
                intent = "store_locator"
                confidence = 0.94
                pin_match = re.search(r"\b\d{6}\b", lower)
                pin = pincode_hint or (pin_match.group(0) if pin_match else None)
                city = (city_hint or "").strip().lower()
                b2b = [r for r in list_owned(db, CRMRecord, user_id, workspace_id=workspace_id) if r.account_type == "b2b"]
                matched = []
                for r in b2b:
                    rc = (r.location_city or "").strip().lower()
                    rp = (r.location_pincode or "").strip()
                    if (pin and rp == pin) or (city and city in rc) or (rc and rc in lower):
                        matched.append({"id": r.id, "name": r.full_name, "city": r.location_city, "pincode": r.location_pincode, "contact": r.phone_or_email})
                if not matched and not pin and not city:
                    matched = [{"id": r.id, "name": r.full_name, "city": r.location_city, "pincode": r.location_pincode, "contact": r.phone_or_email} for r in b2b[:5]]
                stores = matched[:5]
                if stores:
                    names = ", ".join(f"{s['name']} ({s['city'] or s['pincode'] or 'Partner'})" for s in stores)
                    reply = f"Nearest YUJ authorized partners: {names}."
                else:
                    confidence = 0.78
                    handoff_required = True
                    handoff_reason = "No matching partner found in requested city/pincode"
                    reply = "I couldn't find an authorized dealer in that exact area—routing you to our field team."
            elif any(kw in lower for kw in ("price", "cost", "gurukul", "batch", "product", "crack filler", "masala")):
                intent = "offer_inquiry"
                confidence = 0.91
                offers = list_owned(db, Offer, user_id, workspace_id=workspace_id)
                active_names = ", ".join(o.name for o in offers[:3]) or "YUJ Products & Gurukul Programs"
                reply = f"Thanks for reaching out! We currently offer {active_names}. Share your city or requirement and our team will assist."
            else:
                intent = "general_unknown"
                confidence = 0.65
                handoff_required = True
                handoff_reason = "Confidence below 85% threshold"
                reply = "Let me connect you with a human team member to give you the exact answer."

            conv = ChatbotConversation(
                user_id=user_id,
                workspace_id=workspace_id,
                crm_record_id=crm_record_id,
                channel=channel,
                message_text=text_clean,
                detected_intent=intent,
                confidence_score=confidence,
                reply_text=reply,
                handoff_required=handoff_required,
                handoff_reason=handoff_reason,
                store_results_json=stores,
                model_used=model_used,
            )
            db.add(conv)
            db.flush()
            out = {
                "id": conv.id,
                "channel": conv.channel,
                "detected_intent": conv.detected_intent,
                "confidence_score": conv.confidence_score,
                "reply_text": conv.reply_text,
                "handoff_required": conv.handoff_required,
                "handoff_reason": conv.handoff_reason,
                "store_results": conv.store_results_json,
                "model_used": conv.model_used,
                "created_at": conv.created_at.isoformat() if conv.created_at else None,
            }
        self.ecosystem.publish_event(
            user_id=user_id,
            workspace_id=workspace_id,
            event_type="message.received",
            idempotency_key=f"message.received:{out['id']}",
            source_domain="step_8",
            entity_type="chatbot_conversation",
            entity_id=out["id"],
            payload={"intent": out["detected_intent"], "handoff_required": out["handoff_required"], "model_used": out["model_used"]},
        )
        return out

    def list_chatbot_conversations(self, *, user_id: str, workspace_id: str | None = None) -> list[dict[str, Any]]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            rows = list_owned(db, ChatbotConversation, user_id, workspace_id=workspace_id, limit=50)
            return [
                {
                    "id": c.id,
                    "channel": c.channel,
                    "message_text": c.message_text,
                    "detected_intent": c.detected_intent,
                    "confidence_score": c.confidence_score,
                    "reply_text": c.reply_text,
                    "handoff_required": c.handoff_required,
                    "handoff_reason": c.handoff_reason,
                    "store_results": c.store_results_json or [],
                    "model_used": c.model_used,
                    "created_at": c.created_at.isoformat() if c.created_at else None,
                }
                for c in rows
            ]

    # ---------- Step 7: Goal-Based Auto-Stop & Step 14 Retention Loop ----------
    def create_goal_rule(self, *, user_id: str, workspace_id: str | None = None, campaign_id: str | None = None, goal_event: str = "purchase") -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            rule = GoalCampaignRule(
                user_id=user_id,
                workspace_id=workspace_id,
                campaign_id=campaign_id,
                goal_event=goal_event,
                stopped_contacts_json=[],
                is_active=True,
            )
            db.add(rule)
            db.flush()
            return {"id": rule.id, "campaign_id": rule.campaign_id, "goal_event": rule.goal_event, "stopped_contacts": []}

    def record_goal_conversion(self, *, user_id: str, workspace_id: str | None = None, rule_id: str, contact_identifier: str) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            rule = get_owned(db, GoalCampaignRule, rule_id, user_id, workspace_id=workspace_id)
            if not rule:
                raise HTTPException(404, "Goal rule not found")
            stopped = list(rule.stopped_contacts_json or [])
            if contact_identifier not in stopped:
                stopped.append(contact_identifier)
                rule.stopped_contacts_json = stopped
                db.flush()
            return {"id": rule.id, "goal_event": rule.goal_event, "stopped_contacts": stopped, "promo_stopped": True}

    def run_retention_loop(self, *, user_id: str, workspace_id: str | None = None) -> dict[str, Any]:
        """Step 14: Generates Gurukul Alumni->Mentor and B2B/B2C Reorder follow-up recommendations."""
        actions = []
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            for r in list_owned(db, CRMRecord, user_id, workspace_id=workspace_id):
                if r.account_type == "b2b" and r.stage in ("active_partner", "reorder_cycle"):
                    actions.append({"crm_record_id": r.id, "full_name": r.full_name, "loop": "b2b_reorder_reminder", "suggested_action": "Send new stock & reorder reminder"})
                elif r.account_type == "b2c" and r.stage in ("converted", "retention"):
                    actions.append({"crm_record_id": r.id, "full_name": r.full_name, "loop": "b2c_repeat_nurture", "suggested_action": "Send post-purchase care & referral invite"})
                elif r.account_type == "startup_mentor" and r.stage in ("graduate", "alumni"):
                    actions.append({"crm_record_id": r.id, "full_name": r.full_name, "loop": "gurukul_contribution_loop", "suggested_action": "Invite Graduate to Gurukul Alumni & Mentor pool"})
        return {"generated_count": len(actions), "actions": actions}

    # ---------- Step 12: A/B Statistical Significance ----------
    def evaluate_ab_experiment(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        campaign_id: str | None = None,
        name: str,
        variant_a_views: int,
        variant_a_conversions: int,
        variant_b_views: int,
        variant_b_conversions: int,
    ) -> dict[str, Any]:
        if variant_a_views <= 0 or variant_b_views <= 0:
            raise HTTPException(400, "Both variants must have > 0 views")
        p_a = variant_a_conversions / variant_a_views
        p_b = variant_b_conversions / variant_b_views
        p_pool = (variant_a_conversions + variant_b_conversions) / (variant_a_views + variant_b_views)
        se = math.sqrt(max(1e-12, p_pool * (1.0 - p_pool) * (1.0 / variant_a_views + 1.0 / variant_b_views)))
        z = abs(p_a - p_b) / se if se > 0 else 0.0
        p_val = round(max(0.0, min(1.0, math.erfc(z / math.sqrt(2.0)))), 6)
        significant = p_val < 0.05
        winner = ("A" if p_a > p_b else "B") if significant else "inconclusive"
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            exp = ABExperiment(
                user_id=user_id,
                workspace_id=workspace_id,
                campaign_id=campaign_id,
                name=name.strip(),
                variant_a_views=variant_a_views,
                variant_a_conversions=variant_a_conversions,
                variant_b_views=variant_b_views,
                variant_b_conversions=variant_b_conversions,
                winner=winner,
                p_value=p_val,
                is_significant=significant,
            )
            db.add(exp)
            db.flush()
            return {
                "id": exp.id,
                "name": exp.name,
                "rate_a_pct": round(p_a * 100, 2),
                "rate_b_pct": round(p_b * 100, 2),
                "p_value": exp.p_value,
                "is_significant": exp.is_significant,
                "winner": exp.winner,
            }

    # ---------- Step 13: Role-Based Dashboards ----------
    def get_role_dashboard(self, *, user_id: str, workspace_id: str | None = None, role_view: str = "marketing") -> dict[str, Any]:
        if role_view not in ROLE_VIEWS:
            raise HTTPException(400, f"Invalid role_view '{role_view}'. Allowed: {', '.join(ROLE_VIEWS)}")
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            campaigns = list_owned(db, Campaign, user_id, workspace_id=workspace_id)
            field_leads = list_owned(db, FieldLeadCapture, user_id, workspace_id=workspace_id)
            crm = list_owned(db, CRMRecord, user_id, workspace_id=workspace_id)
            tasks = list_owned(db, FieldTask, user_id, workspace_id=workspace_id)
            handoffs = list_owned(db, SalesProHandoff, user_id, workspace_id=workspace_id)
            orders = list_owned(db, D2COrder, user_id, workspace_id=workspace_id)
            lifecycles = list_owned(db, LifecycleEntity, user_id, workspace_id=workspace_id)
            ab_exps = list_owned(db, ABExperiment, user_id, workspace_id=workspace_id)

            d2c_revenue = sum(o.amount_inr for o in orders if o.status == "paid")
            offline_attributed = sum(1 for f in field_leads if f.attribution_code) + sum(1 for c in crm if c.attribution_code)
            gurukul_batches = [item for item in lifecycles if item.template_type == "gurukul_batch"]
            startups = [item for item in lifecycles if item.template_type == "startup_venture"]
            low_stock = [item for item in lifecycles if item.template_type == "product_stock" and item.stage in ("low_stock", "out_of_stock")]

            return {
                "role_view": role_view,
                "marketing": {
                    "campaigns_count": len(campaigns),
                    "offline_qr_attributed_leads": offline_attributed,
                    "ab_experiments_count": len(ab_exps),
                },
                "sales": {
                    "b2b_accounts": sum(1 for c in crm if c.account_type == "b2b"),
                    "sales_pro_handoffs_sent": sum(1 for h in handoffs if h.status == "sent"),
                    "d2c_orders_count": len(orders),
                    "d2c_revenue_inr": d2c_revenue,
                },
                "gurukul_ops": {
                    "batches_total": len(gurukul_batches),
                    "batches_seats_full": sum(1 for b in gurukul_batches if b.stage == "seats_full"),
                    "ads_auto_paused": sum(1 for b in gurukul_batches if b.ads_paused),
                },
                "startup_studio": {
                    "ventures_total": len(startups),
                    "mentors_count": sum(1 for c in crm if c.account_type == "startup_mentor"),
                    "low_stock_alerts": len(low_stock),
                },
                "field_team": {
                    "tasks_total": len(tasks),
                    "tasks_completed": sum(1 for t in tasks if t.status == "completed"),
                    "tasks_escalated": sum(1 for t in tasks if t.status == "escalated"),
                    "field_leads_captured": len(field_leads),
                },
            }
