from tests.conftest import auth_header


def test_anyone_can_list_reviews_for_approved_place(client, approved_place, student, app):
    from app.extensions import db
    from app.models import Review

    db.session.add(
        Review(user_id=student.id, place_id=approved_place.id, rating=5, comment="Great coffee")
    )
    db.session.commit()

    response = client.get(f"/api/places/{approved_place.id}/reviews")
    assert response.status_code == 200
    body = response.get_json()
    assert len(body) == 1
    assert body[0]["comment"] == "Great coffee"
    assert body[0]["user"]["username"] == "jane_doe"
    assert "email" not in body[0]["user"]


def test_reviews_for_pending_place_are_not_public(client, pending_place):
    response = client.get(f"/api/places/{pending_place.id}/reviews")
    assert response.status_code == 404


def test_authenticated_user_can_create_review(client, approved_place, student_token):
    response = client.post(
        f"/api/places/{approved_place.id}/reviews",
        json={"rating": 4, "comment": "Friendly staff"},
        headers=auth_header(student_token),
    )
    assert response.status_code == 201
    assert response.get_json()["rating"] == 4

    listed = client.get(f"/api/places/{approved_place.id}/reviews")
    assert listed.get_json()[0]["comment"] == "Friendly staff"


def test_review_validation_errors(client, approved_place, pending_place, student_token):
    headers = auth_header(student_token)

    unauthenticated = client.post(
        f"/api/places/{approved_place.id}/reviews",
        json={"rating": 5},
    )
    assert unauthenticated.status_code == 401

    too_high = client.post(
        f"/api/places/{approved_place.id}/reviews",
        json={"rating": 9, "comment": "nope"},
        headers=headers,
    )
    assert too_high.status_code == 400

    not_int = client.post(
        f"/api/places/{approved_place.id}/reviews",
        json={"rating": "abc", "comment": "nope"},
        headers=headers,
    )
    assert not_int.status_code == 400
    assert not_int.is_json

    missing = client.post(
        f"/api/places/{approved_place.id}/reviews",
        json={"comment": "no rating"},
        headers=headers,
    )
    assert missing.status_code == 400

    pending = client.post(
        f"/api/places/{pending_place.id}/reviews",
        json={"rating": 5, "comment": "too soon"},
        headers=headers,
    )
    assert pending.status_code == 400


def test_owner_can_edit_review_other_student_cannot(
    client, approved_place, student, student_token, other_token
):
    created = client.post(
        f"/api/places/{approved_place.id}/reviews",
        json={"rating": 3, "comment": "Okay"},
        headers=auth_header(student_token),
    )
    review_id = created.get_json()["id"]

    forbidden = client.put(
        f"/api/reviews/{review_id}",
        json={"comment": "hijacked"},
        headers=auth_header(other_token),
    )
    assert forbidden.status_code == 403

    updated = client.put(
        f"/api/reviews/{review_id}",
        json={"rating": 5, "comment": "Even better"},
        headers=auth_header(student_token),
    )
    assert updated.status_code == 200
    assert updated.get_json()["rating"] == 5
    assert updated.get_json()["comment"] == "Even better"


def test_owner_or_admin_can_delete_review(client, approved_place, student_token, other_token, admin_token):
    first = client.post(
        f"/api/places/{approved_place.id}/reviews",
        json={"rating": 2, "comment": "Busy"},
        headers=auth_header(student_token),
    )
    review_id = first.get_json()["id"]

    forbidden = client.delete(f"/api/reviews/{review_id}", headers=auth_header(other_token))
    assert forbidden.status_code == 403

    deleted = client.delete(f"/api/reviews/{review_id}", headers=auth_header(student_token))
    assert deleted.status_code == 204

    second = client.post(
        f"/api/places/{approved_place.id}/reviews",
        json={"rating": 1, "comment": "Closed"},
        headers=auth_header(student_token),
    )
    admin_deleted = client.delete(
        f"/api/reviews/{second.get_json()['id']}",
        headers=auth_header(admin_token),
    )
    assert admin_deleted.status_code == 204
