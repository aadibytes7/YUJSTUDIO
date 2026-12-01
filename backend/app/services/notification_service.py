"""In-app notifications and configurable SMTP / HTTP email alerts for workspace lifecycle events."""
from __future__ import annotations

import smtplib
from email.message import EmailMessage
from typing import Any

import httpx

from app.config.settings import Config
from app.db.session import DatabaseManager
from app.models.entities import Notification, NotificationPreference, User, WorkspaceMember

NOTIFICATION_EVENTS = (
    "content_awaiting_approval",
    "content_approved",
    "content_rejected",
    "upcoming_publishing",
    "post_published",
    "publishing_failed",
    "instagram_token_expiring",
    "account_disconnected",
    "scheduled_job_failed",
    "worker_failed",
)


def default_event_preferences() -> dict[str, dict[str, bool]]:
    return {ev: {"in_app": True, "email": True} for ev in NOTIFICATION_EVENTS}


class NotificationService:
    def __init__(
        self,
        config: Config,
        db: DatabaseManager,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.config = config
        self.db = db
        self.transport = transport

    def _email_configured(self) -> bool:
        return bool(self.config.resend_api_key or (self.config.smtp_host and self.config.smtp_from))

    def _send_email_sync(self, to_email: str, subject: str, body_text: str) -> str:
        if not to_email:
            return "skipped"
        if self.config.resend_api_key:
            try:
                with httpx.Client(timeout=10.0, transport=self.transport) as client:
                    resp = client.post(
                        "https://api.resend.com/emails",
                        headers={"Authorization": f"Bearer {self.config.resend_api_key}"},
                        json={
                            "from": self.config.smtp_from or "notifications@yuj.studio",
                            "to": [to_email],
                            "subject": subject,
                            "text": body_text,
                        },
                    )
                return "sent" if resp.status_code in (200, 201) else "failed"
            except Exception:
                return "failed"

        if self.config.smtp_host and self.config.smtp_from:
            try:
                msg = EmailMessage()
                msg["Subject"] = subject
                msg["From"] = self.config.smtp_from
                msg["To"] = to_email
                msg.set_content(body_text)
                with smtplib.SMTP(self.config.smtp_host, self.config.smtp_port, timeout=10) as smtp:
                    if self.config.smtp_user and self.config.smtp_password:
                        smtp.starttls()
                        smtp.login(self.config.smtp_user, self.config.smtp_password)
                    smtp.send_message(msg)
                return "sent"
            except Exception:
                return "failed"

        return "unconfigured"

    def emit(
        self,
        *,
        workspace_id: str | None,
        user_id: str | None = None,
        event_type: str,
        title: str,
        message: str,
        severity: str = "info",
        resource_type: str | None = None,
        resource_id: str | None = None,
    ) -> list[str]:
        if event_type not in NOTIFICATION_EVENTS:
            event_type = "scheduled_job_failed" if "fail" in event_type else event_type

        created_ids: list[str] = []
        with self.db.session(user_id, workspace_id=workspace_id, system_worker=workspace_id is None) as db:
            target_user_ids: list[str] = []
            if workspace_id:
                members = (
                    db.query(WorkspaceMember)
                    .filter(WorkspaceMember.workspace_id == workspace_id, WorkspaceMember.status == "active")
                    .all()
                )
                target_user_ids = [m.user_id for m in members]
            if user_id and user_id not in target_user_ids:
                target_user_ids.append(user_id)

            for uid in target_user_ids:
                pref = (
                    db.query(NotificationPreference)
                    .filter(
                        NotificationPreference.user_id == uid,
                        NotificationPreference.workspace_id == (workspace_id or ""),
                    )
                    .first()
                )
                in_app = True if not pref else bool(pref.in_app_enabled)
                ev_cfg = (pref.events_json or {}).get(event_type, {}) if pref else {}
                if ev_cfg.get("in_app", True) is False:
                    in_app = False

                email_status = "skipped"
                if pref and pref.email_enabled and ev_cfg.get("email", True):
                    user_row = db.query(User).filter(User.id == uid).first()
                    to_email = pref.email_address or (user_row.email if user_row else "")
                    email_status = self._send_email_sync(to_email, f"[YUJ STUDIO] {title}", message)

                if in_app or email_status != "skipped":
                    ntf = Notification(
                        workspace_id=workspace_id,
                        user_id=uid,
                        event_type=event_type,
                        severity=severity,
                        title=title[:200],
                        message=message[:2000],
                        resource_type=resource_type,
                        resource_id=resource_id,
                        email_status=email_status,
                    )
                    db.add(ntf)
                    db.flush()
                    created_ids.append(ntf.id)
        return created_ids

    def get_or_create_preferences(self, *, user_id: str, workspace_id: str) -> dict[str, Any]:
        with self.db.session(user_id, workspace_id=workspace_id, system_worker=workspace_id is None) as db:
            pref = (
                db.query(NotificationPreference)
                .filter(
                    NotificationPreference.user_id == user_id,
                    NotificationPreference.workspace_id == workspace_id,
                )
                .first()
            )
            if not pref:
                user_row = db.query(User).filter(User.id == user_id).first()
                pref = NotificationPreference(
                    workspace_id=workspace_id,
                    user_id=user_id,
                    in_app_enabled=True,
                    email_enabled=False,
                    email_address=user_row.email if user_row else None,
                    events_json=default_event_preferences(),
                )
                db.add(pref)
                db.flush()

            merged_events = default_event_preferences()
            for k, v in (pref.events_json or {}).items():
                if k in merged_events and isinstance(v, dict):
                    merged_events[k] = {
                        "in_app": bool(v.get("in_app", True)),
                        "email": bool(v.get("email", True)),
                    }
            return {
                "workspace_id": workspace_id,
                "user_id": user_id,
                "in_app_enabled": pref.in_app_enabled,
                "email_enabled": pref.email_enabled,
                "email_address": pref.email_address,
                "email_provider_configured": self._email_configured(),
                "events": merged_events,
            }

    def update_preferences(
        self,
        *,
        user_id: str,
        workspace_id: str,
        in_app_enabled: bool | None = None,
        email_enabled: bool | None = None,
        email_address: str | None = None,
        events: dict[str, dict[str, bool]] | None = None,
    ) -> dict[str, Any]:
        self.get_or_create_preferences(user_id=user_id, workspace_id=workspace_id)
        with self.db.session(user_id, workspace_id=workspace_id, system_worker=workspace_id is None) as db:
            pref = (
                db.query(NotificationPreference)
                .filter(
                    NotificationPreference.user_id == user_id,
                    NotificationPreference.workspace_id == workspace_id,
                )
                .first()
            )
            if in_app_enabled is not None:
                pref.in_app_enabled = in_app_enabled
            if email_enabled is not None:
                pref.email_enabled = email_enabled
            if email_address is not None:
                pref.email_address = email_address.strip() or None
            if events is not None:
                cur = default_event_preferences()
                for ev in NOTIFICATION_EVENTS:
                    raw_ev = events.get(ev)
                    if isinstance(raw_ev, bool):
                        src = {"in_app": raw_ev, "email": raw_ev}
                    elif isinstance(raw_ev, dict):
                        src = raw_ev
                    else:
                        src = (pref.events_json or {}).get(ev) or {}
                        if isinstance(src, bool):
                            src = {"in_app": src, "email": src}
                    cur[ev] = {
                        "in_app": bool(src.get("in_app", True)),
                        "email": bool(src.get("email", True)),
                    }
                pref.events_json = cur
            db.flush()
        return self.get_or_create_preferences(user_id=user_id, workspace_id=workspace_id)
