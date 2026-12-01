-- Zero-Trust Attendance: Row-Level Security (RLS)
-- PostgreSQL 15+. Run AFTER schema.sql and BEFORE connecting the application.
--
-- TRUST BOUNDARY:
-- 1) Verify Firebase token in the backend.
-- 2) Resolve the user's active institution_membership from PostgreSQL.
-- 3) Set the institution context from that database result, never from client input.
-- 4) Do all tenant queries in the SAME transaction:
--      SELECT set_config('app.current_institution_id', '<trusted UUID>', true);
--    The third argument TRUE makes the setting transaction-local.
--
-- Keep users, institutions and institution_memberships outside tenant RLS:
-- the backend needs them to authenticate and resolve membership before the
-- tenant context is known. The app role must still receive least privilege.

BEGIN;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'attendance_app') THEN
        CREATE ROLE attendance_app NOLOGIN;
    END IF;
END
$$;

GRANT USAGE ON SCHEMA public TO attendance_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO attendance_app;
-- Authentication/bootstrap tables are readable by the app but are not
-- directly mutable by the normal request role. Use a separate admin workflow.
REVOKE INSERT, UPDATE, DELETE, TRUNCATE
    ON institutions, users, institution_memberships FROM attendance_app;
GRANT SELECT ON institutions, users, institution_memberships TO attendance_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO attendance_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO attendance_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO attendance_app;

-- The application must not mutate audit history.
REVOKE UPDATE, DELETE, TRUNCATE ON audit_logs FROM attendance_app;

CREATE OR REPLACE FUNCTION current_institution_id()
RETURNS UUID
LANGUAGE sql
STABLE
AS $$
    SELECT NULLIF(current_setting('app.current_institution_id', true), '')::uuid
$$;

DO $$
DECLARE
    t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'departments',
        'academic_years',
        'semesters',
        'students',
        'teachers',
        'subjects',
        'class_sections',
        'enrollments',
        'teacher_assignments',
        'attendance_sessions',
        'attendance_records',
        'audit_logs'
    ]
    LOOP
        EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
        EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
        EXECUTE format('CREATE POLICY tenant_isolation ON %I
                        USING (institution_id = current_institution_id())
                        WITH CHECK (institution_id = current_institution_id())', t);
    END LOOP;
END
$$;

-- Important:
-- * Do not run the Flask application as table owner or superuser.
-- * Grant attendance_app to a dedicated login role; store its password in a
--   secret manager, not in source control.
-- * SET LOCAL / set_config(..., true) must be done inside each request's DB
--   transaction. Never use session-level SET on pooled connections.
-- * Authentication/membership lookup occurs before tenant context is set.
-- * Platform-level audit events with institution_id NULL must be written by
--   a separate trusted maintenance/service role that bypasses tenant RLS.
--   The normal attendance_app role cannot insert or read those rows.
-- * RLS does not replace authorization checks (student/teacher/admin roles).

COMMIT;

-- Smoke test (replace UUID with an existing institution id):
-- BEGIN;
-- SELECT set_config('app.current_institution_id',
--                   '10000000-0000-4000-8000-000000000001', true);
-- SELECT count(*) FROM students; -- only that institution's rows
-- ROLLBACK;


-- Deployment example (run as database administrator; replace role/password):
-- CREATE ROLE attendance_app_login LOGIN PASSWORD 'set-via-secret-manager';
-- GRANT attendance_app TO attendance_app_login;
-- Do not place a real password in a checked-in SQL file.
