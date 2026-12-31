// SPDX-License-Identifier: GPL-3.0-or-later
// Keys origin=F and rewrite=1 (phase 57). See origin.h. On a real console the fatal error ends the app, and running a
// function written into the heap would fault: both keys are off unless control.txt asks.
#include <3ds.h>
#include <assert.h>
#include <malloc.h>

#include "origin.h"

enum { ORIGIN_PAGE = 0x1000, ORIGIN_CODE_WORDS = 2 };

volatile uint32_t origin_after_mirror;
volatile uint32_t origin_miss_at;
volatile uint32_t origin_mirrored;
volatile uint32_t origin_sys_word;
volatile int32_t origin_strex_word;
volatile uint32_t origin_file_word;
volatile uint32_t origin_pair[2];
volatile uint32_t origin_thrice;
volatile uint32_t origin_src;
volatile uint32_t origin_ptr;
volatile uint32_t origin_read;
volatile uint32_t origin_rewrites;

__attribute__((noinline)) void origin_store(uint32_t value)
{
    origin_src = value;
}

__attribute__((noinline)) void origin_copy(void)
{
    origin_ptr = origin_src;
}

__attribute__((noinline)) void origin_use(void)
{
    origin_read = *(const volatile uint32_t *)(uintptr_t)origin_ptr;
}

__attribute__((noinline)) uint32_t origin_load(const volatile uint32_t *from)
{
    return *from;
}

void origin_misses(void)
{
    enum { LOADS = 5 };
    static volatile uint32_t good = 1u;
    const volatile uint32_t *bad = (const volatile uint32_t *)(uintptr_t)LAZ_ORIGIN_BAD;
    const volatile uint32_t *const from[LOADS] = {&good, bad, &good, bad, bad};
    for (uint32_t i = 0; i < LOADS; i++) {
        origin_miss_at = i;
        (void)origin_load(from[i]);
    }
}

// F-8: a heap page gets a second mapping (only heap memory can have one) and its first word is stored through that.
static void write_mirror(uint32_t f)
{
    u32 out = 0;
    uint8_t *src = memalign(ORIGIN_PAGE, ORIGIN_PAGE);
    if (src == NULL) {
        return;
    }
    origin_mirrored = (uint32_t)src;
    if (R_FAILED(svcControlMemory(&out, LAZ_ORIGIN_MIRROR_AT, (u32)src, ORIGIN_PAGE, MEMOP_MAP,
                                  MEMPERM_READ | MEMPERM_WRITE))) {
        return;
    }
    *(volatile uint32_t *)LAZ_ORIGIN_MIRROR_AT = 0x11110000u + f;
    origin_after_mirror = f;
}

// F-5: four bytes of the control file, read straight into a global.
static void read_file_word(void)
{
    FS_Archive sd;
    Handle file;
    u32 got = 0;
    if (R_FAILED(FSUSER_OpenArchive(&sd, ARCHIVE_SDMC, fsMakePath(PATH_EMPTY, "")))) {
        return;
    }
    if (R_SUCCEEDED(FSUSER_OpenFile(&file, sd, fsMakePath(PATH_ASCII, "/testapp/control.txt"), FS_OPEN_READ, 0))) {
        (void)FSFILE_Read(file, &got, 0, (void *)&origin_file_word, sizeof(origin_file_word));
        (void)FSFILE_Close(file);
    }
    (void)FSUSER_CloseArchive(sd);
}

// F-4: one STM over two words, then three stores to one word.
static void write_pair_and_thrice(uint32_t f)
{
    register uint32_t a __asm__("r2") = 0x44440000u + f;
    register uint32_t b __asm__("r3") = 0x55550000u + f;
    __asm__ volatile("stmia %0, {%1, %2}" : : "r"(origin_pair), "r"(a), "r"(b) : "memory");
    origin_thrice = f;
    origin_thrice = f + 1u;
    origin_thrice = f + 2u;
}

// The fatal error of frame F+1: the app does not go on.
static void fatal(void)
{
    (void)ERRF_ThrowResultWithMessage(MAKERESULT(RL_FATAL, RS_INVALIDSTATE, RM_APPLICATION, RD_INVALID_ADDRESS),
                                      "origin");
    for (;;) {
        svcSleepThread(1000000000LL);
    }
}

static void origin_stage(uint32_t f, uint32_t origin)
{
    s32 count = 0;
    assert(origin >= LAZ_ORIGIN_MIN);
    if (f == origin - 8u) {
        write_mirror(f);
    } else if (f == origin - 7u) {
        (void)svcGetProcessList(&count, (u32 *)&origin_sys_word, 1);
    } else if (f == origin - 6u) {
        (void)__ldrex((s32 *)&origin_strex_word);
        (void)__strex((s32 *)&origin_strex_word, (s32)(0x33330000u + f));
    } else if (f == origin - 5u) {
        read_file_word();
    } else if (f == origin - 4u) {
        write_pair_and_thrice(f);
    } else if (f == origin - 3u) {
        origin_store(LAZ_ORIGIN_BAD);
    } else if (f == origin - 2u) {
        origin_copy();
    } else if (f == origin - 1u) {
        svcSleepThread(1000000LL);
    } else if (f == origin) {
        origin_use();
    } else if (f == origin + 1u) {
        fatal();
    }
}

// rewrite=1: the function "return f & 0xff" is written into the heap, made visible to the processor and called.
static void rewrite_stage(uint32_t f)
{
    static uint32_t *code;
    if (code == NULL) {
        code = memalign(ORIGIN_PAGE, ORIGIN_PAGE);
    }
    if (code == NULL) {
        return;
    }
    code[0] = 0xE3A00000u | (f & 0xffu);   // mov r0, #f
    code[1] = 0xE12FFF1Eu;                 // bx lr
    (void)svcFlushProcessDataCache(CUR_PROCESS_HANDLE, (u32)code, ORIGIN_CODE_WORDS * 4u);
    register u32 r0 __asm__("r0") = (u32)code;
    register u32 r1 __asm__("r1") = ORIGIN_CODE_WORDS * 4u;
    __asm__ volatile("svc 0x93" : "+r"(r0), "+r"(r1) : : "r2", "r3", "r12", "memory");  // InvalidateInstructionCacheRange
    origin_rewrites += ((uint32_t (*)(void))(uintptr_t)code)();
}

void origin_frame(uint32_t f, uint32_t origin, uint32_t rewrite)
{
    if (rewrite != 0) {
        rewrite_stage(f);
    }
    if (origin != 0) {
        origin_stage(f, origin);
    }
}
