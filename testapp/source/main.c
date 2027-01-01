// SPDX-License-Identifier: GPL-3.0-or-later
// libazahar-py test app. Behaviour is specified in docs/plans/phase-b.md section 3.
// The app never exits on a button (START included): it leaves on aptMainLoop() false, at exit_at, or at the frame cap.
#include <3ds.h>
#include <assert.h>
#include <citro3d.h>
#include <malloc.h>
#include <stdlib.h>
#include <string.h>

#include "align.h"
#include "cardwork.h"
#include "starve.h"
#include "control.h"
#include "cycles.h"
#include "draw2d.h"
#include "handover.h"
#include "hooks.h"
#include "hot.h"
#include "kbds.h"
#include "laz_limits.h"
#include "origin.h"
#include "pixels.h"
#include "cmdwords.h"
#include "record.h"
#include "scene3d.h"
#include "scroll.h"
#include "sdlog.h"
#include "stencil.h"
#include "sys.h"
#include "times.h"

enum {
    LAZ_FRAME_CAP = 100000000,
    LAZ_SPIN_WORDS = 16384,           // 64 KiB
    LAZ_SPIN_CHECK_EVERY = 1024,
    LAZ_SPIN_STEP_CAP = 50000000,
    LAZ_CONTROL_BUF = 1100,
    LAZ_CHEAT_EVERY = 30,
    LAZ_MOTION_EVERY = 10,
    LAZ_MIC_EVERY = 10,
    LAZ_MIC_BUF = 0x30000,            // the shared buffer: 0x1000-aligned, as micInit requires
    LAZ_HOOKS_MAX = 160,
    LAZ_ROOM_WAIT = 400,              // rooms=N: A opens the next door this many frames after entering a room
};

// Build variants of the same source (testapp/Makefile VARIANT=): 0 = the plain app.
#ifndef LAZ_SHIFT_EVERY
#define LAZ_SHIFT_EVERY 0             // shift: the loop lets one VBlank pass after every Nth frame
#endif

static laz_control g_ctl;
static laz_record g_record;       // global copy: step G reads it by address
static laz_record *g_heap_record;  // heap copy: same values, same frame
static volatile uint32_t g_cheat_word = 0x1A2B3C4Du;  // opt-in hook "cheatword": no record field holds this value
static volatile uint32_t g_vblank;
static uint32_t g_spin_buf[LAZ_SPIN_WORDS];
static uint32_t g_xorshift = 2463534242u;
static int g_irrst_on;  // key "irrst": 1 only when irrstInit() succeeded
static u8 *g_mic_buf;  // opt-in hook "mic" (laz-1200): NULL unless micInit succeeded
static uint32_t g_room = 1u;      // rooms=N: the room shown
static uint32_t g_room_entered;   // the first frame it was shown
static laz_scroll g_scroll;       // key "scroll"

// The one function pointer the app passes: libctru's GSP event thread calls this on every VBlank0.
// It is registered once at start, before citro3d exists (citro3d owns the single VBlank0 slot after C3D_Init).
static void on_vblank(void *unused)
{
    (void)unused;
    __atomic_fetch_add(&g_vblank, 1u, __ATOMIC_RELAXED);
}

static uint32_t vblank_now(void)
{
    return __atomic_load_n(&g_vblank, __ATOMIC_RELAXED);
}

static void put(const char *line, int len)
{
    if (len > 0) {
        (void)sdlog_line(line, len);  // a failed log write must not stop the app; the checker sees the gap
    }
}

static void put_event(const char *kind, uint32_t f, uint32_t v)
{
    char buf[LAZ_LOG_LINE_MAX];
    put(buf, record_fmt_event(buf, sizeof(buf), kind, f, v));
}

