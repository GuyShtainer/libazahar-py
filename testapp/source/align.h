// SPDX-License-Identifier: GPL-3.0-or-later
// Keys align=F:MODES and ask=F: 64-bit atomics at good and bad addresses, and two system calls to stop at (align.c).
#ifndef LAZ_ALIGN_H
#define LAZ_ALIGN_H

#include <stdint.h>

// The order is fixed: control.c's names follow it.
typedef enum {
    ALIGN_NONE = 0,
    ALIGN_LD,      // an ldrexd at an address with % 8 = 4
    ALIGN_ST,      // a good ldrexd, then a strexd at + 4 whose status register holds ALIGN_MARKER
    ALIGN_ADD,     // __atomic_fetch_add at an address with % 16 = 12
    ALIGN_PLAIN,   // ldrd and strd at + 4
    ALIGN_COND,    // a skipped ldrexd at + 4, a taken one at + 0, a branch not taken
    ALIGN_ATOMIC,  // __atomic_load_n at + 4
    ALIGN_LOOP,    // from this frame on, every frame: ALIGN_LOOP_N good 64-bit atomics
    ALIGN_W,       // ldrex/strex two bytes off, across a 16-byte line
    ALIGN_H,       // ldrexh/strexh one byte off, across a 16-byte line
    ALIGN_MODES,
} align_mode;

#define ALIGN_MARKER 0x5AFE5AFEu

// Log the words' address; call once before the first align_run.
void align_start(void);
// One mode's instructions, now.
void align_run(align_mode mode);
// The work of ALIGN_LOOP for one frame.
void align_loop_frame(void);

// ask=F: open ptm:u (early, so that the open is no part of frame F), then at frame F one svcGetProcessorID and one
// battery request, and a line with their answers.
void ask_start(void);
void ask_frame(uint32_t frame);

#endif
