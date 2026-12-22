/* test_net.c: ABI 11 local wireless (laz-1620, lane W3): the check of a buffer of packets and the copy of the core's packets
 * behind an i32 frame (host/netframe.c). Packets are made-up bytes built here; no address in this file is a real one. */
#include <stdint.h>
#include <string.h>

#include "azh_pure.h"
#include "test_main.h"

/* one packet into out: size data bytes of value fill; type, channel and the 12 address bytes are made up; returns its length */
static int32_t mk(uint8_t *out, uint32_t size, uint8_t type, uint8_t fill)
{
    uint32_t i;

    memset(out, 0, (size_t)AZH_NET_HDR);
    out[0] = (uint8_t)(size & 0xffu);
    out[1] = (uint8_t)((size >> 8) & 0xffu);
    out[2] = (uint8_t)((size >> 16) & 0xffu);
    out[3] = (uint8_t)((size >> 24) & 0xffu);
    out[4] = type;
    out[5] = 1u;
    for (i = 0; i < 12u; i++) {
        out[6 + i] = (uint8_t)(0xa0u + i);
    }
    for (i = 0; i < size && i < (uint32_t)AZH_NET_MAX_DATA + 8u; i++) {
        out[AZH_NET_HDR + i] = fill;
    }
    return (int32_t)(AZH_NET_HDR + size);
}

static uint8_t pk[3][AZH_NET_HDR + AZH_NET_MAX_DATA + 8];
static uint8_t joined[3 * (AZH_NET_HDR + AZH_NET_MAX_DATA + 8)];
static uint8_t out[3 * (4 + AZH_NET_HDR + AZH_NET_MAX_DATA + 8)];

static void test_check(void)
{
    char err[160];
    int32_t n = -1;
    int32_t l0;
    int32_t l1;
    int32_t l2;

    check(azh__net_check(NULL, 0, &n, err, sizeof err) == 0 && n == 0, "an empty buffer is good: 0 packets");
    l0 = mk(pk[0], 0u, 0u, 0u);
    check(azh__net_check(pk[0], l0, &n, err, sizeof err) == 0 && n == 1, "one packet with no data");
    l0 = mk(pk[0], 5u, 3u, 7u);
    check(azh__net_check(pk[0], l0, &n, err, sizeof err) == 0 && n == 1, "one packet of 5 bytes, type 3");
    l0 = mk(pk[0], 4096u, 5u, 9u);
    check(azh__net_check(pk[0], l0, &n, err, sizeof err) == 0 && n == 1, "the largest packet, 4096 bytes, type 5");
    l0 = mk(pk[0], 4097u, 0u, 9u);
    check(azh__net_check(pk[0], l0, &n, err, sizeof err) == AZH_E_ARG && n == 0 && strstr(err, "over 4096") != NULL,
          "4097 bytes is refused at packet 0: %s", err);
    l0 = mk(pk[0], 8u, 0u, 1u);
    check(azh__net_check(pk[0], AZH_NET_HDR - 1, &n, err, sizeof err) == AZH_E_ARG && n == 0 && strstr(err, "header") != NULL,
          "a header cut short: %s", err);
    check(azh__net_check(pk[0], l0 - 1, &n, err, sizeof err) == AZH_E_ARG && n == 0 && strstr(err, "data") != NULL,
          "data cut short by one byte: %s", err);
    l0 = mk(pk[0], 8u, 6u, 1u);
    check(azh__net_check(pk[0], l0, &n, err, sizeof err) == AZH_E_ARG && strstr(err, "type is over 5") != NULL, "type 6: %s", err);
    l0 = mk(pk[0], 8u, 0u, 1u);
    pk[0][19] = 1u;
    check(azh__net_check(pk[0], l0, &n, err, sizeof err) == AZH_E_ARG && strstr(err, "zero field") != NULL, "zero field not 0: %s", err);
    check(azh__net_check(NULL, 5, &n, err, sizeof err) == AZH_E_ARG && azh__net_check(pk[0], -1, &n, err, sizeof err) == AZH_E_ARG,
          "a NULL buffer with bytes, or a negative length");

    l0 = mk(pk[0], 3u, 1u, 1u);
    l1 = mk(pk[1], 0u, 2u, 2u);
    l2 = mk(pk[2], 6u, 9u, 3u);
    memcpy(joined, pk[0], (size_t)l0);
    memcpy(joined + l0, pk[1], (size_t)l1);
    memcpy(joined + l0 + l1, pk[2], (size_t)l2);
    check(azh__net_check(joined, l0 + l1, &n, err, sizeof err) == 0 && n == 2, "two good packets: 2");
    check(azh__net_check(joined, l0 + l1 + l2, &n, err, sizeof err) == AZH_E_ARG && n == 2 && strstr(err, "packet 2:") != NULL,
          "two good and one bad: index 2 (%s)", err);
    check(azh__net_check(joined, l0 + l1 + l2, &n, NULL, 0) == AZH_E_ARG && n == 2, "no err buffer is fine");
}

static void test_append(void)
{
    int32_t l0 = mk(pk[0], 3u, 1u, 0x11u);
    int32_t l1 = mk(pk[1], 0u, 2u, 0x22u);
    int32_t src_len = l0 + l1;
    int32_t used = 0;
    int32_t need = src_len + 8;

    memcpy(joined, pk[0], (size_t)l0);
    memcpy(joined + l0, pk[1], (size_t)l1);
    memset(out, 0xcc, sizeof out);
    check(azh__net_append(out, need, &used, 0x01020304, joined, src_len) == 0 && used == need, "two packets append to src + 8 bytes");
    check(out[0] == 0x04 && out[1] == 0x03 && out[2] == 0x02 && out[3] == 0x01, "the frame is little-endian");
    check(memcmp(out + 4, pk[0], (size_t)l0) == 0 && memcmp(out + 8 + l0, pk[1], (size_t)l1) == 0,
          "each packet follows its own frame prefix, unchanged");
    check(out[4 + l0] == 0x04 && out[5 + l0] == 0x03 && out[6 + l0] == 0x02 && out[7 + l0] == 0x01, "the second packet's frame bytes");

    /* exactly full fits; one byte less does not and writes nothing */
    used = 0;
    memset(out, 0xcc, sizeof out);
    check(azh__net_append(out, need - 1, &used, 2, joined, src_len) == AZH_E_IO && used == 0 && out[0] == 0xcc && out[need - 2] == 0xcc,
          "one byte too small: AZH_E_IO, nothing written");
    check(azh__net_append(out, need, &used, 2, joined, src_len) == 0 && used == need, "exactly full fits");
    check(azh__net_append(out, need, &used, 3, joined, 0) == 0 && used == need, "an empty source adds nothing");
    check(azh__net_append(out, need + 1, &used, 3, joined, src_len) == AZH_E_IO && used == need, "a second batch does not fit; used stays");
    pk[0][4] = 9u;
    check(azh__net_append(out, 1 << 20, &used, 3, pk[0], l0) == AZH_E_ARG, "a bad source is refused");
}

void test_net(void)
{
    test_check();
    test_append();
}
