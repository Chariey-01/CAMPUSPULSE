from tests.conftest import auth_header


def test_public_place_list_returns_only_approved(client, approved_place, pending_place):
    response = client.get("/api/places")
    assert response.status_code == 200
    body = response.get_json()
    names = [item["name"] for item in body["items"]]
    assert names == ["Java House"]
    assert body["total"] == 1
    assert "review_count" in body["items"][0]


def test_place_list_supports_search_filter_and_pagination(client, category, student, approved_place):
    from app.extensions import db
    from app.models import Place

    db.session.add(
        Place(
            name="Main Library",
            category_id=category.id,
            submitted_by=student.id,
            status="Approved",
        )
    )
    db.session.commit()

    search = client.get("/api/places?search=Java")
    assert [item["name"] for item in search.get_json()["items"]] == ["Java House"]

    filtered = client.get(f"/api/places?category_id={category.id}&per_page=1&page=1")
    body = filtered.get_json()
    assert body["per_page"] == 1
    assert body["total"] == 2
    assert body["has_next"] is True


def test_get_approved_place_is_public(client, approved_place):
    response = client.get(f"/api/places/{approved_place.id}")
    assert response.status_code == 200
    assert response.get_json()["name"] == "Java House"


def test_pending_place_is_hidden_from_public_and_other_students(
    client, pending_place, other_token, student_token, admin_token
):
    assert client.get(f"/api/places/{pending_place.id}").status_code == 404
    assert client.get(
        f"/api/places/{pending_place.id}", headers=auth_header(other_token)
    ).status_code == 404

    owner = client.get(f"/api/places/{pending_place.id}", headers=auth_header(student_token))
    assert owner.status_code == 200
    assert owner.get_json()["status"] == "Pending"

    admin = client.get(f"/api/places/{pending_place.id}", headers=auth_header(admin_token))
    assert admin.status_code == 200


def test_authenticated_user_can_submit_place(client, student_token, category):
    response = client.post(
        "/api/places",
        json={
            "name": "Campus Grill",
            "category_id": category.id,
            "description": "Fast food",
            "image_url": "https://images.example.com/grill.jpg",
        },
        headers=auth_header(student_token),
    )
    assert response.status_code == 201
    body = response.get_json()
    assert body["status"] == "Pending"
    assert body["name"] == "Campus Grill"

    mine = client.get("/api/places/mine", headers=auth_header(student_token))
    assert mine.status_code == 200
    assert any(item["name"] == "Campus Grill" for item in mine.get_json()["items"])


def test_place_create_validation_errors(client, student_token, category):
    headers = auth_header(student_token)

    unauthenticated = client.post("/api/places", json={"name": "X", "category_id": category.id})
    assert unauthenticated.status_code == 401

    missing = client.post("/api/places", json={"name": "No category"}, headers=headers)
    assert missing.status_code == 400

    unknown_category = client.post(
        "/api/places",
        json={"name": "Ghost", "category_id": 999},
        headers=headers,
    )
    assert unknown_category.status_code == 404

    bad_url = client.post(
        "/api/places",
        json={"name": "Bad URL", "category_id": category.id, "image_url": "javascript:alert(1)"},
        headers=headers,
    )
    assert bad_url.status_code == 400


def test_owner_and_admin_can_update_place_but_other_student_cannot(
    client, approved_place, student_token, other_token, admin_token
):
    forbidden = client.put(
        f"/api/places/{approved_place.id}",
        json={"opening_hours": "9-5"},
        headers=auth_header(other_token),
    )
    assert forbidden.status_code == 403

    owner = client.put(
        f"/api/places/{approved_place.id}",
        json={"opening_hours": "7:00 AM - 9:00 PM"},
        headers=auth_header(student_token),
    )
    assert owner.status_code == 200
    assert owner.get_json()["opening_hours"] == "7:00 AM - 9:00 PM"

    admin = client.put(
        f"/api/places/{approved_place.id}",
        json={"phone": "0700000000"},
        headers=auth_header(admin_token),
    )
    assert admin.status_code == 200
    assert admin.get_json()["phone"] == "0700000000"


def test_owner_can_delete_place_other_student_cannot(
    client, approved_place, other_token, student_token
):
    forbidden = client.delete(
        f"/api/places/{approved_place.id}",
        headers=auth_header(other_token),
    )
    assert forbidden.status_code == 403

    deleted = client.delete(
        f"/api/places/{approved_place.id}",
        headers=auth_header(student_token),
    )
    assert deleted.status_code == 204
    assert client.get(f"/api/places/{approved_place.id}").status_code == 404
