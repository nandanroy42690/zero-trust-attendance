# Member 4 — C/OpenSSL Attendance Security Engine

This directory implements the C cryptographic-primitives component for the
Zero-Trust Classroom Attendance System.

## Scope

Implemented here:
- OpenSSL cryptographically secure random bytes (`RAND_bytes`)
- Six-digit numeric code generation with rejection sampling
- Random nonce generation
- HMAC-SHA-256 generation and verification
- Constant-time MAC comparison (`CRYPTO_memcmp`)
- Argument/buffer validation, status codes and cleanup of temporary secrets
- Linux shared-library build and Python `ctypes` example

Not implemented here (owned by Flask/backend and database members):
- Firebase token verification, roles, institution membership and authorization
- Session expiry/closure, enrollment and teacher-assignment checks
- Nonce freshness/use tracking and replay policy
- Rate limiting, duplicate attendance prevention and persistence

A six-digit code has limited entropy and is not proof of physical presence.

## Build (Ubuntu / Debian / WSL2)

```bash
sudo apt update
sudo apt install build-essential gcc make libssl-dev python3
make clean
make test
make
python3 examples/python_ctypes_example.py
```

The library is written to `build/libattendance.so`. The backend must build
this library for the same operating system/architecture as its deployment.
Windows uses a DLL, not a `.so`; a Windows build is intentionally not
claimed by this Linux Makefile.

## C API

See `include/attendance_security.h` for the authoritative exported ABI.
All binary inputs are byte arrays plus explicit lengths. HMAC output is
exactly 32 bytes. `att_verify_hmac_sha256` returns `ATT_OK` for a match and
`ATT_ERR_MAC_MISMATCH` for a mismatch.

## Python integration

`examples/python_ctypes_example.py` shows the calling convention for code
generation. The backend developer should wrap the same ABI in their
backend-owned module and translate nonzero status codes into safe internal
errors. Do not expose OpenSSL diagnostics or stack traces to clients.

## Protocol decisions required before end-to-end integration

The master specification explicitly requires the backend and C developers
to agree on:
1. The exact canonical byte sequence authenticated by HMAC (field order,
   encoding, separators/length-prefixing and versioning).
2. Which side creates and stores the HMAC key, where it is stored, and how
   it is rotated. Keys must not be committed to Git or sent to Android.
3. Whether the backend stores a MAC/verifier or recomputes it, and the
   exact database field(s) owned by the database developer.
4. Which request contains the nonce, how the backend checks nonce freshness,
   and how nonce use is made atomic with attendance insertion.
5. How the generated six-digit code is bound to a session and expires.

This package deliberately does not invent those application-protocol
decisions. The C HMAC functions are primitives; a valid MAC alone does not
authorize attendance. Flask/database remain authoritative for identity,
enrollment, session state, replay prevention, duplicate prevention and writes.

## Suggested backend call flow

1. Flask verifies Firebase ID token and resolves the user server-side.
2. Flask checks institution membership, role, enrollment, session status,
   expiry and rate limits.
3. Flask constructs the agreed canonical message and invokes
   `att_verify_hmac_sha256` through `ctypes`.
4. Flask/database atomically checks nonce use and duplicate attendance,
   then records attendance in a transaction.
5. Flask returns a safe result to the client.

The exact order and transaction design must be agreed with the backend and
database owners; this is an integration outline, not a completed endpoint.

## ABI summary

| Function | Purpose |
|---|---|
| `att_generate_random(out, out_len)` | CSPRNG bytes |
| `att_generate_code(out, out_len)` | Six ASCII digits plus NUL |
| `att_generate_nonce(out, out_len)` | Random nonce bytes |
| `att_hmac_sha256(key, key_len, data, data_len, out, out_len, written)` | HMAC-SHA-256 |
| `att_verify_hmac_sha256(key, key_len, data, data_len, expected, expected_len)` | Constant-time verification |
| `att_status_string(status)` | Static status description |
| `att_version()` | ABI version |

## Status reporting

A local C smoke-test pass proves only the tested C functions build and pass
those tests in that environment. It does not prove Flask integration,
database replay protection, production key management or full-system security.
