// SPDX-License-Identifier: GPL-3.0-or-later
// Opt-in hooks "kbds=1" and "kbds=2" (lazpy 0076): several keyboards for the scripted answers.
#ifndef LAZ_KBDS_H
#define LAZ_KBDS_H

#include <stddef.h>
#include <stdint.h>

#define LAZ_KBDS_FIRST 120u  // the frame that opens the first keyboard
#define LAZ_KBDS_STEP 30u    // frames from one keyboard to the next

// kbds=1 opens scene n (1..4) at frame LAZ_KBDS_FIRST + (n-1) * LAZ_KBDS_STEP; kbds=2 opens one keyboard at
// LAZ_KBDS_FIRST whose app refuses every text. Returns the length of the log line written to `line` after the
// keyboard closed, or 0 when frame f opens none.
int kbds_frame(uint32_t f, uint32_t mode, char *line, size_t cap);

#endif
