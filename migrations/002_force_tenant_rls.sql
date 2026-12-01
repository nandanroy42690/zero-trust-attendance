-- Table owners bypass RLS unless FORCE is enabled. Enforce tenant predicates
-- even when the configured application role owns these tables.
ALTER TABLE courses FORCE ROW LEVEL SECURITY;
ALTER TABLE course_teachers FORCE ROW LEVEL SECURITY;
ALTER TABLE enrollments FORCE ROW LEVEL SECURITY;
ALTER TABLE attendance_sessions FORCE ROW LEVEL SECURITY;
ALTER TABLE attendance_nonces FORCE ROW LEVEL SECURITY;
ALTER TABLE attendance_records FORCE ROW LEVEL SECURITY;
