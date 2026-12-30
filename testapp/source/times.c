// SPDX-License-Identifier: GPL-3.0-or-later
// Phase 54 (docs/plans/phase-54.md, section 6): SD card and drawing times. The rows are the ones a real console was
// timed with: whole file jobs, and a 400 x 240 frame that is cleared, drawn and copied to the top screen.
#include "times.h"

#include <3ds.h>
#include <assert.h>
#include <citro2d.h>
#include <citro3d.h>
#include <stdlib.h>
#include <string.h>

#include "laz_limits.h"
#include "vshader_shbin.h"

enum {
    LAZ_KB = 1024,
    LAZ_BIG = 1024 * LAZ_KB,
    LAZ_TRIS = 20000,
    LAZ_MIX_DRAWS = 10,        // of LAZ_TRIS each: 200,000 triangles
    LAZ_CALLS = 1000,
    LAZ_SIGNAL_POLLS = 100000, // of 10 us: give up after a second
    LAZ_EVENTS = 4,            // PSC0, PSC1, P3D, PPF
    LAZ_CMD_BYTES = 0x80000,
};

enum SdWord {
    SW_DONE = 0,
    SW_PHASE,      // 1 while writing, 2 while reading, 3 after
    SW_W4K, SW_W64K, SW_W1M, SW_R4K, SW_R64K, SW_R1M,
    SW_FILE5K,     // open, write 5 KB, close
    SW_STAT,       // open, size, close
    SW_W0, SW_W0_RC,      // a write of 0 bytes to an open file
    SW_BADW, SW_BADW_RC,  // a write to a file opened for reading
    SW_FAILED,     // calls that had to succeed and did not
    SW_COUNT,
};

// wakes=1. The names and places are what tests/python/test_p54_wakes.py reads.
enum WakeWord {
    WK_DONE = 0,
    WK_PHASE,              // 1 while the second signalled wait sleeps, 2 after
    WK_ALL_RC,             // a wait of 20 ms, every waiter signalled after 2 ms
    WK_ONE_RC, WK_ONE,     // then a decrementing wait of 1 s, one waiter signalled after 100 ms; and its ticks
    WK_OUT_RC, WK_OUT,     // a wait of 5 ms that nobody signals
    WK_NOSLEEP_RC,         // a timed call whose value does not make it sleep
    WK_SHORT, WK_SHORT_GOT,        // a read into 1 MB of a file of 10 bytes: ticks, bytes
    WK_END, WK_END_GOT,            // a read at its end
    WK_FAILED,             // calls that had to succeed and did not
    WK_BADOPEN_RC,         // an open on an archive handle that does not exist, made after word 0; all ones until back
    WK_COUNT,
};

enum GpuWord {
    GW_DONE = 0,
    GW_TRI1000, GW_TRI5000, GW_TRI20000,  // the frame's drawing time (C3D_GetDrawingTime), in ticks
    GW_CLEAR, GW_CALLS1000, GW_QUAD1, GW_QUAD4, GW_QUAD16,
    GW_FILL_VRAM, GW_FILL_LINEAR,         // 1 MB, from the call to its signal
    GW_COPY400, GW_COPY512,               // video memory to a screen's format
    GW_TILE400, GW_TILE512,               // linear into tiled form
    GW_FILL_TWO,                          // one command with 1 MB and 256 KB
    GW_QUEUED,     // clear, 20,000 triangles and screen copy sent at once: from the clear to the last signal
    GW_ORDER,      // their signals in the order they came, 4 bits each, the first highest: 1 PSC0 2 PSC1 3 P3D 4 PPF
    GW_FAILED,     // signals that did not come, and buffers that could not be made
    GW_COUNT,
};

typedef struct {
    float x, y, z;
} vertex;

static volatile uint32_t g_sd[SW_COUNT];
static volatile uint32_t g_gpu[GW_COUNT];
static volatile uint32_t g_wake[WK_COUNT];
static volatile uint32_t g_mix;

static volatile uint32_t g_seen[LAZ_EVENTS];
static volatile uint64_t g_at[LAZ_EVENTS];
static volatile uint32_t g_order;
static C3D_RenderTarget *g_target;
static C3D_RenderTarget *g_mix_target;
static DVLB_s *g_dvlb;
static shaderProgram_s g_program;
static C3D_Mtx g_projection;
static int g_uloc;
static vertex *g_tris;
static C3D_Tex g_layer;
static const Tex3DS_SubTexture k_whole = {256, 256, 0.0f, 1.0f, 1.0f, 0.0f};

