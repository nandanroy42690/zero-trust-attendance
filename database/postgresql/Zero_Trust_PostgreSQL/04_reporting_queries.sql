-- Reporting / validation queries — PostgreSQL 15+
-- Bind parameters using the backend's SQLAlchemy parameter mechanism.

-- 1. Student's subject-wise attendance summary (recommended report view).
SELECT *
FROM v_student_subject_attendance
WHERE institution_id = :institution_id
  AND student_id = :student_id
ORDER BY subject_id;

-- 2. Detailed attendance history.
SELECT
    sub.subject_code,
    sub.subject_name,
    ses.started_at,
    ses.status AS session_status,
    rec.status AS attendance_status,
    rec.marked_at
FROM attendance_sessions ses
JOIN subjects sub
  ON sub.id = ses.subject_id
 AND sub.institution_id = ses.institution_id
LEFT JOIN attendance_records rec
  ON rec.attendance_session_id = ses.id
 AND rec.institution_id = ses.institution_id
 AND rec.student_id = :student_id
WHERE ses.institution_id = :institution_id
  AND ses.class_section_id IN (
      SELECT class_section_id
      FROM enrollments
      WHERE institution_id = :institution_id
        AND student_id = :student_id
  )
ORDER BY ses.started_at DESC;

-- 3. Teacher's attendance list for one session.
SELECT
    st.student_registration_number,
    u.full_name,
    rec.status,
    rec.marked_at
FROM attendance_records rec
JOIN students st
  ON st.id = rec.student_id
 AND st.institution_id = rec.institution_id
JOIN users u ON u.id = st.user_id
WHERE rec.institution_id = :institution_id
  AND rec.attendance_session_id = :session_id
ORDER BY st.student_registration_number;

-- 4. Enrolled students, including students with no record yet.
SELECT
    st.id AS student_id,
    st.student_registration_number,
    u.full_name,
    rec.status,
    rec.marked_at
FROM enrollments e
JOIN students st
  ON st.id = e.student_id
 AND st.institution_id = e.institution_id
JOIN users u ON u.id = st.user_id
LEFT JOIN attendance_records rec
  ON rec.student_id = st.id
 AND rec.institution_id = st.institution_id
 AND rec.attendance_session_id = :session_id
WHERE e.institution_id = :institution_id
  AND e.class_section_id = :class_section_id
  AND e.enrollment_status = 'ACTIVE'
ORDER BY st.student_registration_number;

-- 5. Active sessions whose expiry time has passed (backend should transition
-- them to EXPIRED in a controlled transaction).
SELECT id, institution_id, expires_at
FROM attendance_sessions
WHERE status = 'ACTIVE'
  AND expires_at <= now()
ORDER BY expires_at;

-- 6. Duplicate attendance check (should always return zero rows).
SELECT attendance_session_id, student_id, COUNT(*)
FROM attendance_records
GROUP BY attendance_session_id, student_id
HAVING COUNT(*) > 1;

-- 7. Audit trail for an institution.
SELECT timestamp, actor_user_id, action, resource_type,
       resource_id, outcome, metadata
FROM audit_logs
WHERE institution_id = :institution_id
ORDER BY timestamp DESC
LIMIT 100;

-- 8. Data-integrity check: session assignment must match section + subject.
SELECT ses.id
FROM attendance_sessions ses
JOIN teacher_assignments ta
  ON ta.id = ses.teacher_assignment_id
 AND ta.institution_id = ses.institution_id
WHERE ses.class_section_id <> ta.class_section_id
   OR ses.subject_id <> ta.subject_id;
