// SPDX-License-Identifier: GPL-3.0-or-later
// Probe test app: after every VBlank it reads HID (buttons, circle pad, touch) and IR_RST (ZL/ZR, C-stick) at about 0, 8
// and 15 ms (busy-waiting on svcGetSystemTick) and logs the readings, with their real delays, into the ring in
// source/ring.h that the host reads through guest memory. At a set frame it stores to an unmapped address inside the
// named function probe_fault_here; at frame 1 it calls svc 0x11 (svcGetProcessorID) once and logs the value.
// Settings come from sdmc:/probe/control.txt (source/settings.h). The start line in sdmc:/probe/log.txt carries the
// ring's address. Never exits on a button: it leaves on aptMainLoop() false or at exit_at.
#include <3ds.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>

#include "ring.h"
#include "settings.h"

enum {
    UNMAPPED_ADDR = 0x00000004,        // inside the never-mapped first page
    WAIT_CAP = 20000000,               // bound of one busy-wait loop (15 ms is about 50 thousand turns)
    CONTROL_CAP = 512,
    SVC_FRAME = 1,
};

static const uint32_t k_target_ms[PROBE_NSAMPLES] = {0u, 8u, 15u};

probe_ring g_probe_ring;              // global on purpose: the host finds it by this symbol or by the logged address

// The one place that stores to the unmapped address; a host test or a fault handler can name this function.
__attribute__((noinline)) void probe_fault_here(volatile uint32_t *addr, uint32_t value)
{
    assert(addr != NULL);
    __asm__ volatile("" ::: "memory");
    *addr = value;
    __asm__ volatile("" ::: "memory");
}

static void wait_until(uint64_t target)
{
    for (uint32_t i = 0; i < WAIT_CAP; i++) {
        if (svcGetSystemTick() >= target) {
            return;
        }
    }
}

static void read_sample(probe_sample *s, uint64_t t_vblank, uint32_t target_ms)
{
    assert(s != NULL && target_ms <= 15u);
    wait_until(t_vblank + (uint64_t)target_ms * PROBE_TICKS_PER_SEC / 1000u);
    hidScanInput();
    irrstScanInput();
    circlePosition cp;
    circlePosition cs;
    touchPosition tp;
    hidCircleRead(&cp);
    hidTouchRead(&tp);
    irrstCstickRead(&cs);
    s->dt_ticks = (uint32_t)(svcGetSystemTick() - t_vblank);
    s->target_ms = target_ms;
    s->hid_keys = hidKeysHeld();
    s->circle_x = cp.dx;
    s->circle_y = cp.dy;
    s->touch_x = tp.px;
    s->touch_y = tp.py;
    s->ir_keys = irrstKeysHeld();
    s->cstick_x = cs.dx;
    s->cstick_y = cs.dy;
    s->reserved = 0;
}

static uint32_t read_control(char *buf, uint32_t cap)
{
    assert(buf != NULL && cap > 0);
    FILE *f = fopen("sdmc:/probe/control.txt", "r");
    if (f == NULL) {
        return 0;
    }
    size_t n = fread(buf, 1, cap, f);
    (void)fclose(f);
    return (uint32_t)n;
}

static void write_start_line(const probe_settings *st)
{
    FILE *f = fopen("sdmc:/probe/log.txt", "w");
    if (f == NULL) {
        return;                       // the host can still find the ring by its symbol
    }
    (void)fprintf(f, "start ring=0x%08lX size=%lu nslots=%u slot=%u ir_period_ms=%lu fault_frame=%lu exit_at=%lu errors=%lu\n",
                  (unsigned long)(uintptr_t)&g_probe_ring, (unsigned long)sizeof(g_probe_ring), PROBE_NSLOTS,
                  PROBE_SLOT_SIZE, (unsigned long)st->ir_period_ms, (unsigned long)st->fault_frame,
                  (unsigned long)st->exit_at, (unsigned long)st->error_count);
    (void)fclose(f);
}

static void thread_entry(void *unused)
{
    (void)unused;
    svcExitThread();
}

