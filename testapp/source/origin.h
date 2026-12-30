// SPDX-License-Identifier: GPL-3.0-or-later
// Keys origin=F and rewrite=1 (phase 57): writes of known kinds on the frames around F, for a tool that asks where a
// value came from, and a function written anew each frame. Every symbol is global so a test finds it by name.
#ifndef LAZ_ORIGIN_H
#define LAZ_ORIGIN_H

#include <stdint.h>

#define LAZ_ORIGIN_MIN 10u                  // origin=F: the frames F-8..F+1 must exist
#define LAZ_ORIGIN_BAD 0x000BAD00u          // an address nothing is mapped at (below the program)
#define LAZ_ORIGIN_MIRROR_AT 0x0E000000u    // where the second mapping of origin_page is put

extern volatile uint32_t origin_mirrored;   // the address of a heap word that is written through a second mapping
extern volatile uint32_t origin_sys_word;   // written by a system call
extern volatile int32_t origin_strex_word;  // written by STREX
extern volatile uint32_t origin_file_word;  // four bytes a file read puts there
extern volatile uint32_t origin_pair[2];    // one STM over both
extern volatile uint32_t origin_thrice;     // three stores in one frame
extern volatile uint32_t origin_src;        // origin_store puts the bad pointer here
extern volatile uint32_t origin_ptr;        // origin_copy copies it here; origin_use reads through it
extern volatile uint32_t origin_read;       // what origin_use read
extern volatile uint32_t origin_after_mirror; // stored right after the mirrored word, in the same frame
extern volatile uint32_t origin_miss_at;    // misses=F: the number of the load that runs (0 to 4)
extern volatile uint32_t origin_rewrites;   // rewrite=1: the sum of what the written functions returned

void origin_store(uint32_t value);
void origin_copy(void);
void origin_use(void);
uint32_t origin_load(const volatile uint32_t *from);
// misses=F, on frame F.
void origin_misses(void);
// Called once a frame: origin F (0 = off) and rewrite (0 = off).
void origin_frame(uint32_t f, uint32_t origin, uint32_t rewrite);

#endif
