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

_ACTIVE_SESSIONS_SQL = text("""
    SELECT s.id, s.course_id, c.name AS course_name, s.expires_at
    FROM attendance_sessions AS s
    JOIN courses AS c
      ON c.id = s.course_id
     AND c.institution_id = s.institution_id
    JOIN enrollments AS e
      ON e.institution_id = s.institution_id
     AND e.course_id = s.course_id
     AND e.membership_id = :membership_id
     AND e.status = 'ACTIVE'
    WHERE s.institution_id = :institution_id
      AND s.status = 'ACTIVE'
      AND s.expires_at > now()
    ORDER BY s.expires_at
""")

_SESSION_RECORDS_SQL = text("""
    SELECT ar.id, ar.recorded_at, u.full_name, u.email
    FROM attendance_records AS ar
    JOIN institution_memberships AS m
      ON m.id = ar.student_membership_id
     AND m.institution_id = ar.institution_id
    JOIN users AS u ON u.id = m.user_id
    JOIN attendance_sessions AS s
      ON s.id = ar.session_id
     AND s.institution_id = ar.institution_id
    JOIN courses AS c
      ON c.id = s.course_id
     AND c.institution_id = s.institution_id
    WHERE ar.institution_id = :institution_id
      AND s.id = :session_id
      AND (
        :role = 'ADMIN'
        OR EXISTS (
          SELECT 1 FROM course_teachers AS ct
          WHERE ct.institution_id = c.institution_id
            AND ct.course_id = c.id
            AND ct.membership_id = :membership_id
        )
      )
    ORDER BY ar.recorded_at, u.full_name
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
    if isinstance(duration_minutes, bool) or duration_minutes != 1:
        raise AttendanceError(400, "Attendance sessions must last exactly 1 minute")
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

        # The production image compiles and includes the C/OpenSSL engine.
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


def list_active_sessions(membership):
    """List current sessions for courses in which this student is enrolled."""
    session = get_tenant_session(membership["institution_id"])
    try:
        rows = session.execute(_ACTIVE_SESSIONS_SQL, {
            "institution_id": membership["institution_id"],
            "membership_id": membership["id"],
        }).mappings().all()
        return [
            {
                "id": str(row["id"]),
                "course_id": str(row["course_id"]),
                "course_name": row["course_name"],
                "expires_at": row["expires_at"].isoformat(),
            }
            for row in rows
        ]
    finally:
        session.rollback()
        session.close()


def list_session_records(membership, session_id):
    """List attendance records for a teacher's assigned course session."""
    session = get_tenant_session(membership["institution_id"])
    try:
        rows = session.execute(_SESSION_RECORDS_SQL, {
            "institution_id": membership["institution_id"],
            "session_id": session_id,
            "role": membership["role"],
            "membership_id": membership["id"],
        }).mappings().all()
        return [
            {
                "id": str(row["id"]),
                "student_name": row["full_name"],
                "student_email": row["email"],
                "recorded_at": row["recorded_at"].isoformat(),
            }
            for row in rows
        ]
    finally:
        session.rollback()
        session.close()
