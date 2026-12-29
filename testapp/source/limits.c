// SPDX-License-Identifier: GPL-3.0-or-later
// Phase 54 (docs/plans/phase-54.md, section 6): the limits, core 1 and the services of one console model.
#include "laz_limits.h"

#include <3ds.h>
#include <assert.h>
#include <malloc.h>
#include <stdio.h>
#include <string.h>

#include "record.h"
#include "sdlog.h"

enum {
    LAZ_KINDS = 5,            // thread, event, mutex, semaphore, timer, in this order everywhere below
    LAZ_KIND_THREAD = 0,
    LAZ_MOST = 64,            // stop asking after this many of one kind
    LAZ_CHURN = 300,
    LAZ_BAD = 40,
    LAZ_STACK = 0x400,        // bytes a thread
    LAZ_THREAD_PRIO = 0x31,   // below the main thread: they run only while it waits
    LAZ_NAMES = 3,
};

// The words of limits=1. Each group of five is one word a kind.
enum LimitWord {
    LW_DONE = 0,
    LW_LIMIT = 1,       // the resource limit's maximum
    LW_BEFORE = 6,      // its current value before anything here
    LW_MADE = 11,       // how many could be made until the first refusal
    LW_CODE = 16,       // that refusal's result, 0 when LAZ_MOST were made
    LW_CHURN_FAILED = 21,
    LW_BAD_SEM = 22,    // failed creations with a bad count, then the last result
    LW_BAD_THREAD = 24, // failed creations with a bad entry address, then the last result
    LW_MADE2 = 26,      // the same count again, after the churn and the failed creations
    LW_CODE2 = 31,
    LW_AFTER = 36,      // current values at the end, everything closed
    LW_COUNT = 41,
};

static volatile uint32_t g_limits[LW_COUNT];
static volatile uint32_t g_core1[12];
static volatile uint32_t g_svc[20];
static volatile int g_release;
static uint8_t *g_stacks;  // LAZ_MOST stacks, only when limits or core1 is on

void words_log(const char *name, const volatile uint32_t *addr, unsigned n)
{
    char buf[LAZ_LOG_LINE_MAX];
    assert(name != NULL && addr != NULL && n > 0u);
    const int len = snprintf(buf, sizeof(buf), "words name=%s addr=0x%08lx n=%u\n", name,
                             (unsigned long)(uintptr_t)addr, n);
    if (len > 0) {
        (void)sdlog_line(buf, len);  // a failed log write shows as a missing line
    }
}

// arg != 0: stay alive until g_release; arg == 0: end at once.
static void thread_main(void *arg)
{
    while (arg != NULL && !g_release) {
        svcSleepThread(1000000);
    }
    svcExitThread();
}

static Result make_thread(Handle *out, unsigned slot, int stay, s32 core)
{
    assert(g_stacks != NULL && slot < LAZ_MOST);
    u32 *top = (u32 *)(void *)(g_stacks + (slot + 1u) * LAZ_STACK);
    return svcCreateThread(out, thread_main, (u32)stay, top, LAZ_THREAD_PRIO, core);
}

static Result make(int kind, Handle *out, unsigned slot)
{
    switch (kind) {
    case 0: return make_thread(out, slot, 1, -2);
    case 1: return svcCreateEvent(out, RESET_ONESHOT);
    case 2: return svcCreateMutex(out, false);
    case 3: return svcCreateSemaphore(out, 0, 1);
    default: return svcCreateTimer(out, RESET_ONESHOT);
    }
}

