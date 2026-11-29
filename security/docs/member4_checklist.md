# Member 4 work and coordination checklist

## C security deliverables
- [x] C source and public header
- [x] OpenSSL CSPRNG wrapper
- [x] Unbiased six-digit code generator
- [x] Nonce generator
- [x] HMAC-SHA-256 generation and verification
- [x] Constant-time MAC comparison
- [x] Input/output length checks and status codes
- [x] Makefile and Linux shared-library target
- [x] Python ctypes example
- [x] C smoke tests
- [x] Security assumptions and integration contract

## Team coordination
- [ ] Confirm Linux backend deployment OS/architecture with Member 2
- [ ] Agree HMAC canonical message with Member 2
- [ ] Agree secret/key lifecycle with Member 2
- [ ] Agree verifier storage with Members 2 and 3
- [ ] Agree nonce freshness and atomic single-use handling with Members 2 and 3
- [ ] Integrate into backend-owned ctypes wrapper
- [ ] Run Python/backend integration tests with Member 5
- [ ] Review PRs and record blockers/milestones

## Suggested milestones
1. Foundation/build and C API review
2. Code and nonce generation tests
3. HMAC primitive and ABI review
4. Backend ctypes integration after protocol approval
5. Joint integration and security review

Never mark a box complete unless the corresponding work was actually done.
