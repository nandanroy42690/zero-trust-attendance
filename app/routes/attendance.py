"""Attendance session and marking API endpoints."""

import uuid

from flask import Blueprint, current_app, g, jsonify, request

from app.middleware.authentication import require_authentication
from app.middleware.authorization import require_membership
from app.services.attendance_service import (
    AttendanceError,
    create_session,
    list_active_sessions,
    list_courses,
    list_session_records,
    mark_attendance as record_attendance,
)


attendance_bp = Blueprint("attendance", __name__, url_prefix="/attendance")


@attendance_bp.route("/courses", methods=["GET"])
@require_authentication
@require_membership("ADMIN", "TEACHER", "STUDENT")
def get_available_courses():
    try:
        courses = list_courses(g.institution_membership)
    except Exception:
        current_app.logger.exception("Failed to list active attendance courses")
        return jsonify({"error": "Attendance service unavailable"}), 503

    return jsonify({"courses": courses}), 200


@attendance_bp.route("/sessions/active", methods=["GET"])
@require_authentication
@require_membership("STUDENT")
def get_active_sessions():
    try:
        sessions = list_active_sessions(g.institution_membership)
    except Exception:
        current_app.logger.exception("Failed to list active student sessions")
        return jsonify({"error": "Attendance service unavailable"}), 503
    return jsonify({"sessions": sessions}), 200


@attendance_bp.route("/sessions/<uuid:session_id>/records", methods=["GET"])
@require_authentication
@require_membership("TEACHER", "ADMIN")
def get_session_records(session_id):
    try:
        records = list_session_records(g.institution_membership, str(session_id))
    except Exception:
        current_app.logger.exception("Failed to list session attendance records")
        return jsonify({"error": "Attendance service unavailable"}), 503
    return jsonify({"records": records}), 200


@attendance_bp.route("/sessions", methods=["POST"])
@require_authentication
@require_membership("TEACHER", "ADMIN")
def create_attendance_session():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request body"}), 400

    course_id = data.get("course_id")
    try:
        uuid.UUID(course_id)
    except (TypeError, ValueError, AttributeError):
        return jsonify({"error": "A valid course_id is required"}), 400

    duration = data.get("duration_minutes", 10)
    if not isinstance(duration, int) or isinstance(duration, bool) or not 1 <= duration <= 120:
        return jsonify({"error": "duration_minutes must be an integer from 1 to 120"}), 400

    try:
        created = create_session(g.institution_membership, course_id, duration)
    except AttendanceError as error:
        return jsonify({"error": error.message}), error.status_code
    except Exception:
        current_app.logger.exception("Failed to create attendance session")
        return jsonify({"error": "Attendance service unavailable"}), 503

    return jsonify({"session": created}), 201


@attendance_bp.route("/mark", methods=["POST"])
@require_authentication
@require_membership("STUDENT")
def mark_student_attendance():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request body"}), 400

    session_id = data.get("session_id")
    try:
        uuid.UUID(session_id)
    except (TypeError, ValueError, AttributeError):
        return jsonify({"error": "A valid session_id is required"}), 400

    code = data.get("code")
    if not isinstance(code, str) or len(code) != 6 or not code.isdigit():
        return jsonify({"error": "code must be a six-digit attendance code"}), 400

    device_id = data.get("device_id")
    if not isinstance(device_id, str) or not device_id.strip() or len(device_id) > 255:
        return jsonify({"error": "A device_id of 1 to 255 characters is required"}), 400

    try:
        record = record_attendance(
            g.institution_membership, session_id, code, device_id.strip()
        )
    except AttendanceError as error:
        return jsonify({"error": error.message}), error.status_code
    except Exception:
        current_app.logger.exception("Failed to record student attendance")
        return jsonify({"error": "Attendance service unavailable"}), 503

    return jsonify({"attendance": record}), 201
