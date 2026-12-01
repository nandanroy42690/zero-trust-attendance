-- Zero-Trust Classroom Attendance System
-- Member 3: PostgreSQL database schema
-- PostgreSQL 15+ (uses security_invoker views)
-- Apply to a NEW development database. Review with the backend developer before integration.

BEGIN;

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 1. institutions
CREATE TABLE institutions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(200) NOT NULL,
    institution_code VARCHAR(40) NOT NULL UNIQUE,
    contact_information JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'INACTIVE', 'SUSPENDED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 2. users: global identity/profile; institution-specific roles live in memberships.
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    firebase_uid VARCHAR(128) NOT NULL UNIQUE,
    email VARCHAR(254) NOT NULL,
    full_name VARCHAR(160) NOT NULL,
    phone_number VARCHAR(30),
    account_status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE'
        CHECK (account_status IN ('ACTIVE', 'INACTIVE', 'SUSPENDED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_users_email ON users (lower(email));

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS trigger AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_users_updated_at
BEFORE UPDATE ON users
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 6. departments
CREATE TABLE departments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE RESTRICT,
    name VARCHAR(120) NOT NULL,
    code VARCHAR(30) NOT NULL,
    CONSTRAINT uq_departments_institution_id UNIQUE (institution_id, id),
    CONSTRAINT uq_departments_code UNIQUE (institution_id, code),
    CONSTRAINT uq_departments_name UNIQUE (institution_id, name)
);

-- 7. academic_years
CREATE TABLE academic_years (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE RESTRICT,
    name VARCHAR(30) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'PLANNED'
        CHECK (status IN ('PLANNED', 'ACTIVE', 'COMPLETED')),
    CONSTRAINT ck_academic_year_dates CHECK (end_date > start_date),
    CONSTRAINT uq_academic_years_institution_id UNIQUE (institution_id, id),
    CONSTRAINT uq_academic_years_name UNIQUE (institution_id, name)
);

-- 8. semesters
CREATE TABLE semesters (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE RESTRICT,
    academic_year_id UUID NOT NULL,
    semester_number SMALLINT NOT NULL CHECK (semester_number > 0),
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    CONSTRAINT ck_semester_dates CHECK (end_date > start_date),
    CONSTRAINT uq_semesters_institution_id UNIQUE (institution_id, id),
    CONSTRAINT uq_semester_number UNIQUE (institution_id, academic_year_id, semester_number),
    CONSTRAINT fk_semesters_academic_year FOREIGN KEY (institution_id, academic_year_id)
        REFERENCES academic_years (institution_id, id) ON DELETE RESTRICT
);

-- 9. subjects
CREATE TABLE subjects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE RESTRICT,
    department_id UUID NOT NULL,
    subject_code VARCHAR(40) NOT NULL,
    subject_name VARCHAR(160) NOT NULL,
    semester_id UUID NOT NULL,
    credits NUMERIC(4,1) NOT NULL DEFAULT 0 CHECK (credits >= 0),
    CONSTRAINT uq_subjects_institution_id UNIQUE (institution_id, id),
    CONSTRAINT uq_subject_code UNIQUE (institution_id, subject_code),
    CONSTRAINT fk_subjects_department FOREIGN KEY (institution_id, department_id)
        REFERENCES departments (institution_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_subjects_semester FOREIGN KEY (institution_id, semester_id)
        REFERENCES semesters (institution_id, id) ON DELETE RESTRICT
);

-- 10. class_sections
CREATE TABLE class_sections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE RESTRICT,
    subject_id UUID NOT NULL,
    section_name VARCHAR(40) NOT NULL,
    academic_year_id UUID NOT NULL,
    semester_id UUID NOT NULL,
    CONSTRAINT uq_class_sections_institution_id UNIQUE (institution_id, id),
    CONSTRAINT uq_class_section_subject UNIQUE (id, subject_id),
    CONSTRAINT uq_class_section UNIQUE
        (institution_id, subject_id, section_name, academic_year_id),
    CONSTRAINT fk_class_subject FOREIGN KEY (institution_id, subject_id)
        REFERENCES subjects (institution_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_class_academic_year FOREIGN KEY (institution_id, academic_year_id)
        REFERENCES academic_years (institution_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_class_semester FOREIGN KEY (institution_id, semester_id)
        REFERENCES semesters (institution_id, id) ON DELETE RESTRICT
);

-- 3. institution_memberships
CREATE TABLE institution_memberships (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE RESTRICT,
    role VARCHAR(30) NOT NULL CHECK (role IN ('STUDENT', 'TEACHER', 'COLLEGE_ADMIN')),
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'INACTIVE', 'SUSPENDED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_user_institution UNIQUE (user_id, institution_id),
    CONSTRAINT uq_membership_institution_id UNIQUE (institution_id, id)
);
CREATE INDEX idx_memberships_user_status ON institution_memberships(user_id, status);

-- 4. students
CREATE TABLE students (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE RESTRICT,
    student_registration_number VARCHAR(60) NOT NULL,
    department_id UUID NOT NULL,
    semester_id UUID NOT NULL,
    admission_year SMALLINT NOT NULL CHECK (admission_year >= 2000),
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'INACTIVE', 'GRADUATED', 'SUSPENDED')),
    CONSTRAINT uq_students_institution_id UNIQUE (institution_id, id),
    CONSTRAINT uq_student_registration UNIQUE (institution_id, student_registration_number),
    CONSTRAINT uq_student_user_institution UNIQUE (institution_id, user_id),
    CONSTRAINT fk_student_department FOREIGN KEY (institution_id, department_id)
        REFERENCES departments (institution_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_student_semester FOREIGN KEY (institution_id, semester_id)
        REFERENCES semesters (institution_id, id) ON DELETE RESTRICT
);
CREATE INDEX idx_students_department_semester ON students(institution_id, department_id, semester_id);

-- 5. teachers
CREATE TABLE teachers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE RESTRICT,
    employee_id VARCHAR(60) NOT NULL,
    department_id UUID NOT NULL,
    designation VARCHAR(100),
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'INACTIVE', 'SUSPENDED')),
    CONSTRAINT uq_teachers_institution_id UNIQUE (institution_id, id),
    CONSTRAINT uq_employee_id UNIQUE (institution_id, employee_id),
    CONSTRAINT uq_teacher_user_institution UNIQUE (institution_id, user_id),
    CONSTRAINT fk_teacher_department FOREIGN KEY (institution_id, department_id)
        REFERENCES departments (institution_id, id) ON DELETE RESTRICT
);

