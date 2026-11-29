# YUJ STUDIO — Security Audit (Phase 0 Baseline)

**Audit Date:** 2026-11-28  
**Severity Scale:** P0 (Critical / Immediate Exploitation Risk), P1 (High), P2 (Medium)

---

## 1. Critical Findings (P0)

### SEC-001: Hardcoded Administrative Key & Frontend Exposure (P0)
- **Locations:**
  - `backend/gateway.py:404`: `if request.headers.get("X-YUJ-Social-Key") == "yuj_admin_secret_key_1234567890_v05": return` (bypasses `validate_origin`).
  - `backend/gateway.py:417`: `auth_header == "yuj_admin_secret_key_1234567890_v05"` (bypasses `require_session`, granting full admin access without login or CSRF validation).
  - `frontend/app.js:762`: `headers['X-YUJ-Social-Key'] = 'yuj_admin_secret_key_1234567890_v05';`
  - `frontend/engine15.html:4277`: `"X-YUJ-Social-Key": "yuj_admin_secret_key_1234567890_v05"`
- **Impact:** Any unauthenticated user reading public frontend JavaScript/HTML receives a master key that bypasses authentication, origin checks, and CSRF protections in production.
- **Remediation:** Delete every occurrence of `yuj_admin_secret_key_1234567890_v05` from frontend and backend; rotate any previously deployed `SOCIAL_ADMIN_KEY`.

### SEC-002: Missing Authentication on `social_proxy` & `renderer_proxy` Routes (P0)
- **Locations:**
  - `backend/gateway.py:633-926`: `social_proxy` does **not** call `require_session()` on any inline route (`GET /accounts`, `POST /campaigns`, `GET /campaigns`, `POST /content`, `POST /content/{id}/approve`, `POST /content/{id}/schedule`, `POST /jobs/{id}/reschedule`, `GET /content`, `GET /jobs`, `GET /calendar`, `GET /assets`, `GET /ops/overview`, etc.).
  - `backend/gateway.py:932-938`: `renderer_proxy` returns capabilities without `require_session()` when `path` is empty or `renderer_base_url` is unset.
- **Impact:** Unauthenticated internet users can create campaigns, create/approve content, trigger live Instagram/Facebook posts via `/schedule`, and inspect operational data.
- **Remediation:** Enforce `require_session()` at the entry of every protected API route and default-deny unauthenticated requests.

### SEC-003: Broken CSRF Validation on Missing Header (P0)
- **Location:** `backend/gateway.py:424-426`:
  ```python
  header = request.headers.get("X-CSRF-Token", "")
  if header and not hmac.compare_digest(header, csrf_value(token)):
      raise HTTPException(403, "Invalid or missing CSRF token")
  ```
- **Impact:** If `X-CSRF-Token` is omitted (`header == ""`), `if header and ...` evaluates to `False`, completely bypassing CSRF validation on state-changing requests (`POST`, `PUT`, `PATCH`, `DELETE`).
- **Remediation:** Require `not header or not hmac.compare_digest(header, csrf_value(token))` and return HTTP `403`.

### SEC-004: Wildcard CORS Combined with Credentials (P0)
- **Location:** `backend/gateway.py:352-358`:
  ```python
  app.add_middleware(
      CORSMiddleware,
      allow_origins=["*"],
      allow_credentials=True,
      allow_methods=["*"],
      allow_headers=["*"],
  )
  ```
- **And `validate_origin` (`backend/gateway.py:406`):** Allows any `*.vercel.app`, `localhost`, or `127.0.0.1` origin even when `YUJ_CONSOLE_ORIGIN` is configured, and skips checks if `config.console_origin` is empty.
- **Impact:** Violates CORS security boundaries and permits arbitrary third-party Vercel-hosted origins to pass origin checks.
- **Remediation:** Configure `CORSMiddleware` strictly from explicit `YUJ_CONSOLE_ORIGIN` (with explicit dev/prod separation), restrict methods/headers, and remove wildcard `*.vercel.app` bypass.

