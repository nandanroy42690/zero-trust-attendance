
from functools import wraps

from firebase_admin import auth
from flask import current_app, g, jsonify, request

from app.services.firebase_service import verify_firebase_token


def require_authentication(view_function):
    """Require a valid Firebase ID token for an API endpoint."""

    @wraps(view_function)
    def wrapped(*args, **kwargs):
        authorization = request.headers.get("Authorization", "")

        scheme, separator, token = authorization.partition(" ")

        if not separator or scheme.lower() != "bearer" or not token.strip():
            return jsonify({
                "error": "Authentication required",
                "message": "Provide a Firebase ID token using Bearer authentication."
            }), 401

        try:
            claims = verify_firebase_token(token.strip())

            uid = claims.get("uid")
            if not uid:
                return jsonify({"error": "Invalid authentication token"}), 401

            g.firebase_user = {
                "uid": uid,
                "email": claims.get("email"),
                "email_verified": claims.get("email_verified", False)
            }

        except auth.ExpiredIdTokenError:
            return jsonify({"error": "Firebase token expired"}), 401

        except auth.RevokedIdTokenError:
            return jsonify({"error": "Firebase token revoked"}), 401

        except (auth.InvalidIdTokenError, ValueError):
            return jsonify({"error": "Invalid Firebase token"}), 401

        except Exception:
            current_app.logger.exception("Firebase ID token verification failed")
            return jsonify({"error": "Authentication service unavailable"}), 503

        return view_function(*args, **kwargs)

    return wrapped