// Make objects of one kind until one is refused (at most LAZ_MOST), then close them all.
static void until_refused(int kind, volatile uint32_t *made, volatile uint32_t *code)
{
    static Handle h[LAZ_MOST];
    unsigned n = 0;
    Result rc = 0;
    g_release = 0;
    while (n < LAZ_MOST) {
        rc = make(kind, &h[n], n);
        if (R_FAILED(rc)) {
            break;
        }
        n++;
    }
    *made = n;
    *code = n < LAZ_MOST ? (uint32_t)rc : 0u;
    g_release = 1;
    for (unsigned i = 0; i < n; i++) {
        if (kind == LAZ_KIND_THREAD) {
            (void)svcWaitSynchronization(h[i], U64_MAX);  // a thread gives its place back when it ends
        }
        (void)svcCloseHandle(h[i]);
    }
}

// Every limit's current value of this process, into five words.
static void current_values(Handle limit, volatile uint32_t *out, int maximum)
{
    ResourceLimitType names[LAZ_KINDS] = {RESLIMIT_THREAD, RESLIMIT_EVENT, RESLIMIT_MUTEX, RESLIMIT_SEMAPHORE,
                                          RESLIMIT_TIMER};
    s64 values[LAZ_KINDS] = {0};
    const Result rc = maximum ? svcGetResourceLimitLimitValues(values, limit, names, LAZ_KINDS)
                              : svcGetResourceLimitCurrentValues(values, limit, names, LAZ_KINDS);
    for (int k = 0; k < LAZ_KINDS; k++) {
        out[k] = R_SUCCEEDED(rc) ? (uint32_t)values[k] : (uint32_t)rc;
    }
}

// LAZ_CHURN times: make and close each kind (a thread also runs to its end).
static uint32_t churn(void)
{
    uint32_t failed = 0;
    for (int i = 0; i < LAZ_CHURN; i++) {
        for (int kind = 0; kind < LAZ_KINDS; kind++) {
            Handle h = 0;
            const Result rc = kind == LAZ_KIND_THREAD ? make_thread(&h, 0, 0, -2) : make(kind, &h, 0);
            if (R_FAILED(rc)) {
                failed++;
                continue;
            }
            if (kind == LAZ_KIND_THREAD) {
                (void)svcWaitSynchronization(h, U64_MAX);
            }
            (void)svcCloseHandle(h);
        }
    }
    return failed;
}

// LAZ_BAD creations that fail after the kernel reserved a place: a semaphore with more than its maximum, a thread
// whose entry address is not mapped.
static void bad_creations(void)
{
    for (int i = 0; i < LAZ_BAD; i++) {
        Handle h = 0;
        const Result sem = svcCreateSemaphore(&h, 2, 1);
        if (R_FAILED(sem)) {
            g_limits[LW_BAD_SEM]++;
            g_limits[LW_BAD_SEM + 1] = (uint32_t)sem;
        } else {
            (void)svcCloseHandle(h);
        }
        u32 *top = (u32 *)(void *)(g_stacks + LAZ_STACK);
        const Result thread = svcCreateThread(&h, (ThreadFunc)0, 0, top, LAZ_THREAD_PRIO, -2);
        if (R_FAILED(thread)) {
            g_limits[LW_BAD_THREAD]++;
            g_limits[LW_BAD_THREAD + 1] = (uint32_t)thread;
        } else {
            (void)svcCloseHandle(h);
        }
    }
}

static int stacks_up(void)
{
    if (g_stacks == NULL) {
        g_stacks = memalign(8, LAZ_MOST * LAZ_STACK);
    }
    return g_stacks != NULL;
}

void limits_run(void)
{
    Handle limit = 0;
    words_log("limits", g_limits, LW_COUNT);
    if (!stacks_up() || R_FAILED(svcGetResourceLimit(&limit, CUR_PROCESS_HANDLE))) {
        return;  // word 0 stays 0: the test sees it
    }
    current_values(limit, &g_limits[LW_LIMIT], 1);
    current_values(limit, &g_limits[LW_BEFORE], 0);
    for (int k = 0; k < LAZ_KINDS; k++) {
        until_refused(k, &g_limits[LW_MADE + k], &g_limits[LW_CODE + k]);
    }
    g_limits[LW_CHURN_FAILED] = churn();
    bad_creations();
    for (int k = 0; k < LAZ_KINDS; k++) {
        until_refused(k, &g_limits[LW_MADE2 + k], &g_limits[LW_CODE2 + k]);
    }
    current_values(limit, &g_limits[LW_AFTER], 0);
    (void)svcCloseHandle(limit);
    g_limits[LW_DONE] = LAZ_WORDS_DONE;
}