// ---------------------------------------------------------------------------------------------------- the SD card

static void sd_check(Result rc)
{
    if (R_FAILED(rc)) {
        g_sd[SW_FAILED]++;
    }
}

static Result file_open(Handle *h, FS_Archive sd, const char *path, u32 flags)
{
    return FSUSER_OpenFile(h, sd, fsMakePath(PATH_ASCII, path), flags, 0);
}

// Make, write and close a new file: the ticks of the whole job.
static uint32_t sd_write(FS_Archive sd, const char *path, const void *data, u32 size)
{
    Handle h = 0;
    u32 done = 0;
    (void)FSUSER_DeleteFile(sd, fsMakePath(PATH_ASCII, path));  // absent is fine
    const u64 start = svcGetSystemTick();
    Result rc = file_open(&h, sd, path, FS_OPEN_CREATE | FS_OPEN_WRITE);
    if (R_SUCCEEDED(rc)) {
        sd_check(FSFILE_Write(h, &done, 0, data, size, 0));
        sd_check(FSFILE_Close(h));
    }
    const u64 end = svcGetSystemTick();
    sd_check(rc);
    if (done != size) {
        g_sd[SW_FAILED]++;
    }
    return (uint32_t)(end - start);
}

static uint32_t sd_read(FS_Archive sd, const char *path, void *data, u32 size)
{
    Handle h = 0;
    u32 done = 0;
    const u64 start = svcGetSystemTick();
    Result rc = file_open(&h, sd, path, FS_OPEN_READ);
    if (R_SUCCEEDED(rc)) {
        sd_check(FSFILE_Read(h, &done, 0, data, size));
        sd_check(FSFILE_Close(h));
    }
    const u64 end = svcGetSystemTick();
    sd_check(rc);
    if (done != size) {
        g_sd[SW_FAILED]++;
    }
    return (uint32_t)(end - start);
}

static uint32_t sd_stat(FS_Archive sd, const char *path)
{
    Handle h = 0;
    u64 size = 0;
    const u64 start = svcGetSystemTick();
    Result rc = file_open(&h, sd, path, FS_OPEN_READ);
    if (R_SUCCEEDED(rc)) {
        sd_check(FSFILE_GetSize(h, &size));
        sd_check(FSFILE_Close(h));
    }
    const u64 end = svcGetSystemTick();
    sd_check(rc);
    return (uint32_t)(end - start);
}

// The two odd writes: 0 bytes (it must come back), and one the file's mode refuses.
static void sd_odd_writes(FS_Archive sd, const void *data)
{
    static const struct {
        u32 flags, size;
        int ticks, rc;
    } odd[] = {{FS_OPEN_WRITE, 0, SW_W0, SW_W0_RC}, {FS_OPEN_READ, 16, SW_BADW, SW_BADW_RC}};
    for (int i = 0; i < 2; i++) {
        Handle h = 0;
        u32 done = 0;
        const Result open = file_open(&h, sd, "/testapp/t4k.bin", odd[i].flags);
        sd_check(open);
        if (R_FAILED(open)) {
            continue;
        }
        const u64 start = svcGetSystemTick();
        const Result rc = FSFILE_Write(h, &done, 0, data, odd[i].size, 0);
        g_sd[odd[i].ticks] = (uint32_t)(svcGetSystemTick() - start);
        g_sd[odd[i].rc] = (uint32_t)rc;
        sd_check(FSFILE_Close(h));
    }
}

