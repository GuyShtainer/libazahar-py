// SPDX-License-Identifier: GPL-3.0-or-later
// Phase 13 opt-in hooks (laz-1300). Plan: docs/plans/phase-13.md section 6 "L0 test app".
#include "hooks.h"

#include <3ds.h>
#include <assert.h>
#include <stddef.h>
#include <stdio.h>

#include "control.h"
#include "record.h"
#include "w2.h"
#include "sdlog.h"

enum {
    LAZ_CORE1_STACK = 0x4000,
    LAZ_LOOP_ITERATIONS = 5,
    LAZ_SLEEP_NS = 1000000,
    LAZ_BUSY_NS = 100000,
    LAZ_SPIN_SLEEP_NS = 1234567,   // a number no other sleep has, so a test finds the row
    LAZ_NO_COMMAND = 0x7FF,        // a command id no service has
};

volatile uint32_t watch_word;
static volatile uint32_t bp_counter;
static volatile uint32_t g_loop_counter;
static volatile uint32_t g_core1_counter;
static volatile uint32_t g_frame_pub;   // the main thread's frame, read by the core-1 thread
static volatile uint32_t g_core1_calls;
static volatile uint32_t g_spin_sum;
static volatile uint32_t g_core1_value;
static volatile int g_core1_stop;
static uint32_t g_core1_logged;
static Thread g_busy_thread;
static volatile int g_busy_stop;
static Thread g_core1_thread;
static Thread g_spinner_thread;
static volatile int g_spinner_stop;
static aptHookCookie g_cookie;
static int g_hook_on;
static int g_log_suspend;   // home=2: suspend and restore
static int g_log_sleep;     // sys=N: sleep and wake
static volatile uint32_t g_apt_frame;

static void put(const char *line, int len)
{
    if (len > 0) {
        (void)sdlog_line(line, len);  // a failed log write must not stop the app
    }
}

__attribute__((noinline, target("arm"))) uint32_t bp_target(uint32_t x)
{
    bp_counter = bp_counter + x;
    return bp_counter * 3u + 1u;
}

// The Thumb targets are assembly: the hard-float ABI of this build cannot compile Thumb-1 C ("sorry, unimplemented:
// Thumb-1 'hard-float' VFP ABI"). bp_thumb: a BL to bp_thumb_leaf, then a conditional branch (ARMv6K has no Thumb-2
// IT block). Both are global symbols; they interwork with the ARM callers through BLX and POP {PC}.
__asm__(
    ".section .text.bp_thumb,\"ax\",%progbits\n"
    ".syntax unified\n"
    ".thumb\n"
    ".balign 4\n"
    ".type bp_thumb_leaf,%function\n"
    ".thumb_func\n"
    "bp_thumb_leaf:\n"
    "    movs r1, #0x55\n"
    "    eors r0, r1\n"
    "    adds r0, #1\n"
    "    bx lr\n"
    ".size bp_thumb_leaf, .-bp_thumb_leaf\n"
    ".balign 4\n"
    ".global bp_thumb\n"
    ".type bp_thumb,%function\n"
    ".thumb_func\n"
    "bp_thumb:\n"
    "    push {lr}\n"
    "    bl bp_thumb_leaf\n"
    "    movs r1, #1\n"
    "    tst r0, r1\n"
    "    beq 1f\n"
    "    adds r0, #7\n"
    "    b 2f\n"
    "1:  subs r0, #3\n"
    "2:  pop {pc}\n"
    ".size bp_thumb, .-bp_thumb\n"
    ".arm\n"
    ".syntax divided\n"
    ".previous\n");

__attribute__((noinline, target("arm"))) uint32_t bp_loop(void)
{
    for (int i = 0; i < LAZ_LOOP_ITERATIONS; i++) {
        if ((i & 1) != 0) {
            g_loop_counter = g_loop_counter + (uint32_t)i;
        }
        g_loop_counter = g_loop_counter + 1u;
    }
    return g_loop_counter;
}

__attribute__((noinline, target("arm"))) uint32_t bp_core1(uint32_t x)
{
    g_core1_counter = g_core1_counter + x + 1u;
    return g_core1_counter;
}

