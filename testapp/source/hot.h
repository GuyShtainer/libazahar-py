// SPDX-License-Identifier: GPL-3.0-or-later
// Key hot=1: the same work in known functions every frame, for the tests of "time by function" (hot.c).
#ifndef LAZ_HOT_H
#define LAZ_HOT_H

// One frame's work. Call it once per frame from the main thread. The first call starts the second thread.
void hot_frame(void);

#endif
