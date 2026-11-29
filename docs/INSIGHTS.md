# Instagram Insights & Analytics Synchronization

## 1. Official Endpoints Used
- **Account Insights:** `GET https://graph.instagram.com/{version}/{ig_user_id}/insights?metric=reach,views,total_interactions&period=day`
- **Media Insights:** `GET https://graph.instagram.com/{version}/{ig_media_id}/insights?metric=views,reach,likes,comments,shares,saved,total_interactions`
- Requires `instagram_business_manage_insights` scope.

## 2. Delayed & Unavailable Metrics Policy
- Instagram Insights can be delayed up to **48 hours** and subject to privacy thresholds (e.g. 100+ followers for certain account metrics) or media-type differences.
- YUJ STUDIO stores per-metric status (`ok`, `pending`, `unavailable`, `rate_limited`) in `insights_snapshots.metric_statuses_json`.
- **Zero-Fabrication Rule:** Missing or pending metrics are stored as `null` (`None`), never coerced to `0` and never synthesized.
- If Meta returns error code `100` on a batch request, `InstagramInsightsService` falls back to individual metric queries so supported metrics still synchronize cleanly.
