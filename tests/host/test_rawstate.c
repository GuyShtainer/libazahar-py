/* test_rawstate.c: the in-memory state header (laz-1104): round trip, every refusal, no ABI in the bytes. */
#include <stdint.h>
#include <string.h>

#include "azh_pure.h"
#include "test_main.h"

#define SHA_A "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"

static void sample(azh_raw_hdr *h, uint64_t payload)
{
    memset(h, 0, sizeof *h);
    h->k = 3;
    h->frame_total = 6003;
    h->vblanks_total = 6010;
    h->payload = payload;
    (void)strcpy(h->app_sha256, SHA_A);
}

/* a buffer of header + payload bytes */
static size_t make(uint8_t *buf, size_t payload)
{
    azh_raw_hdr h;

    sample(&h, payload);
    memset(buf, 0, AZH_RAW_HDR_BYTES + payload);
    check(azh__raw_encode(&h, buf, AZH_RAW_HDR_BYTES) == AZH_OK, "encode a good header");
    memset(buf + AZH_RAW_HDR_BYTES, 0x5a, payload);
    return AZH_RAW_HDR_BYTES + payload;
}

static void test_roundtrip(void)
{
    uint8_t buf[AZH_RAW_HDR_BYTES + 64];
    azh_raw_hdr back;
    size_t n = make(buf, 64u);

    check(azh__raw_decode(buf, n, &back) == AZH_OK, "decode a good buffer");
    check(back.k == 3 && back.frame_total == 6003 && back.vblanks_total == 6010 && back.payload == 64u &&
          strcmp(back.app_sha256, SHA_A) == 0, "the decoded fields equal the encoded ones (counters included)");
    check(memcmp(buf, "AZRS", 4) == 0 && buf[4] == AZH_RAW_STATE_VERSION && buf[5] == 0, "magic and version bytes");
}

static void test_refusals(void)
{
    uint8_t buf[AZH_RAW_HDR_BYTES + 64], hdr[AZH_RAW_HDR_BYTES];
    azh_raw_hdr h, back;
    size_t n = make(buf, 64u);

    check(azh__raw_decode(buf, n - 1u, &back) == AZH_E_SAVESTATE, "a buffer cut by one byte is refused");
    check(azh__raw_decode(buf, AZH_RAW_HDR_BYTES, &back) == AZH_E_SAVESTATE, "a header with no payload is refused");
    check(azh__raw_decode(buf, 10u, &back) == AZH_E_SAVESTATE, "a 10 byte buffer is refused, not read past");
    check(azh__raw_decode(buf, 0u, &back) == AZH_E_SAVESTATE, "an empty buffer is refused");
    check(azh__raw_decode(NULL, n, &back) == AZH_E_SAVESTATE, "a NULL buffer is refused");
    buf[0] = 'X';
    check(azh__raw_decode(buf, n, &back) == AZH_E_SAVESTATE, "a wrong magic is refused");
    n = make(buf, 64u);
    buf[4] = 2;
    check(azh__raw_decode(buf, n, &back) == AZH_E_SAVESTATE, "version 2 is refused");
    n = make(buf, 64u);
    buf[32] = 'G';
    check(azh__raw_decode(buf, n, &back) == AZH_E_SAVESTATE, "a bad sha is refused");
    n = make(buf, 64u);
    buf[96] = 63;
    check(azh__raw_decode(buf, n, &back) == AZH_E_SAVESTATE, "a payload length that is not the rest is refused");
    n = make(buf, 64u);
    buf[103] = 0x7f;
    check(azh__raw_decode(buf, n, &back) == AZH_E_SAVESTATE, "a huge payload length is refused");
    n = make(buf, 64u);
    buf[8 + 3] = 0x80;
    check(azh__raw_decode(buf, n, &back) == AZH_E_SAVESTATE, "a k above int32 is refused");
    sample(&h, 64u);
    h.k = -1;
    check(azh__raw_encode(&h, hdr, sizeof hdr) == AZH_E_ARG, "encode refuses a negative k");
    sample(&h, 64u);
    check(azh__raw_encode(&h, hdr, sizeof hdr - 1u) == AZH_E_ARG, "encode refuses a short output");
    h.app_sha256[0] = 'Z';
    check(azh__raw_encode(&h, hdr, sizeof hdr) == AZH_E_ARG, "encode refuses a bad sha");
}

/* the header must not depend on the host's ABI number: the same fields give the same bytes whatever it is */
static void test_no_abi(void)
{
    uint8_t buf[AZH_RAW_HDR_BYTES + 64];
    azh_raw_hdr h, back;
    size_t n = make(buf, 64u);
    uint32_t abi = (uint32_t)AZH_ABI_VERSION;
    unsigned i;
    int found = 0;

    for (i = 0; i + 4u <= AZH_RAW_HDR_BYTES; i += 4u) {
        uint32_t w = (uint32_t)buf[i] | ((uint32_t)buf[i + 1u] << 8) | ((uint32_t)buf[i + 2u] << 16) |
                     ((uint32_t)buf[i + 3u] << 24);
        if (i != 4u && i != 8u && w == abi) {
            found = 1;
        }
    }
    check(found == 0, "no header word holds the ABI number %u", abi);
    check(buf[4] == AZH_RAW_STATE_VERSION, "word 1 is the raw version, not the ABI");
    check(azh__raw_decode(buf, n, &back) == AZH_OK, "an old buffer decodes whatever AZH_ABI_VERSION is (%u)", abi);
    sample(&h, 64u);
    check(h.k == back.k, "k survives");
}

static void test_app(void)
{
    azh_raw_hdr h;
    char other[65];

    sample(&h, 64u);
    check(azh__raw_app_ok(&h, SHA_A) == AZH_OK, "the same app is accepted");
    (void)strcpy(other, SHA_A);
    other[63] = 'e';
    check(azh__raw_app_ok(&h, other) == AZH_E_SAVESTATE, "another app (one digit differs) is refused");
    check(azh__raw_app_ok(&h, NULL) == AZH_E_SAVESTATE, "no app hash is refused");
    check(azh__raw_app_ok(&h, "") == AZH_E_SAVESTATE, "an empty app hash is refused");
}

void test_rawstate(void)
{
    test_roundtrip();
    test_refusals();
    test_no_abi();
    test_app();
}
