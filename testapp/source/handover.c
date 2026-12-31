// SPDX-License-Identifier: GPL-3.0-or-later
// Phase 56 (docs/plans/phase-56.md, section 9, T6): four calls, 200 round trips with a thread of core 0 and with a
// thread of core 1 at a processor limit of 30, and a sleep of 100 ms with every thread asleep.
#include "handover.h"

#include <3ds.h>
#include <assert.h>
#include <stdint.h>

#include "laz_limits.h"

enum {
    HO_CALLS = 1000,
    HO_TRIPS = 200,
    HO_STACK = 0x1000,
};
#define HO_SLEEP_NS 100000000LL
#define HO_GIVE_UP_NS 1000000000LL

// The order is the order of the words. tests/python/test_p56_a_handover.py reads them by these places.
enum HandWord {
    HW_DONE = 0,
    HW_TICK_PAIR,      // two svcGetSystemTick in a row
    HW_SLEEP0,         // HO_CALLS of svcSleepThread(0)
    HW_SIGNAL,         // HO_CALLS of svcSignalEvent with nobody waiting
    HW_WAIT,           // HO_CALLS of svcWaitSynchronization on a signalled event
    HW_TRIPS0,         // HO_TRIPS round trips, both threads on core 0
    HW_TRIPS1,         // HO_TRIPS round trips, the other on core 1
    HW_SLEEP,          // one sleep of 100 ms, no other thread
    HW_END,            // the low word of the tick after it
    HW_FAILED,
    HW_COUNT,
};

typedef struct {
    Handle ping, pong;
} pair;

static volatile uint32_t g_words[HW_COUNT];

static void check(Result rc)
{
    if (R_FAILED(rc)) {
        g_words[HW_FAILED]++;
    }
}

static void answer(void *arg)
{
    const pair *p = arg;
    for (int i = 0; i < HO_TRIPS; i++) {
        check(svcWaitSynchronization(p->ping, HO_GIVE_UP_NS));
        check(svcSignalEvent(p->pong));
    }
}

// HO_TRIPS round trips with a thread on `core`: their ticks, 0 when the thread cannot be made.
static uint32_t round_trips(int core)
{
    pair p = {0, 0};
    s32 priority = 0x30;
    check(svcGetThreadPriority(&priority, CUR_THREAD_HANDLE));
    check(svcCreateEvent(&p.ping, RESET_ONESHOT));
    check(svcCreateEvent(&p.pong, RESET_ONESHOT));
    Thread other = threadCreate(answer, &p, HO_STACK, priority - 1, core, false);
    uint32_t ticks = 0;
    if (other == NULL) {
        g_words[HW_FAILED]++;
    } else {
        svcSleepThread(10000000);  // it waits by then
        const u64 start = svcGetSystemTick();
        for (int i = 0; i < HO_TRIPS; i++) {
            check(svcSignalEvent(p.ping));
            check(svcWaitSynchronization(p.pong, HO_GIVE_UP_NS));
        }
        ticks = (uint32_t)(svcGetSystemTick() - start);
        (void)threadJoin(other, U64_MAX);
        threadFree(other);
    }
    check(svcCloseHandle(p.ping));
    check(svcCloseHandle(p.pong));
    return ticks;
}

static void calls(void)
{
    Handle event = 0;
    const u64 first = svcGetSystemTick();
    g_words[HW_TICK_PAIR] = (uint32_t)(svcGetSystemTick() - first);
    u64 start = svcGetSystemTick();
    for (int i = 0; i < HO_CALLS; i++) {
        svcSleepThread(0);
    }
    g_words[HW_SLEEP0] = (uint32_t)(svcGetSystemTick() - start);
    check(svcCreateEvent(&event, RESET_STICKY));
    start = svcGetSystemTick();
    for (int i = 0; i < HO_CALLS; i++) {
        (void)svcSignalEvent(event);
    }
    g_words[HW_SIGNAL] = (uint32_t)(svcGetSystemTick() - start);
    start = svcGetSystemTick();
    for (int i = 0; i < HO_CALLS; i++) {
        (void)svcWaitSynchronization(event, HO_GIVE_UP_NS);
    }
    g_words[HW_WAIT] = (uint32_t)(svcGetSystemTick() - start);
    check(svcCloseHandle(event));
}

void handover_run(void)
{
    words_log("handover", g_words, HW_COUNT);
    calls();
    g_words[HW_TRIPS0] = round_trips(-2);
    check(APT_SetAppCpuTimeLimit(30));
    g_words[HW_TRIPS1] = round_trips(1);
    check(APT_SetAppCpuTimeLimit(0));
    const u64 start = svcGetSystemTick();
    svcSleepThread(HO_SLEEP_NS);
    const u64 end = svcGetSystemTick();
    g_words[HW_SLEEP] = (uint32_t)(end - start);
    g_words[HW_END] = (uint32_t)end;
    g_words[HW_DONE] = LAZ_WORDS_DONE;
}
