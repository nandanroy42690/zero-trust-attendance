#include "attendance_security.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(void) {
    char code[ATTENDANCE_CODE_LEN + 1];
    assert(att_generate_code(code, sizeof(code)) == ATT_OK);
    assert(strlen(code) == ATTENDANCE_CODE_LEN);
    for (size_t i = 0; i < ATTENDANCE_CODE_LEN; ++i)
        assert(code[i] >= '0' && code[i] <= '9');
    assert(att_generate_code(code, 3) == ATT_ERR_BUFFER_TOO_SMALL);

    uint8_t nonce1[ATTENDANCE_DEFAULT_NONCE_LEN], nonce2[ATTENDANCE_DEFAULT_NONCE_LEN];
    assert(att_generate_nonce(nonce1, sizeof(nonce1)) == ATT_OK);
    assert(att_generate_nonce(nonce2, sizeof(nonce2)) == ATT_OK);
    /* Random collisions are possible in theory; this is only a smoke check. */
    assert(memcmp(nonce1, nonce2, sizeof(nonce1)) != 0);

    const uint8_t key[] = "development-test-key";
    const uint8_t message[] = "attendance-session|example";
    uint8_t mac[ATTENDANCE_SHA256_LEN];
    size_t written = 0;
    assert(att_hmac_sha256(key, sizeof(key)-1, message, sizeof(message)-1,
                           mac, sizeof(mac), &written) == ATT_OK);
    assert(written == ATTENDANCE_SHA256_LEN);
    assert(att_verify_hmac_sha256(key, sizeof(key)-1, message, sizeof(message)-1,
                                  mac, sizeof(mac)) == ATT_OK);
    mac[0] ^= 0x01;
    assert(att_verify_hmac_sha256(key, sizeof(key)-1, message, sizeof(message)-1,
                                  mac, sizeof(mac)) == ATT_ERR_MAC_MISMATCH);
    assert(att_verify_hmac_sha256(key, sizeof(key)-1, message, sizeof(message)-1,
                                  mac, 8) == ATT_ERR_INVALID_ARGUMENT);
    assert(strcmp(att_version(), "1.0.0") == 0);
    puts("All C security smoke tests passed.");
    return 0;
}
