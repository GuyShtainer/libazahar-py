// SPDX-License-Identifier: GPL-3.0-or-later
// The presses of the card failure tests (lazpy 0077). Nothing here writes a log to the card: a log would use up room.
//   SELECT: make sdmc:/sd60/ and its files and open the handles the next presses use
//   UP: fopen, fwrite without a buffer (over old bytes, then past the end), fflush, fclose, fsync, ftruncate
//   DOWN: close what is still open
//   LEFT / RIGHT: write g_sd60.size bytes into a new file, with / without the C library's buffer
//   START: fopen(old.bin, "w") and write g_sd60.size bytes over it, without a buffer
// Every press ends by asking the card: free space in all three calls, "is there a card", "can it be written".
#ifndef SDOPEN_CARD_H
#define SDOPEN_CARD_H

#include <3ds.h>

void card_press(u32 down, FS_Archive sd);

#endif
