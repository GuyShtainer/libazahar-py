// SPDX-License-Identifier: GPL-3.0-or-later
// Scene hot=1 (phase 60): time by function. Every function here is in assembly, so the compiler cannot change it, and
// starts on a 256-byte line (none crosses a page), so the ticks of one call can be worked out by hand. A frame:
//   the second thread (one step above the main thread, same processor core) is woken and goes to sleep at once;
//   hot_a runs its loop HOT_N times; a system call; hot_b runs its loop 3 * HOT_N times (both call hot_leaf);
//   hot_chain makes 20 nested calls. The second thread wakes during that work and runs hot_c.
#include "hot.h"

#include <3ds.h>
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>

#include "laz_limits.h"

enum {
    HOT_N = 4000,
    HOT_M = 2000,         // each of the two loops of hot_c
    HOT_STACK = 0x1000,
    HOT_WAKE_NS = 300000, // about 80,000 ticks: inside hot_b
};

// The order is the order of the words: a test reads them by these places.
enum HotWord {
    HW_DONE = 0,  // LAZ_WORDS_DONE once the second thread runs
    HW_CALLS,     // frames of work the main thread has started
    HW_CALLS_C,   // times the second thread has finished hot_c
    HW_N,
    HW_M,
    HW_COUNT,
};

#define HOT_FUNC __attribute__((naked, noinline, used, aligned(256)))

static volatile uint32_t g_words[HW_COUNT];
static LightEvent g_go, g_done;
static Thread g_thread;
static volatile int g_stop;

static HOT_FUNC void hot_leaf(void)
{
    __asm__ volatile("add r1, r1, #1\n add r1, r1, #2\n bx lr\n");
}

static HOT_FUNC void hot_a(uint32_t passes __attribute__((unused)))
{
    __asm__ volatile("push {r4, lr}\n mov r4, r0\n"
                     "1:\n"
                     "bl hot_leaf\n"
                     "subs r4, r4, #1\n bne 1b\n"
                     "pop {r4, pc}\n");
}

// The loop starts with a conditional instruction, which passes on every second pass.
static HOT_FUNC void hot_b(uint32_t passes __attribute__((unused)))
{
    __asm__ volatile("push {r4, lr}\n mov r4, r0\n mov r2, #0\n"
                     "tst r4, #1\n"
                     "1:\n"
                     "addeq r2, r2, #1\n"
                     "bl hot_leaf\n"
                     "subs r4, r4, #1\n beq 2f\n"
                     "tst r4, #1\n b 1b\n"
                     "2:\n"
                     "pop {r4, pc}\n");
}

// Two loops with a system call (svcGetSystemTick) between them and one after.
static HOT_FUNC void hot_c(uint32_t passes __attribute__((unused)))
{
    __asm__ volatile("push {r4, r5}\n mov r4, r0\n mov r5, r0\n"
                     "1:\n"
                     "add r2, r2, #1\n subs r4, r4, #1\n bne 1b\n"
                     "svc 0x28\n"
                     "2:\n"
                     "mul r3, r2, r2\n subs r5, r5, #1\n bne 2b\n"
                     "svc 0x28\n"
                     "pop {r4, r5}\n bx lr\n");
}

// 20 nested calls: the entry and 19 levels each push and call the next; the last one returns.
static HOT_FUNC void hot_chain(void)
{
    __asm__ volatile("push {lr}\n bl 1f\n pop {pc}\n"
                     ".rept 19\n"
                     "1:\n push {lr}\n bl 1f\n pop {pc}\n"
                     ".endr\n"
                     "1:\n bx lr\n");
}

static void hot_second(void *unused)
{
    (void)unused;
    for (;;) {
        LightEvent_Wait(&g_go);
        if (g_stop) {
            break;
        }
        svcSleepThread(HOT_WAKE_NS);
        hot_c(HOT_M);
        g_words[HW_CALLS_C]++;
        LightEvent_Signal(&g_done);
    }
}

static void hot_stop(void)
{
    if (g_thread == NULL) {
        return;
    }
    g_stop = 1;
    LightEvent_Signal(&g_go);
    (void)threadJoin(g_thread, U64_MAX);
    threadFree(g_thread);
    g_thread = NULL;
}

static int hot_start(void)
{
    s32 priority = 0x30;
    (void)svcGetThreadPriority(&priority, CUR_THREAD_HANDLE);
    assert(priority > 0x18);
    LightEvent_Init(&g_go, RESET_ONESHOT);
    LightEvent_Init(&g_done, RESET_ONESHOT);
    g_thread = threadCreate(hot_second, NULL, HOT_STACK, priority - 1, -2, false);
    if (g_thread == NULL) {
        return -1;
    }
    (void)atexit(hot_stop);
    g_words[HW_N] = HOT_N;
    g_words[HW_M] = HOT_M;
    g_words[HW_DONE] = LAZ_WORDS_DONE;
    words_log("hot", g_words, HW_COUNT);
    return 0;
}

void hot_frame(void)
{
    if (g_thread == NULL && hot_start() != 0) {
        return;  // word 0 stays 0: the test sees it
    }
    g_words[HW_CALLS]++;
    LightEvent_Signal(&g_go);
    hot_a(HOT_N);
    (void)svcGetSystemTick();
    hot_b(3 * HOT_N);
    hot_chain();
    LightEvent_Wait(&g_done);
}
