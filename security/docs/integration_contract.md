# C ↔ Flask ↔ Database Integration Contract (to approve)

Do not finalize the attendance HMAC protocol until Member 2 (backend),
Member 3 (database) and Member 4 (C) approve this contract.

## Stable C ABI (provided by Member 4)

- `att_generate_code(char *out, size_t out_len)`
- `att_generate_nonce(uint8_t *out, size_t out_len)`
- `att_hmac_sha256(key, key_len, data, data_len, out, out_len, written)`
- `att_verify_hmac_sha256(key, key_len, data, data_len, expected, expected_len)`

HMAC is SHA-256 and produces 32 bytes. MAC verification uses a constant-time
comparison. C does not parse JSON, query PostgreSQL or authorize users.

## Decisions for joint approval

| Decision | Owner(s) | Agreed value |
|---|---|---|
| Canonical authenticated fields and exact byte encoding | Backend + C | PENDING |
| HMAC key generation, storage, access and rotation | Backend + C | PENDING |
| Stored verifier representation / DB columns | Backend + DB + C | PENDING |
| Nonce size, issuance, expiry and single-use policy | Backend + DB + C | PENDING |
| Atomic nonce-consumption + attendance insert strategy | Backend + DB | PENDING |
| Code/session binding and expiry representation | Backend + C + DB | PENDING |
| Deployment OS/architecture and OpenSSL version | Backend + C | PENDING |

## Non-negotiable boundaries

- Flask verifies Firebase identity and performs authorization.
- PostgreSQL/backend own nonce-use tracking, duplicate prevention and
  attendance persistence.
- The client never receives the HMAC secret.
- Do not treat a successful HMAC check as proof of enrollment or permission.
- Do not merge protocol-specific code until the pending decisions are approved.
