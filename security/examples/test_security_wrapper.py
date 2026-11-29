
from python.security_engine import (
    generate_code,
    generate_nonce,
    create_hmac,
    verify_hmac,
    engine_version,
)

print("Security engine:", engine_version())

# Test code generation
code = generate_code()
assert len(code) == 6 and code.isdigit()
print("Attendance code generation: PASSED")

# Test nonce generation
nonce = generate_nonce()
assert len(nonce) == 32
print("Nonce generation: PASSED")

# Test HMAC generation
key = b"ZeroTrust-Demo-Key"
message = b"ZeroTrust integration test"

mac = create_hmac(key, message)
assert len(mac) == 32
print("HMAC generation: PASSED")

# Test valid HMAC
assert verify_hmac(key, message, mac)
print("Valid HMAC verification: PASSED")

# Test invalid HMAC
modified_mac = bytes([mac[0] ^ 1]) + mac[1:]
assert not verify_hmac(key, message, modified_mac)
print("Invalid HMAC rejection: PASSED")

print("\nAll reusable wrapper tests passed.")
