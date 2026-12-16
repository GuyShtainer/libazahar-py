// SPDX-License-Identifier: GPL-3.0-or-later
// Phase 13 watch=2 sites (laz-1300 F1). The sites are assembly so each accessing instruction has a stable global label
// (w2_<site>): the tests compare a watch stop's pc with it. Results go to w2_res (never watched), then one log line each.
#include "w2.h"

#include <stddef.h>
#include <stdint.h>

#include "record.h"
#include "sdlog.h"

uint32_t w2_res[4];

void w2_atomic_fn(uint32_t *res);
void w2_stm_fn(uint32_t *res);
void w2_ldm_base_fn(uint32_t *res);
void w2_wb_pre_fn(uint32_t *res);
void w2_wb_post_fn(uint32_t *res);
void w2_pop_pc_fn(uint32_t *res);
void w2_stale_fn(uint32_t *res);
void w2_thumb_fn(uint32_t *res);

extern uint32_t w2_data[];        // one 4096-aligned block in bss (so the app's data layout stays as it was)
extern uint32_t w2_unwatched[];
void w2_pop_ret(void);

__asm__(
    ".section .bss.w2,\"aw\",%nobits\n"
    ".balign 4096\n"
    ".global w2_data\n"
    "w2_data:\n"
    "    .space 4096\n"
    ".global w2_unwatched\n"
    "w2_unwatched:\n"
    "    .space 4\n"
    ".previous\n"

    ".section .text.w2,\"ax\",%progbits\n"
    ".arm\n"
    ".balign 4\n"
    // atomic: 8 x (LDREX, ADD, STREX, retry); res[0] = the last value stored
    ".global w2_atomic_fn\n"
    "w2_atomic_fn:\n"
    "    push {r4-r6, lr}\n"
    "    mov r4, r0\n"
    "    ldr r0, =w2_data\n"
    "    mov r5, #8\n"
    "2:\n"
    ".global w2_atomic_ld\n"
    "w2_atomic_ld:\n"
    "    ldrex r1, [r0]\n"
    "    add r1, r1, #1\n"
    ".global w2_atomic_st\n"
    "w2_atomic_st:\n"
    "    strex r2, r1, [r0]\n"
    "    cmp r2, #0\n"
    "    bne 2b\n"
    "    subs r5, r5, #1\n"
    "    bne 2b\n"
    "    str r1, [r4]\n"
    "    pop {r4-r6, pc}\n"
    ".ltorg\n"
    // stm: STMIA r0,{r1,r2}; res[0] = r0 after
    ".global w2_stm_fn\n"
    "w2_stm_fn:\n"
    "    push {r4, lr}\n"
    "    mov r4, r0\n"
    "    ldr r0, =w2_data + 4\n"
    "    ldr r1, =0x11110001\n"
    "    ldr r2, =0x22220002\n"
    ".global w2_stm\n"
    "w2_stm:\n"
    "    stmia r0, {r1, r2}\n"
    "    str r0, [r4]\n"
    "    pop {r4, pc}\n"
    ".ltorg\n"
    // ldm_base: LDMIA r0,{r0,r1} with the base in the list; res[0] = r0, res[1] = r1 after
    ".global w2_ldm_base_fn\n"
    "w2_ldm_base_fn:\n"
    "    push {r4, lr}\n"
    "    mov r4, r0\n"
    "    ldr r0, =w2_data + 12\n"
    ".global w2_ldm_base\n"
    "w2_ldm_base:\n"
    "    ldmia r0, {r0, r1}\n"
    "    str r0, [r4]\n"
    "    str r1, [r4, #4]\n"
    "    pop {r4, pc}\n"
    ".ltorg\n"
    // wb_pre: STR r1,[r0,#-4]! ; res[0] = r0 after
    ".global w2_wb_pre_fn\n"
    "w2_wb_pre_fn:\n"
    "    push {r4, lr}\n"
    "    mov r4, r0\n"
    "    ldr r0, =w2_data + 32\n"
    "    ldr r1, =0x44440004\n"
    ".global w2_wb_pre\n"
    "w2_wb_pre:\n"
    "    str r1, [r0, #-4]!\n"
    "    str r0, [r4]\n"
    "    pop {r4, pc}\n"
    ".ltorg\n"
    // wb_post: LDR r2,[r1],#4 ; res[0] = r1 after, res[1] = r2
    ".global w2_wb_post_fn\n"
    "w2_wb_post_fn:\n"
    "    push {r4, lr}\n"
    "    mov r4, r0\n"
    "    ldr r1, =w2_data + 28\n"
    ".global w2_wb_post\n"
    "w2_wb_post:\n"
    "    ldr r2, [r1], #4\n"
    "    str r1, [r4]\n"
    "    str r2, [r4, #4]\n"
    "    pop {r4, pc}\n"
    ".ltorg\n"
    // pop_pc: LDR pc,[r0],#4 from the word that holds &w2_pop_ret; res[0] = r0 after
    ".global w2_pop_pc_fn\n"
    "w2_pop_pc_fn:\n"
    "    push {r4, lr}\n"
    "    mov r4, r0\n"
    "    ldr r0, =w2_data + 36\n"
    ".global w2_pop_pc\n"
    "w2_pop_pc:\n"
    "    ldr pc, [r0], #4\n"
    "    udf #0\n"
    ".global w2_pop_ret\n"
    "w2_pop_ret:\n"
    "    str r0, [r4]\n"
    "    pop {r4, pc}\n"
    ".ltorg\n"
    // stale: MOV r1,#1 ; STR r1,[watched] ; MOV r1,#5 ; STR r1,[unwatched]; res[0] = r1 after
    ".global w2_stale_fn\n"
    "w2_stale_fn:\n"
    "    push {r4, lr}\n"
    "    mov r4, r0\n"
    "    ldr r0, =w2_data + 40\n"
    "    ldr r3, =w2_unwatched\n"
    "    ldr r1, =0xDEAD0001\n"
    "    mov r1, #1\n"
    ".global w2_stale\n"
    "w2_stale:\n"
    "    str r1, [r0]\n"
    "    mov r1, #5\n"
    "    str r1, [r3]\n"
    "    str r1, [r4]\n"
    "    pop {r4, pc}\n"
    ".ltorg\n"
    // thumb: STMIA r0!,{r1,r2} then LDMIA r3!,{r4,r5}; res[0] = r0, res[1] = r3, res[2] = r4 after
    ".global w2_thumb_fn\n"
    "w2_thumb_fn:\n"
    "    push {r4-r6, lr}\n"
    "    mov r6, r0\n"
    "    ldr r0, =w2_data + 44\n"
    "    ldr r3, =w2_data + 52\n"
    "    ldr r1, =0x55550005\n"
    "    ldr r2, =0x66660006\n"
    "    adr r5, w2_thumb_blk\n"
    "    orr r5, r5, #1\n"
    "    blx r5\n"
    "    str r0, [r6]\n"
    "    str r3, [r6, #4]\n"
    "    str r4, [r6, #8]\n"
    "    pop {r4-r6, pc}\n"
    ".ltorg\n"
    ".balign 4\n"
    ".thumb\n"
    ".syntax unified\n"
    ".thumb_func\n"
    "w2_thumb_blk:\n"
    ".global w2_thumb_stm\n"
    "w2_thumb_stm:\n"
    "    stmia r0!, {r1, r2}\n"
    ".global w2_thumb_ldm\n"
    "w2_thumb_ldm:\n"
    "    ldmia r3!, {r4, r5}\n"
    "    bx lr\n"
    ".arm\n"
    ".syntax divided\n"
    ".previous\n");

