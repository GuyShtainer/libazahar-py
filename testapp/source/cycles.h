// SPDX-License-Identifier: GPL-3.0-or-later
// The key cycles=1 (phase 56): seven loops whose cycles depend on what a processor waits for.
#ifndef LAZ_CYCLES_H
#define LAZ_CYCLES_H

// cycles=1, at boot: the ticks of each loop of cycles.c, as words (CycleWord there).
void cycles_run(void);

#endif
