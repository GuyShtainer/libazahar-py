// SPDX-License-Identifier: GPL-3.0-or-later
#include "uploads.h"

#include <3ds.h>
#include <assert.h>
#include <citro2d.h>
#include <citro3d.h>

#include "control.h"

enum {
    LAZ_UPLOAD_SIDE = 512,
    LAZ_UPLOAD_WORDS = LAZ_UPLOAD_SIDE * LAZ_UPLOAD_SIDE,
    LAZ_UPLOAD_TILE_WORDS = 64,  // one 8 x 8 tile of the PICA200's texture order
    LAZ_UPLOAD_DRAWN = 64,       // pixels a side on the screen
    LAZ_UPLOAD_COLS = 6,
    LAZ_UPLOAD_X = 8,
    LAZ_UPLOAD_Y = 40,
};

static const Tex3DS_SubTexture k_whole = {LAZ_UPLOAD_SIDE, LAZ_UPLOAD_SIDE, 0.0f, 1.0f, 1.0f, 0.0f};
static C3D_Tex g_tex[LAZ_UPLOADS_MAX];
static uint32_t g_count;

int uploads_init(uint32_t n)
{
    assert(g_count == 0);
    if (n == 0 || n > LAZ_UPLOADS_MAX) {
        return -1;
    }
    for (uint32_t i = 0; i < n; i++) {
        if (!C3D_TexInit(&g_tex[i], LAZ_UPLOAD_SIDE, LAZ_UPLOAD_SIDE, GPU_RGBA8)) {
            return -1;
        }
        g_count = i + 1u;
        C3D_TexSetFilter(&g_tex[i], GPU_NEAREST, GPU_NEAREST);
    }
    return 0;
}

// Every word changes each frame. One colour a tile (RGBA8 as 0xRRGGBBAA, always opaque), another in each texture.
static void fill(C3D_Tex *tex, uint32_t frame, uint32_t which)
{
    assert(tex != NULL && tex->data != NULL && tex->size == LAZ_UPLOAD_WORDS * 4u);
    uint64_t *out = tex->data;
    for (uint32_t tile = 0; tile < LAZ_UPLOAD_WORDS / LAZ_UPLOAD_TILE_WORDS; tile++) {
        const uint32_t rgb = (tile * 0x1003u + frame * 0x050709u + which * 0x2F1D3Bu) & 0xFFFFFFu;
        const uint32_t word = rgb << 8 | 0xFFu;
        const uint64_t two = (uint64_t)word << 32 | word;
        for (uint32_t i = 0; i < LAZ_UPLOAD_TILE_WORDS / 2u; i++) {
            *out++ = two;
        }
    }
    C3D_TexFlush(tex);
}

void uploads_draw(uint32_t frame)
{
    assert(g_count <= LAZ_UPLOADS_MAX);
    const float scale = (float)LAZ_UPLOAD_DRAWN / (float)LAZ_UPLOAD_SIDE;
    for (uint32_t i = 0; i < g_count; i++) {
        fill(&g_tex[i], frame, i);
        const C2D_Image image = {&g_tex[i], &k_whole};
        const float x = (float)(LAZ_UPLOAD_X + i % LAZ_UPLOAD_COLS * LAZ_UPLOAD_DRAWN);
        const float y = (float)(LAZ_UPLOAD_Y + i / LAZ_UPLOAD_COLS * LAZ_UPLOAD_DRAWN);
        C2D_DrawImageAt(image, x, y, 0.0f, NULL, scale, scale);
    }
}

void uploads_exit(void)
{
    for (uint32_t i = 0; i < g_count; i++) {
        C3D_TexDelete(&g_tex[i]);
    }
    g_count = 0;
}
