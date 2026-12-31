// SPDX-License-Identifier: GPL-3.0-or-later
#include "scroll.h"

#include <assert.h>
#include <stddef.h>

static int32_t clamp(int32_t value, int32_t most)
{
    return value < 0 ? 0 : value > most ? most : value;
}

void scroll_reset(laz_scroll *s)
{
    assert(s != NULL);
    s->x = s->y = 0;
    s->bx = (LAZ_SCROLL_WIDE - LAZ_SCROLL_BOX_W) / 2;
    s->by = (LAZ_SCROLL_HIGH - LAZ_SCROLL_BOX_H) / 2;
    s->age = 0;
    s->started = 0;
}

int scroll_step(laz_scroll *s, uint32_t every, int r_held, int cx, int cy, int sx, int sy)
{
    assert(s != NULL && every >= 1);
    if (!s->started) {
        s->started = 1;
        return 1;
    }
    s->age++;
    if (!r_held && s->age < every) {
        return 0;
    }
    s->age = 0;
    s->x += cx / 16;
    s->y -= cy / 16;
    s->bx = clamp(s->bx + sx / 16, LAZ_SCROLL_WIDE - LAZ_SCROLL_BOX_W);
    s->by = clamp(s->by - sy / 16, LAZ_SCROLL_HIGH - LAZ_SCROLL_BOX_H);
    return 1;
}

// The colour of one 8x8 block of the world: a hash of where it is, so no stretch of blocks repeats.
static uint32_t block_rgb(uint32_t col, uint32_t row)
{
    uint32_t h = col * 0x9E3779B1u ^ row * 0x85EBCA77u;
    h ^= h >> 15;
    h *= 0x2C1B3C6Du;
    h ^= h >> 13;
    const uint32_t g = 32u + (h & 0xFFu) * 3u / 4u;  // green is what the matcher reads: a wide spread
    return (((h >> 8) & 0x7Fu) << 16) | (g << 8) | ((h >> 16) & 0x7Fu);
}

static int in_box(const laz_scroll *s, int px, int py)
{
    return px >= s->bx && px < s->bx + LAZ_SCROLL_BOX_W && py >= s->by && py < s->by + LAZ_SCROLL_BOX_H;
}

uint32_t scroll_rgb(const laz_scroll *s, int px, int py)
{
    assert(s != NULL);
    if (in_box(s, px, py)) {
        return LAZ_SCROLL_BOX_RGB;
    }
    return block_rgb((uint32_t)(px - s->x) >> 3, (uint32_t)(py - s->y) >> 3);
}

void scroll_draw(const laz_scroll *s, uint8_t *fb)
{
    assert(s != NULL);
    if (fb == NULL) {
        return;
    }
    for (int px = 0; px < LAZ_SCROLL_WIDE; px++) {
        const uint32_t col = (uint32_t)(px - s->x) >> 3;
        uint32_t row = 0, rgb = 0;
        for (int py = 0; py < LAZ_SCROLL_HIGH; py++) {
            const uint32_t here = (uint32_t)(py - s->y) >> 3;
            if (py == 0 || here != row) {  // one hash for the eight pixels of a block
                row = here;
                rgb = block_rgb(col, row);
            }
            const uint32_t c = in_box(s, px, py) ? LAZ_SCROLL_BOX_RGB : rgb;
            uint8_t *p = fb + (px * LAZ_SCROLL_HIGH + (LAZ_SCROLL_HIGH - 1 - py)) * 3;
            p[0] = (uint8_t)c;
            p[1] = (uint8_t)(c >> 8);
            p[2] = (uint8_t)(c >> 16);
        }
    }
}