// Opt-in hook "mic": a 0x1000-aligned shared buffer, micInit, then looped PCM16 sampling at 32730 Hz.
static void mic_start(void)
{
    char buf[LAZ_LOG_LINE_MAX];
    g_mic_buf = memalign(0x1000, LAZ_MIC_BUF);
    if (g_mic_buf == NULL) {
        return;
    }
    memset(g_mic_buf, 0, LAZ_MIC_BUF);
    if (R_FAILED(micInit(g_mic_buf, LAZ_MIC_BUF))) {
        free(g_mic_buf);
        g_mic_buf = NULL;
        put(buf, record_fmt_event(buf, sizeof(buf), "mic init failed", 0, 0));
        return;
    }
    (void)MICU_StartSampling(MICU_ENCODING_PCM16_SIGNED, MICU_SAMPLE_RATE_32730, 0, micGetSampleDataSize(), true);
}

static void mic_stop(void)
{
    if (g_mic_buf != NULL) {
        (void)MICU_StopSampling();
        micExit();
        free(g_mic_buf);
        g_mic_buf = NULL;
    }
}

// What ir:rst itself reads (not hid): ZL, ZR and the C-stick of this frame.
static void hook_irrst(uint32_t f)
{
    char buf[LAZ_LOG_LINE_MAX];
    circlePosition stick = {0, 0};
    irrstScanInput();
    const u32 held = irrstKeysHeld();
    irrstCstickRead(&stick);
    put(buf, record_fmt_irrst(buf, sizeof(buf), f, (held & KEY_ZL) != 0, (held & KEY_ZR) != 0, stick.dx, stick.dy));
}

// The mic row: the last-sample offset, the first and the newest PCM16 sample, and the count of non-zero samples.
static void hook_mic(uint32_t f)
{
    char buf[LAZ_LOG_LINE_MAX];
    const uint32_t size = micGetSampleDataSize();
    const uint32_t count = size / 2u;
    const uint32_t off = micGetLastSampleOffset();
    const int16_t *s = (const int16_t *)(const void *)g_mic_buf;
    uint32_t n = 0;
    for (uint32_t i = 0; i < count; i++) {
        n += s[i] != 0;
    }
    const uint32_t newest = (off / 2u) % (count > 0 ? count : 1u);
    put(buf, record_fmt_mic(buf, sizeof(buf), f, off, count > 0 ? s[0] : 0, count > 0 ? s[newest] : 0, n));
}

static int app_init(void)
{
    char text[LAZ_CONTROL_BUF];
    char buf[LAZ_LOG_LINE_MAX];

    gfxInitDefault();
    // The right eye is only drawn when the stereo hook asks, so the control file is read first (control.txt needs
    // no graphics); gfxSet3D only has to come before the first frame is swapped.
    gspSetEventCallback(GSPGPU_EVENT_VBlank0, on_vblank, NULL, false);
    if (sdlog_init() != 0) {
        (void)svcOutputDebugString("testapp: SD archive failed", 26);
        return -1;
    }
    const uint32_t n = sdlog_read_control(text, sizeof(text));
    (void)control_parse(text, n, &g_ctl);
    if (sdlog_open() != 0) {
        (void)svcOutputDebugString("testapp: log open failed", 24);
        return -1;
    }
    if (g_ctl.motion) {
        (void)HIDUSER_EnableAccelerometer();
        (void)HIDUSER_EnableGyroscope();
    }
    if (g_ctl.stereo) {
        gfxSet3D(true);
    }
    hooks_init(g_ctl.home, g_ctl.bp, g_ctl.sys);
    if (g_ctl.fast) {
        osSetSpeedupEnable(true);  // New 3DS: 804 MHz and the L2 cache
    }
    if (g_ctl.mic) {
        mic_start();
    }
    g_heap_record = malloc(sizeof(*g_heap_record));
    if (g_heap_record == NULL) {
        return -1;
    }
    memset(g_heap_record, 0, sizeof(*g_heap_record));
    memset(&g_record, 0, sizeof(g_record));
    char hooks[LAZ_HOOKS_MAX];
    (void)control_hooks(&g_ctl, hooks, sizeof(hooks));
    put(buf, record_fmt_start(buf, sizeof(buf), (uintptr_t)&g_record, (uintptr_t)g_heap_record,
                              (unsigned)sizeof(laz_record), g_ctl.mode3d, g_ctl.break_at, g_ctl.exit_at,
                              g_ctl.ready_at, g_ctl.boot_frames, hooks));
    for (uint32_t i = 0; i < g_ctl.error_count && i < LAZ_CONTROL_MAX_LINES + 1u; i++) {
        put(buf, record_fmt_control_error(buf, sizeof(buf), g_ctl.error_line[i]));
    }
    sys_start(g_ctl.sys, g_ctl.sys_refuse);
    if (g_ctl.irrst) {  // after the start line, so the first line of the log stays "start"
        const Result rc = irrstInit();
        g_irrst_on = R_SUCCEEDED(rc);
        put(buf, record_fmt_irrst_start(buf, sizeof(buf), (uint32_t)rc));
    }
    return 0;
}