void sdtime_run(void)
{
    static const char *const paths[] = {"/testapp/t4k.bin", "/testapp/t64k.bin", "/testapp/t1m.bin",
                                        "/testapp/t5k.bin"};
    static const u32 sizes[] = {4 * LAZ_KB, 64 * LAZ_KB, LAZ_BIG, 5 * LAZ_KB};
    FS_Archive sd = 0;
    words_log("sdtime", g_sd, SW_COUNT);
    uint8_t *data = malloc(LAZ_BIG);
    if (data == NULL || R_FAILED(FSUSER_OpenArchive(&sd, ARCHIVE_SDMC, fsMakePath(PATH_EMPTY, "")))) {
        free(data);
        return;  // word 0 stays 0: the test sees it
    }
    memset(data, 0x5A, LAZ_BIG);
    g_sd[SW_PHASE] = 1;
    for (int i = 0; i < 3; i++) {
        g_sd[SW_W4K + i] = sd_write(sd, paths[i], data, sizes[i]);
    }
    g_sd[SW_FILE5K] = sd_write(sd, paths[3], data, sizes[3]);
    g_sd[SW_PHASE] = 2;
    for (int i = 0; i < 3; i++) {
        g_sd[SW_R4K + i] = sd_read(sd, paths[i], data, sizes[i]);
    }
    g_sd[SW_STAT] = sd_stat(sd, paths[3]);
    sd_odd_writes(sd, data);
    g_sd[SW_PHASE] = 3;
    for (int i = 0; i < 4; i++) {
        (void)FSUSER_DeleteFile(sd, fsMakePath(PATH_ASCII, paths[i]));
    }
    (void)FSUSER_CloseArchive(sd);
    free(data);
    g_sd[SW_DONE] = LAZ_WORDS_DONE;
}

// ------------------------------------------------------------------------------------------------------- the wakes

typedef struct {
    Handle arbiter;
    s32 *address;
    s64 after_ns;
    s32 count;   // waiters to wake; negative: all
} signaller;

static void signal_later(void *arg)
{
    const signaller *s = arg;
    svcSleepThread(s->after_ns);
    (void)svcArbitrateAddress(s->arbiter, (u32)s->address, ARBITRATION_SIGNAL, s->count, 0);
}

// One timed wait that a second thread ends: the wait's result and its ticks.
static void signalled_wait(Handle arbiter, ArbitrationType type, s64 timeout_ns, signaller *s, int rc, int ticks)
{
    s32 priority = 0x30;
    (void)svcGetThreadPriority(&priority, CUR_THREAD_HANDLE);
    s->arbiter = arbiter;
    Thread helper = threadCreate(signal_later, s, 0x1000, priority - 1, -2, false);
    if (helper == NULL) {
        g_wake[WK_FAILED]++;
        return;
    }
    const u64 start = svcGetSystemTick();
    g_wake[rc] = (uint32_t)svcArbitrateAddress(arbiter, (u32)s->address, type, 1, timeout_ns);
    if (ticks >= 0) {
        g_wake[ticks] = (uint32_t)(svcGetSystemTick() - start);
    }
    (void)threadJoin(helper, U64_MAX);
    threadFree(helper);
}

static void timed_waits(void)
{
    static s32 address;
    static signaller all = {0, &address, 2000000LL, -1};
    static signaller one = {0, &address, 100000000LL, 1};
    Handle arbiter = 0;
    if (R_FAILED(svcCreateAddressArbiter(&arbiter))) {
        g_wake[WK_FAILED]++;
        return;
    }
    address = 0;
    signalled_wait(arbiter, ARBITRATION_WAIT_IF_LESS_THAN_TIMEOUT, 20000000LL, &all, WK_ALL_RC, -1);
    // at once, past the 20 ms of the first: a wake-up left over from it would end this one early
    g_wake[WK_PHASE] = 1;
    signalled_wait(arbiter, ARBITRATION_DECREMENT_AND_WAIT_IF_LESS_THAN_TIMEOUT, 1000000000LL, &one, WK_ONE_RC,
                   WK_ONE);
    g_wake[WK_PHASE] = 2;
    address = 0;
    const u64 start = svcGetSystemTick();
    g_wake[WK_OUT_RC] = (uint32_t)svcArbitrateAddress(arbiter, (u32)&address,
                                                      ARBITRATION_WAIT_IF_LESS_THAN_TIMEOUT, 1, 5000000LL);
    g_wake[WK_OUT] = (uint32_t)(svcGetSystemTick() - start);
    g_wake[WK_NOSLEEP_RC] = (uint32_t)svcArbitrateAddress(arbiter, (u32)&address,
                                                          ARBITRATION_WAIT_IF_LESS_THAN_TIMEOUT, 0, 5000000LL);
    (void)svcCloseHandle(arbiter);
}

