from flask_restful import Resource
from flask_jwt_extended import create_access_token, jwt_required

from app.extensions import db, limiter
from app.models import User, Profile
from app.utils.security import hash_password, verify_password
from app.utils.decorators import get_current_user
from app.utils.validation import (
    require_json,
    validate_username,
    validate_email,
    validate_password,
)


class RegisterResource(Resource):
    # POST /api/auth/register - create a new user + blank profile
    decorators = [limiter.limit("10 per hour")]

    def post(self):
        data, error = require_json()
        if error:
            return error

        username, username_error = validate_username(data.get("username"))
        if username_error:
            return {"error": username_error}, 400

        email, email_error = validate_email(data.get("email"))
        if email_error:
            return {"error": email_error}, 400

        password = data.get("password")
        password_error = validate_password(password)
        if password_error:
            return {"error": password_error}, 400

        if User.query.filter_by(username=username).first():
            return {"error": "username already taken"}, 409

        if User.query.filter_by(email=email).first():
            return {"error": "email already registered"}, 409

        user = User(
            username=username,
            email=email,
            password_hash=hash_password(password),
        )
        db.session.add(user)
        db.session.flush()  # assigns user.id without committing yet

        db.session.add(Profile(user_id=user.id))
        db.session.commit()

        return user.to_dict(), 201


class LoginResource(Resource):
    # POST /api/auth/login - verify credentials, return a JWT
    decorators = [limiter.limit("5 per minute")]

    def post(self):
        data, error = require_json()
        if error:
            return error

        username = data.get("username")
        password = data.get("password")

        if not username or not password:
            return {"error": "username and password are required"}, 400

        user = User.query.filter_by(username=username).first()

        if user is None or not verify_password(user.password_hash, password):
            return {"error": "invalid username or password"}, 401

        access_token = create_access_token(
            identity=str(user.id),
            additional_claims={"role": user.role},
        )

        return {
            "access_token": access_token,
            "user": user.to_dict(),
        }, 200


class MeResource(Resource):
    # GET /api/auth/me - current logged-in user's data
    @jwt_required()
    def get(self):
        user = get_current_user()
        if user is None:
            return {"error": "user not found"}, 401
        return user.to_dict(), 200
