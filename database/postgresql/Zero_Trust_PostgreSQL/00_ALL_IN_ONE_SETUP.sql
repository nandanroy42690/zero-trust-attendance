BEGIN;

SET LOCAL ROLE attendance_app;

SELECT COUNT(*) AS visible_students
FROM students;