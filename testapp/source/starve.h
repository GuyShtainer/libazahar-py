// SPDX-License-Identifier: GPL-3.0-or-later
// The keys starve=F and poll=1: a thread that takes the processor for ever, and one that polls.
#ifndef LAZ_STARVE_H
#define LAZ_STARVE_H

#include <stdint.h>

// Never returns: a thread above the main thread runs it, so the main thread gets no more time.
void starve_forever(void) __attribute__((noreturn));

// Called every frame while starve or poll is on. starve: from that frame a thread at the main thread's priority - 1
// loops in starve_forever. poll: a thread at the main thread's priority + 1 sleeps 0.1 ms over and over.
void starve_frame(uint32_t f, uint32_t starve, uint32_t poll);

// Stop the polling thread. Safe when nothing was started.
void starve_exit(void);

#endif
