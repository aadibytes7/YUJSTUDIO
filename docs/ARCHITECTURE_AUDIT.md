# YUJ STUDIO — Architecture Audit (Phase 0 Baseline)

**Audit Date:** 2026-11-28  
**Repository:** `https://github.com/aadibytes7/YUJSTUDIO` (`main` @ `e6d596d`)  
**Scope:** Full-stack inspection of `backend/gateway.py`, `frontend/index.html`, `frontend/app.js`, `frontend/engine15.html`, `frontend/styles.css`, `backend/Dockerfile`, deployment configs, existing docs, and test suites.

---

## 1. Current Repository Topology

| Path | Role | Audit Observations |
|---|---|---|
| `backend/gateway.py` | Monolithic FastAPI server (944 lines) | Serves static frontend files (`/` `/styles.css` `/app.js` `/engine15.html`), handles auth/CSRF, stores in-memory state (`UPLOADED_ASSETS`, `CREATED_CAMPAIGNS`, `CREATED_CONTENT`, `CREATED_JOBS`), uploads media locally and optionally to Supabase, and directly calls Meta Graph API (`graph.facebook.com/v21.0`). |
| `backend/requirements.txt` | Backend Python dependencies | Pins minimum bounds only (`fastapi>=0.115,<1`, `uvicorn>=0.30,<1`, `httpx>=0.27,<1`, `pydantic>=2.7,<3`, `python-multipart>=0.0.9,<1`, `supabase>=2.0.0`). Missing `cryptography`, `sqlalchemy`, `alembic`, `psycopg`, `redis`, `arq`, `pillow`, `pytest`. |
| `requirements.txt` | Root Python dependencies | Includes `pytest>=8.0` but omits `supabase>=2.0.0`, causing immediate `ModuleNotFoundError: No module named 'supabase'` if installed from root `requirements.txt`. |
| `backend/Dockerfile` | Container definition | Copies `index.html`, `styles.css`, `app.js`, `gateway.py`, `assets/` from the Docker build context (`backend/`), which breaks unless `frontend/` assets are copied into `backend/` first (they are not). No `docker-compose.yml`, no `.dockerignore`, no PostgreSQL or Redis services. |
| `frontend/index.html` | Main SPA shell (321 lines) | Loads `styles.css`, Tailwind CDN (`https://cdn.tailwindcss.com`), and `app.js` (`defer`). Includes login overlay, modal overlay, command palette, sidebar with 9 modules + link to `engine15.html`. |
| `frontend/app.js` | Monolithic SPA runtime (4,994 lines) | Contains icon registry, demo data generator (`freshDemo`), gateway client (`gatewayFetch`), state object, 9 screen renderers, modals, command palette, event listeners, and test exports. Hardcodes `API_BASE_URL = 'https://yujstudio.onrender.com'` for non-localhost hosts and embeds `yuj_admin_secret_key_1234567890_v05`. |
| `frontend/engine15.html` | Standalone creative studio (4,303 lines) | Client-side canvas designer with inline JS. Hardcodes `API_BASE_URL = 'https://yujstudio.onrender.com'` and `X-YUJ-Social-Key: yuj_admin_secret_key_1234567890_v05`. |
| `frontend/vercel.json` | Vercel rewrite config | Proxies `/api/(.*)` to `https://yujstudio.onrender.com/api/$1`. |
| `backend/tests/*` | Backend pytest suite (3 files) | `test_gateway.py` (5 tests), `test_real_social_compat.py` (1 test), `test_full_stack_e2e.py` (1 test). Two files skip unless a local Windows Downloads folder (`C:\Users\praja\Downloads\YUJ_Engine15_Integrated_v1_6\yuj_social_publisher_v0_6\src`) exists. |
| `frontend/tests/*` | Frontend Node VM smoke tests (3 files) | `check_ui_runtime.cjs`, `check_ui_flows.cjs`, `test_dynamic_dashboard.cjs`. Run exclusively in `demo` mode with mocked `fetch` throwing errors. |

---

## 2. End-to-End User Journey Mapping (Current Reality vs. Intended Design)

1. **Onboarding & Login:**
   - **Intended:** Multi-tenant or operator login followed by one-click **Continue with Instagram** OAuth onboarding (`Instagram API with Instagram Login`).
   - **Actual:** Single shared `YUJ_CONSOLE_PASSWORD` form (`POST /api/login`) or hardcoded `X-YUJ-Social-Key` bypass. Zero Instagram OAuth endpoints exist. Accounts are hardcoded in `gateway.py` (`"Taxilaauto · Instagram"`, ID `"17841450567419332"`, Facebook Page `"1331411980059857"`) and read from `META_ACCESS_TOKEN` env var.
2. **Brand & Campaign Creation:**
   - **Actual:** `POST /api/social/v1/campaigns` appends a dict to process-local `CREATED_CAMPAIGNS` in `gateway.py` without calling `require_session()`, without persistence, and without multi-tenant ownership.
