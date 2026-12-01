"""Database-backed institution membership and role authorization."""

from functools import wraps

from flask import g, jsonify, request

from app.services.identity_service import resolve_active_membership


def require_membership(*allowed_roles):
    """Require an active membership for the authenticated user and allowed role."""
    allowed = set(allowed_roles)

    def decorate(view_function):
        @wraps(view_function)
        def wrapped(*args, **kwargs):
            data = request.get_json(silent=True)
            membership_id = data.get("membership_id") if isinstance(data, dict) else None
            if membership_id is None:
                membership_id = request.headers.get("X-Institution-Membership-ID")
            if not isinstance(membership_id, str) or not membership_id.strip():
                return jsonify({
                    "error": "membership_id is required",
                    "message": "Provide an active membership ID from GET /auth/me.",
                }), 400

            try:
                membership = resolve_active_membership(
                    g.firebase_user["uid"], membership_id.strip()
                )
            except Exception:
                return jsonify({"error": "Authorization service unavailable"}), 503

            if membership is None:
                return jsonify({"error": "Active institution membership required"}), 403
            if membership["role"] not in allowed:
                return jsonify({"error": "Insufficient institution role"}), 403

            g.institution_membership = membership
            return view_function(*args, **kwargs)

        return wrapped

    return decorate
