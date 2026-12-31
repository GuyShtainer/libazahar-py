// SPDX-License-Identifier: GPL-3.0-or-later
// The key cmdwords=1 (phase 58): one command list of known length that calls a second one, for the host's count of the
// command words the GPU reads.
#ifndef LAZ_CMDWORDS_H
#define LAZ_CMDWORDS_H

// cmdwords=1, at boot and before citro3d is up: the two lists, run once. Of the first 6 words are read, the second is 12.
void cmdwords_run(void);

#endif
