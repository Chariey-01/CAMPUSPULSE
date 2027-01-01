from flask_restful import Resource
from flask_jwt_extended import jwt_required
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Bookmark, Place
from app.utils.decorators import get_current_user
from app.utils.validation import require_json


class BookmarkListResource(Resource):
    # GET /api/bookmarks - current user's bookmarks
    @jwt_required()
    def get(self):
        current_user = get_current_user()
        if current_user is None:
            return {"error": "user not found"}, 401
        bookmarks = Bookmark.query.filter_by(user_id=current_user.id).all()
        return [b.to_dict() for b in bookmarks], 200

    # POST /api/bookmarks - bookmark a place
    @jwt_required()
    def post(self):
        data, error = require_json()
        if error:
            return error

        place_id = data.get("place_id")

        if not place_id:
            return {"error": "place_id is required"}, 400

        try:
            place_id = int(place_id)
        except (TypeError, ValueError):
            return {"error": "place_id must be an integer"}, 400

        place = Place.query.get(place_id)
        if place is None or place.status != "Approved":
            return {"error": "place not found"}, 404

        current_user = get_current_user()
        if current_user is None:
            return {"error": "user not found"}, 401

        bookmark = Bookmark(user_id=current_user.id, place_id=place_id)
        db.session.add(bookmark)

        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            # blocked by UniqueConstraint(user_id, place_id)
            return {"error": "place already bookmarked"}, 409

        return bookmark.to_dict(), 201


class BookmarkResource(Resource):
    # DELETE /api/bookmarks/<id> - remove a bookmark (owner only)
    @jwt_required()
    def delete(self, bookmark_id):
        bookmark = Bookmark.query.get(bookmark_id)
        if bookmark is None:
            return {"error": "bookmark not found"}, 404

        current_user = get_current_user()
        if current_user is None:
            return {"error": "user not found"}, 401
        if bookmark.user_id != current_user.id:
            return {"error": "you can only remove your own bookmarks"}, 403

        db.session.delete(bookmark)
        db.session.commit()
        return {}, 204
