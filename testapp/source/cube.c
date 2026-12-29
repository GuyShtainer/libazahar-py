// SPDX-License-Identifier: GPL-3.0-or-later
#include "cube.h"

#include <3ds.h>
#include <assert.h>
#include <string.h>

#include "vshader_cube_shbin.h"

enum { LAZ_CUBE_FACES = 6, LAZ_CUBE_SIDE = 8, LAZ_CUBE_VERTS = 4 };

typedef struct {
    float x, y, z;
    float s, t, r;
} cube_vertex;

// GPU_RGBA8 words (0xRRGGBBAA, so A B G R in memory), in face order +X -X +Y -Y +Z -Z.
static const u32 k_face_rgba[LAZ_CUBE_FACES] = {
    0xFF0000FFu, 0x00FF00FFu, 0x0000FFFFu, 0xFFFF00FFu, 0xFF00FFFFu, 0x00FFFFFFu,
};

#ifndef LAZ_CUBE_DX
#define LAZ_CUBE_DX 0.0f  // the build variant "changed" (testapp/Makefile) moves this quad by 20 pixels
#endif

// A 64 x 64 square left of the triangle, clear of the markers and the counter; it looks into the +Z face.
static const cube_vertex k_quad[LAZ_CUBE_VERTS] = {
    {40.0f + LAZ_CUBE_DX, 88.0f, 0.5f, -0.5f, -0.5f, 1.0f},
    {104.0f + LAZ_CUBE_DX, 88.0f, 0.5f, 0.5f, -0.5f, 1.0f},
    {40.0f + LAZ_CUBE_DX, 152.0f, 0.5f, -0.5f, 0.5f, 1.0f},
    {104.0f + LAZ_CUBE_DX, 152.0f, 0.5f, 0.5f, 0.5f, 1.0f},
};

static C3D_Tex g_tex;
static C3D_TexCube g_faces;
static DVLB_s *g_dvlb;
static shaderProgram_s g_program;
static int g_uloc;
static cube_vertex *g_vbo;
static int g_tex_up, g_shader_up;

static int texture_init(void)
{
    if (!C3D_TexInitCube(&g_tex, &g_faces, LAZ_CUBE_SIDE, LAZ_CUBE_SIDE, GPU_RGBA8)) {
        return -1;
    }
    g_tex_up = 1;
    for (int face = 0; face < LAZ_CUBE_FACES; face++) {
        u32 size = 0;
        u32 *p = C3D_TexCubeGetImagePtr(&g_tex, (GPU_TEXFACE)face, 0, &size);
        assert(size == LAZ_CUBE_SIDE * LAZ_CUBE_SIDE * sizeof(u32));
        if (p == NULL) {
            return -1;
        }
        // one colour, so the GPU's tiled texel order does not matter
        for (u32 i = 0; i < size / sizeof(u32); i++) {
            p[i] = k_face_rgba[face];
        }
        if (R_FAILED(GSPGPU_FlushDataCache(p, size))) {
            return -1;
        }
    }
    C3D_TexSetFilter(&g_tex, GPU_NEAREST, GPU_NEAREST);
    C3D_TexSetWrap(&g_tex, GPU_CLAMP_TO_EDGE, GPU_CLAMP_TO_EDGE);
    return 0;
}

int cube_init(void)
{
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
    g_vbo = linearAlloc(sizeof(k_quad));
    if (g_uloc < 0 || g_vbo == NULL) {
        return -1;
    }
    memcpy(g_vbo, k_quad, sizeof(k_quad));
    return texture_init();
}

void cube_draw(const C3D_Mtx *projection)
{
    assert(projection != NULL && g_vbo != NULL && g_tex_up);
    C3D_BindProgram(&g_program);
    C3D_AttrInfo *attr = C3D_GetAttrInfo();
    AttrInfo_Init(attr);
    AttrInfo_AddLoader(attr, 0, GPU_FLOAT, 3);
    AttrInfo_AddLoader(attr, 1, GPU_FLOAT, 3);
    C3D_BufInfo *buf = C3D_GetBufInfo();
    BufInfo_Init(buf);
    BufInfo_Add(buf, g_vbo, sizeof(cube_vertex), 2, 0x10);
    C3D_TexBind(0, &g_tex);
    C3D_TexEnv *env = C3D_GetTexEnv(0);
    C3D_TexEnvInit(env);
    C3D_TexEnvSrc(env, C3D_Both, GPU_TEXTURE0, 0, 0);
    C3D_TexEnvFunc(env, C3D_Both, GPU_REPLACE);
    C3D_DepthTest(false, GPU_ALWAYS, GPU_WRITE_COLOR);
    C3D_CullFace(GPU_CULL_NONE);
    C3D_FVUnifMtx4x4(GPU_VERTEX_SHADER, g_uloc, projection);
    C3D_DrawArrays(GPU_TRIANGLE_STRIP, 0, LAZ_CUBE_VERTS);
    C3D_TexBind(0, NULL);  // citro2d draws next
}

void cube_exit(void)
{
    if (g_vbo != NULL) {
        linearFree(g_vbo);
        g_vbo = NULL;
    }
    if (g_tex_up) {
        C3D_TexDelete(&g_tex);
        g_tex_up = 0;
    }
    if (g_shader_up) {
        shaderProgramFree(&g_program);
        DVLB_Free(g_dvlb);
        g_shader_up = 0;
    }
}
