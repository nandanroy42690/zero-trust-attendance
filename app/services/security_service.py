
from security.python.security_engine import (
    engine_version,
    generate_code,
    generate_nonce,
    create_hmac,
    verify_hmac,
)


def get_engine_version() -> str:
    return engine_version()


def create_attendance_code() -> str:
    """Generate a cryptographically secure six-digit code."""
    return generate_code()


def create_session_nonce(length: int = 32) -> bytes:
    """Generate cryptographically secure random nonce bytes."""
    return generate_nonce(length)


def sign_session_data(key: bytes, data: bytes) -> bytes:
    """Generate an HMAC-SHA-256 signature."""
    return create_hmac(key, data)


def verify_session_signature(
    key: bytes,
    data: bytes,
    signature: bytes
) -> bool:
    """Verify an HMAC-SHA-256 signature."""
    return verify_hmac(key, data, signature)
