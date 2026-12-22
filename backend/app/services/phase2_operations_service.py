"""Phase 2 Operations: Step 9 CRM & Field Tasks, Step 10 Sales Pro Handoff & D2C Orders, Step 11 3-Template Lifecycle Engine."""
from __future__ import annotations

from datetime import datetime, timezone
import secrets
from typing import Any

from fastapi import HTTPException

from app.db.session import DatabaseManager
from app.models.entities import (
    CRMRecord,
    D2COrder,
    FieldTask,
    LifecycleEntity,
    Offer,
    Persona,
    SalesProHandoff,
)
from app.repositories.base import get_owned, list_owned
from app.services.event_bus_service import EcosystemService

CRM_ACCOUNT_TYPES = ("b2c", "b2b", "startup_mentor")
FIELD_TASK_STATES = ("created", "assigned", "accepted", "visit_planned", "completed", "overdue", "escalated")
LIFECYCLE_TEMPLATES = ("gurukul_batch", "startup_venture", "product_stock")
STARTUP_HUMAN_GATED_STAGES = ("screening", "validation", "prototype_mvp", "incubation", "business_launch")


class Phase2OperationsService:
    """Implements Steps 9, 10, and 11 connected to the Step 6 Event Bus."""

    def __init__(self, db: DatabaseManager, ecosystem: EcosystemService) -> None:
        self.db = db
        self.ecosystem = ecosystem

    @staticmethod
    def _serialize_crm(r: CRMRecord) -> dict[str, Any]:
        return {
            "id": r.id,
            "account_type": r.account_type,
            "full_name": r.full_name,
            "phone_or_email": r.phone_or_email,
            "persona_id": r.persona_id,
            "offer_id": r.offer_id,
            "attribution_code": r.attribution_code,
            "stage": r.stage,
            "lead_score": r.lead_score,
            "consent_granted": r.consent_granted,
            "location_city": r.location_city,
            "location_pincode": r.location_pincode,
            "mentor_skills": r.mentor_skills_json or [],
            "matched_mentor_id": r.matched_mentor_id,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }

    @staticmethod
    def _serialize_task(t: FieldTask) -> dict[str, Any]:
        return {
            "id": t.id,
            "crm_record_id": t.crm_record_id,
            "assigned_to": t.assigned_to,
            "title": t.title,
            "notes": t.notes,
            "status": t.status,
            "due_at": t.due_at.isoformat() if t.due_at else None,
            "escalated_at": t.escalated_at.isoformat() if t.escalated_at else None,
            "outcome": t.outcome,
            "created_at": t.created_at.isoformat() if t.created_at else None,
        }

    @staticmethod
    def _serialize_handoff(h: SalesProHandoff) -> dict[str, Any]:
        return {
            "id": h.id,
            "crm_record_id": h.crm_record_id,
            "idempotency_key": h.idempotency_key,
            "delivery_mode": h.delivery_mode,
            "status": h.status,
            "payload": h.payload_json or {},
            "created_at": h.created_at.isoformat() if h.created_at else None,
            "sent_at": h.sent_at.isoformat() if h.sent_at else None,
        }

    @staticmethod
    def _serialize_lifecycle(e: LifecycleEntity) -> dict[str, Any]:
        return {
            "id": e.id,
            "offer_id": e.offer_id,
            "template_type": e.template_type,
            "name": e.name,
            "stage": e.stage,
            "capacity_limit": e.capacity_limit,
            "current_count": e.current_count,
            "low_threshold": e.low_threshold,
            "ads_paused": e.ads_paused,
            "milestones": e.milestones_json or [],
            "created_at": e.created_at.isoformat() if e.created_at else None,
            "updated_at": e.updated_at.isoformat() if e.updated_at else None,
        }

    @staticmethod
    def _serialize_order(o: D2COrder) -> dict[str, Any]:
        return {
            "id": o.id,
            "crm_record_id": o.crm_record_id,
            "lifecycle_entity_id": o.lifecycle_entity_id,
            "idempotency_key": o.idempotency_key,
            "quantity": o.quantity,
            "amount_inr": o.amount_inr,
            "status": o.status,
            "stock_deducted": o.stock_deducted,
            "created_at": o.created_at.isoformat() if o.created_at else None,
            "paid_at": o.paid_at.isoformat() if o.paid_at else None,
        }

    # ---------- Step 9: CRM & Field Tasks ----------
    def create_crm_record(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        account_type: str,
        full_name: str,
        phone_or_email: str,
        persona_id: str | None = None,
        offer_id: str | None = None,
        attribution_code: str | None = None,
        lead_score: int = 50,
        consent_granted: bool = True,
        location_city: str | None = None,
        location_pincode: str | None = None,
        mentor_skills: list[str] | None = None,
    ) -> dict[str, Any]:
        if account_type not in CRM_ACCOUNT_TYPES:
            raise HTTPException(400, f"Invalid account_type '{account_type}'")
        default_stage = "prospect" if account_type == "b2b" else ("idea" if account_type == "startup_mentor" else "lead")
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            rec = CRMRecord(
                user_id=user_id,
                workspace_id=workspace_id,
                account_type=account_type,
                full_name=full_name.strip(),
                phone_or_email=phone_or_email.strip(),
                persona_id=persona_id,
                offer_id=offer_id,
                attribution_code=attribution_code,
                stage=default_stage,
                lead_score=max(0, min(100, lead_score)),
                consent_granted=consent_granted,
                location_city=location_city,
                location_pincode=location_pincode,
                mentor_skills_json=mentor_skills or [],
            )
            db.add(rec)
            db.flush()
            out = self._serialize_crm(rec)
        self.ecosystem.publish_event(
            user_id=user_id,
            workspace_id=workspace_id,
            event_type="lead.created",
            idempotency_key=f"lead.created:{out['id']}",
            source_domain="step_9",
            entity_type="crm_record",
            entity_id=out["id"],
            payload={"account_type": account_type, "stage": default_stage},
        )
        return out

    def list_crm_records(self, *, user_id: str, workspace_id: str | None = None, account_type: str | None = None) -> list[dict[str, Any]]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            rows = list_owned(db, CRMRecord, user_id, workspace_id=workspace_id)
            if account_type:
                rows = [r for r in rows if r.account_type == account_type]
            return [self._serialize_crm(r) for r in rows]

    def advance_crm_stage(self, *, user_id: str, workspace_id: str | None = None, record_id: str, stage: str, lead_score: int | None = None) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            rec = get_owned(db, CRMRecord, record_id, user_id, workspace_id=workspace_id)
            if not rec:
                raise HTTPException(404, "CRM record not found")
            rec.stage = stage.strip()
            if lead_score is not None:
                rec.lead_score = max(0, min(100, lead_score))
            db.flush()
            out = self._serialize_crm(rec)
        if stage in ("qualified", "onboarded", "active_partner"):
            self.ecosystem.publish_event(
                user_id=user_id,
                workspace_id=workspace_id,
                event_type="lead.qualified",
                idempotency_key=f"lead.qualified:{record_id}:{stage}",
                source_domain="step_9",
                entity_type="crm_record",
                entity_id=record_id,
                payload={"stage": stage, "lead_score": out["lead_score"]},
            )
        return out

    def match_mentor(self, *, user_id: str, workspace_id: str | None = None, founder_id: str, required_skills: list[str]) -> dict[str, Any]:
        """Rule-based Startup Founder <-> Mentor matching by skill overlap."""
        req = {s.strip().lower() for s in required_skills if s.strip()}
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            founder = get_owned(db, CRMRecord, founder_id, user_id, workspace_id=workspace_id)
            if not founder:
                raise HTTPException(404, "Founder CRM record not found")
            candidates = [
                r for r in list_owned(db, CRMRecord, user_id, workspace_id=workspace_id)
                if r.id != founder_id and r.account_type == "startup_mentor" and r.mentor_skills_json
            ]
            best, best_score = None, -1
            for c in candidates:
                c_skills = {str(s).strip().lower() for s in (c.mentor_skills_json or [])}
                overlap = len(req & c_skills) if req else len(c_skills)
                if overlap > best_score:
                    best, best_score = c, overlap
            if not best:
                raise HTTPException(404, "No matching mentor found with required skills")
            founder.matched_mentor_id = best.id
            db.flush()
            return {"founder": self._serialize_crm(founder), "matched_mentor": self._serialize_crm(best), "skill_overlap": best_score}

    def create_field_task(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        crm_record_id: str | None = None,
        assigned_to: str = "field-team",
        title: str,
        notes: str = "",
        due_at: datetime | None = None,
    ) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            task = FieldTask(
                user_id=user_id,
                workspace_id=workspace_id,
                crm_record_id=crm_record_id,
                assigned_to=assigned_to.strip() or "field-team",
                title=title.strip(),
                notes=notes,
                status="assigned" if assigned_to else "created",
                due_at=due_at,
            )
            db.add(task)
            db.flush()
            out = self._serialize_task(task)
        self.ecosystem.publish_event(
            user_id=user_id,
            workspace_id=workspace_id,
            event_type="field_task.created",
            idempotency_key=f"field_task.created:{out['id']}",
            source_domain="step_9",
            entity_type="field_task",
            entity_id=out["id"],
            payload={"assigned_to": out["assigned_to"], "title": out["title"]},
        )
        return out

    def transition_field_task(self, *, user_id: str, workspace_id: str | None = None, task_id: str, status: str, outcome: str | None = None) -> dict[str, Any]:
        if status not in FIELD_TASK_STATES:
            raise HTTPException(400, f"Invalid field task status '{status}'")
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            task = get_owned(db, FieldTask, task_id, user_id, workspace_id=workspace_id)
            if not task:
                raise HTTPException(404, "Field task not found")
            task.status = status
            if outcome is not None:
                task.outcome = outcome
            if status == "escalated":
                task.escalated_at = datetime.now(timezone.utc)
            db.flush()
            return self._serialize_task(task)

    def escalate_overdue_tasks(self, *, user_id: str, workspace_id: str | None = None) -> list[dict[str, Any]]:
        now = datetime.now(timezone.utc)
        escalated = []
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            for t in list_owned(db, FieldTask, user_id, workspace_id=workspace_id):
                if t.status in ("created", "assigned", "accepted", "visit_planned") and t.due_at:
                    due = t.due_at.replace(tzinfo=timezone.utc) if t.due_at.tzinfo is None else t.due_at
                    if due < now:
                        t.status = "escalated"
                        t.escalated_at = now
                        escalated.append(self._serialize_task(t))
            db.flush()
        return escalated

    def list_field_tasks(self, *, user_id: str, workspace_id: str | None = None) -> list[dict[str, Any]]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            return [self._serialize_task(t) for t in list_owned(db, FieldTask, user_id, workspace_id=workspace_id)]

    # ---------- Step 10: Sales Pro Handoff & Self-Serve D2C ----------
    def handoff_to_sales_pro(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        crm_record_id: str,
        delivery_mode: str = "realtime",
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        idem = (idempotency_key or "").strip() or f"sales_pro:{crm_record_id}:{delivery_mode}"
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            existing = db.query(SalesProHandoff).filter(SalesProHandoff.user_id == user_id, SalesProHandoff.idempotency_key == idem).first()
            if existing:
                out = self._serialize_handoff(existing)
                out["deduplicated"] = True
                return out

            rec = get_owned(db, CRMRecord, crm_record_id, user_id, workspace_id=workspace_id)
            if not rec:
                raise HTTPException(404, "CRM record not found")
            if not rec.consent_granted:
                raise HTTPException(400, "Cannot hand off lead to Sales Pro without consent_granted=true")
            persona_name = None
            if rec.persona_id:
                p = get_owned(db, Persona, rec.persona_id, user_id, workspace_id=workspace_id)
                persona_name = p.name if p else None
            offer_name = None
            if rec.offer_id:
                o = get_owned(db, Offer, rec.offer_id, user_id, workspace_id=workspace_id)
                offer_name = o.name if o else None

            now = datetime.now(timezone.utc)
            # Appendix Lead/Account Export Schema
            export_payload = {
                "unique_lead_id": rec.id,
                "name_contact": f"{rec.full_name} ({rec.phone_or_email})",
                "account_type": rec.account_type,
                "persona": persona_name or "unassigned",
                "source_utm": rec.attribution_code or "direct",
                "offer_interest": offer_name or "general",
                "lead_score_stage": f"{rec.lead_score} / {rec.stage}",
                "consent_status": rec.consent_granted,
                "timestamp": now.isoformat(),
            }
            handoff = SalesProHandoff(
                user_id=user_id,
                workspace_id=workspace_id,
                crm_record_id=rec.id,
                idempotency_key=idem,
                delivery_mode=delivery_mode,
                status="sent" if delivery_mode == "realtime" else "queued",
                payload_json=export_payload,
                sent_at=now if delivery_mode == "realtime" else None,
            )
            db.add(handoff)
            db.flush()
            out = self._serialize_handoff(handoff)
            out["deduplicated"] = False
            return out

    def list_handoffs(self, *, user_id: str, workspace_id: str | None = None) -> list[dict[str, Any]]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            return [self._serialize_handoff(h) for h in list_owned(db, SalesProHandoff, user_id, workspace_id=workspace_id)]

    def create_d2c_order(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        crm_record_id: str | None = None,
        lifecycle_entity_id: str | None = None,
        quantity: int = 1,
        amount_inr: int = 0,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Step 10 Self-Serve D2C Order: idempotent payment + idempotent stock deduction."""
        if quantity < 1:
            raise HTTPException(400, "Order quantity must be >= 1")
        idem = (idempotency_key or "").strip() or f"ord:{secrets.token_hex(8)}"
        low_stock_triggered = False
        stock_entity_name = None
        remaining_stock = None

        with self.db.session(user_id, workspace_id=workspace_id) as db:
            existing = db.query(D2COrder).filter(D2COrder.user_id == user_id, D2COrder.idempotency_key == idem).first()
            if existing:
                out = self._serialize_order(existing)
                out["deduplicated"] = True
                return out

            stock_deducted = False
            if lifecycle_entity_id:
                ent = get_owned(db, LifecycleEntity, lifecycle_entity_id, user_id, workspace_id=workspace_id)
                if not ent:
                    raise HTTPException(404, "Linked product stock entity not found")
                if ent.template_type == "product_stock":
                    if ent.current_count < quantity:
                        raise HTTPException(409, f"Insufficient stock for {ent.name}: {ent.current_count} available")
                    ent.current_count -= quantity
                    stock_deducted = True
                    remaining_stock = ent.current_count
                    stock_entity_name = ent.name
                    if ent.current_count <= 0:
                        ent.stage = "out_of_stock"
                        low_stock_triggered = True
                    elif ent.current_count <= ent.low_threshold:
                        ent.stage = "low_stock"
                        low_stock_triggered = True

            now = datetime.now(timezone.utc)
            order = D2COrder(
                user_id=user_id,
                workspace_id=workspace_id,
                crm_record_id=crm_record_id,
                lifecycle_entity_id=lifecycle_entity_id,
                idempotency_key=idem,
                quantity=quantity,
                amount_inr=max(0, amount_inr),
                status="paid",
                stock_deducted=stock_deducted,
                paid_at=now,
            )
            db.add(order)
            db.flush()
            out = self._serialize_order(order)
            out["deduplicated"] = False

        if low_stock_triggered and lifecycle_entity_id:
            self.ecosystem.publish_event(
                user_id=user_id,
                workspace_id=workspace_id,
                event_type="stock.low",
                idempotency_key=f"stock.low:{lifecycle_entity_id}:{remaining_stock}",
                source_domain="step_11",
                entity_type="lifecycle_entity",
                entity_id=lifecycle_entity_id,
                payload={"name": stock_entity_name, "remaining_stock": remaining_stock},
            )
        return out

    # ---------- Step 11: 3-Template Entity Lifecycle Engine ----------
    def create_lifecycle_entity(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        offer_id: str | None = None,
        template_type: str,
        name: str,
        capacity_limit: int | None = None,
        current_count: int = 0,
        low_threshold: int = 5,
    ) -> dict[str, Any]:
        if template_type not in LIFECYCLE_TEMPLATES:
            raise HTTPException(400, f"Invalid template_type '{template_type}'")
        initial_stage = "idea" if template_type == "startup_venture" else ("in_stock" if template_type == "product_stock" else "draft")
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            ent = LifecycleEntity(
                user_id=user_id,
                workspace_id=workspace_id,
                offer_id=offer_id,
                template_type=template_type,
                name=name.strip(),
                stage=initial_stage,
                capacity_limit=capacity_limit,
                current_count=max(0, current_count),
                low_threshold=max(0, low_threshold),
            )
            db.add(ent)
            db.flush()
            return self._serialize_lifecycle(ent)

    def transition_lifecycle_entity(
        self,
        *,
        user_id: str,
        workspace_id: str | None = None,
        entity_id: str,
        stage: str | None = None,
        count_delta: int = 0,
        human_approved: bool = False,
        milestone_note: str | None = None,
    ) -> dict[str, Any]:
        emit_type: str | None = None
        emit_payload: dict[str, Any] = {}
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            ent = get_owned(db, LifecycleEntity, entity_id, user_id, workspace_id=workspace_id)
            if not ent:
                raise HTTPException(404, "Lifecycle entity not found")

            if ent.template_type == "startup_venture" and stage and stage != ent.stage:
                if stage in STARTUP_HUMAN_GATED_STAGES and not human_approved:
                    raise HTTPException(400, f"Startup stage '{stage}' requires explicit human_approved=true decision")
                ent.stage = stage
                if milestone_note:
                    ent.milestones_json = [*(ent.milestones_json or []), {"stage": stage, "note": milestone_note, "at": datetime.now(timezone.utc).isoformat()}]
            elif ent.template_type == "gurukul_batch":
                if count_delta:
                    ent.current_count = max(0, ent.current_count + count_delta)
                if stage:
                    ent.stage = stage
                if ent.capacity_limit and ent.current_count >= ent.capacity_limit:
                    ent.stage = "seats_full"
                    ent.ads_paused = True
                if count_delta > 0:
                    emit_type = "program.enrolled"
                    emit_payload = {"name": ent.name, "current_count": ent.current_count, "ads_paused": ent.ads_paused}
            elif ent.template_type == "product_stock":
                if count_delta:
                    ent.current_count = max(0, ent.current_count + count_delta)
                if ent.current_count <= 0:
                    ent.stage = "out_of_stock"
                    emit_type = "stock.low"
                elif ent.current_count <= ent.low_threshold:
                    ent.stage = "low_stock"
                    emit_type = "stock.low"
                else:
                    ent.stage = "in_stock"
                    if count_delta > 0:
                        emit_type = "stock.received"
                emit_payload = {"name": ent.name, "current_count": ent.current_count, "stage": ent.stage}

            db.flush()
            out = self._serialize_lifecycle(ent)

        if emit_type:
            self.ecosystem.publish_event(
                user_id=user_id,
                workspace_id=workspace_id,
                event_type=emit_type,
                idempotency_key=f"{emit_type}:{entity_id}:{out['current_count']}:{out['stage']}",
                source_domain="step_11",
                entity_type="lifecycle_entity",
                entity_id=entity_id,
                payload=emit_payload,
            )
        return out

    def list_lifecycle_entities(self, *, user_id: str, workspace_id: str | None = None, template_type: str | None = None) -> list[dict[str, Any]]:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            rows = list_owned(db, LifecycleEntity, user_id, workspace_id=workspace_id)
            if template_type:
                rows = [r for r in rows if r.template_type == template_type]
            return [self._serialize_lifecycle(r) for r in rows]
