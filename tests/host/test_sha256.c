/* test_sha256.c: host/plat/sha256.c against the standard's own answers, split updates against one call, and (on
 * macOS) against CommonCrypto. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef __APPLE__
#include <CommonCrypto/CommonDigest.h>
#endif

#include "plat/sha256.h"
#include "test_main.h"

static void hex_of(const unsigned char *d, char *hex)
{
    int i;

    for (i = 0; i < AZH_SHA256_DIGEST_LENGTH; i++) {
        (void)snprintf(hex + 2 * i, 3, "%02x", d[i]);
    }
}

static void one(const void *data, size_t n, char *hex)
{
    azh_sha256_ctx c;
    unsigned char d[AZH_SHA256_DIGEST_LENGTH];

    check(azh_sha256_init(&c) == 1, "sha256 init returns 1");
    check(azh_sha256_update(&c, data, n) == 1, "sha256 update returns 1");
    check(azh_sha256_final(d, &c) == 1, "sha256 final returns 1");
    hex_of(d, hex);
}

static void pieces(const unsigned char *data, size_t n, size_t step, char *hex)
{
    azh_sha256_ctx c;
    unsigned char d[AZH_SHA256_DIGEST_LENGTH];
    size_t off;

    (void)azh_sha256_init(&c);
    for (off = 0; off < n; off += step) {
        size_t t = n - off < step ? n - off : step;

        (void)azh_sha256_update(&c, data + off, t);
    }
    (void)azh_sha256_final(d, &c);
    hex_of(d, hex);
}

void test_sha256(void)
{
    char hex[65];
    char ref[65];
    const char *two = "abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq";
    unsigned char *big;
    unsigned char buf[300];
    size_t i;
    static const size_t steps[] = {1, 63, 64, 65};

    one("", 0, hex);
    check(strcmp(hex, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855") == 0, "sha256 empty: %s", hex);
    one("abc", 3, hex);
    check(strcmp(hex, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad") == 0, "sha256 abc: %s", hex);
    one(two, strlen(two), hex);
    check(strlen(two) == 56u, "the 56-byte example is 56 bytes");
    check(strcmp(hex, "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1") == 0, "sha256 56 bytes: %s", hex);

    big = malloc(1000000);
    check(big != NULL, "one million bytes allocated");
    if (big != NULL) {
        memset(big, 'a', 1000000);
        one(big, 1000000, hex);
        check(strcmp(hex, "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0") == 0,
              "sha256 million a: %s", hex);
        pieces(big, 1000000, 64, ref);
        check(strcmp(hex, ref) == 0, "million a in 64-byte pieces equals one call");
        free(big);
    }

    for (i = 0; i < sizeof buf; i++) {
        buf[i] = (unsigned char)(i * 7u + 3u);
    }
    one(buf, sizeof buf, ref);
    for (i = 0; i < sizeof steps / sizeof steps[0]; i++) {
        pieces(buf, sizeof buf, steps[i], hex);
        check(strcmp(hex, ref) == 0, "300 bytes in pieces of %zu equal one call", steps[i]);
    }
#ifdef __APPLE__
    {
        unsigned char d[CC_SHA256_DIGEST_LENGTH];
        size_t n;

        for (n = 0; n <= sizeof buf; n++) {         /* every length across the padding edges */
            (void)CC_SHA256(buf, (CC_LONG)n, d);
            hex_of(d, ref);
            one(buf, n, hex);
            check(strcmp(hex, ref) == 0, "sha256 of %zu bytes equals CommonCrypto", n);
        }
    }
#endif
}
