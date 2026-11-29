# Known Limitations & External Dependencies

1. **Meta App Review (Public Launch):** Without Meta App Review approval for Advanced Access (`instagram_business_basic`, `instagram_business_content_publish`, `instagram_business_manage_insights`), Instagram Login works only for authorized App Roles / Instagram Testers in Development Mode.
2. **Instagram Personal Accounts:** Personal accounts are rejected by Meta's Instagram Business Login API for publishing and Insights; users must switch to Business or Creator.
3. **Stories Interactive Stickers & Insights Limits:** Basic Instagram Stories containers do not support interactive polls/link stickers; Insights under Instagram Login track organic metrics only (no boosted/ad metrics) and may lag up to 48 hours.
4. **External Runtime Services Required for Live Production:**
   - PostgreSQL 16 (or Supabase PostgreSQL) for persistent multi-tenant storage and RLS.
   - Redis 7 for ARQ background worker scheduling.
   - Supabase Storage bucket configured to allow Meta's servers to fetch HTTPS signed/public URLs.
   - Docker Desktop / daemon was not installed in the local authoring environment (`docker` CLI unavailable locally), so Docker build verification is wired into `.github/workflows/ci.yml` for CI execution.
5. **Client-Side Video Duration Extraction:** Direct browser uploads read video duration via HTML5 `<video>` metadata; server-side `ffprobe` transcoding/inspection can be added inside the ARQ worker container if strict codec transcoding is needed.