-- 11. enrollments
CREATE TABLE enrollments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE RESTRICT,
    student_id UUID NOT NULL,
    class_section_id UUID NOT NULL,
    enrollment_status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE'
        CHECK (enrollment_status IN ('ACTIVE', 'INACTIVE', 'COMPLETED', 'WITHDRAWN')),
    enrolled_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_enrollments_institution_id UNIQUE (institution_id, id),
    CONSTRAINT uq_student_class_enrollment UNIQUE (institution_id, student_id, class_section_id),
    CONSTRAINT fk_enrollment_student FOREIGN KEY (institution_id, student_id)
        REFERENCES students (institution_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_enrollment_class FOREIGN KEY (institution_id, class_section_id)
        REFERENCES class_sections (institution_id, id) ON DELETE RESTRICT
);
CREATE INDEX idx_enrollments_class_status ON enrollments(institution_id, class_section_id, enrollment_status);

-- 12. teacher_assignments
CREATE TABLE teacher_assignments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE RESTRICT,
    teacher_id UUID NOT NULL,
    class_section_id UUID NOT NULL,
    subject_id UUID NOT NULL,
    academic_year_id UUID NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'INACTIVE', 'COMPLETED')),
    CONSTRAINT uq_teacher_assignments_institution_id UNIQUE (institution_id, id),
    CONSTRAINT uq_teacher_assignment_session_ref UNIQUE (institution_id, id, class_section_id, subject_id),
    CONSTRAINT uq_teacher_assignment UNIQUE
        (institution_id, teacher_id, class_section_id, subject_id, academic_year_id),
    CONSTRAINT fk_assignment_teacher FOREIGN KEY (institution_id, teacher_id)
        REFERENCES teachers (institution_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_assignment_class FOREIGN KEY (institution_id, class_section_id)
        REFERENCES class_sections (institution_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_assignment_section_subject FOREIGN KEY (class_section_id, subject_id)
        REFERENCES class_sections (id, subject_id) ON DELETE RESTRICT,
    CONSTRAINT fk_assignment_subject FOREIGN KEY (institution_id, subject_id)
        REFERENCES subjects (institution_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_assignment_academic_year FOREIGN KEY (institution_id, academic_year_id)
        REFERENCES academic_years (institution_id, id) ON DELETE RESTRICT
);

-- 13. attendance_sessions
CREATE TABLE attendance_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE RESTRICT,
    teacher_assignment_id UUID NOT NULL,
    subject_id UUID NOT NULL,
    class_section_id UUID NOT NULL,
    created_by UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ NOT NULL,
    closed_at TIMESTAMPTZ,
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'EXPIRED', 'CLOSED', 'CANCELLED')),
    -- Opaque protocol-defined verification material only; exact HMAC design is agreed separately.
    secure_verification_data BYTEA,
    CONSTRAINT ck_session_expiry CHECK (expires_at > started_at),
    CONSTRAINT ck_session_closed_time CHECK (closed_at IS NULL OR closed_at >= started_at),
    CONSTRAINT uq_sessions_institution_id UNIQUE (institution_id, id),
    CONSTRAINT fk_session_assignment FOREIGN KEY
        (institution_id, teacher_assignment_id, class_section_id, subject_id)
        REFERENCES teacher_assignments (institution_id, id, class_section_id, subject_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_session_subject FOREIGN KEY (institution_id, subject_id)
        REFERENCES subjects (institution_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_session_class FOREIGN KEY (institution_id, class_section_id)
        REFERENCES class_sections (institution_id, id) ON DELETE RESTRICT
);
CREATE INDEX idx_sessions_class_started ON attendance_sessions(institution_id, class_section_id, started_at DESC);
CREATE INDEX idx_sessions_active_expiry ON attendance_sessions(institution_id, expires_at) WHERE status = 'ACTIVE';

-- 14. attendance_records
CREATE TABLE attendance_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE RESTRICT,
    attendance_session_id UUID NOT NULL,
    student_id UUID NOT NULL,
    status VARCHAR(20) NOT NULL CHECK (status IN ('PRESENT', 'ABSENT', 'LATE')),
    marked_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    verification_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    CONSTRAINT uq_attendance_session_student UNIQUE (attendance_session_id, student_id),
    CONSTRAINT uq_attendance_records_institution_id UNIQUE (institution_id, id),
    CONSTRAINT fk_record_session FOREIGN KEY (institution_id, attendance_session_id)
        REFERENCES attendance_sessions (institution_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_record_student FOREIGN KEY (institution_id, student_id)
        REFERENCES students (institution_id, id) ON DELETE RESTRICT
);
CREATE INDEX idx_records_student_marked ON attendance_records(institution_id, student_id, marked_at DESC);
CREATE INDEX idx_records_session_status ON attendance_records(institution_id, attendance_session_id, status);

-- 15. audit_logs
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID REFERENCES institutions(id) ON DELETE RESTRICT,
    actor_user_id UUID REFERENCES users(id) ON DELETE RESTRICT,
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(80) NOT NULL,
    resource_id VARCHAR(128),
    timestamp TIMESTAMPTZ NOT NULL DEFAULT now(),
    outcome VARCHAR(20) NOT NULL CHECK (outcome IN ('SUCCESS', 'FAILURE', 'DENIED')),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX idx_audit_institution_timestamp ON audit_logs(institution_id, timestamp DESC);
CREATE INDEX idx_audit_actor_timestamp ON audit_logs(actor_user_id, timestamp DESC);

-- Helpful comments documenting security boundaries.
COMMENT ON TABLE institution_memberships IS
'Role and active membership are checked by the Flask backend on every protected request.';
COMMENT ON TABLE attendance_records IS
'Unique attendance_session_id + student_id prevents duplicate attendance submissions.';
COMMENT ON COLUMN attendance_sessions.secure_verification_data IS
'Protocol-defined opaque verification data. Do not store raw attendance codes or invent the HMAC protocol here.';
COMMENT ON TABLE audit_logs IS
'Store non-secret audit metadata only; never log tokens, passwords, raw attendance codes or private keys.';

-- Audit log is append-only. Use a separate privileged maintenance procedure
-- if retention/legal requirements ever require archival or deletion.
CREATE OR REPLACE FUNCTION prevent_audit_log_mutation()
RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'audit_logs is append-only; UPDATE/DELETE/TRUNCATE is forbidden';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_audit_no_update_delete
BEFORE UPDATE OR DELETE ON audit_logs
FOR EACH ROW EXECUTE FUNCTION prevent_audit_log_mutation();

CREATE TRIGGER trg_audit_no_truncate
BEFORE TRUNCATE ON audit_logs
FOR EACH STATEMENT EXECUTE FUNCTION prevent_audit_log_mutation();

-- Eligible lecture = EXPIRED, CLOSED, or ACTIVE but already past expires_at.
-- CANCELLED and still-running sessions are excluded. LATE is counted as attended.
-- A missing attendance row in an eligible session counts as absent.
CREATE OR REPLACE VIEW v_student_subject_attendance
WITH (security_invoker = true) AS
SELECT
    e.institution_id,
    e.student_id,
    cs.id AS class_section_id,
    cs.subject_id,
    COUNT(s.id) AS eligible_lectures,
    COUNT(r.id) FILTER (WHERE r.status = 'PRESENT') AS present_count,
    COUNT(r.id) FILTER (WHERE r.status = 'LATE') AS late_count,
    COUNT(s.id) - COUNT(r.id) FILTER (WHERE r.status IN ('PRESENT', 'LATE')) AS absent_count,
    CASE WHEN COUNT(s.id) = 0 THEN NULL
         ELSE ROUND(
             100.0 * COUNT(r.id) FILTER (WHERE r.status IN ('PRESENT', 'LATE'))
             / COUNT(s.id), 2
         )
    END AS attendance_percentage
FROM enrollments e
JOIN class_sections cs
  ON cs.id = e.class_section_id
 AND cs.institution_id = e.institution_id
LEFT JOIN attendance_sessions s
  ON s.class_section_id = cs.id
 AND s.institution_id = e.institution_id
 AND (
      s.status IN ('EXPIRED', 'CLOSED')
      OR (s.status = 'ACTIVE' AND s.expires_at <= now())
 )
LEFT JOIN attendance_records r
  ON r.attendance_session_id = s.id
 AND r.student_id = e.student_id
 AND r.institution_id = e.institution_id
WHERE e.enrollment_status = 'ACTIVE'
GROUP BY e.institution_id, e.student_id, cs.id, cs.subject_id;

COMMENT ON VIEW v_student_subject_attendance IS
'Subject-wise attendance; excludes cancelled and not-yet-expired active sessions; LATE counts as attended.';

COMMIT;
