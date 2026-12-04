# ZeroTrust — Group Project Demo Guide

## What to demonstrate

ZeroTrust is a classroom attendance prototype with three app roles. The strongest live demonstration is the complete teacher-to-student attendance flow: a teacher starts a timed session, a student submits the displayed code, and the teacher checks the recorded attendance.

## Before your presentation

- Charge the Android phone and keep it unlocked during the demo.
- Connect the phone to the internet. The app uses the hosted backend at `https://zero-trust-attendance-1.onrender.com/` and Firebase Authentication.
- Open ZeroTrust and sign in with the provisioned teacher demo account. Do not put demo passwords, Firebase credentials, or database URLs in your slides or source repository.
- Confirm the teacher account has an assigned class, such as Demo Mathematics, and the student demo account is actively enrolled in that same class.
- Keep a second phone ready for the student flow, or sign out and back in on the same phone. A second device makes the presentation easier to follow.
- If the first request takes a while, wait for the hosted backend to respond and retry once. Do not create several sessions while waiting.

## Suggested 5-minute presentation

1. **Introduce the problem (30 sec).** Explain that the app records attendance through short-lived, teacher-created session codes rather than a permanent classroom code.
2. **Show sign-in and roles (45 sec).** Sign in as the teacher and point out that the app verifies the account with Firebase and then checks the institution membership and role with the backend.
3. **Start a class session (60 sec).** Tap **Create Session**, choose the assigned course, and start it. The six-digit code expires after exactly one minute; share it verbally with the student device and submit promptly.
4. **Record attendance (60 sec).** Sign in as the enrolled student, tap **Enter Attendance Code**, choose the matching class entry (check its expiry if more than one session is listed), enter the code, and submit. Show the success message.
5. **Verify the record (45 sec).** Return to the teacher account, open **Attendance Records**, and tap **Refresh**. Show the student record. Submitting a second time for the same session should be rejected as already recorded.
6. **Explain the design (60 sec).** Walk through the architecture below and the security checks that protect session creation and attendance submission.

## Architecture to explain

```text
Android app (Kotlin + Jetpack Compose)
        │ Firebase ID token over HTTPS
        ▼
Flask REST API (Render)
        ├── verifies Firebase identity and institution role
        ├── enforces teacher assignment / student enrollment
        ├── calls the compiled C/OpenSSL security library for a six-digit code
        └── accesses tenant-scoped attendance data
                    │
                    ▼
              PostgreSQL (Neon)
```

The C library is compiled in the Docker image and called by the Python service; Python handles the HTTP API and database workflow. The Android client uses the hosted API and does not connect directly to the database.

## Security points you can explain

- The backend authenticates Firebase ID tokens and checks the caller's active institution membership and role.
- Only an assigned teacher (or institution admin) can create a session for a course.
- A session has a six-digit code that expires after exactly one minute. This limits the time available to forward it, while enrollment checks still determine who can record attendance.
- The database stores a SHA-256 hash of the attendance code, not the plain code.
- A student must be actively enrolled in the session's course. Attendance can be recorded only once per student per session.
- Attendance queries are scoped to the institution.

## What is implemented in this demo

- Firebase sign-in and backend membership/role resolution.
- Teacher course list, session creation, session code and expiry display, and session attendance records.
- Student active-session list and code submission.
- Backend validation of role, course assignment/enrollment, session expiry, code correctness, and duplicate attendance.
- C/OpenSSL code-generation component compiled into the backend Docker image.
- Neon PostgreSQL persistence and Render-hosted API.

## Current prototype boundaries

- Student attendance history and aggregate attendance percentages are not connected to a reporting API; the app labels this instead of showing invented statistics.
- The admin app screen confirms the administrator role but does not yet provide student/teacher management, institution settings, or institution-wide reports. Account and course provisioning is handled outside that screen in the current prototype.
- The app is a classroom demonstration build, not a published store release. The installable APK is the debug build at `app/build/outputs/apk/debug/app-debug.apk`.

## If something goes wrong

- **Login fails:** Check internet access and use the provisioned demo account. Verify that the account has an active institution membership.
- **No class appears for the teacher:** The teacher needs an active course assignment. Use an existing configured demo course; do not change production data during the presentation.
- **No session appears for the student:** Confirm the student is enrolled in that course and that the session has not expired.
- **Invalid code:** Check that the student selected the correct class/session, then re-enter the current six-digit code exactly.
- **Already recorded:** This is the expected duplicate-protection response. Use a different enrolled student or create a fresh session for another run.
- **Attendance service unavailable:** Check the hosted service health endpoint at `/`, wait for the backend to respond, and retry. Avoid repeatedly starting sessions during a service wake-up.

## Short closing summary

“ZeroTrust uses a Firebase-authenticated Android app, a role-aware Flask API, tenant-scoped PostgreSQL records, and a C/OpenSSL component that generates short-lived attendance codes. The teacher creates a session, the enrolled student submits its code, and the backend validates and records attendance once.”
