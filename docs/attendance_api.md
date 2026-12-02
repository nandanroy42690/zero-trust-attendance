# Attendance API (initial role-based slice)

All routes require a Firebase ID token in `Authorization: Bearer <token>`.
Each institution-scoped request also needs an active `membership_id` returned by
`GET /auth/me`. For `GET /attendance/courses`, pass it as
`X-Institution-Membership-ID`; for POST routes, include it in the JSON body.

## List available courses

`GET /attendance/courses`

The response is limited by role: admins see active institution courses,
teachers see courses assigned to them, and students see courses in which they
are actively enrolled.

## Create an attendance session

`POST /attendance/sessions`

```json
{
  "membership_id": "...",
  "course_id": "...",
  "duration_minutes": 10
}
```

Teachers can create sessions only for assigned courses; admins can create
sessions for active courses in their institution. The generated six-digit code
is returned once and only its SHA-256 hash is stored. Valid duration is 1–120
minutes.

## Mark attendance

`POST /attendance/mark`

```json
{
  "membership_id": "...",
  "session_id": "...",
  "code": "123456",
  "device_id": "client-device-identifier"
}
```

Only active student memberships can mark attendance, only for active courses
in which they are enrolled. The database unique constraint prevents a second
record for the same student and session.

The initial slice does not yet implement the pending HMAC canonicalization,
nonce issuance/consumption, or rate-limiting decisions documented in
`security/docs/integration_contract.md`. Treat the six-digit code as a session
join code, not as proof of physical presence or a complete production protocol.

## Student app flow

`GET /attendance/sessions/active` returns unexpired sessions for the selected
student membership's enrolled courses. Supply the membership ID in
`X-Institution-Membership-ID`. The student then submits the chosen session ID,
the six-digit code, and a device identifier to `POST /attendance/mark`.

## Teacher attendance list

`GET /attendance/sessions/{session_id}/records` returns the records for a
session. Supply the membership ID in `X-Institution-Membership-ID`. Teachers
can read sessions for courses assigned to them; admins can read sessions for
their institution.
