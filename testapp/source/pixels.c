// SPDX-License-Identifier: GPL-3.0-or-later
// Phase 56 (docs/plans/phase-56.md, section 9, T2 to T5). Every scene is one frame into a 240 x 400 target that is
// never shown: its drawing time (C3D_GetDrawingTime) and, for the scenes of one or two triangles, the pixels that are
// not the clear colour afterwards. The vertex positions are clip coordinates (w = 1, z = -0.5 is inside).
#include "pixels.h"

#include <3ds.h>
#include <assert.h>
#include <citro3d.h>
#include <string.h>

#include "laz_limits.h"
#include "vshader_big_shbin.h"
#include "vshader_long_shbin.h"
#include "vshader_shbin.h"

enum {
    PX_W = 240,
    PX_H = 400,
    PX_TRIS = 20000,          // the most triangles of one draw
    PX_EVEN = 5000,
    PX_SMALL = 1000,
    PX_BIG_DRAWS = 100,       // bigdraw=2, 3 and 7: 100 draws of the first PX_SMALL triangles
    PX_CMD_BYTES = 0x80000,
    PX_CLEAR = 0x202020FF,
    PX_IMM_LEG = 100,         // bigdraw=8: the legs of the triangle sent vertex by vertex: 5,000 pixels
};

// The order is the order of the words. No test reads them: the drawing times they measured are not in this release.
enum PixelScene {
    SC_EMPTY = 0,     // no draw
    SC_LIST,          // the full screen as a list of two triangles: also 1 layer
    SC_STRIP,
    SC_FAN,
    SC_INDEXED,
    SC_HALF_OFF,      // half of a full screen outside the right edge
    SC_NEAR,          // one half-screen triangle with a quarter beyond the near plane
    SC_CULLED,
    SC_SCISSOR,       // a scissor box of half the target
    SC_W0,            // every w is 0
    SC_MATH,          // the full screen through vshader_long
    SC_LAYERS4,
    SC_LAYERS16,
    SC_SMALL,         // 1,000 triangles of 4.5 pixels
    SC_EVEN,          // 5,000 triangles of 1,500 pixels
    SC_UNEVEN,        // two of 48,000 pixels, then 5,000 of 4 pixels
    SC_NINE,          // the draw of SC_EVEN nine times
    SC_TEN,           // and ten times
    SC_COUNT,
};
enum PixelWord {
    PW_DONE = 0,
    PW_FAILED,
    PW_CLEAN4K,                      // ticks of GSPGPU_FlushDataCache of 4 KB
    PW_TICKS,                        // SC_COUNT words
    PW_SHOWN = PW_TICKS + SC_COUNT,  // SC_COUNT words; 0 from SC_LAYERS4 on
    PW_CLEAR_DONE = PW_SHOWN + SC_COUNT,  // ticks from C3D_FrameEnd of a frame that only clears to all of it done
    PW_COUNT,
};

typedef struct {
    float x, y, z;
} vertex;

enum Program { PG_PLAIN = 0, PG_LONG, PG_BIG, PG_COUNT };

static volatile uint32_t g_words[PW_COUNT];
static C3D_RenderTarget *g_target;
static DVLB_s *g_dvlb[PG_COUNT];
static shaderProgram_s g_program[PG_COUNT];
static int g_uloc[PG_COUNT];
static vertex *g_verts;
static u16 *g_indices;
static uint32_t g_big_kind;
static uint32_t g_big_frames;

// ------------------------------------------------------------------------------------------------------------ set up

static int program_up(int i, const u8 *bin, u32 size)
{
    g_dvlb[i] = DVLB_ParseFile((u32 *)(void *)bin, size);
    if (g_dvlb[i] == NULL) {
        return -1;
    }
    shaderProgramInit(&g_program[i]);
    if (R_FAILED(shaderProgramSetVsh(&g_program[i], &g_dvlb[i]->DVLE[0]))) {
        return -1;
    }
    g_uloc[i] = shaderInstanceGetUniformLocation(g_program[i].vertexShader, "projection");
    return g_uloc[i] < 0 ? -1 : 0;
}

static int up(void)
{
    if (!C3D_Init(PX_CMD_BYTES)) {
        return -1;
    }
    g_target = C3D_RenderTargetCreate(PX_W, PX_H, GPU_RB_RGBA8, -1);
    g_verts = linearAlloc(sizeof(vertex) * 3u * PX_TRIS);
    g_indices = linearAlloc(sizeof(u16) * 6u);
    if (g_target == NULL || g_verts == NULL || g_indices == NULL) {
        return -1;
    }
    return program_up(PG_PLAIN, vshader_shbin, vshader_shbin_size) != 0 ||
                   program_up(PG_LONG, vshader_long_shbin, vshader_long_shbin_size) != 0 ||
                   program_up(PG_BIG, vshader_big_shbin, vshader_big_shbin_size) != 0
               ? -1
               : 0;
}

