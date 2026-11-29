# Meta App Review & Compliance Guide

> **Important:** Development-mode functionality works with authorized App Roles / Instagram Testers only. Public access for external users requires Meta App Review approval for Advanced Access permissions. Do not claim App Review completion until Meta formally approves the submission.

## 1. Standard Access vs. Advanced Access
- **Standard Access (Development Mode):** Permitted for app administrators, developers, and invited Instagram Testers.
- **Advanced Access (Live Mode):** Required before general Business/Creator users outside app roles can authenticate with `instagram_business_basic`, `instagram_business_content_publish`, and `instagram_business_manage_insights`.

## 2. Permission Justifications
| Permission | Justification |
|---|---|
| `instagram_business_basic` | Identify the connected Instagram Business/Creator account (`user_id`, `username`, `account_type`), verify eligibility (rejecting Personal accounts), and display connected channels in the user's brand workspace. |
| `instagram_business_content_publish` | Publish human-approved photos, Reels, Carousels, and Stories scheduled by the account owner via the Quick Publish Drawer and Review Queue. |
| `instagram_business_manage_insights` | Sync organic account and media insights (`reach`, `views`, `likes`, `comments`, `shares`, `saved`, `total_interactions`) into the Performance dashboard. |

## 3. Stored Meta User Data & Handling
- Stored fields: `ig_user_id`, `username`, `display_name`, `account_type`, `profile_picture_url`, `scopes`, `token_expires_at`, encrypted access token (`MultiFernet`), and historical `insights_snapshots`.
- Disconnection (`DELETE /api/v1/accounts/{id}`) immediately wipes `encrypted_access_token` and marks the account `disconnected`.
- Data Deletion Callback (`POST /data-deletion-callback`) verifies Meta's HMAC-SHA256 `signed_request`, clears all stored credentials for the requesting `user_id`, records a `DataDeletionRequest`, and returns `{"url": ".../deletion-status?code=...", "confirmation_code": "..."}`.

## 4. App Review Screencast Checklist
Record end-to-end screencasts showing:
1. **OAuth Login & Eligibility:** Clicking **CONTINUE WITH INSTAGRAM**, authorizing scopes, returning to Settings with verified `@username` and `Business`/`Media_Creator` badge (plus showing Personal account rejection & conversion guide).
2. **Photo Publishing:** Uploading an image in Quick Publish Drawer -> human approval -> publishing -> showing the live post on Instagram.
3. **Reel Publishing:** Uploading an MP4 Reel -> approval -> container processing (`IN_PROGRESS` -> `FINISHED`) -> live Reel on Instagram.
4. **Insights Retrieval:** Clicking **Sync Instagram Insights** in Performance and showing fetched `reach`, `views`, and media metrics.
5. **Privacy & Data Deletion:** Demonstrating account disconnect and `/privacy-policy` + `/data-deletion-callback`.
