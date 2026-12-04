"""Tests for FastAPI Flutter Web production serving and SPA fallback routing."""
from __future__ import annotations

import os
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import _resolve_frontend_dir, create_app


def _make_app(tmp_path: Path, monkeypatch, *, legacy: bool = False):
    monkeypatch.setenv("YUJ_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("YUJ_AUTH_MODE", "demo")
    if legacy:
        monkeypatch.setenv("YUJ_FRONTEND_LEGACY", "true")
    else:
        monkeypatch.delenv("YUJ_FRONTEND_LEGACY", raising=False)
    monkeypatch.delenv("YUJ_FRONTEND_DIR", raising=False)
    return create_app()


def test_resolve_frontend_dir_prefers_flutter_build(tmp_path, monkeypatch):
    monkeypatch.delenv("YUJ_FRONTEND_DIR", raising=False)
    monkeypatch.delenv("YUJ_FRONTEND_LEGACY", raising=False)
    resolved = _resolve_frontend_dir()
    assert resolved.name == "web"
    assert (resolved / "index.html").is_file()


def test_flutter_spa_serving_and_api_precedence(tmp_path, monkeypatch):
    app = _make_app(tmp_path, monkeypatch, legacy=False)
    client = TestClient(app)

    home = client.get("/")
    assert home.status_code == 200
    assert "flutter_bootstrap.js" in home.text

    # Deep links must return index.html for client-side GoRouter handling
    for route in ("/campaigns", "/analytics", "/planner", "/reviews"):
        resp = client.get(route)
        assert resp.status_code == 200, f"Expected 200 for SPA route {route}"
        assert "flutter_bootstrap.js" in resp.text

    # API routes must never fall back to index.html
    api_miss = client.get("/api/definitely-not-a-real-endpoint")
    assert api_miss.status_code == 404

    # Missing static file extensions must return 404, not index.html
    asset_miss = client.get("/nonexistent_bundle.js")
    assert asset_miss.status_code == 404

    # Health check remains functional
    health = client.get("/health/live")
    assert health.status_code == 200


def test_legacy_frontend_fallback_env_flag(tmp_path, monkeypatch):
    app = _make_app(tmp_path, monkeypatch, legacy=True)
    client = TestClient(app)

    home = client.get("/")
    assert home.status_code == 200
    assert "flutter_bootstrap.js" not in home.text
    assert client.get("/styles.css").status_code == 200