__attribute__((noinline, target("arm"))) uint32_t bp_spin(uint32_t n)
{
    volatile uint32_t acc = 0;
    for (uint32_t i = 0; i < n; i++) {
        acc = acc + i;
    }
    return acc;
}

__attribute__((noinline)) void bp_svc_site(void)
{
    svcSleepThread(LAZ_SLEEP_NS);
}

// The core-1 thread: whenever the main thread's frame enters a new multiple of 10, call bp_core1.
static void core1_main(void *arg)
{
    uint32_t seen = 0;
    (void)arg;
    while (!g_core1_stop) {
        const uint32_t block = g_frame_pub / LAZ_CORE1_EVERY;
        if (block != seen && block > 0u) {
            seen = block;
            g_core1_value = bp_core1(g_frame_pub);
            g_core1_calls = g_core1_calls + 1u;
            // stay runnable (no sleep) for a few frames: a stopped core-1 thread is then still current on core 1 after a
            // run that stops nothing (laz-1300 F1, check 32)
            while (!g_core1_stop && g_frame_pub < seen * LAZ_CORE1_EVERY + LAZ_CORE1_BUSY_FRAMES) {
            }
        } else {
            svcSleepThread(LAZ_SLEEP_NS);
        }
    }
}

static void on_apt(APT_HookType hook, void *param)
{
    char buf[LAZ_LOG_LINE_MAX];
    (void)param;
    // APTHOOK_ONEXIT is not handled here: libctru calls it from aptExit, after the log and the SD card are closed.
    // main.c writes the "exit" line instead.
    if (g_log_sleep && hook == APTHOOK_ONSLEEP) {
        put(buf, record_fmt_apt(buf, sizeof(buf), "sleep", g_apt_frame));
    } else if (g_log_sleep && hook == APTHOOK_ONWAKEUP) {
        put(buf, record_fmt_apt(buf, sizeof(buf), "wake", g_apt_frame));
    } else if (g_log_suspend && hook == APTHOOK_ONSUSPEND) {
        put(buf, record_fmt_apt(buf, sizeof(buf), "suspend", g_apt_frame));
    } else if (g_log_suspend && hook == APTHOOK_ONRESTORE) {
        put(buf, record_fmt_apt(buf, sizeof(buf), "restore", g_apt_frame));
    }
}

void hooks_init(uint32_t home, uint32_t bp, uint32_t sys)
{
    char buf[LAZ_LOG_LINE_MAX];
    assert(home <= 2u && bp <= 2u);
    if (home == 1u) {
        aptSetHomeAllowed(false);
    }
    g_log_suspend = home == 2u;
    g_log_sleep = sys != 0u;
    if (g_log_suspend || g_log_sleep) {
        aptHook(&g_cookie, on_apt, NULL);
        g_hook_on = 1;
    }
    if (bp == 2u) {
        s32 prio = 0x30;
        (void)svcGetThreadPriority(&prio, CUR_THREAD_HANDLE);
        (void)APT_SetAppCpuTimeLimit(30);
        g_core1_thread = threadCreate(core1_main, NULL, LAZ_CORE1_STACK, prio, 1, false);
        if (g_core1_thread == NULL) {
            put(buf, record_fmt_apt(buf, sizeof(buf), "bp_core1 thread failed", 0));
        }
    }
}

static void bp_frame(uint32_t f)
{
    char buf[LAZ_LOG_LINE_MAX];
    const uint32_t a = bp_target(f);
    bp_svc_site();
    const uint32_t b = bp_thumb(f);
    const uint32_t c = bp_loop();
    put(buf, record_fmt_bp(buf, sizeof(buf), f, a, b, c));
}

// busy=N: a system call every 0.1 ms (the sleep is the call), at a higher priority than the main thread
static void busy_main(void *arg)
{
    (void)arg;
    while (!g_busy_stop) {
        svcSleepThread(LAZ_BUSY_NS);
    }
}

// badcall=N: sleeps once, then runs for ever without another system call
static void spinner_main(void *arg)
{
    (void)arg;
    svcSleepThread(LAZ_SPIN_SLEEP_NS);
    while (!g_spinner_stop) {
    }
}

