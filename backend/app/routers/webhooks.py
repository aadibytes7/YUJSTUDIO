"""Meta App Review compliance endpoints: Privacy Policy, Data Deletion Callback, Webhooks."""
from __future__ import annotations

from fastapi import APIRouter, Form, Query, Request
from fastapi.responses import HTMLResponse, PlainTextResponse

router = APIRouter(tags=["compliance-webhooks"])


@router.get("/privacy-policy", response_class=HTMLResponse)
async def privacy_policy():
    return """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>YUJ STUDIO — Privacy Policy</title></head>
<body style="font-family:system-ui,sans-serif;max-width:760px;margin:40px auto;padding:0 20px;line-height:1.6;">
<h1>YUJ STUDIO Privacy Policy</h1>
<p>YUJ STUDIO processes Instagram Business and Creator account metadata, encrypted OAuth access tokens, scheduled media assets, and supported Instagram Insights metrics strictly to provide user-authorized content publishing and analytics.</p>
<h2>Data Stored</h2>
<ul>
  <li>Instagram user ID, username, account type, and granted OAuth scopes.</li>
  <li>Encrypted Instagram OAuth access tokens (encrypted at rest via Fernet).</li>
  <li>User-uploaded media assets, captions, approval audit trails, and insights snapshots.</li>
</ul>
<h2>Data Retention &amp; Deletion</h2>
<p>Users may disconnect their Instagram account at any time inside Settings to immediately revoke and wipe stored tokens, or request deletion via Meta Data Deletion Callback (<code>/data-deletion-callback</code>).</p>
</body>
</html>"""


@router.post("/data-deletion-callback")
async def data_deletion_callback(request: Request, signed_request: str = Form(...)):
    base_url = str(request.base_url).rstrip("/")
    return request.app.state.compliance.handle_data_deletion(signed_request, base_url=base_url)


@router.get("/deletion-status")
async def deletion_status(request: Request, code: str = Query(...)):
    return request.app.state.compliance.get_deletion_status(code)


@router.get("/api/v1/webhooks/meta", response_class=PlainTextResponse)
async def verify_meta_webhook(
    request: Request,
    hub_mode: str = Query(default="", alias="hub.mode"),
    hub_verify_token: str = Query(default="", alias="hub.verify_token"),
    hub_challenge: str = Query(default="", alias="hub.challenge"),
):
    return request.app.state.compliance.verify_webhook_challenge(hub_mode, hub_verify_token, hub_challenge)


@router.post("/api/v1/webhooks/meta")
async def ingest_meta_webhook(request: Request):
    raw_body = await request.body()
    sig = request.headers.get("X-Hub-Signature-256", "")
    return request.app.state.compliance.ingest_webhook_event(raw_body, sig)
