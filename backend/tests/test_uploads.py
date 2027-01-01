from tests.conftest import auth_header


def test_upload_signature_requires_auth(client):
    response = client.post(
        "/api/uploads/signature",
        json={"content_type": "image/jpeg", "file_size": 1024, "filename": "photo.jpg"},
    )
    assert response.status_code == 401


def test_upload_signature_returns_mocked_cloudinary_payload(client, student_token, monkeypatch):
    monkeypatch.setattr(
        "app.utils.uploads.cloudinary.utils.api_sign_request",
        lambda params, secret: "mocked-signature",
    )

    response = client.post(
        "/api/uploads/signature",
        json={"content_type": "image/png", "file_size": 2048, "filename": "campus.png"},
        headers=auth_header(student_token),
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["signature"] == "mocked-signature"
    assert body["cloud_name"] == "test-cloud"
    assert body["api_key"] == "test-api-key"
    assert body["folder"] == "campuspulse"
    assert "api_secret" not in body
    assert body["max_file_size"] == 5 * 1024 * 1024
    assert "image/png" in body["allowed_content_types"]


def test_upload_signature_rejects_invalid_type_size_and_extension(client, student_token, monkeypatch):
    monkeypatch.setattr(
        "app.utils.uploads.cloudinary.utils.api_sign_request",
        lambda params, secret: "mocked-signature",
    )
    headers = auth_header(student_token)

    bad_type = client.post(
        "/api/uploads/signature",
        json={"content_type": "application/pdf", "file_size": 1024, "filename": "notes.pdf"},
        headers=headers,
    )
    assert bad_type.status_code == 400

    too_big = client.post(
        "/api/uploads/signature",
        json={"content_type": "image/jpeg", "file_size": 6 * 1024 * 1024, "filename": "huge.jpg"},
        headers=headers,
    )
    assert too_big.status_code == 400

    bad_ext = client.post(
        "/api/uploads/signature",
        json={"content_type": "image/jpeg", "file_size": 1024, "filename": "payload.exe"},
        headers=headers,
    )
    assert bad_ext.status_code == 400

    missing = client.post("/api/uploads/signature", json={}, headers=headers)
    assert missing.status_code == 400
