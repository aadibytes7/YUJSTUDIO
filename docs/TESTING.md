# YUJ STUDIO V2.0 — Testing Guide

## 1. Backend Tests (`pytest`)
All backend tests run self-contained with mocked Meta Graph API responses (`httpx.MockTransport`) and isolated SQLite/Alembic databases — no real Instagram credentials or local Download folders required.
```bash
PYTHONPATH=backend pytest -v backend/tests
```
Note: `test_real_social_compat.py` and `test_full_stack_e2e.py` remain optional legacy upstream compatibility suites that skip cleanly when the legacy v0.6 package is absent.

## 2. Linting
```bash
ruff check backend
```

## 3. Frontend Tests (Node)
```bash
node frontend/tests/check_ui_runtime.cjs
node frontend/tests/check_ui_flows.cjs
node frontend/tests/test_dynamic_dashboard.cjs
node frontend/tests/test_v2_modules.cjs
```
