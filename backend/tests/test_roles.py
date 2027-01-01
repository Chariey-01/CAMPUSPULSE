from tests.conftest import auth_header


def test_student_cannot_use_admin_category_or_moderation_endpoints(
    client, student_token, pending_place, category
):
    headers = auth_header(student_token)

    create_category = client.post("/api/categories", json={"name": "Bookstore"}, headers=headers)
    assert create_category.status_code == 403

    update_category = client.put(
        f"/api/categories/{category.id}",
        json={"description": "nope"},
        headers=headers,
    )
    assert update_category.status_code == 403

    delete_category = client.delete(f"/api/categories/{category.id}", headers=headers)
    assert delete_category.status_code == 403

    pending = client.get("/api/places/pending", headers=headers)
    assert pending.status_code == 403

    approve = client.post(f"/api/places/{pending_place.id}/approve", headers=headers)
    assert approve.status_code == 403

    reject = client.post(f"/api/places/{pending_place.id}/reject", headers=headers)
    assert reject.status_code == 403


def test_unauthenticated_admin_endpoints_are_unauthorized(client, pending_place):
    assert client.get("/api/places/pending").status_code == 401
    assert client.post("/api/categories", json={"name": "Bookstore"}).status_code == 401
    assert client.post(f"/api/places/{pending_place.id}/approve").status_code == 401


def test_admin_can_create_category_and_moderate_places(client, admin_token, pending_place):
    headers = auth_header(admin_token)

    created = client.post(
        "/api/categories",
        json={"name": "Bookstore", "description": "Textbooks"},
        headers=headers,
    )
    assert created.status_code == 201
    assert created.get_json()["name"] == "Bookstore"

    pending = client.get("/api/places/pending", headers=headers)
    assert pending.status_code == 200
    assert pending.get_json()["total"] == 1

    approved = client.post(f"/api/places/{pending_place.id}/approve", headers=headers)
    assert approved.status_code == 200
    assert approved.get_json()["status"] == "Approved"

    public = client.get(f"/api/places/{pending_place.id}")
    assert public.status_code == 200
    assert public.get_json()["name"] == "Sunrise Hostel"


def test_admin_can_reject_pending_place(client, admin_token, pending_place):
    rejected = client.post(
        f"/api/places/{pending_place.id}/reject",
        headers=auth_header(admin_token),
    )
    assert rejected.status_code == 200
    assert rejected.get_json()["status"] == "Rejected"

    public = client.get(f"/api/places/{pending_place.id}")
    assert public.status_code == 404
