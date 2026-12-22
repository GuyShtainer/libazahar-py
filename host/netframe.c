/* netframe.c (ABI 11, core lazpy.5): the pure parts of local wireless: the check of a buffer of packets and the copy of the
 * core's packets behind an i32 frame each. No core, no azh_g; the calls are in net.c. Plan: docs/plans/phase-16-b.md 4.2.
 * Numbers are read and written byte by byte, little-endian, never by a cast. */
#include <assert.h>
#include <stdint.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

#include "azh_pure.h"

static void put(char *err, size_t cap, const char *fmt, ...) __attribute__((format(printf, 3, 4)));

static void put(char *err, size_t cap, const char *fmt, ...)
{
    va_list ap;

    assert(fmt != NULL);
    if (err != NULL && cap > 0u) {
        va_start(ap, fmt);
        (void)vsnprintf(err, cap, fmt, ap);
        va_end(ap);
    }
}

static uint32_t rd32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void wr32(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)(v & 0xffu);
    p[1] = (uint8_t)((v >> 8) & 0xffu);
    p[2] = (uint8_t)((v >> 16) & 0xffu);
    p[3] = (uint8_t)((v >> 24) & 0xffu);
}

/* the packet at buf[at..len): its total bytes (header and data) in *total, or a reason text and AZH_E_ARG */
static int one_packet(const uint8_t *buf, int32_t at, int32_t len, int32_t *total, const char **why)
{
    uint32_t size;

    assert(buf != NULL && total != NULL && why != NULL && at >= 0 && at <= len);
    if (len - at < AZH_NET_HDR) {
        *why = "cut short: the 20-byte header is not all there";
        return AZH_E_ARG;
    }
    size = rd32(buf + at);
    if (size > (uint32_t)AZH_NET_MAX_DATA) {
        *why = "size is over 4096";
        return AZH_E_ARG;
    }
    if (buf[at + 4] > (uint8_t)AZH_NET_MAX_TYPE) {
        *why = "type is over 5";
        return AZH_E_ARG;
    }
    if (buf[at + 18] != 0u || buf[at + 19] != 0u) {
        *why = "the zero field is not 0";
        return AZH_E_ARG;
    }
    if ((int64_t)(len - at) < (int64_t)AZH_NET_HDR + (int64_t)size) {
        *why = "cut short: the data is not all there";
        return AZH_E_ARG;
    }
    *total = AZH_NET_HDR + (int32_t)size;
    *why = NULL;
    return 0;
}

int azh__net_check(const uint8_t *buf, int32_t len, int32_t *count, char *err, size_t cap)
{
    int32_t at = 0;
    int32_t n = 0;
    int32_t total = 0;
    const char *why = NULL;

    assert(count != NULL);
    *count = 0;
    if (len < 0 || (len > 0 && buf == NULL)) {
        put(err, cap, "a buffer of %d bytes", (int)len);
        return AZH_E_ARG;
    }
    while (at < len) {                          /* each step moves at forward by at least the 20-byte header */
        if (one_packet(buf, at, len, &total, &why) != 0) {
            *count = n;
            put(err, cap, "packet %d: %s", (int)n, why);
            return AZH_E_ARG;
        }
        at += total;
        n++;
    }
    *count = n;
    return 0;
}

int azh__net_append(uint8_t *dst, int32_t dst_cap, int32_t *dst_len, int32_t frame, const uint8_t *src, int32_t src_len)
{
    int32_t n = 0;
    int32_t at = 0;
    int32_t pos;
    int32_t total = 0;
    int64_t need;
    char err[8];

    assert(dst != NULL && dst_len != NULL && *dst_len >= 0 && *dst_len <= dst_cap);
    if (azh__net_check(src, src_len, &n, err, sizeof err) != 0) {
        return AZH_E_ARG;
    }
    need = (int64_t)*dst_len + (int64_t)src_len + 4 * (int64_t)n;
    if (need > (int64_t)dst_cap) {
        return AZH_E_IO;                        /* nothing written */
    }
    pos = *dst_len;
    while (at < src_len) {
        const char *why = NULL;

        if (one_packet(src, at, src_len, &total, &why) != 0) {
            return AZH_E_ARG;                   /* cannot happen after the check */
        }
        wr32(dst + pos, (uint32_t)frame);
        memcpy(dst + pos + 4, src + at, (size_t)total);
        pos += 4 + total;
        at += total;
    }
    *dst_len = pos;
    return 0;
}
