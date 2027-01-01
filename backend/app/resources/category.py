from flask_restful import Resource
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Category
from app.utils.decorators import admin_required
from app.utils.validation import require_json, clean_str, validate_https_url


class CategoryListResource(Resource):
    # GET /api/categories - list all categories (public)
    def get(self):
        categories = Category.query.all()
        return [c.to_dict() for c in categories], 200

    # POST /api/categories - create a category (admin only)
    @admin_required
    def post(self):
        data, error = require_json()
        if error:
            return error

        name = clean_str(data.get("name"), 100)
        if not name:
            return {"error": "name is required"}, 400

        if Category.query.filter_by(name=name).first():
            return {"error": "category already exists"}, 409

        hero_image, url_error = validate_https_url(data.get("hero_image"), "hero_image")
        if url_error:
            return {"error": url_error}, 400

        category = Category(
            name=name,
            icon=clean_str(data.get("icon"), 255),
            description=clean_str(data.get("description"), 2000),
            hero_image=hero_image,
        )
        db.session.add(category)
        db.session.commit()

        return category.to_dict(), 201


class CategoryResource(Resource):
    # GET /api/categories/<id> - get one category (public)
    def get(self, category_id):
        category = Category.query.get(category_id)
        if category is None:
            return {"error": "category not found"}, 404
        return category.to_dict(), 200

    # PUT /api/categories/<id> - update a category (admin only)
    @admin_required
    def put(self, category_id):
        category = Category.query.get(category_id)
        if category is None:
            return {"error": "category not found"}, 404

        data, error = require_json()
        if error:
            return error

        if "name" in data:
            name = clean_str(data.get("name"), 100)
            if not name:
                return {"error": "name is required"}, 400
            category.name = name
        if "icon" in data:
            category.icon = clean_str(data.get("icon"), 255)
        if "description" in data:
            category.description = clean_str(data.get("description"), 2000)
        if "hero_image" in data:
            hero_image, url_error = validate_https_url(data.get("hero_image"), "hero_image")
            if url_error:
                return {"error": url_error}, 400
            category.hero_image = hero_image

        db.session.commit()

        return category.to_dict(), 200

    # DELETE /api/categories/<id> - delete a category (admin only)
    @admin_required
    def delete(self, category_id):
        category = Category.query.get(category_id)
        if category is None:
            return {"error": "category not found"}, 404

        try:
            db.session.delete(category)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            # blocked by FK constraint if places still reference this category
            return {"error": "cannot delete a category that still has places assigned to it"}, 409

        return {}, 204
