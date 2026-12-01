# Database setup

The schema is versioned under `migrations/` and is applied explicitly. The
application does not create or alter tables during normal startup.

From the project root, configure the PostgreSQL connection variables in `.env`
and run:

```powershell
.\.venv\Scripts\python.exe -m app.db_cli migrate
```

For local development only, load fictional records with:

```powershell
$env:APP_ENV = "development"
.\.venv\Scripts\python.exe -m app.db_cli seed-dev
```

The seed is idempotent. It creates one synthetic institution, one teacher,
two students, one course, and the related teaching/enrollment records. Its
Firebase UIDs are placeholders. Create matching Firebase Auth test accounts
with those UIDs in a development Firebase project before testing login.
Never use this seed in staging or production.

Tenant-owned course and attendance tables enforce row-level security using the
transaction-local `app.current_institution_id` setting. Resolve a user's active
membership before opening a tenant transaction, then use
`get_tenant_session(institution_id)` for every tenant-scoped query.
