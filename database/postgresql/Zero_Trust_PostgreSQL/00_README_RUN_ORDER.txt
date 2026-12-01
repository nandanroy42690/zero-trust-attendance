ZERO-TRUST ATTENDANCE — POSTGRESQL FILE ORDER
PostgreSQL 15+

RECOMMENDED: use 00_ALL_IN_ONE_SETUP.sql only on a NEW, EMPTY development database.
It combines the schema, demo seed data, RLS setup, and manual validation checks in order.

If running files separately, follow this exact order:
1. 01_schema.sql
2. 02_seed_data.sql       (development demo records only)
3. 03_rls.sql
4. 05_validation_checks.sql

04_reporting_queries.sql contains report templates using SQLAlchemy named parameters
such as :institution_id and :student_id. Run those through the backend/SQLAlchemy,
or replace the placeholders with test values before using a plain psql client.
Do not blindly execute the reporting template as a standalone psql script.

Example:
  createdb attendance_db
  psql -d attendance_db -f 00_ALL_IN_ONE_SETUP.sql

IMPORTANT:
- PostgreSQL 15+ is required (security_invoker view).
- Run on a disposable development database first.
- RLS role and backend integration need review before production.
- Validation checks require the database administrator to be allowed to SET ROLE
  attendance_app. Inspect the test output; do not assume PASS without checking it.
