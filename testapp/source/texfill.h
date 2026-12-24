// SPDX-License-Identifier: GPL-3.0-or-later
// The bytes of the 14 textures of key view=1. Pure C (<stdint.h> only), so the host test compiles it too.
#ifndef LAZ_TEXFILL_H
#define LAZ_TEXFILL_H

#include <assert.h>
#include <stddef.h>
#include <stdint.h>

enum {
    LAZ_TEX_COUNT = 14,  // one per format, ids 0..13
    LAZ_TEX_W = 32,
    LAZ_TEX_H = 16,
    LAZ_TEX_MAX_BYTES = LAZ_TEX_W * LAZ_TEX_H * 4,
    LAZ_TEX_ETC1 = 12,
    LAZ_TEX_ETC1A4 = 13,
};

#define LAZ_TEX_SEED 2463534242u  // xorshift32, started once for all 14 textures

// Bytes of one 32 x 16 texture of the given format.
static inline uint32_t texfill_size(unsigned format)
{
    static const uint8_t bits[LAZ_TEX_COUNT] = {32, 24, 16, 16, 16, 16, 16, 8, 8, 8, 4, 4, 4, 8};
    assert(format < LAZ_TEX_COUNT);
    return (uint32_t)(LAZ_TEX_W * LAZ_TEX_H) * bits[format] / 8u;
}

// One little-endian ETC1 colour word. In the differential mode (bit 33) each 5-bit base plus its signed 3-bit delta
// must stay in 0..31 (hardware does not define the rest); if one leaves it, clear bit 33.
static inline void texfill_fix_etc1(uint8_t word[8])
{
    assert(word != NULL);
    if ((word[4] & 0x02u) == 0) {
        return;
    }
    for (int i = 5; i < 8; i++) {  // bytes 5, 6, 7 = B, G, R: delta in bits 0-2, base in bits 3-7
        const int delta = (int)(word[i] & 7u) - ((word[i] & 4u) != 0 ? 8 : 0);
        const int second = (int)(word[i] >> 3) + delta;
        if (second < 0 || second > 31) {
            word[4] &= (uint8_t)~0x02u;
            return;
        }
    }
}

// Fill out[f] (texfill_size(f) bytes) for every format f, in id order.
static inline void texfill_all(uint8_t *const out[LAZ_TEX_COUNT])
{
    uint32_t x = LAZ_TEX_SEED;
    assert(out != NULL);
    for (unsigned format = 0; format < LAZ_TEX_COUNT; format++) {
        uint8_t *p = out[format];
        const uint32_t size = texfill_size(format);
        assert(p != NULL && size % 4u == 0);
        for (uint32_t i = 0; i < size; i += 4u) {
            x ^= x << 13;
            x ^= x >> 17;
            x ^= x << 5;
            p[i] = (uint8_t)x;
            p[i + 1u] = (uint8_t)(x >> 8);
            p[i + 2u] = (uint8_t)(x >> 16);
            p[i + 3u] = (uint8_t)(x >> 24);
        }
        if (format == LAZ_TEX_ETC1 || format == LAZ_TEX_ETC1A4) {
            // ETC1A4 blocks are 8 bytes of alpha, then the colour word
            const uint32_t block = format == LAZ_TEX_ETC1A4 ? 16u : 8u;
            for (uint32_t i = block - 8u; i < size; i += block) {
                texfill_fix_etc1(p + i);
            }
        }
    }
}

#endif
