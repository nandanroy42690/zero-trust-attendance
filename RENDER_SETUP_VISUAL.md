# Render setup: visual walkthrough

This guide deploys the backend from GitHub and connects it to Neon. The
repository is `nandanroy42690/zero-trust-attendance`, branch `main`.

## At a glance

```text
┌──────────────────────────┐       deploys code       ┌─────────────────────────┐
│ GitHub                   │ ───────────────────────▶ │ Render Web Service      │
│ main + Dockerfile        │                           │ Flask API + C/OpenSSL   │
└──────────────────────────┘                           └───────────┬─────────────┘
                                                                  │ DATABASE_URL
                                                                  ▼
                                                       ┌─────────────────────────┐
                                                       │ Neon PostgreSQL         │
                                                       │ pooled connection       │
                                                       └─────────────────────────┘

Firebase Auth ◀── FIREBASE_SERVICE_ACCOUNT_JSON ── Render
```

## Before you click

- The deployment files are pushed to GitHub `main`.
- Create a Neon project first and keep its pooled connection string ready.
- In Firebase Console, download a service account JSON for the same project
  used by the Android app. This is a **private server key**; do not commit it
  or paste it into chat.
- This setup uses Render's **Free Docker web service**. The Dockerfile compiles
  the C/OpenSSL engine. The initial database
  migration is run from your computer because Render's pre-deploy migration
  feature requires a paid plan.

## 1. Create the Neon database

1. Open [Neon Console](https://console.neon.tech/) and sign in.
2. Click **Create project**.
3. Give the project a name, choose a region near your Render service, and
   create it.
4. On the project dashboard, click **Connect**.
5. Choose the database and branch. Turn on **Pooled connection** if the option
   is shown, then copy the connection string.

It will look similar to this (example only):

```text
postgresql://USER:PASSWORD@ep-example-pooler.REGION.aws.neon.tech/DB?sslmode=require
```

Treat the real value like a password. Don’t include it in a screenshot, GitHub,
or a message.

## 2. Switch the existing service to Docker

Go to [Render Dashboard](https://dashboard.render.com/) and open the existing
`zero-trust-attendance` web service. Do not create a new service.

```text
┌────────────────────────────────────────────┐
│ Service → Settings                         │
│                                            │
│ Build                                      │
│   Source                         [ Edit ]  │
│   Runtime / Language             Docker    │
│   Dockerfile path                ./Dockerfile
└────────────────────────────────────────────┘
```

1. Open **Settings → Build → Source → Edit**.
2. Change the runtime/language from **Python** to **Docker**.
3. Set Dockerfile path to **`./Dockerfile`**.
4. Save the change. Keep the existing **Free** plan and environment values.
5. Render will build and deploy the Docker image from the connected GitHub
   `main` branch.

## 3. Confirm the service secrets

The existing service should keep the configured values for `DATABASE_URL` and
`FIREBASE_SERVICE_ACCOUNT_JSON`. If either is missing, add it under
**Environment**:

```text
┌──────────────────────────────────────────────────────────────┐
│ Environment variables                                        │
├───────────────────────────────────┬──────────────────────────┤
│ Key                               │ Value                    │
├───────────────────────────────────┼──────────────────────────┤
│ DATABASE_URL                      │ paste Neon pooled URL    │
│ FIREBASE_SERVICE_ACCOUNT_JSON     │ paste full JSON object   │
└───────────────────────────────────┴──────────────────────────┘
```

Also confirm `FIREBASE_PROJECT_ID` is `zerotrust-classroom-attendance`,
`FLASK_DEBUG` is `false`, and `SECRET_KEY` is set. Keep existing values when
switching the service runtime.

For `FIREBASE_SERVICE_ACCOUNT_JSON`, paste the complete JSON file contents,
including the opening `{` and closing `}`. Render keeps environment values
private; don’t enter them into `render.yaml` or a GitHub file.

## 4. Run the initial migration

From PowerShell in your local project folder, set the Neon URL temporarily and
run the migration using your project's Python environment:

```powershell
$env:DATABASE_URL = "<Neon pooled connection string>"
.\.venv\Scripts\python.exe -m app.db_cli migrate
Remove-Item Env:DATABASE_URL
```

If `.venv` does not exist yet, create it and install dependencies first:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Wait until the command prints that both migration files have been applied.
Keep the Neon URL private and remove it from the PowerShell session when done.

## 5. Let Render deploy the Docker image

Watch the service's deploy page. The Docker build compiles `libattendance.so`
and runs a code-generation check before starting the API. Free services sleep
after 15 minutes without traffic and can take around a minute to wake up.
The Neon migrations were run locally in the previous step. For later schema
changes, run migrations from your computer before deploying dependent code.

## 6. Check the live API

When Render marks the service **Live**, click its `onrender.com` URL. The root
address should return JSON similar to:

```json
{
  "system": "ZeroTrust Classroom Attendance API",
  "status": "running",
  "version": "1.0.0"
}
```

The health check path is `/`. Check the Render **Logs** tab if the service
doesn’t become live:

| Log symptom | Check |
| --- | --- |
| Missing `DATABASE_URL` | Confirm the Neon URL is saved in Environment. |
| Database connection or SSL error | Copy the pooled Neon URL again; keep its query options. |
| Invalid service-account JSON | Paste the entire JSON object as the Render variable value. |
| Database tables are missing | Rerun the local migration command and inspect its SQL error. |
| `libattendance.so` missing | Check that the service runtime is Docker and the image build completed. |

After initial setup, pushes to `main` can trigger automatic deploys. To see or
change this, open the service’s **Settings → Build & Deploy** section.

## References

- [Render Docker services](https://render.com/docs/docker)
- [Render free services](https://render.com/docs/free)
- [Render Blueprint specification](https://render.com/docs/blueprint-spec)
- [Render environment variables and secrets](https://render.com/docs/configure-environment-variables)
- [Render pre-deploy commands](https://render.com/docs/deploys)
- [Neon connection strings](https://neon.tech/docs/connect/connect-from-any-app)
