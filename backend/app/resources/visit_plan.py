from datetime import datetime, timezone

from flask_restful import Resource
from flask_jwt_extended import jwt_required

from app.extensions import db
from app.models import VisitPlan, Place
from app.utils.decorators import get_current_user
from app.utils.validation import require_json, clean_str, ALLOWED_VISIT_STATUSES


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class VisitPlanListResource(Resource):
    # GET /api/visit-plans - current user's own visit plans
    @jwt_required()
    def get(self):
        current_user = get_current_user()
        if current_user is None:
            return {"error": "user not found"}, 401
        plans = VisitPlan.query.filter_by(user_id=current_user.id).all()
        return [p.to_dict() for p in plans], 200

    # POST /api/visit-plans - create a visit plan for a place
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

        status = data.get("status", "Planned")
        if status not in ALLOWED_VISIT_STATUSES:
            return {"error": "status must be Planned, Visited, or Cancelled"}, 400

        notes = data.get("notes")
        if notes is not None:
            notes = clean_str(notes, 2000)
            if notes is None:
                return {"error": "notes are too long"}, 400

        current_user = get_current_user()
        if current_user is None:
            return {"error": "user not found"}, 401

        plan = VisitPlan(
            user_id=current_user.id,
            place_id=place_id,
            status=status,
            notes=notes,
        )
        db.session.add(plan)
        db.session.commit()

        return plan.to_dict(), 201


class VisitPlanResource(Resource):
    # PUT /api/visit-plans/<id> - update status/notes (owner only)
    @jwt_required()
    def put(self, plan_id):
        plan = VisitPlan.query.get(plan_id)
        if plan is None:
            return {"error": "visit plan not found"}, 404

        current_user = get_current_user()
        if current_user is None:
            return {"error": "user not found"}, 401
        if plan.user_id != current_user.id:
            return {"error": "you can only edit your own visit plans"}, 403

        data, error = require_json()
        if error:
            return error

        if "status" in data:
            if data["status"] not in ALLOWED_VISIT_STATUSES:
                return {"error": "status must be Planned, Visited, or Cancelled"}, 400
            plan.status = data["status"]
            # auto-stamp the first time it flips to Visited
            if data["status"] == "Visited" and plan.visited_at is None:
                plan.visited_at = _utcnow()

        if "notes" in data:
            notes = data["notes"]
            if notes is not None:
                notes = clean_str(notes, 2000)
                if notes is None:
                    return {"error": "notes are too long"}, 400
            plan.notes = notes

        db.session.commit()
        return plan.to_dict(), 200

    # DELETE /api/visit-plans/<id> - cancel/delete a visit plan (owner only)
    @jwt_required()
    def delete(self, plan_id):
        plan = VisitPlan.query.get(plan_id)
        if plan is None:
            return {"error": "visit plan not found"}, 404

        current_user = get_current_user()
        if current_user is None:
            return {"error": "user not found"}, 401
        if plan.user_id != current_user.id:
            return {"error": "you can only delete your own visit plans"}, 403

        db.session.delete(plan)
        db.session.commit()
        return {}, 204
