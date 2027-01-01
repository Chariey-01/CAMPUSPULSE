from flask_restful import Resource
from flask_jwt_extended import jwt_required

from app.extensions import db
from app.utils.decorators import get_current_user
from app.utils.validation import require_json, clean_str, validate_https_url


class ProfileResource(Resource):
    # GET /api/profile - current user's profile
    @jwt_required()
    def get(self):
        current_user = get_current_user()
        if current_user is None:
            return {"error": "user not found"}, 401
        return current_user.profile.to_dict(), 200

    # PUT /api/profile - update current user's profile
    @jwt_required()
    def put(self):
        current_user = get_current_user()
        if current_user is None:
            return {"error": "user not found"}, 401
        profile = current_user.profile

        data, error = require_json()
        if error:
            return error

        if "bio" in data:
            bio = data.get("bio")
            if bio in (None, ""):
                profile.bio = None
            else:
                cleaned = clean_str(bio, 2000)
                if cleaned is None:
                    return {"error": "bio is too long"}, 400
                profile.bio = cleaned

        if "course" in data:
            course = data.get("course")
            if course in (None, ""):
                profile.course = None
            else:
                cleaned = clean_str(course, 100)
                if cleaned is None:
                    return {"error": "course is invalid"}, 400
                profile.course = cleaned

        if "phone" in data:
            phone = data.get("phone")
            if phone in (None, ""):
                profile.phone = None
            else:
                cleaned = clean_str(phone, 20)
                if cleaned is None:
                    return {"error": "phone is invalid"}, 400
                profile.phone = cleaned

        if "year_of_study" in data:
            year = data.get("year_of_study")
            if year in (None, ""):
                profile.year_of_study = None
            else:
                try:
                    year = int(year)
                except (TypeError, ValueError):
                    return {"error": "year_of_study must be an integer"}, 400
                if year < 0 or year > 10:
                    return {"error": "year_of_study must be between 0 and 10"}, 400
                profile.year_of_study = year

        if "avatar" in data:
            avatar, url_error = validate_https_url(data.get("avatar"), "avatar")
            if url_error:
                return {"error": url_error}, 400
            if avatar and len(avatar) > 255:
                return {"error": "avatar is too long"}, 400
            profile.avatar = avatar

        db.session.commit()
        return profile.to_dict(), 200