static uint32_t spin_checksum(void)
{
    uint32_t sum = 0;
    for (int i = 0; i < LAZ_SPIN_WORDS; i++) {
        sum = (sum << 1 | sum >> 31) ^ g_spin_buf[i];
    }
    return sum;
}

// One boot frame: a bounded xorshift loop over a 64 KiB buffer until the VBlank counter moves.
// Returns 1 if the step cap was hit. Assumption B4: libctru's GSP thread preempts us, so the counter moves.
static int spin_one_frame(void)
{
    assert(g_xorshift != 0);  // xorshift32 is stuck at zero
    const uint32_t start = vblank_now();
    uint32_t x = g_xorshift;
    for (uint32_t steps = 1; steps <= LAZ_SPIN_STEP_CAP; steps++) {
        x ^= x << 13;
        x ^= x >> 17;
        x ^= x << 5;
        g_spin_buf[x & (LAZ_SPIN_WORDS - 1)] += x;
        if (steps % LAZ_SPIN_CHECK_EVERY == 0 && vblank_now() != start) {
            g_xorshift = x;
            return 0;
        }
    }
    g_xorshift = x;
    return 1;
}

static void busy_boot(void)
{
    char buf[LAZ_LOG_LINE_MAX];
    int capped = 0;
    assert(g_ctl.boot_frames <= 10000u);
    for (uint32_t f = 1; f <= g_ctl.boot_frames && aptMainLoop(); f++) {
        if (spin_one_frame() && !capped) {
            capped = 1;
            put(buf, record_fmt_spin_cap(buf, sizeof(buf), f));
        }
        gfxFlushBuffers();
        gfxSwapBuffers();
    }
    if (g_ctl.boot_frames > 0) {
        put(buf, record_fmt_booted(buf, sizeof(buf), g_ctl.boot_frames, vblank_now(), spin_checksum()));
    }
}

// Fill both record copies, then write the per-frame line.
static void log_frame(uint32_t f, uint32_t v)
{
    char buf[LAZ_LOG_LINE_MAX];
    touchPosition touch;
    circlePosition circle;
    assert(f >= 1 && f <= LAZ_FRAME_CAP);
    memset(&touch, 0, sizeof(touch));
    memset(&circle, 0, sizeof(circle));
    hidScanInput();
    const uint32_t keys = hidKeysHeld();
    hidTouchRead(&touch);
    hidCircleRead(&circle);
    const uint64_t tick = svcGetSystemTick();
    record_fill(&g_record, f, v, keys, (uint16_t)touch.px, (uint16_t)touch.py, (int16_t)circle.dx,
                (int16_t)circle.dy, tick);
    if (g_heap_record != NULL) {
        memcpy(g_heap_record, &g_record, sizeof(g_record));
    }
    put(buf, record_fmt_frame(buf, sizeof(buf), &g_record, osGetTime()));
}

// break_at, ready_at, exit_at for frame f. Returns 1 when the app should leave after this frame.
static int run_events(uint32_t f, uint32_t v)
{
    assert(f >= 1);
    if (g_ctl.break_at == f) {
        put_event("break", f, v);
        svcBreak(USERBREAK_ASSERT);  // the guest runs on after this returns
    }
    if (g_ctl.ready_at == f) {
        put_event("ready", f, v);
    }
    if (g_ctl.exit_at == f) {
        put_event("exit", f, v);
        return 1;
    }
    return 0;
}

