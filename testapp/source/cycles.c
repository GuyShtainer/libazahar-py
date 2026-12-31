// SPDX-License-Identifier: GPL-3.0-or-later
// Phase 56 (docs/plans/phase-56.md, section 9, T7 and T8). Each loop is in assembly, so the compiler cannot change it,
// starts on a 256-byte line (none crosses a page) and ends with "subs; bne". At 268 MHz a tick is a cycle.
#include "cycles.h"

#include <3ds.h>
#include <stdint.h>

#include "laz_limits.h"

enum {
    CY_PASSES = 100000,
    CY_LONG_PASSES = 2000000,  // the chained multiplies again, for a state saved inside: about 0.3 s
};

// The order is the order of the words. tests/python/test_p56_b_cycles.py reads them by these places.
enum CycleWord {
    CW_DONE = 0,
    CW_PHASE,          // 1 while the long loop runs, 2 after
    CW_PASSES,         // CY_PASSES
    CW_MUL_CHAIN,      // 8 multiplies, each on the one before
    CW_MUL_APART,      // 8 multiplies that share no result
    CW_VMLA_CHAIN,     // 8 float multiply-adds into one register
    CW_VMLA_APART,     // into eight
    CW_LOAD_ADDRESS,   // 8 loads, each address from the load before
    CW_LOCK,           // one free LightLock: lock and unlock
    CW_EDGE,           // a float add that needs the multiply before the loop (charged on every pass)
    CW_LONG,           // CY_LONG_PASSES of CW_MUL_CHAIN
    CW_COUNT,
};

#define LAZ_LOOP __attribute__((naked, noinline, aligned(256)))

static volatile uint32_t g_words[CW_COUNT];
static const void *g_cell = &g_cell;  // a load from here gives the same address

static LAZ_LOOP void mul_chain(uint32_t passes __attribute__((unused)))
{
    __asm__ volatile("mov r1, #1\n mov r2, #1\n"
                     "1:\n"
                     ".rept 8\n mul r1, r2, r1\n .endr\n"
                     "subs r0, r0, #1\n bne 1b\n bx lr\n");
}

static LAZ_LOOP void mul_apart(uint32_t passes __attribute__((unused)))
{
    __asm__ volatile("push {r4-r9}\n mov r1, #1\n mov r2, #1\n"
                     "1:\n"
                     "mul r3, r2, r1\n mul r4, r2, r1\n mul r5, r2, r1\n mul r6, r2, r1\n"
                     "mul r7, r2, r1\n mul r8, r2, r1\n mul r9, r2, r1\n mul r12, r2, r1\n"
                     "subs r0, r0, #1\n bne 1b\n pop {r4-r9}\n bx lr\n");
}

static LAZ_LOOP void vmla_chain(uint32_t passes __attribute__((unused)))
{
    __asm__ volatile("mov r1, #0\n vmov s0, r1\n vmov s1, r1\n vmov s2, r1\n"
                     ".rept 8\n nop\n .endr\n"  // the first multiply-add must not wait for the moves above
                     "1:\n"
                     ".rept 8\n vmla.f32 s0, s1, s2\n .endr\n"
                     "subs r0, r0, #1\n bne 1b\n bx lr\n");
}

static LAZ_LOOP void vmla_apart(uint32_t passes __attribute__((unused)))
{
    __asm__ volatile("mov r1, #0\n vmov s0, r1\n vmov s1, r1\n vmov s2, r1\n vmov s3, r1\n"
                     "vmov s4, r1\n vmov s5, r1\n vmov s6, r1\n vmov s7, r1\n vmov s8, r1\n vmov s9, r1\n"
                     "1:\n"
                     "vmla.f32 s2, s0, s1\n vmla.f32 s3, s0, s1\n vmla.f32 s4, s0, s1\n vmla.f32 s5, s0, s1\n"
                     "vmla.f32 s6, s0, s1\n vmla.f32 s7, s0, s1\n vmla.f32 s8, s0, s1\n vmla.f32 s9, s0, s1\n"
                     "subs r0, r0, #1\n bne 1b\n bx lr\n");
}

static LAZ_LOOP void load_address(uint32_t passes __attribute__((unused)), const void *cell __attribute__((unused)))
{
    __asm__ volatile("1:\n"
                     ".rept 8\n ldr r1, [r1]\n .endr\n"
                     "subs r0, r0, #1\n bne 1b\n bx lr\n");
}

static LAZ_LOOP void edge_wait(uint32_t passes __attribute__((unused)))
{
    __asm__ volatile("mov r1, #0\n vmov s2, r1\n vmov s3, r1\n vmov s4, r1\n"
                     "vmul.f32 s0, s2, s3\n"
                     "1:\n"
                     "vadd.f32 s1, s0, s4\n"
                     "subs r0, r0, #1\n bne 1b\n bx lr\n");
}

static void lock_loop(uint32_t passes)
{
    static LightLock lock;
    LightLock_Init(&lock);
    for (uint32_t i = 0; i < passes; i++) {
        LightLock_Lock(&lock);
        LightLock_Unlock(&lock);
    }
}

static uint32_t ticks_of(void (*loop)(uint32_t), uint32_t passes)
{
    const u64 start = svcGetSystemTick();
    loop(passes);
    return (uint32_t)(svcGetSystemTick() - start);
}

void cycles_run(void)
{
    words_log("cycles", g_words, CW_COUNT);
    g_words[CW_PASSES] = CY_PASSES;
    g_words[CW_MUL_CHAIN] = ticks_of(mul_chain, CY_PASSES);
    g_words[CW_MUL_APART] = ticks_of(mul_apart, CY_PASSES);
    g_words[CW_VMLA_CHAIN] = ticks_of(vmla_chain, CY_PASSES);
    g_words[CW_VMLA_APART] = ticks_of(vmla_apart, CY_PASSES);
    const u64 start = svcGetSystemTick();
    load_address(CY_PASSES, &g_cell);
    g_words[CW_LOAD_ADDRESS] = (uint32_t)(svcGetSystemTick() - start);
    g_words[CW_LOCK] = ticks_of(lock_loop, CY_PASSES);
    g_words[CW_EDGE] = ticks_of(edge_wait, CY_PASSES);
    g_words[CW_PHASE] = 1;
    g_words[CW_LONG] = ticks_of(mul_chain, CY_LONG_PASSES);
    g_words[CW_PHASE] = 2;
    g_words[CW_DONE] = LAZ_WORDS_DONE;
}