static void down(void)
{
    for (int i = 0; i < PG_COUNT; i++) {
        if (g_dvlb[i] != NULL) {
            shaderProgramFree(&g_program[i]);
            DVLB_Free(g_dvlb[i]);
            g_dvlb[i] = NULL;
        }
    }
    linearFree(g_indices);
    linearFree(g_verts);
    g_indices = NULL;
    g_verts = NULL;
    if (g_target != NULL) {
        C3D_RenderTargetDelete(g_target);
        g_target = NULL;
    }
    C3D_Fini();
}

// -------------------------------------------------------------------------------------------------------- the meshes

// A vertex at pixel (px, py) of the 240 x 400 target.
static vertex at(float px, float py)
{
    return (vertex){px / (PX_W / 2.0f) - 1.0f, py / (PX_H / 2.0f) - 1.0f, -0.5f};
}

// A right triangle with legs of a and b pixels: a * b / 2 pixels.
static void triangle(vertex *v, float px, float py, float a, float b)
{
    v[0] = at(px, py);
    v[1] = at(px + a, py);
    v[2] = at(px, py + b);
}

static void full_quad(vertex *v, float shift_x)
{
    static const float k_at[6][2] = {{0, 0}, {PX_W, 0}, {PX_W, PX_H}, {0, 0}, {PX_W, PX_H}, {0, PX_H}};
    for (int i = 0; i < 6; i++) {
        v[i] = at(k_at[i][0] + shift_x, k_at[i][1]);
    }
}

// The vertices of one scene, and their number.
static uint32_t mesh(int scene)
{
    vertex *v = g_verts;
    switch (scene) {
    case SC_STRIP:
        v[0] = at(0, 0), v[1] = at(PX_W, 0), v[2] = at(0, PX_H), v[3] = at(PX_W, PX_H);
        return 4;
    case SC_FAN:
    case SC_INDEXED:
        v[0] = at(0, 0), v[1] = at(PX_W, 0), v[2] = at(PX_W, PX_H), v[3] = at(0, PX_H);
        return 4;
    case SC_HALF_OFF:
        full_quad(v, PX_W / 2.0f);
        return 6;
    case SC_NEAR:
        triangle(v, 0, 0, PX_W, PX_H);
        v[2].z = -1.5f;  // the near plane is z = -w: half of both edges to this corner is cut
        return 3;
    case SC_SMALL:
        for (int i = 0; i < PX_SMALL; i++) {
            triangle(v + i * 3, (float)(i % 50) * 4.0f, (float)(i / 50) * 4.0f, 3.0f, 3.0f);
        }
        return 3u * PX_SMALL;
    case SC_EVEN:
    case SC_NINE:
    case SC_TEN:
        for (int i = 0; i < PX_EVEN; i++) {
            triangle(v + i * 3, 10.0f, 10.0f, 60.0f, 50.0f);
        }
        return 3u * PX_EVEN;
    case SC_UNEVEN:
        triangle(v, 0, 0, PX_W, PX_H);
        triangle(v + 3, 0, 0, PX_W, PX_H);
        for (int i = 2; i < PX_EVEN + 2; i++) {
            triangle(v + i * 3, (float)(i % 50) * 4.0f, (float)(i / 50 % 90) * 4.0f, 2.0f, 4.0f);
        }
        return 3u * (PX_EVEN + 2);
    default:
        full_quad(v, 0.0f);
        return 6;
    }
}

static void use_buffers(int program, const C3D_Mtx *projection, const vertex *v)
{
    C3D_BindProgram(&g_program[program]);
    C3D_AttrInfo *attr = C3D_GetAttrInfo();
    AttrInfo_Init(attr);
    AttrInfo_AddLoader(attr, 0, GPU_FLOAT, 3);
    AttrInfo_AddFixed(attr, 1);
    C3D_FixedAttribSet(1, 0.2f, 0.8f, 0.4f, 1.0f);
    C3D_BufInfo *buf = C3D_GetBufInfo();
    BufInfo_Init(buf);
    BufInfo_Add(buf, v, sizeof(vertex), 1, 0x0);
    C3D_TexEnv *env = C3D_GetTexEnv(0);
    C3D_TexEnvInit(env);
    C3D_TexEnvSrc(env, C3D_Both, GPU_PRIMARY_COLOR, 0, 0);
    C3D_TexEnvFunc(env, C3D_Both, GPU_REPLACE);
    C3D_DepthTest(false, GPU_ALWAYS, GPU_WRITE_COLOR);
    C3D_CullFace(GPU_CULL_NONE);
    C3D_FVUnifMtx4x4(GPU_VERTEX_SHADER, g_uloc[program], projection);
    if (program == PG_LONG || program == PG_BIG) {
        const int table = shaderInstanceGetUniformLocation(g_program[program].vertexShader, "table");
        for (int i = 0; i < 8; i++) {
            C3D_FVUnifSet(GPU_VERTEX_SHADER, table + i, 0.0f, 0.0f, 0.0f, 0.0f);
        }
    }
}

