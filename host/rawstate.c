/* rawstate.c (pure): the header of an in-memory state (laz-1104; layout in azh_pure.h). Strict on decode: nothing
 * is trusted until the whole header and the length are checked, so a cut or foreign buffer is a clean refusal. */
#include <assert.h>
#include <string.h>

#include "azh_pure.h"

#define OFF_VERSION 4u
#define OFF_K 8u
#define OFF_FRAME 16u
#define OFF_VBLANKS 24u
#define OFF_SHA 32u
#define OFF_LEN 96u
#define SHA_HEX 64u

static const uint8_t magic[4] = { 'A', 'Z', 'R', 'S' };

static void put32(uint8_t *p, uint32_t v)
{
    unsigned i;

    assert(p != NULL);
    for (i = 0; i < 4u; i++) {
        p[i] = (uint8_t)(v >> (8u * i));
    }
}

static void put64(uint8_t *p, uint64_t v)
{
    unsigned i;

    assert(p != NULL);
    for (i = 0; i < 8u; i++) {
        p[i] = (uint8_t)(v >> (8u * i));
    }
}

static uint32_t get32(const uint8_t *p)
{
    uint32_t v = 0u;
    unsigned i;

    assert(p != NULL);
    for (i = 0; i < 4u; i++) {
        v |= (uint32_t)p[i] << (8u * i);
    }
    return v;
}

static uint64_t get64(const uint8_t *p)
{
    uint64_t v = 0u;
    unsigned i;

    assert(p != NULL);
    for (i = 0; i < 8u; i++) {
        v |= (uint64_t)p[i] << (8u * i);
    }
    return v;
}

/* exactly 64 lowercase hex digits (and a NUL after them) */
static int sha_ok(const char *s)
{
    unsigned i;

    assert(s != NULL);
    for (i = 0; i < SHA_HEX; i++) {
        if (!((s[i] >= '0' && s[i] <= '9') || (s[i] >= 'a' && s[i] <= 'f'))) {
            return 0;
        }
    }
    return 1;
}

int azh__raw_encode(const azh_raw_hdr *h, uint8_t *out, size_t cap)
{
    assert(h != NULL && out != NULL);
    if (cap < AZH_RAW_HDR_BYTES || h->k < 0 || h->frame_total < 0 || h->vblanks_total < 0 || !sha_ok(h->app_sha256)) {
        return AZH_E_ARG;
    }
    memcpy(out, magic, sizeof magic);
    put32(out + OFF_VERSION, (uint32_t)AZH_RAW_STATE_VERSION);
    put32(out + OFF_K, (uint32_t)h->k);
    put32(out + OFF_K + 4u, 0u);
    put64(out + OFF_FRAME, (uint64_t)h->frame_total);
    put64(out + OFF_VBLANKS, (uint64_t)h->vblanks_total);
    memcpy(out + OFF_SHA, h->app_sha256, SHA_HEX);
    put64(out + OFF_LEN, h->payload);
    return AZH_OK;
}

int azh__raw_decode(const uint8_t *buf, size_t n, azh_raw_hdr *h)
{
    uint64_t frame, vblanks;
    uint32_t k;

    assert(h != NULL);
    memset(h, 0, sizeof *h);
    if (buf == NULL || n <= AZH_RAW_HDR_BYTES || memcmp(buf, magic, sizeof magic) != 0 ||
        get32(buf + OFF_VERSION) != (uint32_t)AZH_RAW_STATE_VERSION) {
        return AZH_E_SAVESTATE;
    }
    k = get32(buf + OFF_K);
    frame = get64(buf + OFF_FRAME);
    vblanks = get64(buf + OFF_VBLANKS);
    memcpy(h->app_sha256, buf + OFF_SHA, SHA_HEX);
    h->app_sha256[SHA_HEX] = '\0';
    h->payload = get64(buf + OFF_LEN);
    if (k > 0x7fffffffu || frame > (uint64_t)INT64_MAX || vblanks > (uint64_t)INT64_MAX || !sha_ok(h->app_sha256) ||
        h->payload == 0u || h->payload != (uint64_t)(n - AZH_RAW_HDR_BYTES)) {
        memset(h, 0, sizeof *h);
        return AZH_E_SAVESTATE;
    }
    h->k = (int32_t)k;
    h->frame_total = (int64_t)frame;
    h->vblanks_total = (int64_t)vblanks;
    return AZH_OK;
}

int azh__raw_app_ok(const azh_raw_hdr *h, const char *hex)
{
    assert(h != NULL);
    if (hex == NULL || strncmp(h->app_sha256, hex, SHA_HEX + 1u) != 0) {
        return AZH_E_SAVESTATE;
    }
    return AZH_OK;
}

/* A core's state is a 256-byte head and one zstd frame, whose header holds the unpacked size. A New 3DS state always
 * holds four memories whole, so its unpacked size is at least their sum. */
#define NEW_STATE_BYTES 279445504ULL    /* 268435456 main + 6291456 video + 4194304 New extra + 524288 DSP */
#define STATE_HEAD 256u                 /* AZH_STATE_PEEK less the longest zstd frame header */

int azh__state_console(const uint8_t *buf, size_t n)
{
    static const uint8_t size_length[4] = { 0u, 2u, 4u, 8u }, dictionary_length[4] = { 0u, 1u, 2u, 4u };
    const uint8_t *frame;
    size_t left, at, length, i;
    uint64_t size = 0u;
    unsigned descriptor, single;

    assert(buf != NULL);
    if (n < STATE_HEAD + 5u || memcmp(buf, "CST\x1b", 4) != 0) {
        return -1;
    }
    frame = buf + STATE_HEAD;
    left = n - STATE_HEAD;
    if (memcmp(frame, "\x28\xb5\x2f\xfd", 4) != 0) {
        return -1;
    }
    descriptor = frame[4];
    single = (descriptor >> 5) & 1u;
    length = (descriptor >> 6) == 0u ? (size_t)single : (size_t)size_length[descriptor >> 6];
    at = 5u + (single != 0u ? 0u : 1u) + dictionary_length[descriptor & 3u];
    if (length == 0u || (descriptor & 0x08u) != 0u || left < at + length) {
        return -1;
    }
    for (i = 0; i < length; i++) {
        size |= (uint64_t)frame[at + i] << (8u * i);
    }
    if (length == 2u) {
        size += 256u;
    }
    return size >= NEW_STATE_BYTES ? 1 : 0;
}
