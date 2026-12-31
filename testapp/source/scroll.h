// SPDX-License-Identifier: GPL-3.0-or-later
// Key "scroll=N": a scrolling picture with known offsets (pure C: <stdint.h> only; phase 61).
#ifndef LAZ_SCROLL_H
#define LAZ_SCROLL_H

#include <stdint.h>

#define LAZ_SCROLL_WIDE 400
#define LAZ_SCROLL_HIGH 240
#define LAZ_SCROLL_BOX_W 32
#define LAZ_SCROLL_BOX_H 40
#define LAZ_SCROLL_BOX_RGB 0xFF00FFu

typedef struct {
    int32_t x, y;    // how far the background has moved on the screen: right and down
    int32_t bx, by;  // the small box's top left corner
    uint32_t age;    // frames the picture has been on
    int started;     // 0 until the first picture
} laz_scroll;

void scroll_reset(laz_scroll *s);

// One frame. Returns 1 when a new picture is due: the first frame, every `every` frames, and every frame while R is
// held. The Circle Pad (cx, cy) moves the background and the C-stick (sx, sy) the box, their units divided by 16 in
// pixels a picture; pushing up moves up.
int scroll_step(laz_scroll *s, uint32_t every, int r_held, int cx, int cy, int sx, int sy);

// The colour (0xRRGGBB) of screen pixel (px, py): blocks of 8 by 8 that do not repeat, and the box over them.
uint32_t scroll_rgb(const laz_scroll *s, int px, int py);

// The whole picture into a top screen framebuffer (columns, bottom pixel first, three bytes B, G, R).
void scroll_draw(const laz_scroll *s, uint8_t *fb);

#endif