// rooms=N: A, newly pressed LAZ_ROOM_WAIT frames or more after entering, goes on to the next room.
static void room_step(uint32_t f)
{
    assert(g_room >= 1 && g_room <= LAZ_ROOMS_MAX);
    if (g_room >= g_ctl.rooms || f < g_room_entered + LAZ_ROOM_WAIT || (hidKeysDown() & KEY_A) == 0) {
        return;
    }
    g_room++;
    g_room_entered = f;
    put_event("room", f, g_room);
}

// One screen's background: the room's colour, or the plain one.
static void draw_backdrop(uint8_t *fb, int width)
{
    if (g_ctl.rooms != 0) {
        draw_room(fb, width, g_room);
    } else {
        draw_background(fb, width);
    }
}

// 2D drawing for frame f: background and markers once per buffer in the first two frames after the boot (and after
// entering a room), then the counter.
static void draw_frame_2d(uint32_t f)
{
    assert(f > g_ctl.boot_frames);
    uint8_t *top = gfxGetFramebuffer(GFX_TOP, GFX_LEFT, NULL, NULL);
    uint8_t *bottom = gfxGetFramebuffer(GFX_BOTTOM, GFX_LEFT, NULL, NULL);
    uint8_t *right = g_ctl.stereo ? gfxGetFramebuffer(GFX_TOP, GFX_RIGHT, NULL, NULL) : NULL;
    if (top == NULL || bottom == NULL || (g_ctl.stereo && right == NULL)) {
        return;
    }
    if (g_ctl.rooms != 0) {
        room_step(f);
    }
    if (f == g_room_entered || f == g_room_entered + 1u) {
        draw_backdrop(top, LAZ_TOP_W);
        draw_markers_on(top, LAZ_TOP_W, 1);
        if (right != NULL) {
            if (g_ctl.rooms != 0) {
                draw_room(right, LAZ_TOP_W, g_room);
            } else {
                draw_background_right(right, LAZ_TOP_W);
            }
            draw_markers_on(right, LAZ_TOP_W, 1);
        }
        draw_backdrop(bottom, LAZ_BOTTOM_W);
        draw_markers_on(bottom, LAZ_BOTTOM_W, 0);
    }
    draw_counter(top, LAZ_TOP_W, f);
    gfxFlushBuffers();
    gfxSwapBuffers();
    gspWaitForVBlank0();
}

// Key "scroll": frame f of the scrolling picture, from the inputs log_frame and hook_irrst read. Only a new picture is
// drawn, logged and swapped in, and only the top screen.
static void scroll_frame(uint32_t f, uint32_t v)
{
    char buf[LAZ_LOG_LINE_MAX];
    circlePosition stick;
    memset(&stick, 0, sizeof(stick));
    if (g_irrst_on) {
        irrstCstickRead(&stick);
    }
    if (scroll_step(&g_scroll, g_ctl.scroll, (g_record.keys & KEY_R) != 0, g_record.cx, g_record.cy, stick.dx,
                    stick.dy)) {
        scroll_draw(&g_scroll, gfxGetFramebuffer(GFX_TOP, GFX_LEFT, NULL, NULL));
        put(buf, record_fmt_scroll(buf, sizeof(buf), f, v, g_scroll.x, g_scroll.y, g_scroll.bx, g_scroll.by));
        gfxFlushBuffers();
        gfxScreenSwapBuffers(GFX_TOP, false);
    }
    gspWaitForVBlank0();
}

// Opt-in hook "kbd": open the software keyboard once and log the button and the text it returns.
static void hook_kbd(uint32_t f)
{
    char buf[LAZ_LOG_LINE_MAX];
    char text[LAZ_KBD_TEXT_MAX + 1];
    SwkbdState swkbd;
    memset(text, 0, sizeof(text));
    swkbdInit(&swkbd, SWKBD_TYPE_NORMAL, 1, LAZ_KBD_TEXT_MAX);
    const SwkbdButton button = swkbdInputText(&swkbd, text, sizeof(text));
    put(buf, record_fmt_kbd(buf, sizeof(buf), f, (int)button, text));
}