// ------------------------------------------------------------------------------------------------------------ scenes

static void draw_scene(int scene, uint32_t count)
{
    C3D_Mtx projection;
    Mtx_Identity(&projection);
    if (scene == SC_W0) {
        projection.r[3] = FVec4_New(0.0f, 0.0f, 0.0f, 0.0f);
    }
    use_buffers(scene == SC_MATH ? PG_LONG : PG_PLAIN, &projection, g_verts);
    if (scene == SC_CULLED) {
        C3D_CullFace(GPU_CULL_FRONT_CCW);
    }
    C3D_SetScissor(scene == SC_SCISSOR ? GPU_SCISSOR_NORMAL : GPU_SCISSOR_DISABLE, 0, 0, PX_W / 2, PX_H);
    if (scene == SC_STRIP || scene == SC_FAN) {
        C3D_DrawArrays(scene == SC_STRIP ? GPU_TRIANGLE_STRIP : GPU_TRIANGLE_FAN, 0, (int)count);
        return;
    }
    if (scene == SC_INDEXED) {
        C3D_DrawElements(GPU_TRIANGLES, 6, C3D_UNSIGNED_SHORT, g_indices);
        return;
    }
    const int draws = scene == SC_LAYERS4 ? 4 : scene == SC_LAYERS16 ? 16 : scene == SC_NINE ? 9
                    : scene == SC_TEN ? 10 : scene == SC_EMPTY ? 0 : 1;
    for (int i = 0; i < draws; i++) {
        C3D_DrawArrays(GPU_TRIANGLES, 0, (int)count);
    }
}

static uint32_t shown_pixels(void)
{
    const u32 *colour = g_target->frameBuf.colorBuf;
    (void)GSPGPU_InvalidateDataCache(colour, PX_W * PX_H * 4);
    uint32_t n = 0;
    for (uint32_t i = 0; i < PX_W * PX_H; i++) {
        n += colour[i] != (u32)PX_CLEAR;
    }
    return n;
}

static void scene_run(int scene)
{
    assert(scene >= 0 && scene < SC_COUNT);
    const uint32_t count = mesh(scene);
    (void)GSPGPU_FlushDataCache(g_verts, sizeof(vertex) * count);
    (void)C3D_FrameBegin(0);  // without SYNCDRAW it returns when the frame before is drawn
    C3D_RenderTargetClear(g_target, C3D_CLEAR_COLOR, PX_CLEAR, 0);
    C3D_FrameDrawOn(g_target);
    draw_scene(scene, count);
    C3D_FrameEnd(0);
    (void)C3D_FrameBegin(0);
    g_words[PW_TICKS + scene] = (uint32_t)(C3D_GetDrawingTime() * (float)CPU_TICKS_PER_MSEC + 0.5f);
    C3D_FrameEnd(0);
    (void)C3D_FrameBegin(0);
    if (scene < SC_LAYERS4) {
        g_words[PW_SHOWN + scene] = shown_pixels();
    }
    C3D_FrameEnd(0);
}

// A frame that only clears the top screen (colour and depth, then the copy to the screen): the ticks of C3D_FrameEnd,
// which writes back the whole linear memory, and of the wait for both.
static void clear_to_done(void)
{
    C3D_RenderTarget *screen = C3D_RenderTargetCreate(PX_W, PX_H, GPU_RB_RGBA8, GPU_RB_DEPTH24_STENCIL8);
    if (screen == NULL) {
        g_words[PW_FAILED]++;
        return;
    }
    C3D_RenderTargetSetOutput(screen, GFX_TOP, GFX_LEFT,
                              GX_TRANSFER_IN_FORMAT(GX_TRANSFER_FMT_RGBA8) |
                                  GX_TRANSFER_OUT_FORMAT(GX_TRANSFER_FMT_RGB8));
    for (int i = 0; i < 3; i++) {
        (void)C3D_FrameBegin(0);
        C3D_RenderTargetClear(screen, C3D_CLEAR_ALL, PX_CLEAR, 0);
        C3D_FrameDrawOn(screen);
        const u64 start = svcGetSystemTick();
        C3D_FrameEnd(0);
        (void)C3D_FrameBegin(0);
        g_words[PW_CLEAR_DONE] = (uint32_t)(svcGetSystemTick() - start);
        C3D_FrameEnd(0);
    }
    C3D_RenderTargetDelete(screen);
}

