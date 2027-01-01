import os

import cloudinary
from flask import Flask
from flask_restful import Api

from app.config import Config
from app.extensions import db, migrate, jwt, cors, limiter


def _is_production():
    return os.getenv("FLASK_ENV") == "production" or bool(os.getenv("RENDER"))


def _require_runtime_secrets(app):
    if app.config.get("TESTING"):
        return
    missing = [
        name
        for name in ("SECRET_KEY", "JWT_SECRET_KEY", "SQLALCHEMY_DATABASE_URI")
        if not app.config.get(name)
    ]
    if missing:
        raise RuntimeError(f"Missing required configuration: {', '.join(missing)}")
    if _is_production() and not app.config.get("FRONTEND_URL"):
        raise RuntimeError("FRONTEND_URL must be set in production")


def _cors_origins(app):
    frontend_url = app.config.get("FRONTEND_URL")
    if frontend_url:
        return frontend_url
    if _is_production():
        raise RuntimeError("FRONTEND_URL must be set in production")
    # Local development fallback when FRONTEND_URL is unset.
    return "http://localhost:5173"


def _register_security_headers(app):
    @app.after_request
    def set_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("X-XSS-Protection", "0")
        response.headers.setdefault("Cache-Control", "no-store")
        if _is_production():
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response


def create_app(config_object=None):
    app = Flask(__name__)

    app.config.from_object(config_object or Config)
    app.config["DEBUG"] = False
    _require_runtime_secrets(app)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cors.init_app(app, resources={r"/api/.*": {"origins": _cors_origins(app)}})
    limiter.init_app(app)
    limiter.enabled = bool(app.config.get("RATELIMIT_ENABLED", True))

    # No Flask extension wrapper for this SDK - it just holds config as module-level
    # state once set, which app/utils/uploads.py then reads at signature-generation time.
    cloudinary.config(
        cloud_name=app.config.get("CLOUDINARY_CLOUD_NAME"),
        api_key=app.config.get("CLOUDINARY_API_KEY"),
        api_secret=app.config.get("CLOUDINARY_API_SECRET"),
        secure=True,
    )

    # Must be imported (even though unused directly) before Flask-Migrate/SQLAlchemy
    # can see the model metadata needed for `flask db migrate` autogeneration.
    from app import models  # noqa: F401

    api = Api(app)
    from app.resources import register_resources
    register_resources(api)

    from app.utils.error_handlers import register_error_handlers
    register_error_handlers(app)
    _register_security_headers(app)

    @app.get("/")
    def home():
        return {
            "message": "Welcome to CampusPulse API",
            "status": "running"
        }

    return app
