# YUJ STUDIO V2.0 — Security Architecture

## 1. Zero-Trust Client & Credential Isolation
- **No Frontend Secrets:** All hardcoded administrative keys (`yuj_admin_secret_key_*`) have been removed from `frontend/` and `backend/`.
- **Encrypted OAuth Tokens at Rest:** Instagram access tokens are encrypted with `cryptography.fernet.MultiFernet` (`TOKEN_ENCRYPTION_KEYS`), supporting seamless key rotation. Decryption failures mark accounts `reauth_required` without exposing secrets.
- **No Raw Token Exposure:** API serializers omit `encrypted_access_token` and never return access tokens to browser clients.

## 2. Authentication, Sessions & RBAC
- **Server-Side Revocable Sessions:** `user_sessions` stores `token_hash` (HMAC-SHA256) and `revoked_at`. Cookies use `HttpOnly`, `SameSite=Strict`, and `Secure` (configurable via `YUJ_COOKIE_SECURE`, required `true` in `production`).
- **Password Hashing:** User passwords are hashed with `hashlib.scrypt` and per-user 16-byte random salts; comparisons use `hmac.compare_digest`.
- **RBAC:** Enforced via `require_session(min_role=...)` across `viewer`, `editor`, `reviewer`, and `admin`. Only `reviewer` and `admin` can approve or reject content.
- **Rate Limiting:** Sliding-window IP rate limiter protects `/api/login`, `/api/auth/login`, and `/api/auth/register`.

## 3. CSRF & Origin Protection
- Every state-changing request (`POST`, `PUT`, `PATCH`, `DELETE`) on cookie-authenticated routes validates:
  1. `Origin` header against explicit `YUJ_CONSOLE_ORIGIN` (no wildcard `*` with credentials, no `*.vercel.app` wildcard).
  2. `X-CSRF-Token` header via `hmac.compare_digest`. Missing or invalid tokens return HTTP `403`.

## 4. Public vs. Protected Routes
- **Public Routes:** `/`, `/styles.css`, `/app.js`, `/src/*`, `/engine15.html`, `/assets/*`, `/health/live`, `/health/ready`, `/api/config`, `/api/session`, `/api/login`, `/api/auth/register`, `/api/auth/login`, `/privacy-policy`, `/data-deletion-callback` (verified via Meta `signed_request` HMAC), `/deletion-status`, `/api/v1/webhooks/meta` (verified via `hub.verify_token` / `X-Hub-Signature-256`), and `/uploads/{filename}` when accompanied by a valid expiring HMAC `?exp=&sig=`.
- **Protected Routes:** Every `/api/v1/*`, `/api/social/*`, `/api/renderer/*`, `/api/auth/me`, and `/api/logout` endpoint enforces `require_session()`.

## 5. Multi-Tenant & File Security
- All tenant queries scope strictly by `(id, user_id)`, backed by PostgreSQL Row-Level Security (`tenant_isolation_*` policies).
- Uploads validate MIME type, magic-byte signatures (JPEG/PNG/WEBP/MP4/MOV), file size, and image dimensions, using generated hex/UUID storage keys and `Path.resolve().is_relative_to()` path-traversal checks.
