"""Instagram Insights synchronization service with honest missing/delayed metric handling."""
from __future__ import annotations

from datetime import datetime, timezone
import httpx
from fastapi import HTTPException

from app.config.settings import Config
from app.db.session import DatabaseManager
from app.models.entities import InsightsSnapshot, InstagramAccount, PublishJob
from app.repositories.base import get_owned, list_owned
from app.services.instagram_oauth import INSTAGRAM_GRAPH_BASE, InstagramOAuthService

ACCOUNT_METRICS = ["reach", "views", "total_interactions"]
MEDIA_METRICS = ["views", "reach", "likes", "comments", "shares", "saved", "total_interactions"]


class InstagramInsightsService:
    def __init__(
        self,
        config: Config,
        db: DatabaseManager,
        oauth: InstagramOAuthService,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.config = config
        self.db = db
        self.oauth = oauth
        self.transport = transport

    def _base(self) -> str:
        return f"{INSTAGRAM_GRAPH_BASE}/{self.config.meta_graph_api_version}"

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=20.0, transport=self.transport, follow_redirects=False)

    async def sync_account_insights(
        self, *, user_id: str, account_id: str, workspace_id: str | None = None
    ) -> dict:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            account = get_owned(db, InstagramAccount, account_id, user_id, workspace_id=workspace_id)
            if not account:
                raise HTTPException(404, "Instagram account not found")
            if not account.eligible or account.status != "connected":
                raise HTTPException(400, "Account is not connected for insights")
            ig_user_id = account.ig_user_id
            wks_id = account.workspace_id or workspace_id
            access_token = self.oauth.get_decrypted_token(
                account, required_scope="instagram_business_manage_insights"
            )

        metrics_out: dict[str, int | float | None] = {m: None for m in ACCOUNT_METRICS}
        statuses_out: dict[str, str] = {m: "pending" for m in ACCOUNT_METRICS}

        async with self._client() as client:
            resp = await client.get(
                f"{self._base()}/{ig_user_id}/insights",
                params={
                    "metric": ",".join(ACCOUNT_METRICS),
                    "period": "day",
                    "access_token": access_token,
                },
            )
            payload = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}

        if resp.status_code == 200:
            for item in payload.get("data", []):
                name = item.get("name")
                values = item.get("values") or []
                if name in metrics_out:
                    if values and values[-1].get("value") is not None:
                        metrics_out[name] = values[-1]["value"]
                        statuses_out[name] = "ok"
                    else:
                        statuses_out[name] = "pending"
            for m in ACCOUNT_METRICS:
                if statuses_out[m] == "pending" and metrics_out[m] is None:
                    statuses_out[m] = "unavailable"
        else:
            err = payload.get("error") or {}
            code = err.get("code")
            status_label = "rate_limited" if code in (4, 17, 32, 613) else "unavailable"
            for m in ACCOUNT_METRICS:
                statuses_out[m] = status_label

        now = datetime.now(timezone.utc)
        today = now.strftime("%Y-%m-%d")
        with self.db.session(user_id, workspace_id=wks_id) as db:
            snap = InsightsSnapshot(
                user_id=user_id,
                workspace_id=wks_id,
                instagram_account_id=account_id,
                scope="account",
                metric_date=today,
                period="day",
                metrics_json=metrics_out,
                metric_statuses_json=statuses_out,
                synced_at=now,
            )
            db.add(snap)
            db.flush()

        return {
            "account_id": account_id,
            "scope": "account",
            "metric_date": today,
            "metrics": metrics_out,
            "metric_statuses": statuses_out,
            "synced_at": now.isoformat(),
            "latency_note": "Meta Insights may be delayed up to 48 hours; missing metrics remain null, never zero.",
        }

    async def sync_media_insights(
        self,
        *,
        user_id: str,
        account_id: str,
        remote_media_id: str,
        content_id: str | None = None,
        workspace_id: str | None = None,
    ) -> dict:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            account = get_owned(db, InstagramAccount, account_id, user_id, workspace_id=workspace_id)
            if not account:
                raise HTTPException(404, "Instagram account not found")
            wks_id = account.workspace_id or workspace_id
            access_token = self.oauth.get_decrypted_token(
                account, required_scope="instagram_business_manage_insights"
            )

        metrics_out: dict[str, int | float | None] = {m: None for m in MEDIA_METRICS}
        statuses_out: dict[str, str] = {m: "pending" for m in MEDIA_METRICS}

        async with self._client() as client:
            resp = await client.get(
                f"{self._base()}/{remote_media_id}/insights",
                params={"metric": ",".join(MEDIA_METRICS), "access_token": access_token},
            )
            payload = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}

        if resp.status_code == 200:
            for item in payload.get("data", []):
                name = item.get("name")
                values = item.get("values") or []
                if name in metrics_out:
                    if values and values[0].get("value") is not None:
                        metrics_out[name] = values[0]["value"]
                        statuses_out[name] = "ok"
                    else:
                        statuses_out[name] = "pending"
            for m in MEDIA_METRICS:
                if statuses_out[m] == "pending" and metrics_out[m] is None:
                    statuses_out[m] = "unavailable"
        else:
            err = payload.get("error") or {}
            code = err.get("code")
            # Fallback individually if Meta rejects one unsupported metric in batch
            if code == 100:
                async with self._client() as client:
                    for m in MEDIA_METRICS:
                        r_single = await client.get(
                            f"{self._base()}/{remote_media_id}/insights",
                            params={"metric": m, "access_token": access_token},
                        )
                        if r_single.status_code == 200:
                            d_single = r_single.json().get("data", [])
                            vals = d_single[0].get("values", []) if d_single else []
                            if vals and vals[0].get("value") is not None:
                                metrics_out[m] = vals[0]["value"]
                                statuses_out[m] = "ok"
                            else:
                                statuses_out[m] = "pending"
                        else:
                            statuses_out[m] = "unavailable"
            else:
                status_label = "rate_limited" if code in (4, 17, 32, 613) else "unavailable"
                for m in MEDIA_METRICS:
                    statuses_out[m] = status_label

        now = datetime.now(timezone.utc)
        today = now.strftime("%Y-%m-%d")
        with self.db.session(user_id, workspace_id=wks_id) as db:
            snap = InsightsSnapshot(
                user_id=user_id,
                workspace_id=wks_id,
                instagram_account_id=account_id,
                content_id=content_id,
                remote_media_id=remote_media_id,
                scope="media",
                metric_date=today,
                period="lifetime",
                metrics_json=metrics_out,
                metric_statuses_json=statuses_out,
                synced_at=now,
            )
            db.add(snap)
            db.flush()

        return {
            "account_id": account_id,
            "remote_media_id": remote_media_id,
            "scope": "media",
            "metrics": metrics_out,
            "metric_statuses": statuses_out,
            "synced_at": now.isoformat(),
        }

    def get_overview(
        self,
        *,
        user_id: str,
        days: int = 30,
        workspace_id: str | None = None,
        allowed_brand_ids: tuple[str, ...] | None = None,
        brand_access_mode: str = "all",
    ) -> dict:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            snapshots = list_owned(
                db,
                InsightsSnapshot,
                user_id,
                workspace_id=workspace_id,
                limit=200,
            )
            published_jobs = [
                j
                for j in list_owned(
                    db,
                    PublishJob,
                    user_id,
                    workspace_id=workspace_id,
                    allowed_brand_ids=allowed_brand_ids,
                    brand_access_mode=brand_access_mode,
                    limit=200,
                )
                if j.status == "PUBLISHED"
            ][:50]

        by_date: dict[str, dict] = {}
        media_latest: dict[str, InsightsSnapshot] = {}
        latest_sync: datetime | None = None

        for s in snapshots:
            if latest_sync is None or (s.synced_at and s.synced_at > latest_sync):
                latest_sync = s.synced_at
            if s.scope == "account":
                entry = by_date.setdefault(s.metric_date, {"date": s.metric_date, "reach": None, "views": None, "total_interactions": None})
                for k in ("reach", "views", "total_interactions"):
                    if entry[k] is None and s.metrics_json.get(k) is not None:
                        entry[k] = s.metrics_json.get(k)
            elif s.scope == "media" and s.remote_media_id and s.remote_media_id not in media_latest:
                media_latest[s.remote_media_id] = s

        posts = []
        for j in published_jobs:
            snap = media_latest.get(j.remote_media_id or "")
            m = snap.metrics_json if snap else {}
            st = snap.metric_statuses_json if snap else {}
            posts.append({
                "id": j.id,
                "content_id": j.content_id,
                "remote_post_id": j.remote_media_id,
                "permalink": j.permalink,
                "platform": "instagram",
                "published_at": j.published_at.isoformat() if j.published_at else None,
                "reach": m.get("reach"),
                "views": m.get("views"),
                "likes": m.get("likes"),
                "comments": m.get("comments"),
                "saved": m.get("saved"),
                "shares": m.get("shares"),
                "total_interactions": m.get("total_interactions"),
                "metric_statuses": st,
            })

        return {
            "days": days,
            "last_synced_at": latest_sync.isoformat() if latest_sync else None,
            "time_series": sorted(by_date.values(), key=lambda x: x["date"])[-days:],
            "posts": posts,
            "groups": [],
            "source": "INSTAGRAM_GRAPH_API" if snapshots else "NO_INSIGHTS_SYNCED_YET",
        }
