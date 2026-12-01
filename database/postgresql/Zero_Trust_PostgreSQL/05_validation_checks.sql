-- Manual smoke tests. Run only after schema.sql, seed_data.sql and rls.sql.
-- Expected demo data: 2 students in institution 10000000-0000-4000-8000-000000000001.
-- Run as a database administrator who is allowed to SET ROLE attendance_app.

-- Test 1: correct tenant context exposes only its own seeded rows.
BEGIN;
SELECT set_config('app.current_institution_id',
                  '10000000-0000-4000-8000-000000000001', true);
SET LOCAL ROLE attendance_app;
SELECT count(*) AS visible_students,
       CASE WHEN count(*) = 2 THEN 'PASS' ELSE 'CHECK' END AS result
FROM students;
ROLLBACK;

-- Test 2: no tenant context exposes no tenant rows.
BEGIN;
SET LOCAL ROLE attendance_app;
SELECT count(*) AS visible_students,
       CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'FAIL' END AS result
FROM students;
ROLLBACK;

-- Test 3: unknown tenant context exposes no tenant rows.
BEGIN;
SELECT set_config('app.current_institution_id',
                  'ffffffff-ffff-4fff-8fff-ffffffffffff', true);
SET LOCAL ROLE attendance_app;
SELECT count(*) AS visible_students,
       CASE WHEN count(*) = 0 THEN 'PASS' ELSE 'FAIL' END AS result
FROM students;
ROLLBACK;

-- Test 4: audit log is readable only for the active tenant; app cannot mutate it.
-- Expected: SELECT succeeds for tenant context. UPDATE/DELETE/TRUNCATE should
-- be rejected by privileges or append-only triggers. Do not run destructive SQL
-- against non-demo records.

-- Test 5: attendance summary view should return two rows for the seeded class
-- after any eligible attendance sessions exist; currently seed_data.sql creates
-- no attendance sessions, so percentage should be NULL and eligible_lectures=0.
BEGIN;
SELECT set_config('app.current_institution_id',
                  '10000000-0000-4000-8000-000000000001', true);
SET LOCAL ROLE attendance_app;
SELECT count(*) AS report_rows,
       COALESCE(bool_and(eligible_lectures = 0 AND attendance_percentage IS NULL), true)
           AS empty_session_state_ok
FROM v_student_subject_attendance
WHERE institution_id = '10000000-0000-4000-8000-000000000001';
ROLLBACK;
