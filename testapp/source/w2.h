// SPDX-License-Identifier: GPL-3.0-or-later
// Phase 13 watch=2 sites (laz-1300 F1): one memory instruction per distinct dynarmic path, each with a global label
// at the accessing instruction, all data in the page-aligned block w2_data (the tests watch its words by offset).
#ifndef LAZ_W2_H
#define LAZ_W2_H

// Word offsets (bytes) inside w2_data of the words the tests watch. Initial values are in w2.c's assembly.
enum {
    W2_ATOMIC = 0,   // LDREX/STREX counter
    W2_PAIR = 4,     // 2 words, STMIA target
    W2_PAIR2 = 12,   // 2 words, LDMIA source; word 0 holds the address of the decoy
    W2_DECOY = 20,   // 2 words
    W2_STACK = 28,   // 2 words: pre-index store hits the first, post-index load reads it
    W2_POP = 36,     // holds the address of the return label of the "ldr pc,[r0],#4" site
    W2_STALE = 40,   // the stale-register store target
    W2_TW = 44,      // 2 words, Thumb STMIA target
    W2_TR = 52,      // 2 words, Thumb LDMIA source
};

// Fill w2_data (frame LAZ_WATCH2_INIT_FRAME); the tests add their watches later.
void w2_init(void);
// Run every site once in a fixed order and log one "w2 <site> a= b= c=" line per site. The app never reads w2_data.
void w2_run(void);

#endif
