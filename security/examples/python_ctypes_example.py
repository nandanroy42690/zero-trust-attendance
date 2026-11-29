
"""Windows/Linux ctypes integration test for ZeroTrust C security."""

import ctypes
import os
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
BUILD_DIR = PROJECT_DIR / "build"

if os.name == "nt":
    LIB_PATH = BUILD_DIR / "attendance_security.dll"
    DLL_DIR = Path(r"C:\msys64\ucrt64\bin")
    dll_directory_handle = os.add_dll_directory(str(DLL_DIR))
else:
    LIB_PATH = BUILD_DIR / "libattendance.so"
    dll_directory_handle = None

if not LIB_PATH.exists():
    raise FileNotFoundError(LIB_PATH)

lib = ctypes.CDLL(str(LIB_PATH))

# Function signatures
lib.att_generate_code.argtypes = [
    ctypes.POINTER(ctypes.c_char), ctypes.c_size_t
]
lib.att_generate_code.restype = ctypes.c_int

lib.att_generate_nonce.argtypes = [
    ctypes.POINTER(ctypes.c_uint8), ctypes.c_size_t
]
lib.att_generate_nonce.restype = ctypes.c_int

lib.att_hmac_sha256.argtypes = [
    ctypes.POINTER(ctypes.c_uint8), ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_uint8), ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_uint8), ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_size_t)
]
lib.att_hmac_sha256.restype = ctypes.c_int

lib.att_verify_hmac_sha256.argtypes = [
    ctypes.POINTER(ctypes.c_uint8), ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_uint8), ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_uint8), ctypes.c_size_t
]
lib.att_verify_hmac_sha256.restype = ctypes.c_int

lib.att_status_string.argtypes = [ctypes.c_int]
lib.att_status_string.restype = ctypes.c_char_p


def check_status(status):
    if status != 0:
        message = lib.att_status_string(status)
        raise RuntimeError(message.decode("utf-8"))


# 1. Generate attendance code
code = ctypes.create_string_buffer(7)
check_status(lib.att_generate_code(code, len(code)))

# 2. Generate nonce
nonce = (ctypes.c_uint8 * 32)()
check_status(lib.att_generate_nonce(nonce, len(nonce)))

# 3. Prepare HMAC test data
key_bytes = b"ZeroTrust-Demo-Key-Only"
message_bytes = b"ZeroTrust attendance HMAC test"

key = (ctypes.c_uint8 * len(key_bytes)).from_buffer_copy(key_bytes)
message = (ctypes.c_uint8 * len(message_bytes)).from_buffer_copy(message_bytes)

mac = (ctypes.c_uint8 * 32)()
written = ctypes.c_size_t(0)

# 4. Generate HMAC
check_status(
    lib.att_hmac_sha256(
        key, len(key_bytes),
        message, len(message_bytes),
        mac, len(mac),
        ctypes.byref(written)
    )
)

assert written.value == 32, "Incorrect HMAC length"

# 5. Verify correct HMAC
verify_status = lib.att_verify_hmac_sha256(
    key, len(key_bytes),
    message, len(message_bytes),
    mac, len(mac)
)
check_status(verify_status)

# 6. Verify altered HMAC is rejected
bad_mac = (ctypes.c_uint8 * 32).from_buffer_copy(bytes(mac))
bad_mac[0] ^= 1

bad_status = lib.att_verify_hmac_sha256(
    key, len(key_bytes),
    message, len(message_bytes),
    bad_mac, len(bad_mac)
)

if bad_status != 5:
    raise RuntimeError(
        f"Expected ATT_ERR_MAC_MISMATCH (5), got {bad_status}"
    )

print("C security engine loaded successfully.")
print("Attendance code generation: PASSED")
print("Nonce generation: PASSED")
print("HMAC-SHA-256 generation: PASSED")
print("Valid HMAC verification: PASSED")
print("Invalid HMAC rejection: PASSED")
print("All Python/C integration tests passed.")
