// SPDX-License-Identifier: GPL-3.0-or-later
#include "starve.h"

#include <3ds.h>
#include <assert.h>

#define STARVE_STACK 0x1000
#define POLL_NS 100000LL

static Thread g_starve_thread;
static Thread g_poll_thread;
static volatile int g_poll_stop;
volatile uint32_t g_starve_rounds;

__attribute__((noinline)) void starve_forever(void)
{
    for (;;) {  // the point of the key: this loop must not end
        g_starve_rounds++;
    }
}

static void starve_main(void *arg)
{
    (void)arg;
    starve_forever();
}

static void poll_main(void *arg)
{
    (void)arg;
    while (!g_poll_stop) {  // bounded by starve_exit
        svcSleepThread(POLL_NS);
    }
}

void starve_frame(uint32_t f, uint32_t starve, uint32_t poll)
{
    s32 prio = 0x30;
    assert(starve != 0 || poll != 0);
    (void)svcGetThreadPriority(&prio, CUR_THREAD_HANDLE);
    if (poll != 0 && g_poll_thread == NULL) {
        g_poll_thread = threadCreate(poll_main, NULL, STARVE_STACK, prio + 1, -2, false);
    }
    if (starve != 0 && f >= starve && g_starve_thread == NULL) {
        g_starve_thread = threadCreate(starve_main, NULL, STARVE_STACK, prio - 1, -2, false);
    }
}

void starve_exit(void)
{
    if (g_poll_thread != NULL) {
        g_poll_stop = 1;
        threadJoin(g_poll_thread, U64_MAX);
        threadFree(g_poll_thread);
        g_poll_thread = NULL;
    }
}
