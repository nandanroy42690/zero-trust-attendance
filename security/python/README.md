
# ZeroTrust Python Security Engine

Python interface for the C/OpenSSL attendance security engine.

## Requirements

- Python 3.10 or newer
- Compiled C security library
- OpenSSL runtime libraries

## Available functions

```python
from python.security_engine import (
    generate_code,
    generate_nonce,
    create_hmac,
    verify_hmac,
    engine_version,
)
```

### Generate attendance code

```python
code = generate_code()
```

Returns a six-character numeric string.

### Generate nonce

```python
nonce = generate_nonce()
```

Returns 32 cryptographically secure random bytes by default.

### Generate HMAC

```python
mac = create_hmac(key, message)
```

Returns a 32-byte HMAC-SHA-256.

### Verify HMAC

```python
is_valid = verify_hmac(key, message, mac)
```

Returns `True` for a valid MAC and `False` for a MAC mismatch.

### Get engine version

```python
version = engine_version()
```

## Important security notes

- Never hardcode production HMAC keys.
- Never commit secrets to GitHub.
- HMAC message serialization must be agreed with the backend developer.
- Nonce freshness and replay prevention must be implemented by the backend and database.
- Code expiry and attendance authorization are backend responsibilities.
- This package provides cryptographic primitives, not complete attendance authorization.
