# YUJ STUDIO V2.0 — Deployment Guide

## 1. Environment Modes
- `demo`: Offline seeded frontend simulation; live API routes return `503`.
- `development`: Local live mode with SQLite or PostgreSQL, local or Supabase storage.
- `production`: Enforces PostgreSQL (`DATABASE_URL`), `TOKEN_ENCRYPTION_KEYS`, `YUJ_SESSION_SECRET` (>= 32 chars), explicit `YUJ_CONSOLE_ORIGIN`, and `YUJ_COOKIE_SECURE=true`.

## 2. Local Development
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env

# Run database migrations
cd backend
alembic upgrade head

# Start API server
uvicorn app.main:app --host 127.0.0.1 --port 8088 --reload

# Start ARQ background worker (requires Redis)
arq app.workers.tasks.WorkerSettings
```

## 3. Docker Compose (PostgreSQL + Redis + API + Worker)
```bash
cp .env.example .env
# Populate secrets in .env (TOKEN_ENCRYPTION_KEYS, YUJ_SESSION_SECRET, INSTAGRAM_APP_*, SUPABASE_*)
docker compose up --build -d
docker compose exec api alembic upgrade head
```
Generate a Fernet key for `TOKEN_ENCRYPTION_KEYS`:
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

## 4. Production Flutter Web & Render Docker Deployment
The repository's `Dockerfile` and `backend/Dockerfile` use a **two-stage build**:
1. **Builder stage (`debian:bookworm-slim`)**: installs Flutter `3.50.1`, runs `flutter pub get`, `flutter analyze --no-fatal-infos`, and `flutter build web --release --no-web-resources-cdn` inside `frontend_flutter/`.
2. **Runtime stage (`python:3.12-slim`)**: installs Python dependencies from `requirements.txt`, copies `backend/` and the compiled `frontend_flutter/build/web` directory, and starts `uvicorn` on `${PORT:-8088}` without including the Flutter SDK in the final image.

### Frontend Resolution & Fallback Flags
- By default, FastAPI (`backend/app/main.py`) serves `frontend_flutter/build/web` with SPA fallback routing for deep links (`/campaigns`, `/analytics`, `/planner`, `/reviews`, etc.) while preserving `/api/*`, `/health*`, `/media/*`, and `/uploads/*` precedence.
- Set `YUJ_FRONTEND_LEGACY=true` to serve the legacy Vanilla JS frontend (`frontend/`) as an emergency fallback.
- Set `YUJ_FRONTEND_DIR=/custom/path` to override the frontend directory explicitly.

### Render Configuration
- **Build**: Docker (`./Dockerfile` at repo root)
- **Required Env Vars**:
  - `YUJ_ENV=production`
  - `YUJ_AUTH_MODE=live`
  - `DATABASE_URL=<postgres-connection-string>`
  - `YUJ_SESSION_SECRET=<32+-char-secret>`
  - `TOKEN_ENCRYPTION_KEYS=<fernet-key>`
  - `YUJ_CONSOLE_ORIGIN=https://yujstudio.onrender.com`
  - `YUJ_COOKIE_SECURE=true`
- **Health Check**: `GET /health`