// One read into 1 MB at `offset` of the 10-byte file: its ticks, and the bytes it got.
static void timed_read(FS_Archive sd, u64 offset, void *data, int ticks, int got)
{
    Handle h = 0;
    u32 done = 0;
    if (R_FAILED(file_open(&h, sd, "/testapp/wakes.dat", FS_OPEN_READ))) {
        g_wake[WK_FAILED]++;
        return;
    }
    const u64 start = svcGetSystemTick();
    const Result rc = FSFILE_Read(h, &done, offset, data, LAZ_BIG);
    g_wake[ticks] = (uint32_t)(svcGetSystemTick() - start);
    g_wake[got] = done;
    if (R_FAILED(rc)) {
        g_wake[WK_FAILED]++;
    }
    (void)FSFILE_Close(h);
}

static void short_reads(FS_Archive sd, uint8_t *data)
{
    Handle h = 0;
    u32 done = 0;
    if (R_FAILED(file_open(&h, sd, "/testapp/wakes.dat", FS_OPEN_CREATE | FS_OPEN_WRITE)) ||
        R_FAILED(FSFILE_Write(h, &done, 0, "ten bytes.", 10, FS_WRITE_FLUSH)) || R_FAILED(FSFILE_Close(h))) {
        g_wake[WK_FAILED]++;
        return;
    }
    timed_read(sd, 0, data, WK_SHORT, WK_SHORT_GOT);
    timed_read(sd, 10, data, WK_END, WK_END_GOT);
    (void)FSUSER_DeleteFile(sd, fsMakePath(PATH_ASCII, "/testapp/wakes.dat"));
}

void wakes_run(void)
{
    FS_Archive sd = 0;
    g_wake[WK_BADOPEN_RC] = 0xFFFFFFFFu;
    words_log("wakes", g_wake, WK_COUNT);
    timed_waits();
    uint8_t *data = malloc(LAZ_BIG);
    if (data == NULL || R_FAILED(FSUSER_OpenArchive(&sd, ARCHIVE_SDMC, fsMakePath(PATH_EMPTY, "")))) {
        free(data);
        return;  // word 0 stays 0: the test sees it
    }
    short_reads(sd, data);
    (void)FSUSER_CloseArchive(sd);
    free(data);
    g_wake[WK_DONE] = LAZ_WORDS_DONE;
    // last: a core without patch 0065 never answers this one
    Handle none = 0;
    const FS_Archive gone = 0x1234567812345678ULL;
    g_wake[WK_BADOPEN_RC] = (uint32_t)file_open(&none, gone, "/testapp/wakes.dat", FS_OPEN_READ);
}

// ---------------------------------------------------------------------------------------------------- the signals

static void on_signal(void *which)
{
    const uint32_t i = (uint32_t)(uintptr_t)which;
    g_at[i] = svcGetSystemTick();
    g_order = g_order << 4 | (i + 1u);
    __atomic_fetch_add(&g_seen[i], 1u, __ATOMIC_SEQ_CST);
}

static const GSPGPU_Event k_events[LAZ_EVENTS] = {GSPGPU_EVENT_PSC0, GSPGPU_EVENT_PSC1, GSPGPU_EVENT_P3D,
                                                  GSPGPU_EVENT_PPF};

static void signals_listen(int on)
{
    for (int i = 0; i < LAZ_EVENTS; i++) {
        gspSetEventCallback(k_events[i], on ? on_signal : NULL, (void *)(uintptr_t)i, false);
    }
}

static void signals_clear(void)
{
    for (int i = 0; i < LAZ_EVENTS; i++) {
        g_seen[i] = 0;
        g_at[i] = 0;
    }
    g_order = 0;
}

// Wait for one signal of event i since signals_clear; returns its ticks after `start`.
static uint32_t signal_after(int i, u64 start)
{
    for (int n = 0; n < LAZ_SIGNAL_POLLS; n++) {
        if (__atomic_load_n(&g_seen[i], __ATOMIC_SEQ_CST) != 0u) {
            return (uint32_t)(g_at[i] - start);
        }
        svcSleepThread(10000);
    }
    g_gpu[GW_FAILED]++;
    return 0;
}

enum { LAZ_PSC0 = 0, LAZ_PSC1 = 1, LAZ_P3D = 2, LAZ_PPF = 3 };