// Opt-in hooks "align" and "ask": from frame F one mode a frame; "loop" stays on once it has had its frame.
static void hook_align(uint32_t f)
{
    static int started, looping;
    if (!started) {
        started = 1;
        if (g_ctl.align_at != 0) {
            align_start();
        }
        if (g_ctl.ask != 0) {
            ask_start();
        }
    }
    if (g_ctl.align_at != 0 && f >= g_ctl.align_at && f - g_ctl.align_at < g_ctl.align_count) {
        const align_mode mode = (align_mode)g_ctl.align_modes[f - g_ctl.align_at];
        looping |= mode == ALIGN_LOOP;
        align_run(mode);
    }
    if (looping) {
        align_loop_frame();
    }
    if (g_ctl.ask == f) {
        ask_frame(f);
    }
}

// Opt-in hooks "cheatword" and "motion": their log lines after frame f's own line.
static void run_hooks(uint32_t f)
{
    char buf[LAZ_LOG_LINE_MAX];
    if (g_ctl.cheatword && f % LAZ_CHEAT_EVERY == 0) {
        put(buf, record_fmt_cheat(buf, sizeof(buf), f, g_cheat_word));
    }
    if (g_ctl.motion && f % LAZ_MOTION_EVERY == 0) {
        accelVector accel;
        angularRate gyro;
        memset(&accel, 0, sizeof(accel));
        memset(&gyro, 0, sizeof(gyro));
        hidAccelRead(&accel);
        hidGyroRead(&gyro);
        put(buf, record_fmt_motion(buf, sizeof(buf), f, accel.x, accel.y, accel.z, gyro.x, gyro.y, gyro.z));
    }
    if (g_ctl.load != 0) {
        hooks_load(g_ctl.load);
    }
    if (g_ctl.hot != 0) {
        hot_frame();
    }
    if ((g_ctl.align_at | g_ctl.ask) != 0) {
        hook_align(f);
    }
    if (g_irrst_on) {
        hook_irrst(f);
    }
    if (g_ctl.mic && g_mic_buf != NULL && f % LAZ_MIC_EVERY == 0) {
        hook_mic(f);
    }
    if ((g_ctl.home | g_ctl.bp | g_ctl.watch | g_ctl.sys) != 0) {
        hooks_frame(f, g_ctl.home, g_ctl.bp, g_ctl.watch);
    }
    if ((g_ctl.origin | g_ctl.rewrite) != 0) {
        origin_frame(f, g_ctl.origin, g_ctl.rewrite);
    }
    if (g_ctl.misses == f) {
        origin_misses();
    }
    if ((g_ctl.starve | g_ctl.poll) != 0) {
        starve_frame(f, g_ctl.starve, g_ctl.poll);
    }
    if ((g_ctl.sys | g_ctl.sys_allow_at) != 0) {
        sys_frame(f, g_ctl.sys, g_ctl.sys_allow_at);
    }
}

// limits, core1, svcinfo, sdtime, wakes, gputime, pixels, cycles, handover, cmdwords, reads: measured once, before the frame loop and before the scene is set up.
static void run_measurements(void)
{
    if (g_ctl.limits) {
        limits_run();
    }
    if (g_ctl.core1) {
        core1_run();
    }
    if (g_ctl.svcinfo) {
        svcinfo_run((int)g_ctl.fast);
    }
    if (g_ctl.sdtime) {
        sdtime_run();
    }
    if (g_ctl.wakes) {
        wakes_run();
    }
    if (g_ctl.gputime) {
        gputime_run();
    }
    if (g_ctl.cmdwords) {
        cmdwords_run();
    }
    if (g_ctl.pixels) {
        pixels_run();
    }
    if (g_ctl.cycles) {
        cycles_run();
    }
    if (g_ctl.handover) {
        handover_run();
    }
    if (g_ctl.reads) {
        reads_run(g_ctl.reads, g_ctl.reads_size);
    }
}

