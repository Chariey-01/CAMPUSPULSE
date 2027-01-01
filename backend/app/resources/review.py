from flask_restful import Resource
from flask_jwt_extended import jwt_required
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Review, Place
from app.utils.decorators import get_current_user
from app.utils.validation import require_json, parse_rating, clean_str


def _review_payload(review):
    data = review.to_dict()
    user = data.get("user") or {}
    data["user"] = {"id": user.get("id"), "username": user.get("username")}
    data.pop("place", None)
    return data


class ReviewListResource(Resource):
    # GET /api/places/<id>/reviews - list reviews for a place (public)
    def get(self, place_id):
        place = Place.query.get(place_id)
        if place is None or place.status != "Approved":
            return {"error": "place not found"}, 404

        reviews = Review.query.filter_by(place_id=place_id).all()
        return [_review_payload(r) for r in reviews], 200

    # POST /api/places/<id>/reviews - post a review (rating 1-5)
    @jwt_required()
    def post(self, place_id):
        place = Place.query.get(place_id)
        if place is None:
            return {"error": "place not found"}, 404

        current_user = get_current_user()
        if current_user is None:
            return {"error": "user not found"}, 401
        if place.status != "Approved":
            return {"error": "reviews can only be posted on approved places"}, 400

        data, error = require_json()
        if error:
            return error

        rating = parse_rating(data.get("rating"))
        if rating is None:
            return {"error": "rating must be an integer between 1 and 5"}, 400

        comment = data.get("comment")
        if comment is not None:
            comment = clean_str(comment, 2000)
            if comment is None:
                return {"error": "comment is too long"}, 400

        review = Review(
            user_id=current_user.id,
            place_id=place_id,
            rating=rating,
            comment=comment,
        )
        db.session.add(review)

        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return {"error": "could not create review"}, 400

        return _review_payload(review), 201


class ReviewResource(Resource):
    # PUT /api/reviews/<id> - edit your own review
    @jwt_required()
    def put(self, review_id):
        review = Review.query.get(review_id)
        if review is None:
            return {"error": "review not found"}, 404

        current_user = get_current_user()
        if current_user is None:
            return {"error": "user not found"}, 401
        if review.user_id != current_user.id:
            return {"error": "you can only edit your own reviews"}, 403

        data, error = require_json()
        if error:
            return error

        if "rating" in data:
            rating = parse_rating(data["rating"])
            if rating is None:
                return {"error": "rating must be an integer between 1 and 5"}, 400
            review.rating = rating

        if "comment" in data:
            comment = data["comment"]
            if comment is not None:
                comment = clean_str(comment, 2000)
                if comment is None:
                    return {"error": "comment is too long"}, 400
            review.comment = comment

        db.session.commit()
        return _review_payload(review), 200

    # DELETE /api/reviews/<id> - delete a review (owner or admin)
    @jwt_required()
    def delete(self, review_id):
        review = Review.query.get(review_id)
        if review is None:
            return {"error": "review not found"}, 404

        current_user = get_current_user()
        if current_user is None:
            return {"error": "user not found"}, 401
        if review.user_id != current_user.id and current_user.role != "admin":
            return {"error": "you do not have permission to delete this review"}, 403

        db.session.delete(review)
        db.session.commit()
        return {}, 204
