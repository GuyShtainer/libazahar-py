// SPDX-License-Identifier: GPL-3.0-or-later
#include "textures.h"

#include <3ds.h>
#include <assert.h>

#include "texfill.h"
#include "vshader_cube_shbin.h"

enum {
    LAZ_DEPTH_QUADS = 2,
    LAZ_QUADS = LAZ_TEX_COUNT + LAZ_DEPTH_QUADS,
    LAZ_QUAD_VERTS = 4,
    LAZ_TEX_COLS = 3,
    LAZ_TEX_X = 280,  // the grid: 36 x 20, right of the triangle
    LAZ_TEX_Y = 40,   // from the screen's bottom
    LAZ_GRID_W = 36,
    LAZ_GRID_H = 20,
    LAZ_DEPTH_Y = 150,
    LAZ_DEPTH_SIDE = 32,
    LAZ_TEV_STAGES_USED = 4,  // the stages citro2d writes for its own drawing
};

typedef struct {
    float x, y, z;
    float s, t, r;
} quad_vertex;

// TexEnv constants (0xAABBGGRR) of the near quad (z 0.25, left) and the far one (z 0.75, right).
static const u32 k_depth_abgr[LAZ_DEPTH_QUADS] = {0xFF00C0FFu, 0xFFFFC000u};
static const float k_depth_z[LAZ_DEPTH_QUADS] = {0.25f, 0.75f};

static C3D_Tex g_tex[LAZ_TEX_COUNT];
static DVLB_s *g_dvlb;
static shaderProgram_s g_program;
static int g_uloc;
static quad_vertex *g_vbo;
static int g_tex_up, g_shader_up;  // g_tex_up: how many textures exist

// One quad as a strip. t = 1 at the top, so the first row of a texture's memory is the quad's top row.
static void set_quad(quad_vertex *v, float x, float y, float w, float h, float z)
{
    assert(v != NULL && w > 0.0f && h > 0.0f);
    for (int i = 0; i < LAZ_QUAD_VERTS; i++) {
        const float s = (float)(i & 1);
        const float t = (float)(i >> 1);
        v[i] = (quad_vertex){x + s * w, y + t * h, z, s, t, 0.0f};
    }
}

static void quads_init(void)
{
    assert(g_vbo != NULL);
    for (int n = 0; n < LAZ_TEX_COUNT; n++) {
        set_quad(g_vbo + n * LAZ_QUAD_VERTS, (float)(LAZ_TEX_X + n % LAZ_TEX_COLS * LAZ_GRID_W),
                 (float)(LAZ_TEX_Y + n / LAZ_TEX_COLS * LAZ_GRID_H), (float)LAZ_TEX_W, (float)LAZ_TEX_H, 0.5f);
    }
    for (int n = 0; n < LAZ_DEPTH_QUADS; n++) {
        set_quad(g_vbo + (LAZ_TEX_COUNT + n) * LAZ_QUAD_VERTS, (float)(LAZ_TEX_X + n * LAZ_GRID_W),
                 (float)LAZ_DEPTH_Y, (float)LAZ_DEPTH_SIDE, (float)LAZ_DEPTH_SIDE, k_depth_z[n]);
    }
}

static int textures_make(void)
{
    uint8_t *data[LAZ_TEX_COUNT];
    assert(g_tex_up == 0);
    for (int f = 0; f < LAZ_TEX_COUNT; f++) {
        // the format ids are GPU_TEXCOLOR's values
        if (!C3D_TexInit(&g_tex[f], LAZ_TEX_W, LAZ_TEX_H, (GPU_TEXCOLOR)f)) {
            return -1;
        }
        g_tex_up = f + 1;
        assert(g_tex[f].size == texfill_size((unsigned)f));
        if (g_tex[f].size != texfill_size((unsigned)f)) {
            return -1;
        }
        data[f] = g_tex[f].data;
    }
    texfill_all(data);
    for (int f = 0; f < LAZ_TEX_COUNT; f++) {
        if (R_FAILED(GSPGPU_FlushDataCache(data[f], g_tex[f].size))) {
            return -1;
        }
        C3D_TexSetFilter(&g_tex[f], GPU_NEAREST, GPU_NEAREST);
        C3D_TexSetWrap(&g_tex[f], GPU_CLAMP_TO_EDGE, GPU_CLAMP_TO_EDGE);
    }
    return 0;
}

