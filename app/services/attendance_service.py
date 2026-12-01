"""Role-authorized attendance session and attendance record operations."""

import hashlib
import secrets

from sqlalchemy import text

from app.database import get_tenant_session


class AttendanceError(Exception):
    def __init__(self, status_code, message):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


_AUTHORIZED_COURSE_SQL = text("""
    SELECT c.id
    FROM courses AS c
    WHERE c.id = :course_id
      AND c.institution_id = :institution_id
      AND c.status = 'ACTIVE'
      AND (
          :role = 'ADMIN'
          OR EXISTS (
              SELECT 1
              FROM course_teachers AS ct
              WHERE ct.institution_id = c.institution_id
                AND ct.course_id = c.id
                AND ct.membership_id = :membership_id
          )
      )
""")

_LIST_COURSES_SQL = text("""
    SELECT c.id, c.name, c.code
    FROM courses AS c
    WHERE c.institution_id = :institution_id
      AND c.status = 'ACTIVE'
      AND (
          :role = 'ADMIN'
          OR EXISTS (
              SELECT 1 FROM course_teachers AS ct
              WHERE ct.institution_id = c.institution_id
                AND ct.course_id = c.id
                AND ct.membership_id = :membership_id
          )
          OR EXISTS (
              SELECT 1 FROM enrollments AS e
              WHERE e.institution_id = c.institution_id
                AND e.course_id = c.id
                AND e.membership_id = :membership_id
                AND e.status = 'ACTIVE'
          )
      )
    ORDER BY c.name, c.id
""")

_INSERT_SESSION_SQL = text("""
    INSERT INTO attendance_sessions (
        institution_id, course_id, created_by_membership_id,
        code_hash, expires_at
    )
    VALUES (
        :institution_id, :course_id, :membership_id,
        :code_hash, now() + (:duration_minutes * interval '1 minute')
    )
    RETURNING id, expires_at
""")

_ACTIVE_SESSION_SQL = text("""
    SELECT id, course_id, code_hash
    FROM attendance_sessions
    WHERE id = :session_id
      AND institution_id = :institution_id
      AND status = 'ACTIVE'
      AND expires_at > now()
    FOR UPDATE
""")

_ACTIVE_ENROLLMENT_SQL = text("""
    SELECT 1
    FROM enrollments
    WHERE institution_id = :institution_id
      AND course_id = :course_id
      AND membership_id = :membership_id
      AND status = 'ACTIVE'
""")

_INSERT_ATTENDANCE_SQL = text("""
    INSERT INTO attendance_records (
        institution_id, session_id, student_membership_id, device_id
    )
    VALUES (:institution_id, :session_id, :membership_id, :device_id)
    ON CONFLICT (session_id, student_membership_id) DO NOTHING
    RETURNING id, recorded_at
""")


def list_courses(membership):
    """List active courses available to this institution membership."""
    session = get_tenant_session(membership["institution_id"])
    try:
        rows = session.execute(_LIST_COURSES_SQL, {
            "institution_id": membership["institution_id"],
            "role": membership["role"],
            "membership_id": membership["id"],
        }).mappings().all()
        return [
            {"id": str(row["id"]), "name": row["name"], "code": row["code"]}
            for row in rows
        ]
    finally:
        session.rollback()
        session.close()


def create_session(membership, course_id, duration_minutes):
    """Create an attendance session for an assigned course (or admin)."""
    session = get_tenant_session(membership["institution_id"])
    try:
        course = session.execute(_AUTHORIZED_COURSE_SQL, {
            "course_id": course_id,
            "institution_id": membership["institution_id"],
            "role": membership["role"],
            "membership_id": membership["id"],
        }).mappings().all()
        if not course:
            raise AttendanceError(404, "Active course not found or not assigned to this teacher")

        from app.services.security_service import create_attendance_code

        code = create_attendance_code()
        result = session.execute(_INSERT_SESSION_SQL, {
            "institution_id": membership["institution_id"],
            "course_id": course_id,
            "membership_id": membership["id"],
            "code_hash": hashlib.sha256(code.encode("ascii")).digest(),
            "duration_minutes": duration_minutes,
        }).mappings().all()
        created = result[0]
        session.commit()
        return {
            "id": str(created["id"]),
            "course_id": str(course_id),
            "code": code,
            "expires_at": created["expires_at"].isoformat(),
        }
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def mark_attendance(membership, session_id, code, device_id):
    """Record a student's own attendance once for an enrolled active session."""
    session = get_tenant_session(membership["institution_id"])
    try:
        matches = session.execute(_ACTIVE_SESSION_SQL, {
            "session_id": session_id,
            "institution_id": membership["institution_id"],
        }).mappings().all()
        if not matches:
            raise AttendanceError(404, "Active attendance session not found")

        active_session = matches[0]
        provided_hash = hashlib.sha256(code.encode("ascii")).digest()
        if not secrets.compare_digest(bytes(active_session["code_hash"]), provided_hash):
            raise AttendanceError(401, "Invalid attendance code")

        enrollment = session.execute(_ACTIVE_ENROLLMENT_SQL, {
            "institution_id": membership["institution_id"],
            "course_id": active_session["course_id"],
            "membership_id": membership["id"],
        }).mappings().all()
        if not enrollment:
            raise AttendanceError(403, "Active course enrollment required")

        created = session.execute(_INSERT_ATTENDANCE_SQL, {
            "institution_id": membership["institution_id"],
            "session_id": session_id,
            "membership_id": membership["id"],
            "device_id": device_id,
        }).mappings().all()
        if not created:
            raise AttendanceError(409, "Attendance already recorded for this session")

        record = created[0]
        session.commit()
        return {
            "id": str(record["id"]),
            "session_id": str(session_id),
            "recorded_at": record["recorded_at"].isoformat(),
        }
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
