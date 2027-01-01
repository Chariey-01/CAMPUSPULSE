from datetime import datetime, timezone

from flask_restful import Resource
from flask_jwt_extended import jwt_required, verify_jwt_in_request, get_jwt_identity

from app.extensions import db
from app.models import Place, Category
from app.utils.decorators import admin_required, get_current_user
from app.utils.pagination import paginate_query
from app.services.place_service import attach_review_stats
from app.utils.validation import require_json, clean_str, validate_https_url
from flask import request


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _optional_user():
    verify_jwt_in_request(optional=True)
    if get_jwt_identity() is None:
        return None
    return get_current_user()


def _can_view_place(place, user):
    if place.status == "Approved":
        return True
    if user is None:
        return False
    return user.role == "admin" or place.submitted_by == user.id


def _apply_place_fields(place, data, creating=False):
    name = data.get("name") if creating or "name" in data else place.name
    if creating or "name" in data:
        name = clean_str(name, 150)
        if not name:
            return {"error": "name is required"}, 400
        place.name = name

    for field, max_length in (
        ("description", 5000),
        ("address", 255),
        ("phone", 20),
        ("opening_hours", 100),
    ):
        if field in data:
            value = data.get(field)
            if value in (None, ""):
                setattr(place, field, None)
            else:
                cleaned = clean_str(value, max_length)
                if cleaned is None:
                    return {"error": f"{field} is invalid"}, 400
                setattr(place, field, cleaned)

    if "image_url" in data:
        url, error = validate_https_url(data.get("image_url"), "image_url")
        if error:
            return {"error": error}, 400
        if url and len(url) > 255:
            return {"error": "image_url is too long"}, 400
        place.image_url = url

    if "google_maps_link" in data:
        url, error = validate_https_url(data.get("google_maps_link"), "google_maps_link")
        if error:
            return {"error": error}, 400
        if url and len(url) > 255:
            return {"error": "google_maps_link is too long"}, 400
        place.google_maps_link = url

    return None


class PlaceListResource(Resource):
    # GET /api/places - list approved places, with pagination/filter/search (public)
    def get(self):
        category_id = request.args.get("category_id", type=int)
        search = request.args.get("search")

        query = Place.query.filter_by(status="Approved")

        if category_id:
            query = query.filter_by(category_id=category_id)

        if search:
            query = query.filter(Place.name.ilike(f"%{search}%"))

        query = query.order_by(Place.created_at.desc())

        return paginate_query(query, serializer=attach_review_stats), 200

    # POST /api/places - submit a new place, always starts Pending
    @jwt_required()
    def post(self):
        data, error = require_json()
        if error:
            return error

        current_user = get_current_user()
        if current_user is None:
            return {"error": "user not found"}, 401

        name = clean_str(data.get("name"), 150)
        category_id = data.get("category_id")

        if not name or not category_id:
            return {"error": "name and category_id are required"}, 400

        try:
            category_id = int(category_id)
        except (TypeError, ValueError):
            return {"error": "category_id must be an integer"}, 400

        if Category.query.get(category_id) is None:
            return {"error": "category does not exist"}, 404

        place = Place(
            category_id=category_id,
            submitted_by=current_user.id,
            status="Pending",
        )
        field_error = _apply_place_fields(place, {**data, "name": name}, creating=True)
        if field_error:
            return field_error

        db.session.add(place)
        db.session.commit()

        return place.to_dict(), 201


class PlaceResource(Resource):
    # GET /api/places/<id> - approved places are public; pending/rejected are owner/admin only
    def get(self, place_id):
        place = Place.query.get(place_id)
        if place is None:
            return {"error": "place not found"}, 404

        user = _optional_user()
        if not _can_view_place(place, user):
            return {"error": "place not found"}, 404

        return attach_review_stats([place])[0], 200

    # PUT /api/places/<id> - update a place (owner or admin only)
    @jwt_required()
    def put(self, place_id):
        place = Place.query.get(place_id)
        if place is None:
            return {"error": "place not found"}, 404

        current_user = get_current_user()
        if current_user is None:
            return {"error": "user not found"}, 401
        if place.submitted_by != current_user.id and current_user.role != "admin":
            return {"error": "you do not have permission to edit this place"}, 403

        data, error = require_json()
        if error:
            return error

        field_error = _apply_place_fields(place, data)
        if field_error:
            return field_error

        db.session.commit()
        return place.to_dict(), 200

    # DELETE /api/places/<id> - delete a place (owner or admin only)
    @jwt_required()
    def delete(self, place_id):
        place = Place.query.get(place_id)
        if place is None:
            return {"error": "place not found"}, 404

        current_user = get_current_user()
        if current_user is None:
            return {"error": "user not found"}, 401
        if place.submitted_by != current_user.id and current_user.role != "admin":
            return {"error": "you do not have permission to delete this place"}, 403

        db.session.delete(place)
        db.session.commit()
        return {}, 204


class MyPlacesResource(Resource):
    # GET /api/places/mine - places the current user submitted, any status
    @jwt_required()
    def get(self):
        current_user = get_current_user()
        if current_user is None:
            return {"error": "user not found"}, 401
        query = Place.query.filter_by(submitted_by=current_user.id).order_by(Place.created_at.desc())
        return paginate_query(query), 200


class PendingPlacesResource(Resource):
    # GET /api/places/pending - admin moderation queue
    @admin_required
    def get(self):
        query = Place.query.filter_by(status="Pending").order_by(Place.created_at.asc())
        return paginate_query(query), 200


# shared by approve/reject below - only the resulting status differs
def _set_place_status(place_id, status):
    place = Place.query.get(place_id)
    if place is None:
        return {"error": "place not found"}, 404

    place.status = status
    place.approved_by = get_current_user().id
    place.approved_at = _utcnow()
    db.session.commit()

    return place.to_dict(), 200


class PlaceApproveResource(Resource):
    # POST /api/places/<id>/approve - admin approves a pending place
    @admin_required
    def post(self, place_id):
        return _set_place_status(place_id, "Approved")


class PlaceRejectResource(Resource):
    # POST /api/places/<id>/reject - admin rejects a pending place
    @admin_required
    def post(self, place_id):
        return _set_place_status(place_id, "Rejected")