static void main_loop(void)
{
    const int mode3d = g_ctl.mode3d;
    int leave = 0;
    uint32_t last = 0;
    assert(mode3d == 0 || mode3d == 1);
    assert(g_ctl.boot_frames < LAZ_FRAME_CAP);
    g_room_entered = g_ctl.boot_frames + 1u;
    scroll_reset(&g_scroll);
    for (uint32_t f = g_ctl.boot_frames + 1u; f <= LAZ_FRAME_CAP && !leave && aptMainLoop(); f++) {
        if (mode3d) {
            scene3d_begin();
        }
        // citro3d has the one VBlank callback while bigdraw draws
        const uint32_t v = mode3d ? scene3d_vblank() : g_ctl.bigdraw != 0 ? C3D_FrameCounter(0) : vblank_now();
        if (g_ctl.kbd && f == g_ctl.boot_frames + 1u) {
            hook_kbd(f);
        }
        if (g_ctl.kbds != 0) {
            char buf[LAZ_LOG_LINE_MAX];
            put(buf, kbds_frame(f, g_ctl.kbds, buf, sizeof(buf)));
        }
        last = f;
        log_frame(f, v);
        run_hooks(f);
        hooks_fault(f);
        leave = run_events(f, v);
        if (mode3d) {
            scene3d_draw(f, g_ctl.flip);
            scene3d_end();
            if (g_ctl.mix == f) {
                mix_frame();
            }
        } else if (g_ctl.bigdraw != 0) {
            bigdraw_frame();
        } else if (g_ctl.scroll != 0) {
            scroll_frame(f, v);
        } else {
            draw_frame_2d(f);
        }
#if LAZ_SHIFT_EVERY
        if (f % LAZ_SHIFT_EVERY == 0) {  // one VBlank passes with no frame of ours
            if (mode3d) {
                C3D_FrameSync();
            } else {
                gspWaitForVBlank0();
            }
        }
#endif
    }
    if (g_ctl.sys != 0 && aptShouldClose()) {  // the system told the app to close (POWER)
        char buf[LAZ_LOG_LINE_MAX];
        put(buf, record_fmt_apt(buf, sizeof(buf), "exit", last));
    }
}

int main(void)
{
    int rc = 0;
    if (app_init() != 0) {
        rc = 1;
    } else {
        busy_boot();
        run_measurements();
        if (g_ctl.stencil != 0) {
            if (stencil_run(g_ctl.stencil) != 0) {
                rc = 1;
            }
            for (uint32_t f = 0; f < LAZ_FRAME_CAP && aptMainLoop(); f++) {
                stencil_idle_frame();
            }
            stencil_exit();
        } else if (g_ctl.mode3d && scene3d_init((int)g_ctl.stereo, (int)g_ctl.cube, (int)g_ctl.view, g_ctl.uploads) != 0) {
            put_event("scene3d init failed", 0, 0);
            rc = 1;
        } else {
            if (g_ctl.mix != 0) {
                mix_init();
            }
            if (g_ctl.bigdraw != 0 && bigdraw_init(g_ctl.bigdraw) != 0) {
                put_event("bigdraw init failed", 0, 0);
                rc = 1;
            } else {
                main_loop();
                if (g_ctl.bigdraw != 0) {
                    bigdraw_exit();
                }
            }
            if (g_ctl.mix != 0) {
                mix_exit();
            }
        }
        if (g_ctl.mode3d) {
            scene3d_exit();
        }
    }
    if (g_ctl.motion) {
        (void)HIDUSER_DisableGyroscope();
        (void)HIDUSER_DisableAccelerometer();
    }
    mic_stop();
    if (g_irrst_on) {
        irrstExit();
    }
    sys_stop();
    hooks_exit();
    starve_exit();
    sdlog_close();
    free(g_heap_record);
    gfxExit();
    return rc;
}
