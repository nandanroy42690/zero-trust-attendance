from flask import Blueprint, current_app, g, jsonify, request

from app.middleware.authentication import require_authentication
from app.services.identity_service import (
    get_institution_profile,
    resolve_firebase_user,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/me", methods=["GET"])
@require_authentication
def get_current_user():
    """Return the PostgreSQL profile and active institution choices."""
    try:
        result = resolve_firebase_user(g.firebase_user["uid"])
    except Exception:
        # Keep database and internal details out of the authentication response.
        current_app.logger.exception("Failed to resolve authenticated user profile")
        return jsonify({"error": "Authentication service unavailable"}), 503

    if result is None:
        return jsonify({
            "error": "Application account not found",
            "message": "This Firebase account is not linked to an active application user."
        }), 403

    user, memberships = result
    return jsonify({
        "authenticated": True,
        "user": {
            **user,
            "email_verified": g.firebase_user["email_verified"],
        },
        "memberships": memberships,
    }), 200


@auth_bp.route("/institution", methods=["POST"])
@require_authentication
def select_institution():
    """Confirm an active institution membership for the authenticated user."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request body"}), 400

    membership_id = data.get("membership_id")
    if not isinstance(membership_id, str) or not membership_id.strip():
        return jsonify({
            "error": "membership_id is required",
            "message": "Provide an active membership ID from GET /auth/me.",
        }), 400

    try:
        profile = get_institution_profile(
            g.firebase_user["uid"], membership_id.strip()
        )
        if profile is None:
            return jsonify({
                "error": "Institution membership not found",
                "message": "Choose an active institution membership from GET /auth/me.",
            }), 403
    except Exception:
        current_app.logger.exception("Failed to resolve selected institution membership")
        return jsonify({"error": "Authentication service unavailable"}), 503

    return jsonify({
        "selected": True,
        "institution": {
            "id": profile["id"],
            "name": profile["name"],
        },
        "membership": {
            "id": profile["membership_id"],
            "role": profile["role"],
        },
    }), 200
