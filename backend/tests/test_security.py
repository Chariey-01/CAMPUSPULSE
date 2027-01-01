from app.config import TestConfig
from app import create_app
from seed import seed_allowed
from tests.conftest import auth_header


def test_security_headers_are_set(client):
    response = client.get("/api/categories")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"


def test_cors_allows_configured_frontend_origin(client):
    response = client.get("/api/categories", headers={"Origin": "http://localhost:5173"})
    assert response.headers.get("Access-Control-Allow-Origin") == "http://localhost:5173"


def test_unknown_route_returns_json_404(client):
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert response.get_json()["error"] == "resource not found"


def test_seed_is_blocked_in_production_without_allow_flag(monkeypatch):
    monkeypatch.setenv("FLASK_ENV", "production")
    monkeypatch.delenv("ALLOW_SEED", raising=False)
    monkeypatch.delenv("RENDER", raising=False)
    assert seed_allowed() is False

    monkeypatch.setenv("ALLOW_SEED", "true")
    assert seed_allowed() is True


def test_login_rate_limit_returns_429(monkeypatch):
    class LimitedConfig(TestConfig):
        RATELIMIT_ENABLED = True

    application = create_app(LimitedConfig)
    client = application.test_client()
    with application.app_context():
        from app.extensions import db

        db.create_all()
        last_status = None
        for _ in range(6):
            last_status = client.post(
                "/api/auth/login",
                json={"username": "nobody", "password": "whatever1"},
            ).status_code
        db.session.remove()
        db.drop_all()

    assert last_status == 429


def test_sql_injection_style_search_does_not_error(client, approved_place):
    response = client.get("/api/places?search=' OR 1=1 --")
    assert response.status_code == 200
    assert response.get_json()["total"] == 0
