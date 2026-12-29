// SPDX-License-Identifier: GPL-3.0-or-later
// The keys limits=1, core1=1 and svcinfo=1 (phase 54): what a real console refuses. Each measurement runs once, at
// boot, and leaves its results as 32-bit words in one array; a log line "words name=<n> addr=0x... n=<count>" names
// it before the measurement starts. Word 0 is 0 until the array is complete, then LAZ_WORDS_DONE.
#ifndef LAZ_LIMITS_H
#define LAZ_LIMITS_H

#include <stdint.h>

#define LAZ_WORDS_DONE 0x600D0054u

// Write the "words" line of an array to the log.
void words_log(const char *name, const volatile uint32_t *addr, unsigned n);

// limits=1: threads, events, mutexes, semaphores and timers until refused (LimitWord in limits.c).
void limits_run(void);
// core1=1: a thread on core 1 without and with a processor limit, and the limit back to 0.
void core1_run(void);
// svcinfo=1: the two srv calls for three names, and svcGetSystemInfo(0x10001). fast: the clock to leave set.
void svcinfo_run(int fast);

#endif