// badcall=N: a command ptm:u does not have, and two system call numbers nothing handles (one of them past every table).
// Returns the result word of the request's answer.
static uint32_t unknown_calls(void)
{
    uint32_t answer = 0xFFFFFFFFu;
    Handle ptm = 0;
    if (R_SUCCEEDED(srvGetServiceHandle(&ptm, "ptm:u"))) {
        u32 *command = getThreadCommandBuffer();
        command[0] = IPC_MakeHeader(LAZ_NO_COMMAND, 0, 0);
        if (R_SUCCEEDED(svcSendSyncRequest(ptm))) {
            answer = command[1];
        }
        (void)svcCloseHandle(ptm);
    }
    __asm__ volatile("svc 0x04" ::: "r0", "r1", "r2", "r3", "r12", "memory");  // GetProcessAffinityMask
    __asm__ volatile("svc 0xFF" ::: "r0", "r1", "r2", "r3", "r12", "memory");
    return answer;
}

// badcall=N: two requests the kernel refuses, on no handle and on a session whose server side is closed; then the
// calls nothing implements, and the spinning thread (below the main thread, on its core)
static void bad_calls(uint32_t f)
{
    char buf[LAZ_LOG_LINE_MAX];
    const Result none = svcSendSyncRequest(0);
    Result closed = 0;
    Handle server = 0;
    Handle client = 0;
    if (R_SUCCEEDED(svcCreateSession(&server, &client))) {
        (void)svcCloseHandle(server);
        closed = svcSendSyncRequest(client);
        (void)svcCloseHandle(client);
    }
    const uint32_t unknown = unknown_calls();
    put(buf, snprintf(buf, sizeof(buf), "badcall f=%lu none=%08lx closed=%08lx unknown=%08lx\n", (unsigned long)f,
                      (unsigned long)none, (unsigned long)closed, (unsigned long)unknown));
    s32 prio = 0x30;
    (void)svcGetThreadPriority(&prio, CUR_THREAD_HANDLE);
    g_spinner_thread = threadCreate(spinner_main, NULL, LAZ_CORE1_STACK, prio + 1, -2, false);
    if (g_spinner_thread == NULL) {
        put(buf, record_fmt_apt(buf, sizeof(buf), "spinner thread failed", f));
    }
}

// The keys of the call log's test (busy, badcall, hang). They act only while one of home, bp, watch and sys is on,
// since main.c calls hooks_frame only then.
static void calls_frame(uint32_t f)
{
    char buf[LAZ_LOG_LINE_MAX];
    const laz_control *ctl = control_last();
    if (ctl == NULL) {
        return;
    }
    if (ctl->badcall == f) {
        bad_calls(f);
    }
    if (ctl->busy != 0u && f >= ctl->busy && g_busy_thread == NULL) {
        s32 prio = 0x30;
        (void)svcGetThreadPriority(&prio, CUR_THREAD_HANDLE);
        g_busy_thread = threadCreate(busy_main, NULL, LAZ_CORE1_STACK, prio - 1, -2, false);
        if (g_busy_thread == NULL) {
            put(buf, record_fmt_apt(buf, sizeof(buf), "busy thread failed", f));
        }
    }
    if (ctl->hang == f) {
        Handle never = 0;
        put(buf, record_fmt_apt(buf, sizeof(buf), "hang", f));
        if (R_SUCCEEDED(svcCreateEvent(&never, RESET_ONESHOT))) {
            (void)svcWaitSynchronization(never, U64_MAX);
        }
    }
}

