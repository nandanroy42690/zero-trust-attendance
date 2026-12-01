"""Explicit database migration and synthetic development seed commands."""

import argparse
import os
from pathlib import Path

from sqlalchemy import text

from app.database import get_engine, init_database
from app import create_app


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS_DIR = PROJECT_ROOT / "migrations"


def apply_migrations():
    """Apply unapplied SQL migrations in filename order."""
    engine = get_engine()
    with engine.begin() as connection:
        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
        """))
        applied = set(connection.execute(
            text("SELECT version FROM schema_migrations")
        ).scalars())

    for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
        with engine.connect() as connection:
            with connection.begin():
                applied = set(connection.execute(
                    text("SELECT version FROM schema_migrations")
                ).scalars())
                if path.name in applied:
                    continue
                sql = path.read_text(encoding="utf-8")
                # psycopg's raw cursor supports multi-statement migration scripts.
                raw_connection = connection.connection
                cursor = raw_connection.cursor()
                try:
                    cursor.execute(sql)
                    cursor.execute(
                        "INSERT INTO schema_migrations (version) VALUES (%s)",
                        (path.name,),
                    )
                finally:
                    cursor.close()
            print(f"Applied {path.name}")


def seed_development_data():
    """Insert stable fictional demo data; safe to run repeatedly."""
    engine = get_engine()
    with engine.begin() as connection:
        institution_id = connection.execute(text("""
            INSERT INTO institutions (name, slug)
            VALUES ('Example Academy (Synthetic)', 'example-academy-synthetic')
            ON CONFLICT (slug) DO NOTHING
            RETURNING id
        """)).scalar_one_or_none()
        if institution_id is None:
            institution_id = connection.execute(text("""
                SELECT id FROM institutions
                WHERE slug = 'example-academy-synthetic'
            """)).scalar_one()

        # The seed writes tenant-owned course and enrollment rows under RLS.
        connection.execute(text("""
            SELECT set_config(
                'app.current_institution_id', :institution_id, true
            )
        """), {"institution_id": str(institution_id)})

        people = [
            ("demo-teacher-001", "teacher@example.invalid", "Demo Teacher", "TEACHER"),
            ("demo-student-001", "student1@example.invalid", "Demo Student One", "STUDENT"),
            ("demo-student-002", "student2@example.invalid", "Demo Student Two", "STUDENT"),
        ]
        membership_ids = {}
        for firebase_uid, email, full_name, role in people:
            user_id = connection.execute(text("""
                INSERT INTO users (firebase_uid, email, full_name)
                VALUES (:firebase_uid, :email, :full_name)
                ON CONFLICT (firebase_uid) DO UPDATE
                    SET email = EXCLUDED.email, full_name = EXCLUDED.full_name
                RETURNING id
            """), {
                "firebase_uid": firebase_uid, "email": email, "full_name": full_name,
            }).scalar_one()
            membership_key = {
                "demo-teacher-001": "teacher",
                "demo-student-001": "student1",
                "demo-student-002": "student2",
            }[firebase_uid]
            membership_ids[membership_key] = connection.execute(text("""
                INSERT INTO institution_memberships (institution_id, user_id, role)
                VALUES (:institution_id, :user_id, :role)
                ON CONFLICT (institution_id, user_id) DO UPDATE SET role = EXCLUDED.role
                RETURNING id
            """), {
                "institution_id": institution_id, "user_id": user_id, "role": role,
            }).scalar_one()

        course_id = connection.execute(text("""
            INSERT INTO courses (institution_id, name, code)
            VALUES (:institution_id, 'Demo Mathematics', 'DEMO-MATH-01')
            ON CONFLICT (institution_id, code) DO UPDATE SET name = EXCLUDED.name
            RETURNING id
        """), {"institution_id": institution_id}).scalar_one()

        connection.execute(text("""
            INSERT INTO course_teachers (institution_id, course_id, membership_id)
            VALUES (:institution_id, :course_id, :membership_id)
            ON CONFLICT DO NOTHING
        """), {
            "institution_id": institution_id, "course_id": course_id,
            "membership_id": membership_ids["teacher"],
        })
        for key in ("student1", "student2"):
            connection.execute(text("""
                INSERT INTO enrollments (institution_id, course_id, membership_id)
                VALUES (:institution_id, :course_id, :membership_id)
                ON CONFLICT DO NOTHING
            """), {
                "institution_id": institution_id, "course_id": course_id,
                "membership_id": membership_ids[key],
            })

    print("Inserted synthetic institution, teacher, students, and course.")
    print("Demo Firebase UIDs: demo-teacher-001, demo-student-001, demo-student-002")
    print("These are database placeholders only; provision matching Firebase users before sign-in.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("migrate", "seed-dev"))
    args = parser.parse_args()
    if args.command == "seed-dev" and os.environ.get("APP_ENV", "development").lower() != "development":
        parser.error("seed-dev is available only when APP_ENV=development")
    app = create_app()
    with app.app_context():
        init_database(app)
        if args.command == "migrate":
            apply_migrations()
        else:
            seed_development_data()


if __name__ == "__main__":
    main()
