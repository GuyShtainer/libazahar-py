// SPDX-License-Identifier: GPL-3.0-or-later
// The key handover=1 (phase 56): what system calls cost and how long two threads take to answer each other.
#ifndef LAZ_HANDOVER_H
#define LAZ_HANDOVER_H

// handover=1, at boot: ticks, as words (HandWord in handover.c). Leaves the processor limit of core 1 at 0.
void handover_run(void);

#endif
