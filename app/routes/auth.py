
from flask import Blueprint, g, jsonify

from app.middleware.authentication import require_authentication

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/me", methods=["GET"])
@require_authentication
def get_current_user():
    """Return the identity established by Firebase authentication."""

    return jsonify({
        "authenticated": True,
        "user": {
            "uid": g.firebase_user["uid"],
            "email": g.firebase_user["email"],
            "email_verified": g.firebase_user["email_verified"]
        },
        "role": None,
        "message": "Application role will be loaded from PostgreSQL."
    }), 200