// ------------------------------------------------------------------------------- fills and copies, without citro3d

static uint32_t time_fill(void *buf, u32 size)
{
    signals_clear();
    const u64 start = svcGetSystemTick();
    (void)GX_MemoryFill(buf, 0x11223344u, (u32 *)(void *)((u8 *)buf + size), GX_FILL_TRIGGER | GX_FILL_32BIT_DEPTH,
                        NULL, 0, NULL, 0);
    return signal_after(LAZ_PSC0, start);
}

// Two buffers in one command, the larger first: the time until the command's one signal (GSP sends PSC0 for both).
static uint32_t time_fill_two(void *big, u32 big_size, void *small, u32 small_size)
{
    signals_clear();
    const u64 start = svcGetSystemTick();
    (void)GX_MemoryFill(big, 0x11223344u, (u32 *)(void *)((u8 *)big + big_size),
                        GX_FILL_TRIGGER | GX_FILL_32BIT_DEPTH, small, 0x55667788u,
                        (u32 *)(void *)((u8 *)small + small_size), GX_FILL_TRIGGER | GX_FILL_32BIT_DEPTH);
    const uint32_t ticks = signal_after(LAZ_PSC0, start);
    svcSleepThread(20000000);  // a second signal, where one comes, is not the next test's
    return ticks;
}

static uint32_t time_copy(void *in, void *out, u32 w, u32 h, u32 flags)
{
    signals_clear();
    const u64 start = svcGetSystemTick();
    (void)GX_DisplayTransfer(in, GX_BUFFER_DIM(h, w), out, GX_BUFFER_DIM(h, w), flags);
    return signal_after(LAZ_PPF, start);
}

static void gx_rows(void)
{
    const u32 to_screen = GX_TRANSFER_IN_FORMAT(GX_TRANSFER_FMT_RGBA8) | GX_TRANSFER_OUT_FORMAT(GX_TRANSFER_FMT_RGB8);
    const u32 to_tiled = GX_TRANSFER_FLIP_VERT(1) | GX_TRANSFER_OUT_TILED(1) |
                         GX_TRANSFER_IN_FORMAT(GX_TRANSFER_FMT_RGBA8) |
                         GX_TRANSFER_OUT_FORMAT(GX_TRANSFER_FMT_RGBA8);
    void *vram = vramAlloc(LAZ_BIG);
    void *in = linearAlloc(LAZ_BIG);
    void *out = linearAlloc(LAZ_BIG);
    if (vram == NULL || in == NULL || out == NULL) {
        g_gpu[GW_FAILED]++;
    } else {
        memset(in, 0x33, LAZ_BIG);
        (void)GSPGPU_FlushDataCache(in, LAZ_BIG);
        g_gpu[GW_FILL_VRAM] = time_fill(vram, LAZ_BIG);
        g_gpu[GW_FILL_LINEAR] = time_fill(out, LAZ_BIG);
        g_gpu[GW_FILL_TWO] = time_fill_two(out, LAZ_BIG, in, 256 * LAZ_KB);
        g_gpu[GW_COPY400] = time_copy(vram, out, 400, 240, to_screen);
        g_gpu[GW_COPY512] = time_copy(vram, out, 512, 256, to_screen);
        g_gpu[GW_TILE400] = time_copy(in, out, 400, 240, to_tiled);
        g_gpu[GW_TILE512] = time_copy(in, out, 512, 256, to_tiled);
    }
    linearFree(out);
    linearFree(in);
    vramFree(vram);
}

// --------------------------------------------------------------------------------------------------------- frames

