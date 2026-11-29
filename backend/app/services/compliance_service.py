"""Meta App Review compliance: Privacy Policy, signed_request Data Deletion, and Webhooks."""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from datetime import datetime, timezone

from fastapi import HTTPException

from app.config.settings import Config
from app.db.session import DatabaseManager
from app.models.entities import AuditLog, DataDeletionRequest, InstagramAccount, WebhookEvent
from app.security.crypto import b64decode


class ComplianceService:
    def __init__(self, config: Config, db: DatabaseManager, notifications=None) -> None:
        self.config = config
        self.db = db
        self.notifications = notifications

    def parse_signed_request(self, signed_request: str) -> dict:
        if not signed_request or "." not in signed_request:
            raise HTTPException(400, "Malformed signed_request payload")
        secret = self.config.meta_app_secret or self.config.instagram_app_secret
        if not secret:
            raise HTTPException(503, "Meta App Secret is not configured for signature verification")

        encoded_sig, payload = signed_request.split(".", 1)
        try:
            sig = b64decode(encoded_sig)
            data = json.loads(b64decode(payload).decode("utf-8"))
        except Exception as exc:
            raise HTTPException(400, "Unable to decode signed_request") from exc

        expected_sig = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).digest()
        if not hmac.compare_digest(sig, expected_sig):
            raise HTTPException(403, "Invalid signed_request signature")
        return data

    def handle_data_deletion(self, signed_request: str, base_url: str = "") -> dict:
        data = self.parse_signed_request(signed_request)
        ig_or_meta_user_id = str(data.get("user_id") or "")
        if not ig_or_meta_user_id:
            raise HTTPException(400, "signed_request missing user_id")

        confirmation_code = f"del_{secrets.token_hex(8)}"
        now = datetime.now(timezone.utc)

        with self.db.session(system_worker=True) as db:
            accounts = (
                db.query(InstagramAccount)
                .filter(InstagramAccount.ig_user_id == ig_or_meta_user_id)
                .all()
            )
            for acc in accounts:
                acc.encrypted_access_token = None
                acc.token_expires_at = None
                acc.status = "deleted_by_user_request"
                acc.eligible = False
                acc.profile_picture_url = None
                acc.last_error = "Deleted via Meta Data Deletion Callback"

            req = DataDeletionRequest(
                confirmation_code=confirmation_code,
                ig_or_meta_user_id=ig_or_meta_user_id,
                status="completed",
                details=f"Cleared tokens and credentials for {len(accounts)} connected account record(s).",
                completed_at=now,
            )
            db.add(req)
            db.add(
                AuditLog(
                    user_id=accounts[0].user_id if accounts else None,
                    actor_type="meta_callback",
                    action="meta_data_deletion_completed",
                    resource_type="data_deletion_request",
                    resource_id=confirmation_code,
                    metadata_json={"ig_user_id": ig_or_meta_user_id, "accounts_cleared": len(accounts)},
                )
            )

        prefix = (base_url or self.config.public_base_url or "").rstrip("/")
        status_url = f"{prefix}/deletion-status?code={confirmation_code}"
        return {"url": status_url, "confirmation_code": confirmation_code}

    def get_deletion_status(self, code: str) -> dict:
        with self.db.session() as db:
            req = db.query(DataDeletionRequest).filter(DataDeletionRequest.confirmation_code == code).first()
            if not req:
                raise HTTPException(404, "Deletion request confirmation code not found")
            return {
                "confirmation_code": req.confirmation_code,
                "status": req.status,
                "details": req.details,
                "created_at": req.created_at.isoformat() if req.created_at else None,
                "completed_at": req.completed_at.isoformat() if req.completed_at else None,
            }

    def verify_webhook_challenge(self, mode: str, verify_token: str, challenge: str) -> str:
        expected = self.config.meta_webhook_verify_token
        if not expected:
            raise HTTPException(503, "META_WEBHOOK_VERIFY_TOKEN not configured")
        if mode == "subscribe" and hmac.compare_digest(verify_token or "", expected):
            return challenge
        raise HTTPException(403, "Webhook verification failed")

    def verify_webhook_signature(self, raw_body: bytes, signature_header: str) -> None:
        secret = self.config.meta_app_secret or self.config.instagram_app_secret
        if not secret:
            raise HTTPException(503, "Meta App Secret not configured for webhook signature verification")
        if not signature_header or not signature_header.startswith("sha256="):
            raise HTTPException(403, "Missing or invalid X-Hub-Signature-256")
        provided_hex = signature_header.split("=", 1)[1].strip()
        expected_hex = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(provided_hex, expected_hex):
            raise HTTPException(403, "Webhook signature mismatch")

    def ingest_webhook_event(self, raw_body: bytes, signature_header: str) -> dict:
        self.verify_webhook_signature(raw_body, signature_header)
        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except Exception as exc:
            raise HTTPException(400, "Invalid JSON webhook payload") from exc

        event_key = hashlib.sha256(raw_body).hexdigest()
        object_type = str(payload.get("object") or "instagram")

        with self.db.session(system_worker=True) as db:
            existing = db.query(WebhookEvent).filter(WebhookEvent.event_key == event_key).first()
            if existing:
                return {"status": "duplicate_ignored", "event_id": existing.id}

            evt = WebhookEvent(
                provider="meta",
                event_key=event_key,
                object_type=object_type,
                payload_json=payload,
                status="processed",
                processed_at=datetime.now(timezone.utc),
            )
            db.add(evt)

            revoked_targets: list[tuple[str | None, str, str, str]] = []
            # Handle deauthorization / permission revocation if reported
            for entry in payload.get("entry", []):
                uid = str(entry.get("id") or "")
                for change in entry.get("changes", []):
                    if change.get("field") in ("deauthorize", "permissions"):
                        accs = db.query(InstagramAccount).filter(InstagramAccount.ig_user_id == uid).all()
                        for acc in accs:
                            acc.status = "revoked"
                            acc.last_error = "Permission revoked via Meta webhook"
                            revoked_targets.append((acc.workspace_id, acc.user_id, acc.id, acc.username))

            db.flush()
        if self.notifications:
            for wks_id, u_id, a_id, uname in revoked_targets:
                self.notifications.emit(
                    workspace_id=wks_id,
                    user_id=u_id,
                    event_type="account_disconnected",
                    severity="danger",
                    title=f"Permissions revoked for @{uname}",
                    message=f"Meta webhook reported permission revocation/deauthorization for @{uname}.",
                    resource_type="instagram_account",
                    resource_id=a_id,
                )
        return {"status": "processed", "event_id": evt.id}
