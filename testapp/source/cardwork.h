// SPDX-License-Identifier: GPL-3.0-or-later
// The key reads=N:SIZE: known SD card work at boot, between two functions a script can stop at. Its own counts and
// ticks are the words of g_reads.
#ifndef LAZ_CARDWORK_H
#define LAZ_CARDWORK_H

#include <stdint.h>

#define LAZ_READS_FILE_BYTES 0x200000u  // one file of 2 MB; N * SIZE may not be larger

enum { READS_OPENS, READS_READS, READS_BYTES, READS_TICKS, READS_ONE_TICKS, READS_WORDS };

extern volatile uint32_t g_reads[READS_WORDS];

void reads_begin(void);  // the file is made; nothing of the card work under test has run
void reads_end(void);    // the file is closed again

// One open, `n` reads of `size` bytes at scattered places, one read of n * size bytes, one close.
void reads_run(uint32_t n, uint32_t size);

#endif
