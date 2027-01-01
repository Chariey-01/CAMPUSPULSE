from tests.conftest import auth_header


def test_bookmark_crud_and_idor(client, approved_place, student_token, other_token):
    created = client.post(
        "/api/bookmarks",
        json={"place_id": approved_place.id},
        headers=auth_header(student_token),
    )
    assert created.status_code == 201
    bookmark_id = created.get_json()["id"]

    duplicate = client.post(
        "/api/bookmarks",
        json={"place_id": approved_place.id},
        headers=auth_header(student_token),
    )
    assert duplicate.status_code == 409

    listed = client.get("/api/bookmarks", headers=auth_header(student_token))
    assert listed.status_code == 200
    assert listed.get_json()[0]["place_id"] == approved_place.id

    forbidden = client.delete(f"/api/bookmarks/{bookmark_id}", headers=auth_header(other_token))
    assert forbidden.status_code == 403

    deleted = client.delete(f"/api/bookmarks/{bookmark_id}", headers=auth_header(student_token))
    assert deleted.status_code == 204


def test_bookmark_requires_auth_and_valid_place(client, student_token, pending_place):
    assert client.get("/api/bookmarks").status_code == 401
    missing = client.post("/api/bookmarks", json={}, headers=auth_header(student_token))
    assert missing.status_code == 400
    pending = client.post(
        "/api/bookmarks",
        json={"place_id": pending_place.id},
        headers=auth_header(student_token),
    )
    assert pending.status_code == 404


def test_visit_plan_crud_and_idor(client, approved_place, student_token, other_token):
    created = client.post(
        "/api/visit-plans",
        json={"place_id": approved_place.id, "notes": "Study Friday"},
        headers=auth_header(student_token),
    )
    assert created.status_code == 201
    plan_id = created.get_json()["id"]
    assert created.get_json()["status"] == "Planned"

    listed = client.get("/api/visit-plans", headers=auth_header(student_token))
    assert listed.status_code == 200
    assert listed.get_json()[0]["id"] == plan_id

    forbidden = client.put(
        f"/api/visit-plans/{plan_id}",
        json={"status": "Visited"},
        headers=auth_header(other_token),
    )
    assert forbidden.status_code == 403

    updated = client.put(
        f"/api/visit-plans/{plan_id}",
        json={"status": "Visited"},
        headers=auth_header(student_token),
    )
    assert updated.status_code == 200
    assert updated.get_json()["status"] == "Visited"
    assert updated.get_json()["visited_at"] is not None

    invalid = client.put(
        f"/api/visit-plans/{plan_id}",
        json={"status": "Maybe"},
        headers=auth_header(student_token),
    )
    assert invalid.status_code == 400

    deleted = client.delete(f"/api/visit-plans/{plan_id}", headers=auth_header(student_token))
    assert deleted.status_code == 204


def test_profile_get_and_update_own_only(client, student_token):
    current = client.get("/api/profile", headers=auth_header(student_token))
    assert current.status_code == 200

    updated = client.put(
        "/api/profile",
        json={"bio": "Second year CS", "course": "Computer Science", "year_of_study": 2},
        headers=auth_header(student_token),
    )
    assert updated.status_code == 200
    assert updated.get_json()["bio"] == "Second year CS"
    assert updated.get_json()["year_of_study"] == 2

    invalid_year = client.put(
        "/api/profile",
        json={"year_of_study": "senior"},
        headers=auth_header(student_token),
    )
    assert invalid_year.status_code == 400

    assert client.get("/api/profile").status_code == 401


def test_category_list_and_detail_are_public(client, category):
    listed = client.get("/api/categories")
    assert listed.status_code == 200
    assert listed.get_json()[0]["name"] == "Cafeteria"

    detail = client.get(f"/api/categories/{category.id}")
    assert detail.status_code == 200

    missing = client.get("/api/categories/999")
    assert missing.status_code == 404