void hooks_frame(uint32_t f, uint32_t home, uint32_t bp, uint32_t watch)
{
    char buf[LAZ_LOG_LINE_MAX];
    g_apt_frame = f;
    g_frame_pub = f;
    if (home == 1u && aptCheckHomePressRejected()) {
        put(buf, record_fmt_home_rejected(buf, sizeof(buf), f));
    }
    if (bp == 2u && f == LAZ_SPIN_FRAME) {
        g_spin_sum = bp_spin(LAZ_SPIN_ITERS);
    }
    if (bp != 0u && f == LAZ_BP_FRAME) {
        bp_frame(f);
    }
    if (bp == 2u && g_core1_calls != g_core1_logged) {
        g_core1_logged = g_core1_calls;
        put(buf, record_fmt_core1(buf, sizeof(buf), f, g_core1_logged, g_core1_value));
    }
    if (watch != 0u && f == LAZ_WATCH_STORE_FRAME) {
        watch_word = 0xC0FFEE00u + f;
        put(buf, record_fmt_watch(buf, sizeof(buf), f, 0xC0FFEE00u + f));
    }
    if (watch != 0u && f == LAZ_WATCH_READ_FRAME) {
        put(buf, record_fmt_watch(buf, sizeof(buf), f, watch_word));
    }
    if (watch == 2u && f == LAZ_WATCH2_INIT_FRAME) {
        w2_init();
    }
    if (watch == 2u && f == LAZ_WATCH2_FRAME) {
        w2_run();
    }
    calls_frame(f);
}

// A read the compiler cannot drop: it is written as the instruction itself.
__attribute__((noinline, target("arm"))) uint32_t crash_abort(void)
{
    uint32_t value;
    __asm__ volatile("ldr %0, [%1]" : "=r"(value) : "r"(0u) : "memory");
    return value;
}

__attribute__((noinline, target("arm"))) void crash_undef(void)
{
    __asm__ volatile(".inst 0xE7F000F0" ::: "memory");  // udf #0: permanently undefined
}

__attribute__((noinline, target("arm"))) void spin_forever(void)
{
    __asm__ volatile("1: b 1b" ::: "memory");
}

void hooks_fault(uint32_t f)
{
    char buf[LAZ_LOG_LINE_MAX];
    const laz_control *ctl = control_last();
    assert(f >= 1u);
    if (ctl == NULL) {
        return;
    }
    if (ctl->abort_at == f) {  // the read comes first when undef is on the same frame
        put(buf, record_fmt_apt(buf, sizeof(buf), "abort", f));
        (void)crash_abort();
    }
    if (ctl->undef_at == f) {
        put(buf, record_fmt_apt(buf, sizeof(buf), "undef", f));
        crash_undef();
    }
    if (ctl->spin_at == f) {
        put(buf, record_fmt_apt(buf, sizeof(buf), "spin", f));
        spin_forever();
    }
    if (ctl->jump_at != f) {
        return;
    }
    put(buf, record_fmt_apt(buf, sizeof(buf), "jump", f));
    // libctru's chainloader asks APT only when a HOME Menu is registered, so ask it here
    static const u8 hmac[0x20] = {0};
    if (R_SUCCEEDED(APT_PrepareToDoApplicationJump(0, ctl->jump_title, MEDIATYPE_SD))) {
        (void)APT_DoApplicationJump(NULL, 0, hmac);
    }
}

static volatile uint32_t g_load_word = 1u;  // xorshift32 never reaches 0 from here

void hooks_load(uint32_t thousands)
{
    assert(thousands <= 100000u);
    uint32_t x = g_load_word;
    for (uint32_t i = 0; i < thousands * 1000u; i++) {
        x ^= x << 13;
        x ^= x >> 17;
        x ^= x << 5;
    }
    g_load_word = x;
}

void hooks_exit(void)
{
    if (g_spinner_thread != NULL) {
        g_spinner_stop = 1;
        threadJoin(g_spinner_thread, U64_MAX);
        threadFree(g_spinner_thread);
        g_spinner_thread = NULL;
    }
    if (g_busy_thread != NULL) {
        g_busy_stop = 1;
        threadJoin(g_busy_thread, U64_MAX);
        threadFree(g_busy_thread);
        g_busy_thread = NULL;
    }
    if (g_core1_thread != NULL) {
        g_core1_stop = 1;
        threadJoin(g_core1_thread, U64_MAX);
        threadFree(g_core1_thread);
        g_core1_thread = NULL;
    }
    if (g_hook_on) {
        aptUnhook(&g_cookie);
        g_hook_on = 0;
    }
}