void pixels_run(void)
{
    static const u16 k_indices[6] = {0, 1, 2, 0, 2, 3};
    words_log("pixels", g_words, PW_COUNT);
    if (up() != 0) {
        g_words[PW_FAILED]++;
    } else {
        memcpy(g_indices, k_indices, sizeof(k_indices));
        (void)GSPGPU_FlushDataCache(g_indices, sizeof(k_indices));
        const u64 start = svcGetSystemTick();
        (void)GSPGPU_FlushDataCache(g_verts, 0x1000);
        g_words[PW_CLEAN4K] = (uint32_t)(svcGetSystemTick() - start);
        for (int scene = 0; scene < SC_COUNT; scene++) {
            scene_run(scene);
        }
        clear_to_done();
    }
    down();
    g_words[PW_DONE] = LAZ_WORDS_DONE;
}

// ---------------------------------------------------------------------------------------------------------- bigdraw

int bigdraw_init(uint32_t kind)
{
    assert(kind >= 1 && kind <= 8);
    g_big_kind = kind;
    g_big_frames = 0;
    if (up() != 0) {
        return -1;
    }
    for (int i = 0; i < PX_TRIS; i++) {
        triangle(g_verts + i * 3, (float)(i % 60) * 4.0f, (float)(i / 60 % 100) * 4.0f, 3.0f, 3.0f);
    }
    (void)GSPGPU_FlushDataCache(g_verts, sizeof(vertex) * 3u * PX_TRIS);
    return 0;
}

// One triangle sent vertex by vertex, position and colour in turn: the host cannot count its pixels.
static void immediate_triangle(void)
{
    vertex v[3];
    triangle(v, 0.0f, 0.0f, PX_IMM_LEG, PX_IMM_LEG);
    C3D_AttrInfo *attr = C3D_GetAttrInfo();
    AttrInfo_Init(attr);
    AttrInfo_AddLoader(attr, 0, GPU_FLOAT, 3);
    AttrInfo_AddLoader(attr, 1, GPU_FLOAT, 4);
    C3D_ImmDrawBegin(GPU_TRIANGLES);
    for (int i = 0; i < 3; i++) {
        C3D_ImmSendAttrib(v[i].x, v[i].y, v[i].z, 1.0f);
        C3D_ImmSendAttrib(0.2f, 0.8f, 0.4f, 1.0f);
    }
    C3D_ImmDrawEnd();
}

// 8: one draw of PX_SMALL triangles, then immediate_triangle.
// 1: one draw of PX_TRIS triangles, 8 instructions. 2: PX_BIG_DRAWS draws of PX_SMALL, 100 instructions. 3: the same
// draws, 8 instructions. 4, 5, 6: as 1, 2, 3 with a matrix that turns a little each frame. 7: the draws of 2 and 3 in
// turn in one list, the short shader first.
void bigdraw_frame(void)
{
    const int moving = g_big_kind >= 4 && g_big_kind <= 6;
    const uint32_t scene = moving ? g_big_kind - 3u : g_big_kind;
    C3D_Mtx projection;
    Mtx_Identity(&projection);
    if (moving) {
        Mtx_RotateZ(&projection, (float)(g_big_frames % 628u) * 0.01f, true);
    }
    g_big_frames++;
    (void)C3D_FrameBegin(C3D_FRAME_SYNCDRAW);
    C3D_RenderTargetClear(g_target, C3D_CLEAR_COLOR, PX_CLEAR, 0);
    C3D_FrameDrawOn(g_target);
    if (scene == 1) {
        use_buffers(PG_PLAIN, &projection, g_verts);
        C3D_DrawArrays(GPU_TRIANGLES, 0, 3 * PX_TRIS);
    } else if (scene == 8) {
        use_buffers(PG_PLAIN, &projection, g_verts);
        C3D_DrawArrays(GPU_TRIANGLES, 0, 3 * PX_SMALL);
        immediate_triangle();
    } else {
        for (int i = 0; i < PX_BIG_DRAWS; i++) {
            if (scene == 7) {
                use_buffers((i & 1) ? PG_BIG : PG_PLAIN, &projection, g_verts);
            } else if (i == 0) {
                use_buffers(scene == 2 ? PG_BIG : PG_PLAIN, &projection, g_verts);
            }
            C3D_DrawArrays(GPU_TRIANGLES, 0, 3 * PX_SMALL);
        }
    }
    C3D_FrameEnd(0);
}

void bigdraw_exit(void)
{
    down();
}
