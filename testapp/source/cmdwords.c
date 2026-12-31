// SPDX-License-Identifier: GPL-3.0-or-later
// Phase 58. The first list (16 words) writes the second one's size and address and jumps to it: its 10 words after the
// jump are never read. The second list (12 words) ends with the command that raises the P3D interrupt. So the GPU reads
// 6 + 12 = 18 words in 2 lists. A host that counts the queue's size says 16, one that counts both lists whole says 28.
#include "cmdwords.h"

#include <3ds.h>
#include <string.h>

#include "laz_limits.h"

enum { FIRST_WORDS = 16, SECOND_WORDS = 12, FINALIZE_VALUE = 0x12345678 };

static volatile uint32_t g_words[2];  // done, failed

// A command is its value, then this header: the register, the byte mask and the number of further values.
static u32 header(u32 reg, u32 mask, u32 extra)
{
    return GPUCMD_HEADER(0, mask, reg) | extra << 20;
}

static void fill(u32 *first, u32 *second)
{
    memset(first, 0, FIRST_WORDS * 4);      // value 0 under mask 0: writes nothing
    memset(second, 0, SECOND_WORDS * 4);
    first[0] = SECOND_WORDS * 4 >> 3;
    first[1] = header(GPUREG_CMDBUF_SIZE0, 0xF, 0);
    first[2] = osConvertVirtToPhys(second) >> 3;
    first[3] = header(GPUREG_CMDBUF_ADDR0, 0xF, 0);
    first[4] = 1;
    first[5] = header(GPUREG_CMDBUF_JUMP0, 0xF, 0);
    second[5] = header(0, 0, 3);            // words 4 to 8: a command with three further values; 9 pads to 8 bytes
    second[10] = FINALIZE_VALUE;
    second[11] = header(GPUREG_FINALIZE, 0xF, 0);
}

void cmdwords_run(void)
{
    u32 *first = linearAlloc(FIRST_WORDS * 4);
    u32 *second = linearAlloc(SECOND_WORDS * 4);
    words_log("cmdwords", g_words, 2);
    if (first == NULL || second == NULL) {
        g_words[1] = 1;
    } else {
        fill(first, second);
        for (int i = 0; i < 3; i++) {
            gspWaitForVBlank();             // the lists get a frame of their own
        }
        (void)GSPGPU_FlushDataCache(second, SECOND_WORDS * 4);
        if (R_FAILED(GX_ProcessCommandList(first, FIRST_WORDS * 4, GX_CMDLIST_FLUSH))) {
            g_words[1] = 2;
        } else {
            gspWaitForP3D();
        }
        for (int i = 0; i < 3; i++) {
            gspWaitForVBlank();
        }
    }
    linearFree(second);
    linearFree(first);
    g_words[0] = LAZ_WORDS_DONE;
}