// The shader of scene3d (position, one fixed colour) and LAZ_TRIS triangles of about 4 pixels.
static int mesh_up(void)
{
    g_dvlb = DVLB_ParseFile((u32 *)vshader_shbin, vshader_shbin_size);
    g_tris = linearAlloc(sizeof(vertex) * 3u * LAZ_TRIS);
    if (g_dvlb == NULL || g_tris == NULL) {
        return -1;
    }
    shaderProgramInit(&g_program);
    if (R_FAILED(shaderProgramSetVsh(&g_program, &g_dvlb->DVLE[0]))) {
        return -1;
    }
    g_uloc = shaderInstanceGetUniformLocation(g_program.vertexShader, "projection");
    Mtx_OrthoTilt(&g_projection, 0.0, 400.0, 0.0, 240.0, 0.0, 1.0, true);
    for (int i = 0; i < LAZ_TRIS; i++) {
        const float x = (float)(i % 100) * 4.0f;
        const float y = (float)(i / 100 % 60) * 4.0f;
        vertex *v = g_tris + i * 3;
        v[0] = (vertex){x, y, 0.5f};
        v[1] = (vertex){x + 3.0f, y, 0.5f};
        v[2] = (vertex){x, y + 3.0f, 0.5f};
    }
    (void)GSPGPU_FlushDataCache(g_tris, sizeof(vertex) * 3u * LAZ_TRIS);
    return g_uloc >= 0 ? 0 : -1;
}

static void mesh_down(void)
{
    if (g_dvlb != NULL) {
        shaderProgramFree(&g_program);
        DVLB_Free(g_dvlb);
        g_dvlb = NULL;
    }
    linearFree(g_tris);
    g_tris = NULL;
}

static void mesh_bind(void)
{
    C3D_BindProgram(&g_program);
    C3D_AttrInfo *attr = C3D_GetAttrInfo();
    AttrInfo_Init(attr);
    AttrInfo_AddLoader(attr, 0, GPU_FLOAT, 3);
    AttrInfo_AddFixed(attr, 1);
    C3D_FixedAttribSet(1, 0.2f, 0.8f, 0.4f, 1.0f);
    C3D_BufInfo *buf = C3D_GetBufInfo();
    BufInfo_Init(buf);
    BufInfo_Add(buf, g_tris, sizeof(vertex), 1, 0x0);
    C3D_TexEnv *env = C3D_GetTexEnv(0);
    C3D_TexEnvInit(env);
    C3D_TexEnvSrc(env, C3D_Both, GPU_PRIMARY_COLOR, 0, 0);
    C3D_TexEnvFunc(env, C3D_Both, GPU_REPLACE);
    C3D_DepthTest(false, GPU_ALWAYS, GPU_WRITE_COLOR);
    C3D_CullFace(GPU_CULL_NONE);
    C3D_FVUnifMtx4x4(GPU_VERTEX_SHADER, g_uloc, &g_projection);
}

typedef struct {
    int word, triangles, calls, layers;
} frame_row;

// One frame: clear the top screen's target, then `calls` draws of `triangles` triangles, or `layers` full screens.
static void draw_row(const frame_row *row)
{
    C3D_RenderTargetClear(g_target, C3D_CLEAR_ALL, 0x202020FFu, 0);
    C3D_FrameDrawOn(g_target);
    if (row->triangles > 0) {
        mesh_bind();
        for (int i = 0; i < row->calls; i++) {
            C3D_DrawArrays(GPU_TRIANGLES, 0, row->triangles * 3);
        }
    }
    if (row->layers > 0) {
        const C2D_Image image = {&g_layer, &k_whole};
        C2D_Prepare();
        C2D_SceneBegin(g_target);
        for (int i = 0; i < row->layers; i++) {
            C2D_DrawImageAt(image, 0.0f, 0.0f, 0.0f, NULL, 400.0f / 256.0f, 240.0f / 256.0f);
        }
        C2D_Flush();
    }
}

static uint32_t drawing_ticks(void)
{
    return (uint32_t)(C3D_GetDrawingTime() * (float)CPU_TICKS_PER_MSEC + 0.5f);
}

// The second of two equal frames: the drawing time citro3d has when the third one begins.
static void time_frame(const frame_row *row)
{
    for (int i = 0; i < 3; i++) {
        (void)C3D_FrameBegin(0);  // without SYNCDRAW it returns when the frame before is drawn
        if (i == 2) {
            g_gpu[row->word] = drawing_ticks();
        }
        draw_row(row);
        C3D_FrameEnd(0);
    }
    (void)C3D_FrameBegin(0);
    C3D_FrameEnd(0);
}

// Clear, 20,000 triangles and the screen copy, none waited for: ticks from the clear to the copy's signal.
static void time_queued(void)
{
    static const frame_row row = {GW_QUEUED, LAZ_TRIS, 1, 0};
    (void)C3D_FrameBegin(0);
    signals_listen(1);
    signals_clear();
    const u64 start = svcGetSystemTick();
    draw_row(&row);
    C3D_FrameEnd(0);
    g_gpu[GW_QUEUED] = signal_after(LAZ_PPF, start);
    g_gpu[GW_ORDER] = g_order;
    signals_listen(0);
}

