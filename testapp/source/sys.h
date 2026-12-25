// SPDX-License-Identifier: GPL-3.0-or-later
// The system keys sys, sys_refuse, sys_allow_at (lazpy.6: lid, battery, steps, slider, sleep).
#ifndef LAZ_SYS_H
#define LAZ_SYS_H

#include <stdint.h>

// Returns 0x51. Never inlined or folded into a caller, so that a test can change the constant in guest memory.
uint32_t sys_answer(void);

// Called once after the start line. every != 0: ptmuInit and the "sys_start" line. refuse != 0: sleep not allowed.
void sys_start(uint32_t every, uint32_t refuse);
// Called every frame f: allows sleep at frame allow_at, writes the "sys" line every `every` frames.
void sys_frame(uint32_t f, uint32_t every, uint32_t allow_at);
// ptmuExit, when sys_start did ptmuInit.
void sys_stop(void);

#endif
