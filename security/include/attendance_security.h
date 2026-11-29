#ifndef ATTENDANCE_SECURITY_H
#define ATTENDANCE_SECURITY_H

#include <stddef.h>
#include <stdint.h>

#if defined(_WIN32)
  #if defined(ATTENDANCE_BUILD)
    #define ATT_API __declspec(dllexport)
  #else
    #define ATT_API __declspec(dllimport)
  #endif
#else
  #define ATT_API __attribute__((visibility("default")))
#endif

#ifdef __cplusplus
extern "C" {
#endif

#define ATTENDANCE_SHA256_LEN 32
#define ATTENDANCE_CODE_LEN 6
#define ATTENDANCE_DEFAULT_NONCE_LEN 32

typedef enum {
    ATT_OK = 0,
    ATT_ERR_INVALID_ARGUMENT = 1,
    ATT_ERR_BUFFER_TOO_SMALL = 2,
    ATT_ERR_RANDOM_FAILURE = 3,
    ATT_ERR_CRYPTO_FAILURE = 4,
    ATT_ERR_MAC_MISMATCH = 5
} att_status;

/* out must have at least ATTENDANCE_CODE_LEN + 1 bytes. Produces six digits
 * plus NUL. Uses rejection sampling to avoid modulo bias. */
ATT_API int att_generate_code(char *out, size_t out_len);

/* Fills exactly out_len bytes with OpenSSL CSPRNG output. */
ATT_API int att_generate_random(uint8_t *out, size_t out_len);

/* Fills exactly out_len bytes with a fresh random nonce. The caller chooses
 * nonce length; 32 bytes is the project default. */
ATT_API int att_generate_nonce(uint8_t *out, size_t out_len);

/* HMAC-SHA-256. key/data are byte strings and may contain NUL bytes.
 * out must be at least 32 bytes. out_written is optional. */
ATT_API int att_hmac_sha256(
    const uint8_t *key, size_t key_len,
    const uint8_t *data, size_t data_len,
    uint8_t *out, size_t out_len,
    size_t *out_written);

/* Verifies an expected 32-byte MAC against a supplied 32-byte MAC using
 * OpenSSL constant-time comparison. */
ATT_API int att_verify_hmac_sha256(
    const uint8_t *key, size_t key_len,
    const uint8_t *data, size_t data_len,
    const uint8_t *expected_mac, size_t expected_len);

ATT_API const char *att_status_string(int status);
ATT_API const char *att_version(void);

#ifdef __cplusplus
}
#endif
#endif
