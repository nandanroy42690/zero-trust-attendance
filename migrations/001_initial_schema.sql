-- Core institution-scoped attendance schema.
-- Apply with: python -m app.db_cli migrate

BEGIN;

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS institutions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    slug TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'INACTIVE')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    firebase_uid TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL,
    full_name TEXT NOT NULL,
    account_status TEXT NOT NULL DEFAULT 'ACTIVE'
        CHECK (account_status IN ('ACTIVE', 'INACTIVE')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS institution_memberships (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID NOT NULL REFERENCES institutions(id),
    user_id UUID NOT NULL REFERENCES users(id),
    role TEXT NOT NULL CHECK (role IN ('ADMIN', 'TEACHER', 'STUDENT')),
    status TEXT NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'INACTIVE')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (institution_id, user_id)
);

CREATE TABLE IF NOT EXISTS courses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID NOT NULL REFERENCES institutions(id),
    name TEXT NOT NULL,
    code TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'INACTIVE')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (institution_id, code),
    UNIQUE (institution_id, id)
);

CREATE TABLE IF NOT EXISTS course_teachers (
    institution_id UUID NOT NULL REFERENCES institutions(id),
    course_id UUID NOT NULL,
    membership_id UUID NOT NULL REFERENCES institution_memberships(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (course_id, membership_id),
    FOREIGN KEY (institution_id, course_id)
        REFERENCES courses(institution_id, id)
);

CREATE TABLE IF NOT EXISTS enrollments (
    institution_id UUID NOT NULL REFERENCES institutions(id),
    course_id UUID NOT NULL,
    membership_id UUID NOT NULL REFERENCES institution_memberships(id),
    status TEXT NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'INACTIVE')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (course_id, membership_id),
    FOREIGN KEY (institution_id, course_id)
        REFERENCES courses(institution_id, id)
);

CREATE TABLE IF NOT EXISTS attendance_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID NOT NULL REFERENCES institutions(id),
    course_id UUID NOT NULL,
    created_by_membership_id UUID NOT NULL REFERENCES institution_memberships(id),
    code_hash BYTEA NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    status TEXT NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'CLOSED', 'EXPIRED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (institution_id, course_id)
        REFERENCES courses(institution_id, id),
    UNIQUE (institution_id, id)
);

CREATE TABLE IF NOT EXISTS attendance_nonces (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID NOT NULL REFERENCES institutions(id),
    session_id UUID NOT NULL,
    membership_id UUID NOT NULL REFERENCES institution_memberships(id),
    nonce_hash BYTEA NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    consumed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (institution_id, session_id)
        REFERENCES attendance_sessions(institution_id, id),
    UNIQUE (nonce_hash)
);

CREATE TABLE IF NOT EXISTS attendance_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID NOT NULL REFERENCES institutions(id),
    session_id UUID NOT NULL,
    student_membership_id UUID NOT NULL REFERENCES institution_memberships(id),
    device_id TEXT NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (institution_id, session_id)
        REFERENCES attendance_sessions(institution_id, id),
    UNIQUE (session_id, student_membership_id)
);

CREATE INDEX IF NOT EXISTS idx_memberships_user_status
    ON institution_memberships(user_id, status);
CREATE INDEX IF NOT EXISTS idx_courses_institution_status
    ON courses(institution_id, status);
CREATE INDEX IF NOT EXISTS idx_sessions_institution_course
    ON attendance_sessions(institution_id, course_id, status);
CREATE INDEX IF NOT EXISTS idx_attendance_institution_session
    ON attendance_records(institution_id, session_id);

-- RLS is enabled on tenant-owned records. Bootstrap identity tables remain
-- accessible without tenant context for account and membership resolution.
ALTER TABLE courses ENABLE ROW LEVEL SECURITY;
ALTER TABLE course_teachers ENABLE ROW LEVEL SECURITY;
ALTER TABLE enrollments ENABLE ROW LEVEL SECURITY;
ALTER TABLE attendance_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE attendance_nonces ENABLE ROW LEVEL SECURITY;
ALTER TABLE attendance_records ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS courses_institution_isolation ON courses;
CREATE POLICY courses_institution_isolation ON courses
    USING (institution_id = NULLIF(current_setting('app.current_institution_id', true), '')::uuid)
    WITH CHECK (institution_id = NULLIF(current_setting('app.current_institution_id', true), '')::uuid);

DROP POLICY IF EXISTS course_teachers_institution_isolation ON course_teachers;
CREATE POLICY course_teachers_institution_isolation ON course_teachers
    USING (institution_id = NULLIF(current_setting('app.current_institution_id', true), '')::uuid)
    WITH CHECK (institution_id = NULLIF(current_setting('app.current_institution_id', true), '')::uuid);

DROP POLICY IF EXISTS enrollments_institution_isolation ON enrollments;
CREATE POLICY enrollments_institution_isolation ON enrollments
    USING (institution_id = NULLIF(current_setting('app.current_institution_id', true), '')::uuid)
    WITH CHECK (institution_id = NULLIF(current_setting('app.current_institution_id', true), '')::uuid);

DROP POLICY IF EXISTS sessions_institution_isolation ON attendance_sessions;
CREATE POLICY sessions_institution_isolation ON attendance_sessions
    USING (institution_id = NULLIF(current_setting('app.current_institution_id', true), '')::uuid)
    WITH CHECK (institution_id = NULLIF(current_setting('app.current_institution_id', true), '')::uuid);

DROP POLICY IF EXISTS nonces_institution_isolation ON attendance_nonces;
CREATE POLICY nonces_institution_isolation ON attendance_nonces
    USING (institution_id = NULLIF(current_setting('app.current_institution_id', true), '')::uuid)
    WITH CHECK (institution_id = NULLIF(current_setting('app.current_institution_id', true), '')::uuid);

DROP POLICY IF EXISTS attendance_institution_isolation ON attendance_records;
CREATE POLICY attendance_institution_isolation ON attendance_records
    USING (institution_id = NULLIF(current_setting('app.current_institution_id', true), '')::uuid)
    WITH CHECK (institution_id = NULLIF(current_setting('app.current_institution_id', true), '')::uuid);

COMMIT;