### SEC-005: Forced Live Mode (`or True`) Bypassing Demo Isolation (P0)
- **Locations:**
  - `backend/gateway.py:348`: `live = bool(config.social_base_url or os.getenv("META_ACCESS_TOKEN") or True)`
  - `backend/gateway.py:490-491`: `"social_configured": bool(... or True)`, `"renderer_configured": bool(... or True)`
  - `backend/gateway.py:807, 841`: Marks drafts `"published"` and returns HTTP 200 success even when `meta_token` is missing.
- **Impact:** Demo mode is broken (`test_demo_mode_is_isolated_and_works_without_secrets` fails); unconfigured production deployments falsely report operational status and simulate publishing success.
- **Remediation:** Implement explicit `ENV_MODE` (`demo`, `development`, `production`) without `or True` fallbacks.

### SEC-006: Unsanitized `/uploads/{filename}` Serving & Path Traversal Risk (P0)
- **Locations:**
  - `backend/gateway.py:469-480`: `file_path = UPLOADS_DIR / filename` with no `resolve().is_relative_to(UPLOADS_DIR)` verification, no strict filename regex/UUID enforcement, and no authentication/tenant ownership check.
  - `backend/gateway.py:575-581`: Trusts `file.filename` extension, reads entire upload into memory without size limit or MIME/magic-byte validation.
- **Impact:** Risk of path traversal, unsafe file upload (e.g., HTML/SVG/script), memory exhaustion DoS, and cross-tenant media exposure.
- **Remediation:** Migrate media uploads to signed direct-to-Supabase Storage URLs with tenant isolation, MIME/magic-byte verification, generated UUID object keys, and hardened local fallback (disabled or strictly sandboxed with UUID keys and `resolve().is_relative_to()`).

### SEC-007: Unencrypted / Env-Only Shared Social Tokens & Hardcoded Account IDs (P0)
- **Locations:**
  - `backend/gateway.py:146-148, 200-207, 637-645, 760-768`: Reads single global `META_ACCESS_TOKEN` and falls back to hardcoded `"17841450567419332"` and `"1331411980059857"`.
  - `backend/gateway.py:588`: Hardcodes `SUPABASE_URL` fallback `"https://wztnopehqmufawgkjzya.supabase.co"`.
- **Impact:** No multi-tenant isolation, no encryption at rest (`Fernet`), no per-user OAuth token lifecycle, and hardcoded third-party IDs in source control.
- **Remediation:** Encrypt all OAuth tokens at rest using `cryptography.Fernet` (with key rotation support via `MultiFernet`), store keys outside the database (`TOKEN_ENCRYPTION_KEYS`), remove all hardcoded account IDs and Supabase URLs.

---

## 2. High/Medium Findings (P1/P2)

- **SEC-008 (P1):** No multi-user accounts, password hashing (`scrypt`/`argon2`/`pbkdf2`), or role-based authorization (`admin`, `reviewer`, `editor`, `viewer`). Only a single global `"workspace_admin"` sub exists.
- **SEC-009 (P1):** Sessions are stateless HMAC cookies with no server-side revocation table (`user_sessions`), meaning `/api/logout` only deletes the browser cookie and stolen cookies remain valid until `exp`.
- **SEC-010 (P1):** `Content-Security-Policy` (`gateway.py:438-442`) includes `'unsafe-inline' 'unsafe-eval'` and hardcodes `https://yujstudio.onrender.com` / `https://yuj-engine15.onrender.com`.
- **SEC-011 (P2):** Rate limiter (`attempts = defaultdict(deque)`) is process-local and only guards `/api/login`, not OAuth callbacks, uploads, or publishing endpoints.
- **SEC-012 (P2):** Error handling prints raw exceptions (`print(f"Failed to resolve meta context: {e}")`) and returns raw Meta `details` JSON (`gateway.py:172, 186, 230`) directly to the client.