int textures_init(void)
{
    const size_t bytes = sizeof(quad_vertex) * LAZ_QUADS * LAZ_QUAD_VERTS;
    g_dvlb = DVLB_ParseFile((u32 *)vshader_cube_shbin, vshader_cube_shbin_size);
    if (g_dvlb == NULL) {
        return -1;
    }
    shaderProgramInit(&g_program);
    g_shader_up = 1;
    if (R_FAILED(shaderProgramSetVsh(&g_program, &g_dvlb->DVLE[0]))) {
        return -1;
    }
    g_uloc = shaderInstanceGetUniformLocation(g_program.vertexShader, "projection");
    g_vbo = linearAlloc(bytes);
    if (g_uloc < 0 || g_vbo == NULL) {
        return -1;
    }
    quads_init();
    return textures_make();
}

// Stage 0 takes one source as it is; citro2d's stages after it must pass that through.
static void set_stages(GPU_TEVSRC source, u32 constant)
{
    C3D_TexEnv *env = C3D_GetTexEnv(0);
    assert(env != NULL);
    C3D_TexEnvInit(env);
    C3D_TexEnvSrc(env, C3D_Both, source, 0, 0);
    C3D_TexEnvFunc(env, C3D_Both, GPU_REPLACE);
    C3D_TexEnvColor(env, constant);
    for (int i = 1; i < LAZ_TEV_STAGES_USED; i++) {
        C3D_TexEnvInit(C3D_GetTexEnv(i));
    }
}

void textures_draw(const C3D_Mtx *projection)
{
    assert(projection != NULL && g_vbo != NULL && g_tex_up == LAZ_TEX_COUNT);
    C3D_BindProgram(&g_program);
    C3D_AttrInfo *attr = C3D_GetAttrInfo();
    AttrInfo_Init(attr);
    AttrInfo_AddLoader(attr, 0, GPU_FLOAT, 3);
    AttrInfo_AddLoader(attr, 1, GPU_FLOAT, 3);
    C3D_BufInfo *buf = C3D_GetBufInfo();
    BufInfo_Init(buf);
    BufInfo_Add(buf, g_vbo, sizeof(quad_vertex), 2, 0x10);
    C3D_CullFace(GPU_CULL_NONE);
    C3D_FVUnifMtx4x4(GPU_VERTEX_SHADER, g_uloc, projection);
    set_stages(GPU_TEXTURE0, 0xFFFFFFFFu);
    C3D_DepthTest(false, GPU_ALWAYS, GPU_WRITE_COLOR);
    for (int n = 0; n < LAZ_TEX_COUNT; n++) {
        C3D_TexBind(0, &g_tex[n]);
        C3D_DrawArrays(GPU_TRIANGLE_STRIP, n * LAZ_QUAD_VERTS, LAZ_QUAD_VERTS);
    }
    C3D_DepthTest(true, GPU_GEQUAL, GPU_WRITE_ALL);  // larger is nearer; the clear value is 0
    for (int n = 0; n < LAZ_DEPTH_QUADS; n++) {
        set_stages(GPU_CONSTANT, k_depth_abgr[n]);
        C3D_DrawArrays(GPU_TRIANGLE_STRIP, (LAZ_TEX_COUNT + n) * LAZ_QUAD_VERTS, LAZ_QUAD_VERTS);
    }
    C3D_TexBind(0, NULL);  // citro2d draws next
}

void textures_exit(void)
{
    if (g_vbo != NULL) {
        linearFree(g_vbo);
        g_vbo = NULL;
    }
    for (int f = 0; f < g_tex_up; f++) {
        C3D_TexDelete(&g_tex[f]);
    }
    g_tex_up = 0;
    if (g_shader_up) {
        shaderProgramFree(&g_program);
        DVLB_Free(g_dvlb);
        g_shader_up = 0;
    }
}
