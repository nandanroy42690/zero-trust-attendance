-- Replace the UID placeholders below, then run in Neon SQL Editor after these
-- accounts have active ZeroTrust Academy memberships. Safe to run again.
-- Keep personal account IDs out of the repository.
BEGIN;

DO $$
DECLARE
    institution_uuid UUID;
    teacher_membership_uuid UUID;
    student_membership_uuid UUID;
    course_uuid UUID;
BEGIN
    SELECT id INTO institution_uuid
    FROM institutions
    WHERE slug = 'zero-trust-academy' AND status = 'ACTIVE';

    IF institution_uuid IS NULL THEN
        RAISE EXCEPTION 'Active ZeroTrust Academy institution not found';
    END IF;

    PERFORM set_config(
        'app.current_institution_id', institution_uuid::TEXT, true
    );

    INSERT INTO courses (institution_id, name, code)
    VALUES (institution_uuid, 'Demo Mathematics', 'DEMO-MATH-01')
    ON CONFLICT (institution_id, code) DO UPDATE
        SET name = EXCLUDED.name
    RETURNING id INTO course_uuid;

    SELECT m.id INTO teacher_membership_uuid
    FROM institution_memberships AS m
    JOIN users AS u ON u.id = m.user_id
    WHERE m.institution_id = institution_uuid
      AND u.firebase_uid = '<TEACHER_FIREBASE_UID>'
      AND m.role = 'TEACHER'
      AND m.status = 'ACTIVE';

    IF teacher_membership_uuid IS NULL THEN
        RAISE EXCEPTION 'Active teacher membership not found';
    END IF;

    INSERT INTO course_teachers (institution_id, course_id, membership_id)
    VALUES (institution_uuid, course_uuid, teacher_membership_uuid)
    ON CONFLICT DO NOTHING;

    FOR student_membership_uuid IN
        SELECT m.id
        FROM institution_memberships AS m
        JOIN users AS u ON u.id = m.user_id
        WHERE m.institution_id = institution_uuid
          AND u.firebase_uid IN (
              '<STUDENT_1_FIREBASE_UID>',
              '<STUDENT_2_FIREBASE_UID>'
          )
          AND m.role = 'STUDENT'
          AND m.status = 'ACTIVE'
    LOOP
        INSERT INTO enrollments (institution_id, course_id, membership_id)
        VALUES (institution_uuid, course_uuid, student_membership_uuid)
        ON CONFLICT DO NOTHING;
    END LOOP;
END $$;

COMMIT;