static void frame_rows(void)
{
    static const frame_row rows[] = {
        {GW_CLEAR, 0, 0, 0},         {GW_TRI1000, 1000, 1, 0},  {GW_TRI5000, 5000, 1, 0},
        {GW_TRI20000, LAZ_TRIS, 1, 0}, {GW_CALLS1000, 1, LAZ_CALLS, 0},
        {GW_QUAD1, 0, 0, 1},         {GW_QUAD4, 0, 0, 4},       {GW_QUAD16, 0, 0, 16},
    };
    if (!C3D_Init(LAZ_CMD_BYTES) || !C2D_Init(C2D_DEFAULT_MAX_OBJECTS)) {
        g_gpu[GW_FAILED]++;
        return;
    }
    g_target = C2D_CreateScreenTarget(GFX_TOP, GFX_LEFT);
    if (g_target == NULL || mesh_up() != 0 || !C3D_TexInit(&g_layer, 256, 256, GPU_RGBA8)) {
        g_gpu[GW_FAILED]++;
    } else {
        memset(g_layer.data, 0x7F, g_layer.size);
        C3D_TexFlush(&g_layer);
        for (size_t i = 0; i < sizeof(rows) / sizeof(rows[0]); i++) {
            time_frame(&rows[i]);
        }
        time_queued();
        (void)C3D_FrameBegin(0);
        C3D_FrameEnd(0);
        C3D_TexDelete(&g_layer);
    }
    mesh_down();
    C2D_Fini();
    C3D_Fini();
}

void gputime_run(void)
{
    words_log("gputime", g_gpu, GW_COUNT);
    signals_listen(1);
    gx_rows();
    signals_listen(0);
    frame_rows();
    g_gpu[GW_DONE] = LAZ_WORDS_DONE;
}

// ------------------------------------------------------------------------------------------- a draw and a write

static void on_mix_drawn(void *unused)
{
    (void)unused;
    __atomic_fetch_and(&g_mix, ~1u, __ATOMIC_SEQ_CST);
}

void mix_init(void)
{
    words_log("mix", &g_mix, 1);
    g_mix_target = C3D_RenderTargetCreate(240, 400, GPU_RB_RGBA8, -1);  // never shown
}

void mix_frame(void)
{
    Handle h = 0;
    FS_Archive sd = 0;
    u32 done = 0;
    const u32 size = 64 * LAZ_KB;
    uint8_t *data = calloc(1, size);
    if (data == NULL || g_mix_target == NULL || mesh_up() != 0) {
        free(data);
        return;
    }
    (void)C3D_FrameBegin(0);
    C3D_FrameDrawOn(g_mix_target);
    mesh_bind();
    for (int i = 0; i < LAZ_MIX_DRAWS; i++) {
        C3D_DrawArrays(GPU_TRIANGLES, 0, LAZ_TRIS * 3);
    }
    __atomic_store_n(&g_mix, 1u, __ATOMIC_SEQ_CST);
    gspSetEventCallback(GSPGPU_EVENT_P3D, on_mix_drawn, NULL, false);
    C3D_FrameEnd(0);
    __atomic_fetch_or(&g_mix, 2u, __ATOMIC_SEQ_CST);
    if (R_SUCCEEDED(FSUSER_OpenArchive(&sd, ARCHIVE_SDMC, fsMakePath(PATH_EMPTY, "")))) {
        if (R_SUCCEEDED(file_open(&h, sd, "/testapp/mix.bin", FS_OPEN_CREATE | FS_OPEN_WRITE))) {
            (void)FSFILE_Write(h, &done, 0, data, size, 0);
            (void)FSFILE_Close(h);
        }
        (void)FSUSER_CloseArchive(sd);
    }
    __atomic_fetch_and(&g_mix, ~2u, __ATOMIC_SEQ_CST);
    free(data);
}

void mix_exit(void)
{
    mesh_down();
    if (g_mix_target != NULL) {
        C3D_RenderTargetDelete(g_mix_target);
        g_mix_target = NULL;
    }
}
