// SPDX-License-Identifier: GPL-3.0-or-later
// Phase 13 opt-in hooks (laz-1300): HOME, breakpoint targets with a core-1 thread, a watched word.
// Every symbol below is global and kept in the ELF so a script can find its address (tests look them up by name).
#ifndef LAZ_HOOKS_H
#define LAZ_HOOKS_H

#include <stdint.h>

#define LAZ_BP_FRAME 120u
#define LAZ_WATCH_STORE_FRAME 150u
#define LAZ_WATCH_READ_FRAME 160u
#define LAZ_WATCH2_INIT_FRAME 10u   // watch=2: w2_data gets its initial words
#define LAZ_WATCH2_FRAME 170u   // watch=2: the w2 sites (w2.c) run once
#define LAZ_CORE1_EVERY 10u
#define LAZ_SPIN_FRAME 130u     // bp=2: the main thread busy-loops here (bp_spin) while the core-1 thread is told to call bp_core1
#define LAZ_SPIN_ITERS 300000u
#define LAZ_CORE1_BUSY_FRAMES 3u   // bp=2: after a bp_core1 call the core-1 thread busy-waits this many frames (it stays current on core 1)

// Breakpoint targets, all noinline: ARM, Thumb (with a BL and a conditional branch), a 5-iteration loop, and the
// function the core-1 thread calls. bp_svc_site holds the one svcSleepThread(1000000) call.
uint32_t bp_target(uint32_t x);
uint32_t bp_thumb(uint32_t x);
uint32_t bp_loop(void);
uint32_t bp_core1(uint32_t x);
void bp_svc_site(void);
uint32_t bp_spin(uint32_t n);   // ~6 instructions an iteration; a long run of the main thread with no block (laz-1300 F1, check 31)

extern volatile uint32_t watch_word;  // stored at frame 150 (0xC0FFEE00 + frame), read back at frame 160

// The crash and hang targets (keys abort, undef, spin), global and never inlined so a debugger can name them.
uint32_t crash_abort(void);   // one read of address 0
void crash_undef(void);       // one undefined instruction
void spin_forever(void);      // never returns

// Called once after the control file is parsed: home 1/2, bp 2 and sys need setup (0 = off).
void hooks_init(uint32_t home, uint32_t bp, uint32_t sys);
// Called every frame f when any of the four keys is on (it also keeps the frame number for the APT hook's lines).
void hooks_frame(uint32_t f, uint32_t home, uint32_t bp, uint32_t watch);
// Keys abort, undef, spin and jump at frame f; nothing when none is set. Returns 1 when the app must leave the main
// loop, so that the system jumps to the title of jump=.
int hooks_fault(uint32_t f);
// load=N: N thousand rounds of plain arithmetic, the result kept so the compiler cannot drop them.
void hooks_load(uint32_t thousands);
// Stop the core-1 thread and drop the apt hook. Safe when nothing was started.
void hooks_exit(void);

#endif
