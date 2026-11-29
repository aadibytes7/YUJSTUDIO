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