// A thread on core 1: the result of making it; *ran = 1 + the core it ran on, 0 when it did not run within 100 ms.
static volatile uint32_t g_ran_on;

static void core1_thread(void *arg)
{
    (void)arg;
    g_ran_on = (uint32_t)svcGetProcessorID() + 1u;
    svcExitThread();
}

static uint32_t try_core1(volatile uint32_t *ran)
{
    Handle h = 0;
    g_ran_on = 0;
    const Result rc = svcCreateThread(&h, core1_thread, 0, (u32 *)(void *)(g_stacks + LAZ_STACK),
                                      LAZ_THREAD_PRIO, 1);
    if (R_SUCCEEDED(rc)) {
        (void)svcWaitSynchronization(h, 100000000);
        (void)svcCloseHandle(h);
    }
    *ran = g_ran_on;
    return (uint32_t)rc;
}

void core1_run(void)
{
    words_log("core1", g_core1, sizeof(g_core1) / sizeof(g_core1[0]));
    if (!stacks_up()) {
        return;
    }
    u32 percent = 0xFFFFFFFFu;
    g_core1[1] = (uint32_t)APT_GetAppCpuTimeLimit(&percent);
    g_core1[2] = percent;                                  // the start value
    g_core1[3] = try_core1(&g_core1[4]);                   // without a limit
    g_core1[5] = (uint32_t)APT_SetAppCpuTimeLimit(30);
    g_core1[6] = try_core1(&g_core1[7]);                   // with one
    g_core1[8] = (uint32_t)APT_SetAppCpuTimeLimit(0);      // back to the start value
    percent = 0xFFFFFFFFu;
    (void)APT_GetAppCpuTimeLimit(&percent);
    g_core1[9] = percent;
    g_core1[0] = LAZ_WORDS_DONE;
}

// svcGetSystemInfo(0x10001) with parameters 0 and 1: result and value of each.
static void clock_call(volatile uint32_t *out)
{
    for (s32 param = 0; param < 2; param++) {
        s64 value = -1;
        out[param * 2] = (uint32_t)svcGetSystemInfo(&value, 0x10001, param);
        out[param * 2 + 1] = (uint32_t)value;
    }
}

void svcinfo_run(int fast)
{
    static const char *const names[LAZ_NAMES] = {"qtm:u", "ac:u", "laz:none"};
    words_log("svcinfo", g_svc, sizeof(g_svc) / sizeof(g_svc[0]));
    srvSetBlockingPolicy(true);  // an unknown name must answer at once, not wait for ever
    for (int i = 0; i < LAZ_NAMES; i++) {
        Handle h = 0;
        bool registered = false;
        assert(strlen(names[i]) <= 8u);  // the longest a srv name can be
        const Result got = srvGetServiceHandleDirect(&h, names[i]);
        g_svc[1 + i * 3] = (uint32_t)got;
        if (R_SUCCEEDED(got)) {
            (void)svcCloseHandle(h);
        }
        g_svc[2 + i * 3] = (uint32_t)srvIsServiceRegistered(&registered, names[i]);
        g_svc[3 + i * 3] = registered ? 1u : 0u;
    }
    srvSetBlockingPolicy(false);
    clock_call(&g_svc[10]);  // before asking for speed
    osSetSpeedupEnable(true);
    clock_call(&g_svc[14]);  // after
    osSetSpeedupEnable(fast != 0);
    g_svc[0] = LAZ_WORDS_DONE;
}