// thread_core=N: one thread on core N; the result code of svcCreateThread goes to the log. It ends at once.
static void try_thread_core(uint32_t core)
{
    static u64 stack[512];            // 4 KiB, aligned to 8 as the kernel wants
    Handle thread = 0;
    assert(core <= 3u);
    const Result rc = svcCreateThread(&thread, thread_entry, 0, (u32 *)(stack + 512), 0x30, (s32)core);
    if (R_SUCCEEDED(rc)) {
        (void)svcWaitSynchronization(thread, 1000000000LL);
        (void)svcCloseHandle(thread);
    }
    FILE *f = fopen("sdmc:/probe/log.txt", "a");
    if (f == NULL) {
        return;
    }
    (void)fprintf(f, "thread_core=%lu rc=0x%08lX\n", (unsigned long)core, (unsigned long)rc);
    (void)fclose(f);
}

static void ring_init(const probe_settings *st, Result ir_rc)
{
    probe_header *h = &g_probe_ring.hdr;
    memset(&g_probe_ring, 0, sizeof g_probe_ring);
    h->version = PROBE_VERSION;
    h->nslots = PROBE_NSLOTS;
    h->slot_size = PROBE_SLOT_SIZE;
    h->ir_period_ms = st->ir_period_ms;
    h->ir_init_rc = (uint32_t)ir_rc;
    h->fault_frame = st->fault_frame;
    h->fault_addr = UNMAPPED_ADDR;
    __atomic_store_n(&h->magic, PROBE_MAGIC, __ATOMIC_RELEASE);   // last: a reader that sees it sees the rest
}

static void do_frame(uint32_t frame, const probe_settings *st)
{
    probe_header *h = &g_probe_ring.hdr;
    probe_slot *slot = &g_probe_ring.slot[frame % PROBE_NSLOTS];
    int is_fault = st->fault_frame != 0 && frame == st->fault_frame;
    if (frame == SVC_FRAME) {
        h->svc11_value = svcGetProcessorID();       // svc 0x11
        h->svc11_frame = frame;
        h->svc11_called = 1;
    }
    memset(slot, 0, sizeof *slot);
    slot->frame = frame;
    slot->t_vblank = svcGetSystemTick();
    for (uint32_t i = 0; i < PROBE_NSAMPLES; i++) {
        read_sample(&slot->sample[i], slot->t_vblank, k_target_ms[i]);
    }
    const uint32_t held = slot->sample[0].hid_keys | slot->sample[0].ir_keys;
    is_fault = is_fault || (st->fault_keys != 0 && (held & st->fault_keys) == st->fault_keys);
    slot->flags = is_fault ? 1u : 0u;
    slot->t_end = svcGetSystemTick();
    __atomic_store_n(&h->head, frame + 1u, __ATOMIC_RELEASE);
    if (is_fault) {
        h->fault_state = 1;
        probe_fault_here((volatile uint32_t *)(uintptr_t)UNMAPPED_ADDR, frame);
        h->fault_state = 2;
    }
}

int main(void)
{
    char text[CONTROL_CAP];
    probe_settings st;
    uint32_t frame = 0;

    gfxInitDefault();
    (void)mkdir("sdmc:/probe", 0777);
    (void)settings_parse(text, read_control(text, sizeof text), &st);
    Result rc = irrstInit();
    if (R_SUCCEEDED(rc) && st.ir_period_ms != 0) {
        rc = IRRST_Initialize(st.ir_period_ms, 0);   // the second call carries the period; irrstInit's own is 10 ms
    }
    ring_init(&st, rc);
    write_start_line(&st);
    if (st.thread_core != 0) {
        try_thread_core(st.thread_core - 1u);
    }

    while (aptMainLoop()) {
        if (st.exit_at != 0 && frame >= st.exit_at) {
            break;
        }
        gspWaitForVBlank();
        do_frame(frame, &st);
        frame++;
        gfxSwapBuffers();
    }
    irrstExit();
    gfxExit();
    return 0;
}
