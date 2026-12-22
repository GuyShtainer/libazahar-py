/* SPDX-License-Identifier: GPL-3.0-or-later */
/* plat/sha256.c: SHA-256 written from FIPS 180-4 (sections 4.1.2, 4.2.2, 5.1.1, 6.2). No library. */
#include <assert.h>
#include <string.h>

#include "plat/sha256.h"

static const uint32_t K[64] = {
    0x428a2f98u, 0x71374491u, 0xb5c0fbcfu, 0xe9b5dba5u, 0x3956c25bu, 0x59f111f1u, 0x923f82a4u, 0xab1c5ed5u,
    0xd807aa98u, 0x12835b01u, 0x243185beu, 0x550c7dc3u, 0x72be5d74u, 0x80deb1feu, 0x9bdc06a7u, 0xc19bf174u,
    0xe49b69c1u, 0xefbe4786u, 0x0fc19dc6u, 0x240ca1ccu, 0x2de92c6fu, 0x4a7484aau, 0x5cb0a9dcu, 0x76f988dau,
    0x983e5152u, 0xa831c66du, 0xb00327c8u, 0xbf597fc7u, 0xc6e00bf3u, 0xd5a79147u, 0x06ca6351u, 0x14292967u,
    0x27b70a85u, 0x2e1b2138u, 0x4d2c6dfcu, 0x53380d13u, 0x650a7354u, 0x766a0abbu, 0x81c2c92eu, 0x92722c85u,
    0xa2bfe8a1u, 0xa81a664bu, 0xc24b8b70u, 0xc76c51a3u, 0xd192e819u, 0xd6990624u, 0xf40e3585u, 0x106aa070u,
    0x19a4c116u, 0x1e376c08u, 0x2748774cu, 0x34b0bcb5u, 0x391c0cb3u, 0x4ed8aa4au, 0x5b9cca4fu, 0x682e6ff3u,
    0x748f82eeu, 0x78a5636fu, 0x84c87814u, 0x8cc70208u, 0x90befffau, 0xa4506cebu, 0xbef9a3f7u, 0xc67178f2u
};

static uint32_t rotr(uint32_t x, unsigned n)
{
    return (x >> n) | (x << (32u - n));
}

/* one 64-byte block into the running hash */
static void compress(uint32_t h[8], const unsigned char *p)
{
    uint32_t w[64];
    uint32_t v[8];
    uint32_t t1, t2, s0, s1;
    int i;

    for (i = 0; i < 16; i++) {
        w[i] = ((uint32_t)p[4 * i] << 24) | ((uint32_t)p[4 * i + 1] << 16) | ((uint32_t)p[4 * i + 2] << 8) |
               (uint32_t)p[4 * i + 3];
    }
    for (i = 16; i < 64; i++) {
        s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >> 3);
        s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >> 10);
        w[i] = w[i - 16] + s0 + w[i - 7] + s1;
    }
    for (i = 0; i < 8; i++) {
        v[i] = h[i];
    }
    for (i = 0; i < 64; i++) {
        s1 = rotr(v[4], 6) ^ rotr(v[4], 11) ^ rotr(v[4], 25);
        t1 = v[7] + s1 + ((v[4] & v[5]) ^ (~v[4] & v[6])) + K[i] + w[i];
        s0 = rotr(v[0], 2) ^ rotr(v[0], 13) ^ rotr(v[0], 22);
        t2 = s0 + ((v[0] & v[1]) ^ (v[0] & v[2]) ^ (v[1] & v[2]));
        v[7] = v[6];
        v[6] = v[5];
        v[5] = v[4];
        v[4] = v[3] + t1;
        v[3] = v[2];
        v[2] = v[1];
        v[1] = v[0];
        v[0] = t1 + t2;
    }
    for (i = 0; i < 8; i++) {
        h[i] += v[i];
    }
}

int azh_sha256_init(azh_sha256_ctx *c)
{
    static const uint32_t init[8] = {0x6a09e667u, 0xbb67ae85u, 0x3c6ef372u, 0xa54ff53au,
                                     0x510e527fu, 0x9b05688cu, 0x1f83d9abu, 0x5be0cd19u};

    assert(c != NULL);
    memcpy(c->h, init, sizeof init);
    c->bytes = 0;
    memset(c->block, 0, sizeof c->block);
    return 1;
}

int azh_sha256_update(azh_sha256_ctx *c, const void *data, size_t len)
{
    const unsigned char *p = (const unsigned char *)data;
    size_t fill;

    assert(c != NULL && (data != NULL || len == 0u));
    fill = (size_t)(c->bytes % 64u);
    c->bytes += (uint64_t)len;
    if (fill > 0u) {
        size_t take = 64u - fill;

        if (take > len) {
            take = len;
        }
        memcpy(c->block + fill, p, take);
        p += take;
        len -= take;
        if (fill + take < 64u) {
            return 1;
        }
        compress(c->h, c->block);
    }
    while (len >= 64u) {
        compress(c->h, p);
        p += 64;
        len -= 64u;
    }
    if (len > 0u) {
        memcpy(c->block, p, len);
    }
    return 1;
}

int azh_sha256_final(unsigned char *digest32, azh_sha256_ctx *c)
{
    size_t fill;
    uint64_t bits;
    int i;

    assert(digest32 != NULL && c != NULL);
    fill = (size_t)(c->bytes % 64u);
    bits = c->bytes * 8u;
    c->block[fill++] = 0x80u;
    if (fill > 56u) {
        memset(c->block + fill, 0, 64u - fill);
        compress(c->h, c->block);
        fill = 0;
    }
    memset(c->block + fill, 0, 56u - fill);
    for (i = 0; i < 8; i++) {
        c->block[56 + i] = (unsigned char)(bits >> (56 - 8 * i));
    }
    compress(c->h, c->block);
    for (i = 0; i < 8; i++) {
        digest32[4 * i] = (unsigned char)(c->h[i] >> 24);
        digest32[4 * i + 1] = (unsigned char)(c->h[i] >> 16);
        digest32[4 * i + 2] = (unsigned char)(c->h[i] >> 8);
        digest32[4 * i + 3] = (unsigned char)c->h[i];
    }
    return 1;
}
