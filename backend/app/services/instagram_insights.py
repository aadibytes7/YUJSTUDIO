"""Instagram Insights synchronization service with honest missing/delayed metric handling."""
from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
import httpx
from fastapi import HTTPException

from app.config.settings import Config
from app.db.session import DatabaseManager
from app.models.entities import ContentItem, InsightsSnapshot, InstagramAccount, PublishJob
from app.repositories.base import get_owned, list_owned
from app.services.instagram_oauth import INSTAGRAM_GRAPH_BASE, InstagramOAuthService
from app.services.social_platforms import MultiPlatformInsightsService, MultiPlatformOAuthService

ACCOUNT_METRICS = ["reach", "views", "total_interactions"]
MEDIA_METRICS = [
    "views",
    "reach",
    "likes",
    "comments",
    "shares",
    "saved",
    "total_interactions",
    "subscribers_gained",
    "average_view_percentage",
]


class InstagramInsightsService:
    def __init__(
        self,
        config: Config,
        db: DatabaseManager,
        oauth: InstagramOAuthService,
        transport: httpx.AsyncBaseTransport | None = None,
        social_insights: MultiPlatformInsightsService | None = None,
        social_oauth: MultiPlatformOAuthService | None = None,
    ) -> None:
        self.config = config
        self.db = db
        self.oauth = oauth
        self.transport = transport
        self.social_insights = social_insights or MultiPlatformInsightsService(config, transport=transport)
        self.social_oauth = social_oauth or MultiPlatformOAuthService(config, db, oauth.cipher, transport=transport)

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
            plat = (account.platform or "instagram").lower()
            b_id = account.brand_id
            if plat == "instagram":
                access_token = self.oauth.get_decrypted_token(
                    account, required_scope="instagram_business_manage_insights"
                )
            else:
                access_token = self.social_oauth.get_decrypted_token(account)

        if plat != "instagram":
            metrics_out, statuses_out = await self.social_insights.fetch_account_metrics(plat, account, access_token)
            now = datetime.now(timezone.utc)
            today = now.strftime("%Y-%m-%d")
            with self.db.session(user_id, workspace_id=wks_id) as db:
                snap = InsightsSnapshot(
                    user_id=user_id,
                    workspace_id=wks_id,
                    instagram_account_id=account_id,
                    brand_id=b_id,
                    platform=plat,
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
                "platform": plat,
                "scope": "account",
                "metric_date": today,
                "metrics": metrics_out,
                "metric_statuses": statuses_out,
                "synced_at": now.isoformat(),
                "latency_note": "Platform telemetry reflects official API responses; unavailable metrics stay null, never zero.",
            }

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
                brand_id=b_id,
                platform="instagram",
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
                raise HTTPException(404, "Social account not found")
            wks_id = account.workspace_id or workspace_id
            plat = (account.platform or "instagram").lower()
            b_id = account.brand_id
            if plat == "instagram":
                access_token = self.oauth.get_decrypted_token(
                    account, required_scope="instagram_business_manage_insights"
                )
            else:
                access_token = self.social_oauth.get_decrypted_token(account)

        if plat != "instagram":
            metrics_out, statuses_out = await self.social_insights.fetch_media_metrics(plat, account, remote_media_id, access_token)
            now = datetime.now(timezone.utc)
            today = now.strftime("%Y-%m-%d")
            with self.db.session(user_id, workspace_id=wks_id) as db:
                snap = InsightsSnapshot(
                    user_id=user_id,
                    workspace_id=wks_id,
                    instagram_account_id=account_id,
                    brand_id=b_id,
                    platform=plat,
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
                "platform": plat,
                "remote_media_id": remote_media_id,
                "scope": "media",
                "metrics": metrics_out,
                "metric_statuses": statuses_out,
                "synced_at": now.isoformat(),
            }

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
                brand_id=b_id,
                platform="instagram",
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
        brand_id: str | None = None,
        platform: str | None = None,
        account_id: str | None = None,
        campaign_id: str | None = None,
    ) -> dict:
        with self.db.session(user_id, workspace_id=workspace_id) as db:
            accounts = list_owned(
                db,
                InstagramAccount,
                user_id,
                workspace_id=workspace_id,
                allowed_brand_ids=allowed_brand_ids,
                brand_access_mode=brand_access_mode,
                limit=200,
            )
            acc_map = {a.id: a for a in accounts}
            snapshots = list_owned(
                db,
                InsightsSnapshot,
                user_id,
                workspace_id=workspace_id,
                limit=400,
            )
            if brand_access_mode == "restricted":
                snapshots = [s for s in snapshots if s.instagram_account_id in acc_map]
            published_jobs = [
                j
                for j in list_owned(
                    db,
                    PublishJob,
                    user_id,
                    workspace_id=workspace_id,
                    allowed_brand_ids=allowed_brand_ids,
                    brand_access_mode=brand_access_mode,
                    limit=250,
                )
                if j.status == "PUBLISHED"
            ]
            content_map: dict[str, ContentItem] = {}
            if published_jobs:
                cids = list({j.content_id for j in published_jobs if j.content_id})
                if cids:
                    for c in db.query(ContentItem).filter(ContentItem.id.in_(cids)).all():
                        content_map[c.id] = c

        norm_plat = platform.lower() if platform and platform.lower() != "all" else None
        if account_id:
            snapshots = [s for s in snapshots if s.instagram_account_id == account_id]
            published_jobs = [j for j in published_jobs if j.instagram_account_id == account_id]
        if brand_id and brand_id != "all":
            snapshots = [
                s for s in snapshots
                if (s.brand_id or (acc_map.get(s.instagram_account_id).brand_id if acc_map.get(s.instagram_account_id) else None)) == brand_id
            ]
            published_jobs = [j for j in published_jobs if j.brand_id == brand_id]
        if norm_plat:
            snapshots = [
                s for s in snapshots
                if ((s.platform or (acc_map.get(s.instagram_account_id).platform if acc_map.get(s.instagram_account_id) else "instagram")) or "instagram").lower() == norm_plat
            ]
            published_jobs = [j for j in published_jobs if (j.platform or "instagram").lower() == norm_plat]
        if campaign_id:
            published_jobs = [
                j for j in published_jobs
                if (content_map.get(j.content_id).campaign_id if content_map.get(j.content_id) else None) == campaign_id
            ]

        published_jobs = published_jobs[:100]
        by_date: dict[str, dict] = {}
        media_latest: dict[str, InsightsSnapshot] = {}
        latest_sync: datetime | None = None
        plat_groups: dict[str, dict] = {}

        for s in snapshots:
            if latest_sync is None or (s.synced_at and s.synced_at > latest_sync):
                latest_sync = s.synced_at
            s_plat = (s.platform or (acc_map.get(s.instagram_account_id).platform if acc_map.get(s.instagram_account_id) else "instagram") or "instagram").lower()
            if s.scope == "account":
                entry = by_date.setdefault(
                    s.metric_date,
                    {"date": s.metric_date, "reach": None, "views": None, "total_interactions": None, "followers": None},
                )
                for k in ("reach", "views", "total_interactions", "followers"):
                    val = (s.metrics_json or {}).get(k)
                    if val is not None:
                        entry[k] = (entry[k] or 0) + val
            elif s.scope == "media" and s.remote_media_id and s.remote_media_id not in media_latest:
                media_latest[s.remote_media_id] = s
                grp = plat_groups.setdefault(s_plat, {"platform": s_plat, "posts": 0, "reach": 0, "views": 0, "likes": 0, "comments": 0, "shares": 0, "clicks": 0})
                grp["posts"] += 1
                for k in ("reach", "views", "likes", "comments", "shares", "clicks"):
                    v = (s.metrics_json or {}).get(k)
                    if isinstance(v, (int, float)):
                        grp[k] += v

        posts = []
        for j in published_jobs:
            snap = media_latest.get(j.remote_media_id or "")
            m = snap.metrics_json if snap else {}
            st = snap.metric_statuses_json if snap else {}
            c_item = content_map.get(j.content_id)
            j_plat = (j.platform or (acc_map.get(j.instagram_account_id).platform if acc_map.get(j.instagram_account_id) else "instagram") or "instagram").lower()
            posts.append({
                "id": j.id,
                "content_id": j.content_id,
                "brand_id": j.brand_id,
                "account_id": j.instagram_account_id,
                "campaign_id": c_item.campaign_id if c_item else None,
                "remote_post_id": j.remote_media_id,
                "permalink": j.permalink,
                "platform": j_plat,
                "published_at": j.published_at.isoformat() if j.published_at else None,
                "reach": m.get("reach"),
                "views": m.get("views"),
                "likes": m.get("likes"),
                "comments": m.get("comments"),
                "saved": m.get("saved"),
                "shares": m.get("shares"),
                "clicks": m.get("clicks"),
                "total_interactions": m.get("total_interactions"),
                "subscribers_gained": m.get("subscribers_gained"),
                "average_view_percentage": m.get("average_view_percentage"),
                "metric_statuses": st,
            })

        return {
            "days": days,
            "last_synced_at": latest_sync.isoformat() if latest_sync else None,
            "time_series": sorted(by_date.values(), key=lambda x: x["date"])[-days:],
            "posts": posts,
            "groups": list(plat_groups.values()),
            "source": "OFFICIAL_PLATFORM_APIS" if snapshots else "NO_INSIGHTS_SYNCED_YET",
        }

    def export_csv(self, **kwargs) -> str:
        overview = self.get_overview(**kwargs)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "job_id", "content_id", "brand_id", "account_id", "platform",
            "remote_post_id", "published_at", "views", "reach", "likes",
            "comments", "shares", "saved", "clicks", "total_interactions",
            "subscribers_gained", "average_view_percentage", "permalink",
        ])
        for p in overview.get("posts", []):
            writer.writerow([
                p.get("id", ""), p.get("content_id", ""), p.get("brand_id", ""),
                p.get("account_id", ""), p.get("platform", ""), p.get("remote_post_id", ""),
                p.get("published_at", ""), p.get("views") if p.get("views") is not None else "",
                p.get("reach") if p.get("reach") is not None else "",
                p.get("likes") if p.get("likes") is not None else "",
                p.get("comments") if p.get("comments") is not None else "",
                p.get("shares") if p.get("shares") is not None else "",
                p.get("saved") if p.get("saved") is not None else "",
                p.get("clicks") if p.get("clicks") is not None else "",
                p.get("total_interactions") if p.get("total_interactions") is not None else "",
                p.get("subscribers_gained") if p.get("subscribers_gained") is not None else "",
                p.get("average_view_percentage") if p.get("average_view_percentage") is not None else "",
                p.get("permalink", ""),
            ])
        return buf.getvalue()
