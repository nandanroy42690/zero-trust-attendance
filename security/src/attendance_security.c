#include "attendance_security.h"

#include <limits.h>
#include <string.h>
#include <openssl/crypto.h>
#include <openssl/evp.h>
#include <openssl/hmac.h>
#include <openssl/rand.h>

#define ATT_MAX_RANDOM_REQUEST (1024U * 1024U)

static int valid_bytes(const void *p, size_t n) {
    return n == 0 || p != NULL;
}

int att_generate_random(uint8_t *out, size_t out_len) {
    if (out == NULL || out_len == 0 || out_len > ATT_MAX_RANDOM_REQUEST)
        return ATT_ERR_INVALID_ARGUMENT;

    /* RAND_bytes accepts an int length. Chunking keeps conversion safe. */
    size_t offset = 0;
    while (offset < out_len) {
        size_t remaining = out_len - offset;
        int chunk = (remaining > (size_t)INT_MAX) ? INT_MAX : (int)remaining;
        if (RAND_bytes(out + offset, chunk) != 1) {
            OPENSSL_cleanse(out, out_len);
            return ATT_ERR_RANDOM_FAILURE;
        }
        offset += (size_t)chunk;
    }
    return ATT_OK;
}

int att_generate_nonce(uint8_t *out, size_t out_len) {
    return att_generate_random(out, out_len);
}

int att_generate_code(char *out, size_t out_len) {
    if (out == NULL) return ATT_ERR_INVALID_ARGUMENT;
    if (out_len < ATTENDANCE_CODE_LEN + 1) return ATT_ERR_BUFFER_TOO_SMALL;

    /* 252 is the largest multiple of 10 below 256. Reject 252..255. */
    size_t produced = 0;
    while (produced < ATTENDANCE_CODE_LEN) {
        uint8_t random_byte = 0;
        int status = att_generate_random(&random_byte, 1);
        if (status != ATT_OK) {
            OPENSSL_cleanse(out, out_len);
            return status;
        }
        if (random_byte >= 250) continue;
        out[produced++] = (char)('0' + (random_byte % 10));
    }
    out[ATTENDANCE_CODE_LEN] = '\0';
    return ATT_OK;
}

int att_hmac_sha256(const uint8_t *key, size_t key_len,
                    const uint8_t *data, size_t data_len,
                    uint8_t *out, size_t out_len, size_t *out_written) {
    if (!valid_bytes(key, key_len) || key_len == 0 ||
        !valid_bytes(data, data_len) || data_len == 0 || out == NULL)
        return ATT_ERR_INVALID_ARGUMENT;
    if (out_len < ATTENDANCE_SHA256_LEN) return ATT_ERR_BUFFER_TOO_SMALL;
    if (key_len > (size_t)INT_MAX) return ATT_ERR_INVALID_ARGUMENT;

    unsigned int produced = 0;
    unsigned char *result = HMAC(EVP_sha256(), key, (int)key_len,
                                 data, data_len, out, &produced);
    if (result == NULL || produced != ATTENDANCE_SHA256_LEN) {
        OPENSSL_cleanse(out, out_len);
        return ATT_ERR_CRYPTO_FAILURE;
    }
    if (out_written != NULL) *out_written = (size_t)produced;
    return ATT_OK;
}

int att_verify_hmac_sha256(const uint8_t *key, size_t key_len,
                           const uint8_t *data, size_t data_len,
                           const uint8_t *expected_mac, size_t expected_len) {
    if (!valid_bytes(expected_mac, expected_len) ||
        expected_mac == NULL || expected_len != ATTENDANCE_SHA256_LEN)
        return ATT_ERR_INVALID_ARGUMENT;

    uint8_t calculated[ATTENDANCE_SHA256_LEN];
    int status = att_hmac_sha256(key, key_len, data, data_len,
                                 calculated, sizeof(calculated), NULL);
    if (status != ATT_OK) {
        OPENSSL_cleanse(calculated, sizeof(calculated));
        return status;
    }
    int equal = CRYPTO_memcmp(calculated, expected_mac, sizeof(calculated)) == 0;
    OPENSSL_cleanse(calculated, sizeof(calculated));
    return equal ? ATT_OK : ATT_ERR_MAC_MISMATCH;
}

const char *att_status_string(int status) {
    switch (status) {
        case ATT_OK: return "success";
        case ATT_ERR_INVALID_ARGUMENT: return "invalid argument";
        case ATT_ERR_BUFFER_TOO_SMALL: return "buffer too small";
        case ATT_ERR_RANDOM_FAILURE: return "secure random generation failed";
        case ATT_ERR_CRYPTO_FAILURE: return "cryptographic operation failed";
        case ATT_ERR_MAC_MISMATCH: return "MAC mismatch";
        default: return "unknown status";
    }
}

const char *att_version(void) {
    return "1.0.0";
}