3. **Content Planning & Creative Lab:**
   - **Actual:** `planner` calls `/v1/plans/weekly`, which is NOT implemented in `social_proxy` inline handlers and falls through to `JSONResponse([])` when `SOCIAL_BASE_URL` is unset! `creative` / `engine15.html` exports PNGs to `POST /api/social/v1/assets`.
4. **Media Upload:**
   - **Actual:** `POST /api/social/v1/assets` reads full file bytes into FastAPI memory, writes to `frontend/uploads/{safe_name}` (using unvalidated user filename suffix), optionally uploads to Supabase bucket `social-media-assets` (`SUPABASE_URL` hardcoded fallback `https://wztnopehqmufawgkjzya.supabase.co`), and appends metadata to in-memory `UPLOADED_ASSETS`. No video/Reels support, no signed browser-to-Supabase direct upload, no MIME magic-byte verification.
5. **Approval Gate:**
   - **Actual:** `POST /api/social/v1/content/{id}/approve` sets `status = "approved"` in `CREATED_CONTENT` in memory, **without checking `require_session()`** and **without enforcing approval before scheduling/publishing**. `POST /api/social/v1/content/{id}/schedule` never checks `draft["status"] == "approved"`!
6. **Scheduling & Publishing:**
   - **Actual:** `POST /api/social/v1/content/{id}/schedule` **ignores `scheduled_at`** (except saving the string in `job_record`) and **immediately executes `publish_to_instagram()` and `publish_to_facebook()` synchronously inside the HTTP request**. If `META_ACCESS_TOKEN` is unset, it falsely sets `draft["status"] = "published"` (`gateway.py:807`) and returns HTTP 200 `"status": "success"`! Only single-photo publishing via `graph.facebook.com/v21.0/{ig_id}/media` is implemented — no Reels (`media_type=REELS` + container status polling), no Carousel, no Stories, no background worker queue, no idempotency.
7. **Analytics & Insights:**
   - **Actual:** `GET /api/social/v1/analytics/overview` matches `any(k in path for k in ["plans", "analytics", ...])` and returns an empty `[]` (`gateway.py:924-925`). No real Meta Insights API integration exists.

---

## 3. Broken or Incomplete Features Summary

| Area | Status | Details |
|---|---|---|
| Demo vs. Live Isolation | **Broken** | `live = bool(config.social_base_url or os.getenv("META_ACCESS_TOKEN") or True)` forces live mode even with empty `Config()`. |
| Upstream Proxy Reachability | **Shadowed** | `social_proxy` intercepts `accounts`, `campaigns`, `content`, `jobs`, `calendar`, `ops/overview`, `analytics`, `production` before `forward()` is reached, breaking proxy compatibility when `SOCIAL_BASE_URL` is configured. |
| Persistence | **Missing** | All runtime state (`UPLOADED_ASSETS`, `CREATED_CAMPAIGNS`, `CREATED_CONTENT`, `CREATED_JOBS`) is lost on server restart. |
| Instagram OAuth & Account Type Check | **Missing** | No OAuth authorize/callback, no Personal vs. Business/Creator check, hardcoded Taxilaauto IDs. |
| Reels / Carousel / Stories Publishing | **Missing** | Only synchronous single-image `graph.facebook.com/v21.0` publish exists. |
| Background Worker & Scheduling | **Missing** | No Redis/ARQ/Celery worker; `/schedule` publishes immediately. |
| Approval Enforcement | **Bypassable** | `/schedule` does not verify `approved` state; editing after approval is not locked in inline handlers. |
| Insights Sync | **Missing** | `/analytics/overview` returns `[]` in live mode. |
| Docker Build | **Broken** | `backend/Dockerfile` references `index.html`, `styles.css`, `app.js`, `assets` relative to `backend/`, where only `assets/` exists. |
| Baseline Backend Tests | **Failing** | `pytest` fails collection with `ModuleNotFoundError: No module named 'supabase'` in default Python environment; `test_gateway.py` fails on demo mode, CSRF, and shadowed routes even after `supabase` install. |

---

## 4. Baseline Test Report (Pre-Change)

Executed on 2026-11-28:

1. **System Python (`py -3.10 -m pytest -v`)**:
   - **Result:** `3 collection errors` (`test_gateway.py`, `test_real_social_compat.py`, `test_full_stack_e2e.py`) due to `ModuleNotFoundError: No module named 'supabase'` in `backend/gateway.py:30`.
2. **Frontend Node VM Suite (`node frontend/tests/*.cjs`)**:
   - `check_ui_runtime.cjs`: **PASS** (all 9 demo page renderers boot in offline demo mode).
   - `check_ui_flows.cjs`: **PASS** (demo-mode campaign creation, approval, and scheduling simulation).
   - `test_dynamic_dashboard.cjs`: **PASS** (demo-mode pulse chart, analytics filters, and empty/error states).
   - **Caveat:** All 3 Node tests stub `fetch` to throw and only exercise `env.mode === 'demo'`; none test live mode, CSRF, OAuth, uploads, Quick Publish, or real backend integration.
