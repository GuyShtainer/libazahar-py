// SPDX-License-Identifier: GPL-3.0-or-later
// Keys align=F:MODES and ask=F (phase 64): the input for the count of badly aligned 64-bit atomics, the alignment stop,
// the call stops and the "which lines ran" table. The functions with an exact instruction list are in assembly, so the
// compiler cannot change them.
#include "align.h"

#include <3ds.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>

#include "laz_limits.h"
#include "record.h"
#include "sdlog.h"

enum { ALIGN_LOOP_N = 20000 };

// The order is the order of the words: a test reads them by these places.
enum AlignWord {
    AW_DONE = 0,  // LAZ_WORDS_DONE once align_start ran
    AW_LD,        // the address ALIGN_LD loads from
    AW_ST,        // the address ALIGN_ST stores to
    AW_ADD,       // the address ALIGN_ADD adds at
    AW_STATUS,    // the status register of ALIGN_ST's strexd afterwards
    AW_ADD_LOW,   // the 64-bit value at AW_ADD after ALIGN_ADD: 0x00000002_00000000 when right
    AW_ADD_HIGH,
    AW_RUNS,      // modes run so far
    AW_COUNT,
};

static volatile uint32_t g_words[AW_COUNT];
static uint64_t g_buf[ALIGN_MODES][4] __attribute__((aligned(16)));
static uint64_t g_loop __attribute__((aligned(8)));

static uint8_t *bytes_of(align_mode mode)
{
    assert(mode > ALIGN_NONE && mode < ALIGN_MODES);
    return (uint8_t *)g_buf[mode];
}

#define ASM_FUNC __attribute__((naked, noinline, used))

static ASM_FUNC void align_ld(const void *at __attribute__((unused)))
{
    __asm__ volatile("push {r4, r5}\n ldrexd r4, r5, [r0]\n clrex\n pop {r4, r5}\n bx lr\n");
}

// r0: an address with % 8 = 0. Returns the status register of the strexd at r0 + 4.
static ASM_FUNC uint32_t align_st(void *good __attribute__((unused)), uint32_t marker __attribute__((unused)))
{
    __asm__ volatile("push {r4, r5, r6, r7}\n mov r6, r1\n add r1, r0, #4\n mov r2, #1\n mov r3, #2\n"
                     "ldrexd r4, r5, [r0]\n"
                     "strexd r6, r2, r3, [r1]\n"
                     "mov r0, r6\n pop {r4, r5, r6, r7}\n bx lr\n");
}

static ASM_FUNC void align_plain(void *at __attribute__((unused)))
{
    __asm__ volatile("push {r4, r5}\n ldrd r4, r5, [r0, #4]\n strd r4, r5, [r0, #4]\n pop {r4, r5}\n bx lr\n");
}

static ASM_FUNC void align_cond(const void *good __attribute__((unused)))
{
    __asm__ volatile("push {r4, r5}\n"
                     "mov r3, #0\n"
                     "add r1, r0, #4\n"
                     "cmp r3, #1\n"
                     "beq 1f\n"
                     "addeq r3, r3, #5\n"
                     "ldrexdeq r4, r5, [r1]\n"
                     "ldrexdne r4, r5, [r0]\n"
                     "clrex\n"
                     "1:\n"
                     "pop {r4, r5}\n bx lr\n");
}

static ASM_FUNC void align_word(void *at __attribute__((unused)))
{
    __asm__ volatile("ldrex r1, [r0]\n strex r2, r1, [r0]\n bx lr\n");
}

static ASM_FUNC void align_half(void *at __attribute__((unused)))
{
    __asm__ volatile("ldrexh r1, [r0]\n strexh r2, r1, [r0]\n bx lr\n");
}

static __attribute__((noipa)) void align_add(uint64_t *at)
{
    (void)__atomic_fetch_add(at, 1u, __ATOMIC_SEQ_CST);
}

static __attribute__((noipa)) uint64_t align_atomic(const uint64_t *at)
{
    return __atomic_load_n(at, __ATOMIC_SEQ_CST);
}

static __attribute__((noipa)) void align_loop(uint32_t n)
{
    for (uint32_t i = 0; i < n; i++) {
        (void)__atomic_fetch_add(&g_loop, 1u, __ATOMIC_RELAXED);
    }
}

void align_loop_frame(void)
{
    align_loop(ALIGN_LOOP_N);
}

void align_start(void)
{
    g_words[AW_LD] = (uint32_t)(uintptr_t)(bytes_of(ALIGN_LD) + 4);
    g_words[AW_ST] = (uint32_t)(uintptr_t)(bytes_of(ALIGN_ST) + 4);
    g_words[AW_ADD] = (uint32_t)(uintptr_t)(bytes_of(ALIGN_ADD) + 12);
    g_words[AW_DONE] = LAZ_WORDS_DONE;
    words_log("align", g_words, AW_COUNT);
}

void align_run(align_mode mode)
{
    switch (mode) {
    case ALIGN_LD:
        align_ld(bytes_of(mode) + 4);
        break;
    case ALIGN_ST:
        g_words[AW_STATUS] = align_st(bytes_of(mode), ALIGN_MARKER);
        break;
    case ALIGN_ADD: {
        volatile uint32_t *half = (volatile uint32_t *)(bytes_of(mode) + 12);
        half[0] = 0xFFFFFFFFu;
        half[1] = 1u;
        align_add((uint64_t *)(void *)(bytes_of(mode) + 12));
        g_words[AW_ADD_LOW] = half[0];
        g_words[AW_ADD_HIGH] = half[1];
        break;
    }
    case ALIGN_PLAIN:
        align_plain(bytes_of(mode));
        break;
    case ALIGN_COND:
        align_cond(bytes_of(mode));
        break;
    case ALIGN_ATOMIC:
        (void)align_atomic((const uint64_t *)(const void *)(bytes_of(mode) + 4));
        break;
    case ALIGN_W:
        align_word(bytes_of(mode) + 14);
        break;
    case ALIGN_H:
        align_half(bytes_of(mode) + 15);
        break;
    default:  // ALIGN_LOOP runs from the frame loop
        break;
    }
    g_words[AW_RUNS]++;
}

static __attribute__((noipa)) void laz_ask(s32 *core, Result *rc, u8 *level)
{
    *core = svcGetProcessorID();
    *rc = PTMU_GetBatteryLevel(level);
}

void ask_start(void)
{
    static int open;
    if (!open && R_SUCCEEDED(ptmuInit())) {
        open = 1;
        (void)atexit(ptmuExit);
    }
}

void ask_frame(uint32_t frame)
{
    char buf[LAZ_LOG_LINE_MAX];
    s32 core = -1;
    Result rc = -1;
    u8 level = 0;
    laz_ask(&core, &rc, &level);
    const int len = snprintf(buf, sizeof(buf), "ask f=%lu core=%ld rc=%08lx level=%u\n", (unsigned long)frame,
                             (long)core, (unsigned long)rc, (unsigned)level);
    if (len > 0) {
        (void)sdlog_line(buf, len);  // a failed log write shows as a missing line
    }
}