// Set the initial words. Runs once at LAZ_WATCH2_INIT_FRAME, long before the tests add their watches.
void w2_init(void)
{
    w2_data[W2_ATOMIC / 4] = 0x00001000u;
    w2_data[W2_PAIR2 / 4] = (uint32_t)(uintptr_t)&w2_data[W2_DECOY / 4];
    w2_data[W2_PAIR2 / 4 + 1] = 0x33330003u;
    w2_data[W2_DECOY / 4] = 0xAAAA0005u;
    w2_data[W2_DECOY / 4 + 1] = 0xBBBB0006u;
    w2_data[W2_STACK / 4 + 1] = 0x88880008u;
    w2_data[W2_POP / 4] = (uint32_t)(uintptr_t)&w2_pop_ret;
    w2_data[W2_STALE / 4] = 0x99990009u;
    w2_data[W2_TR / 4] = 0xCCCC000Cu;
    w2_data[W2_TR / 4 + 1] = 0xDDDD000Du;
}

static void line(const char *site, uint32_t n)
{
    char buf[LAZ_LOG_LINE_MAX];
    const int len = record_fmt_w2(buf, sizeof(buf), site, n > 0 ? w2_res[0] : 0u, n > 1 ? w2_res[1] : 0u,
                                  n > 2 ? w2_res[2] : 0u);
    if (len > 0) {
        (void)sdlog_line(buf, len);
    }
}

void w2_run(void)
{
    static const struct {
        const char *name;
        void (*fn)(uint32_t *);
        uint32_t n;
    } sites[] = {{"atomic", w2_atomic_fn, 1}, {"stm", w2_stm_fn, 1},         {"ldm_base", w2_ldm_base_fn, 2},
                 {"wb_pre", w2_wb_pre_fn, 1}, {"wb_post", w2_wb_post_fn, 2}, {"pop_pc", w2_pop_pc_fn, 1},
                 {"stale", w2_stale_fn, 1},   {"thumb", w2_thumb_fn, 3}};
    for (size_t i = 0; i < sizeof(sites) / sizeof(sites[0]); i++) {
        w2_res[0] = w2_res[1] = w2_res[2] = 0;
        sites[i].fn(w2_res);
        line(sites[i].name, sites[i].n);
    }
}
