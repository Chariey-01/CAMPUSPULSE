from datetime import timedelta

from flask_jwt_extended import decode_token

from app.extensions import db
from app.models import User
from tests.conftest import auth_header, login


def test_register_creates_student_and_hides_password(client):
    response = client.post(
        "/api/auth/register",
        json={"username": "new_student", "email": "new@campuspulse.com", "password": "secure-pass"},
    )
    assert response.status_code == 201
    body = response.get_json()
    assert body["username"] == "new_student"
    assert body["role"] == "student"
    assert "password" not in body
    assert "password_hash" not in body

    stored = User.query.filter_by(username="new_student").first()
    assert stored is not None
    assert stored.password_hash != "secure-pass"
    assert stored.password_hash.startswith("scrypt:")


def test_register_rejects_missing_and_invalid_fields(client):
    missing = client.post("/api/auth/register", json={"username": "ab"})
    assert missing.status_code == 400

    short_password = client.post(
        "/api/auth/register",
        json={"username": "valid_user", "email": "valid@campuspulse.com", "password": "short"},
    )
    assert short_password.status_code == 400
    assert "8 characters" in short_password.get_json()["error"]

    bad_username = client.post(
        "/api/auth/register",
        json={"username": "no spaces", "email": "valid@campuspulse.com", "password": "secure-pass"},
    )
    assert bad_username.status_code == 400

    bad_email = client.post(
        "/api/auth/register",
        json={"username": "valid_user", "email": "not-an-email", "password": "secure-pass"},
    )
    assert bad_email.status_code == 400

    empty_body = client.post("/api/auth/register", data="not-json", content_type="text/plain")
    assert empty_body.status_code == 400


def test_register_rejects_duplicate_username_and_email(client, student):
    username_taken = client.post(
        "/api/auth/register",
        json={"username": "jane_doe", "email": "other@campuspulse.com", "password": "secure-pass"},
    )
    assert username_taken.status_code == 409

    email_taken = client.post(
        "/api/auth/register",
        json={"username": "other_user", "email": "jane@campuspulse.com", "password": "secure-pass"},
    )
    assert email_taken.status_code == 409


def test_login_returns_jwt_with_role_and_expiry(client, student, app):
    response = client.post(
        "/api/auth/login",
        json={"username": "jane_doe", "password": "student-pass"},
    )
    assert response.status_code == 200
    body = response.get_json()
    token = body["access_token"]
    assert body["user"]["username"] == "jane_doe"
    assert "password_hash" not in body["user"]

    with app.app_context():
        decoded = decode_token(token)
    assert decoded["sub"] == str(student.id)
    assert decoded["role"] == "student"
    assert decoded["type"] == "access"
    lifetime = decoded["exp"] - decoded["iat"]
    assert lifetime == int(timedelta(minutes=15).total_seconds())


def test_login_rejects_bad_credentials_and_missing_fields(client, student):
    wrong = client.post("/api/auth/login", json={"username": "jane_doe", "password": "wrong-pass"})
    assert wrong.status_code == 401
    assert wrong.get_json()["error"] == "invalid username or password"

    unknown = client.post("/api/auth/login", json={"username": "nobody", "password": "student-pass"})
    assert unknown.status_code == 401

    missing = client.post("/api/auth/login", json={"username": "jane_doe"})
    assert missing.status_code == 400

    empty = client.post("/api/auth/login")
    assert empty.status_code == 400


def test_me_requires_valid_jwt(client, student_token):
    ok = client.get("/api/auth/me", headers=auth_header(student_token))
    assert ok.status_code == 200
    assert ok.get_json()["username"] == "jane_doe"

    missing = client.get("/api/auth/me")
    assert missing.status_code == 401

    invalid = client.get("/api/auth/me", headers=auth_header("not-a-token"))
    assert invalid.status_code in (401, 422)


def test_protected_route_rejects_expired_token(client, student, app):
    with app.app_context():
        from flask_jwt_extended import create_access_token

        expired = create_access_token(
            identity=str(student.id),
            additional_claims={"role": "student"},
            expires_delta=timedelta(seconds=-1),
        )

    response = client.get("/api/auth/me", headers=auth_header(expired))
    assert response.status_code == 401
