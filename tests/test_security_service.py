
from app.services.security_service import (
    get_engine_version,
    create_attendance_code,
    create_session_nonce,
    sign_session_data,
    verify_session_signature,
)


def test_security_engine_version():
    assert get_engine_version() == "1.0.0"


def test_attendance_code_generation():
    code = create_attendance_code()

    assert isinstance(code, str)
    assert len(code) == 6
    assert code.isdigit()


def test_nonce_generation():
    nonce = create_session_nonce()

    assert isinstance(nonce, bytes)
    assert len(nonce) == 32


def test_hmac_generation():
    key = b"test-secret-key-for-unit-testing"
    data = b"attendance-session-test"

    signature = sign_session_data(key, data)

    assert isinstance(signature, bytes)
    assert len(signature) == 32


def test_valid_hmac_verification():
    key = b"test-secret-key-for-unit-testing"
    data = b"attendance-session-test"

    signature = sign_session_data(key, data)

    assert verify_session_signature(key, data, signature) is True


def test_invalid_hmac_rejection():
    key = b"test-secret-key-for-unit-testing"
    data = b"attendance-session-test"

    signature = sign_session_data(key, data)

    tampered_data = b"modified-attendance-session"

    assert verify_session_signature(
        key,
        tampered_data,
        signature
    ) is False
