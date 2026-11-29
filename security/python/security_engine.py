
"""Reusable Python interface for the ZeroTrust C/OpenSSL security engine."""

import ctypes
import os
from pathlib import Path


# Locate the compiled library
PROJECT_DIR = Path(__file__).resolve().parents[1]
BUILD_DIR = PROJECT_DIR / "build"

if os.name == "nt":
    LIB_PATH = BUILD_DIR / "attendance_security.dll"
    DLL_DIR = Path(r"C:\msys64\ucrt64\bin")

    if not DLL_DIR.exists():
        raise RuntimeError(f"MSYS2 runtime directory not found: {DLL_DIR}")

    # Keep this handle alive so dependent DLLs remain discoverable.
    _dll_directory_handle = os.add_dll_directory(str(DLL_DIR))

elif os.name == "posix":
    LIB_PATH = BUILD_DIR / "libattendance.so"
    _dll_directory_handle = None

else:
    raise RuntimeError(f"Unsupported operating system: {os.name}")


if not LIB_PATH.exists():
    raise FileNotFoundError(f"Security library not found: {LIB_PATH}")


_lib = ctypes.CDLL(str(LIB_PATH))


# Status codes from attendance_security.h
ATT_OK = 0
ATT_ERR_MAC_MISMATCH = 5

SHA256_LENGTH = 32
DEFAULT_NONCE_LENGTH = 32
ATTENDANCE_CODE_LENGTH = 6


# Configure C function signatures
_lib.att_generate_code.argtypes = [
    ctypes.POINTER(ctypes.c_char),
    ctypes.c_size_t,
]
_lib.att_generate_code.restype = ctypes.c_int

_lib.att_generate_nonce.argtypes = [
    ctypes.POINTER(ctypes.c_uint8),
    ctypes.c_size_t,
]
_lib.att_generate_nonce.restype = ctypes.c_int

_lib.att_hmac_sha256.argtypes = [
    ctypes.POINTER(ctypes.c_uint8),
    ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_uint8),
    ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_uint8),
    ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_size_t),
]
_lib.att_hmac_sha256.restype = ctypes.c_int

_lib.att_verify_hmac_sha256.argtypes = [
    ctypes.POINTER(ctypes.c_uint8),
    ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_uint8),
    ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_uint8),
    ctypes.c_size_t,
]
_lib.att_verify_hmac_sha256.restype = ctypes.c_int

_lib.att_status_string.argtypes = [ctypes.c_int]
_lib.att_status_string.restype = ctypes.c_char_p

_lib.att_version.argtypes = []
_lib.att_version.restype = ctypes.c_char_p


def _check_status(status: int) -> None:
    """Raise an exception when a C operation fails."""
    if status != ATT_OK:
        message = _lib.att_status_string(status)
        description = message.decode("utf-8") if message else "Unknown error"
        raise RuntimeError(f"C security engine error {status}: {description}")


def _byte_array(data: bytes):
    """Convert non-empty bytes into a ctypes uint8 array."""
    if not isinstance(data, bytes) or not data:
        raise ValueError("Input must be non-empty bytes.")

    return (ctypes.c_uint8 * len(data)).from_buffer_copy(data)


def generate_code() -> str:
    """Generate a cryptographically secure six-digit attendance code."""
    buffer = ctypes.create_string_buffer(ATTENDANCE_CODE_LENGTH + 1)

    status = _lib.att_generate_code(buffer, len(buffer))
    _check_status(status)

    return buffer.value.decode("ascii")


def generate_nonce(length: int = DEFAULT_NONCE_LENGTH) -> bytes:
    """Generate cryptographically secure random nonce bytes."""
    if not isinstance(length, int) or isinstance(length, bool) or length <= 0:
        raise ValueError("Nonce length must be a positive integer.")

    buffer = (ctypes.c_uint8 * length)()

    status = _lib.att_generate_nonce(buffer, length)
    _check_status(status)

    return bytes(buffer)


def create_hmac(key: bytes, data: bytes) -> bytes:
    """Generate a 32-byte HMAC-SHA-256."""
    key_array = _byte_array(key)
    data_array = _byte_array(data)

    output = (ctypes.c_uint8 * SHA256_LENGTH)()
    written = ctypes.c_size_t(0)

    status = _lib.att_hmac_sha256(
        key_array,
        len(key),
        data_array,
        len(data),
        output,
        len(output),
        ctypes.byref(written),
    )
    _check_status(status)

    if written.value != SHA256_LENGTH:
        raise RuntimeError("Unexpected HMAC output length.")

    return bytes(output)


def verify_hmac(key: bytes, data: bytes, expected_mac: bytes) -> bool:
    """Verify an HMAC. Return False only when the MAC does not match."""
    key_array = _byte_array(key)
    data_array = _byte_array(data)
    mac_array = _byte_array(expected_mac)

    if len(expected_mac) != SHA256_LENGTH:
        raise ValueError("Expected MAC must be exactly 32 bytes.")

    status = _lib.att_verify_hmac_sha256(
        key_array,
        len(key),
        data_array,
        len(data),
        mac_array,
        len(expected_mac),
    )

    if status == ATT_ERR_MAC_MISMATCH:
        return False

    _check_status(status)
    return True


def engine_version() -> str:
    """Return the C security engine version."""
    version = _lib.att_version()
    return version.decode("utf-8") if version else "Unknown"
