# Meta Developer App & Instagram Login Setup

## 1. Prerequisites
- A Meta Developer account at `https://developers.facebook.com/`.
- A professional Instagram account (**Business** or **Creator**) for development testing.

## 2. Create & Configure Meta App
1. Create a new App in Meta App Dashboard and add the **Instagram** product (**Instagram API with Instagram Login**).
2. Under **Instagram → API setup with Instagram login**, record:
   - **Instagram App ID** (`INSTAGRAM_APP_ID`)
   - **Instagram App Secret** (`INSTAGRAM_APP_SECRET` and `META_APP_SECRET`)
3. Add **OAuth Redirect URI**:
   - Production: `https://<your-domain>/api/v1/instagram/oauth/callback`
   - Local HTTPS tunnel (e.g. ngrok/cloudflared): `https://<tunnel-domain>/api/v1/instagram/oauth/callback`
4. Request permissions/scopes:
   - `instagram_business_basic`
   - `instagram_business_content_publish`
   - `instagram_business_manage_insights`
   - `instagram_business_manage_comments` (optional)

## 3. Compliance URLs (App Settings → Basic)
- **Privacy Policy URL:** `https://<your-domain>/privacy-policy`
- **Data Deletion Request URL:** `https://<your-domain>/data-deletion-callback`

## 4. Webhooks Configuration
- **Callback URL:** `https://<your-domain>/api/v1/webhooks/meta`
- **Verify Token:** Must match `META_WEBHOOK_VERIFY_TOKEN` in `.env`.

## 5. Environment Variables
```env
INSTAGRAM_APP_ID=...
INSTAGRAM_APP_SECRET=...
INSTAGRAM_REDIRECT_URI=https://<your-domain>/api/v1/instagram/oauth/callback
META_GRAPH_API_VERSION=v22.0
META_APP_SECRET=...
META_WEBHOOK_VERIFY_TOKEN=...
```

## 6. Development Mode vs. Public Launch
- **Development Mode (Standard Access):** Only Instagram accounts added as **Instagram Testers** under **App Roles → Roles** can complete OAuth and publish.
- **Public Launch (Advanced Access):** Requires completing Meta App Review (see [META_APP_REVIEW.md](META_APP_REVIEW.md)) and switching the app to **Live** mode.
