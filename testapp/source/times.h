// SPDX-License-Identifier: GPL-3.0-or-later
// The keys sdtime=1, gputime=1, wakes=1 and mix=F (phase 54): how long SD card work and drawing take. Results are words in an
// array named by a "words" log line (laz_limits.h). Nothing is logged while a time is taken.
#ifndef LAZ_TIMES_H
#define LAZ_TIMES_H

#include <stdint.h>

// sdtime=1, at boot: ticks of whole SD card jobs in /testapp (SdWord in times.c).
void sdtime_run(void);
// wakes=1, at boot: how timed waits end and what short reads cost (WakeWord in times.c).
void wakes_run(void);
// gputime=1, at boot and before citro3d is up: ticks of drawing work (GpuWord in times.c). Leaves citro3d down.
void gputime_run(void);
// mix=F: names the word of mix_frame in the log. Call once before the frame loop.
void mix_init(void);
// mix=F, after frame F was sent: a draw of 200,000 triangles without waiting, then a file write. The word holds 1
// while the draw runs, 2 while the file is being written.
void mix_frame(void);
void mix_exit(void);

#endif
