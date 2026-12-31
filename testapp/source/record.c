// SPDX-License-Identifier: GPL-3.0-or-later
#include "record.h"

#include <assert.h>
#include <stdio.h>

// Every argument is cast to its format's own type: uint32_t is unsigned long on devkitARM and
// unsigned int on the Mac, and no <inttypes.h> keeps this file warning-free on both.

static int finish(int n, size_t cap)
{
    assert(cap > 0);
    assert(n >= 0);  // snprintf encoding errors cannot happen with these formats
    if (n < 0 || (size_t)n >= cap) {
        return 0;
    }
    return n;
}

void record_fill(laz_record *rec, uint32_t frame, uint32_t vblank, uint32_t keys,
                 uint16_t tx, uint16_t ty, int16_t cx, int16_t cy, uint64_t tick)
{
    assert(rec != NULL);
    assert(sizeof(*rec) == 32);
    rec->magic = LAZ_RECORD_MAGIC;
    rec->frame = frame;
    rec->vblank = vblank;
    rec->keys = keys;
    rec->tx = tx;
    rec->ty = ty;
    rec->cx = cx;
    rec->cy = cy;
    rec->tick = tick;
}

int record_fmt_start(char *buf, size_t cap, uintptr_t addr_global, uintptr_t addr_heap, unsigned size,
                     int mode3d, uint32_t break_at, uint32_t exit_at, uint32_t ready_at, uint32_t boot_frames,
                     const char *hooks)
{
    if (buf == NULL || cap == 0 || hooks == NULL) {
        return 0;
    }
    assert(cap > 0);
    int n = snprintf(buf, cap,
                     "start addr_global=0x%08lx addr_heap=0x%08lx size=%u mode=%s break_at=%lu exit_at=%lu "
                     "ready_at=%lu boot_frames=%lu hooks=%s\n",
                     (unsigned long)addr_global, (unsigned long)addr_heap, size, mode3d ? "3d" : "2d",
                     (unsigned long)break_at, (unsigned long)exit_at, (unsigned long)ready_at,
                     (unsigned long)boot_frames, hooks);
    return finish(n, cap);
}

int record_fmt_frame(char *buf, size_t cap, const laz_record *rec, uint64_t time_ms)
{
    if (buf == NULL || cap == 0 || rec == NULL) {
        return 0;
    }
    assert(cap > 0);
    int n = snprintf(buf, cap, "f=%lu v=%lu s=%llu t=%llu k=%08lx tx=%u ty=%u td=%u cx=%d cy=%d\n",
                     (unsigned long)rec->frame, (unsigned long)rec->vblank, (unsigned long long)rec->tick,
                     (unsigned long long)time_ms, (unsigned long)rec->keys, (unsigned)rec->tx,
                     (unsigned)rec->ty, (unsigned)((rec->keys >> 20) & 1u), (int)rec->cx, (int)rec->cy);
    return finish(n, cap);
}

int record_fmt_event(char *buf, size_t cap, const char *kind, uint32_t frame, uint32_t vblank)
{
    if (buf == NULL || cap == 0 || kind == NULL) {
        return 0;
    }
    assert(cap > 0);
    int n = snprintf(buf, cap, "%s f=%lu v=%lu\n", kind, (unsigned long)frame, (unsigned long)vblank);
    return finish(n, cap);
}

int record_fmt_booted(char *buf, size_t cap, uint32_t frame, uint32_t vblank, uint32_t sum)
{
    if (buf == NULL || cap == 0) {
        return 0;
    }
    assert(cap > 0);
    int n = snprintf(buf, cap, "booted f=%lu v=%lu sum=%08lx\n", (unsigned long)frame, (unsigned long)vblank,
                     (unsigned long)sum);
    return finish(n, cap);
}

int record_fmt_control_error(char *buf, size_t cap, uint32_t line_no)
{
    if (buf == NULL || cap == 0) {
        return 0;
    }
    assert(cap > 0);
    return finish(snprintf(buf, cap, "control error line=%lu\n", (unsigned long)line_no), cap);
}

int record_fmt_spin_cap(char *buf, size_t cap, uint32_t frame)
{
    if (buf == NULL || cap == 0) {
        return 0;
    }
    assert(cap > 0);
    return finish(snprintf(buf, cap, "boot spin cap f=%lu\n", (unsigned long)frame), cap);
}

int record_fmt_cheat(char *buf, size_t cap, uint32_t frame, uint32_t word)
{
    if (buf == NULL || cap == 0) {
        return 0;
    }
    assert(cap > 0);
    return finish(snprintf(buf, cap, "cheat f=%lu word=%08lx\n", (unsigned long)frame, (unsigned long)word), cap);
}

int record_fmt_kbd(char *buf, size_t cap, uint32_t frame, int button, const char *text)
{
    char clean[LAZ_KBD_TEXT_MAX + 1];
    size_t n = 0;
    if (buf == NULL || cap == 0 || text == NULL) {
        return 0;
    }
    assert(cap > 0);
    while (n < LAZ_KBD_TEXT_MAX && text[n] >= 0x20 && text[n] <= 0x7E) {
        clean[n] = text[n];
        n++;
    }
    clean[n] = '\0';
    return finish(snprintf(buf, cap, "kbd f=%lu button=%d text=%s\n", (unsigned long)frame, button, clean), cap);
}

int record_fmt_irrst_start(char *buf, size_t cap, uint32_t rc)
{
    if (buf == NULL || cap == 0) {
        return 0;
    }
    assert(cap > 0);
    return finish(snprintf(buf, cap, "irrst rc=%08lx\n", (unsigned long)rc), cap);
}

int record_fmt_irrst(char *buf, size_t cap, uint32_t frame, int zl, int zr, int cx, int cy)
{
    if (buf == NULL || cap == 0) {
        return 0;
    }
    assert(cap > 0);
    return finish(snprintf(buf, cap, "irrst f=%lu zl=%d zr=%d cx=%d cy=%d\n", (unsigned long)frame, zl, zr, cx, cy), cap);
}

int record_fmt_scroll(char *buf, size_t cap, uint32_t frame, uint32_t vblank, int32_t x, int32_t y, int32_t bx,
                      int32_t by)
{
    if (buf == NULL || cap == 0) {
        return 0;
    }
    return finish(snprintf(buf, cap, "scroll f=%lu v=%lu x=%ld y=%ld bx=%ld by=%ld\n", (unsigned long)frame,
                           (unsigned long)vblank, (long)x, (long)y, (long)bx, (long)by), cap);
}

int record_fmt_motion(char *buf, size_t cap, uint32_t frame, int ax, int ay, int az, int gx, int gy, int gz)
{
    if (buf == NULL || cap == 0) {
        return 0;
    }
    assert(cap > 0);
    return finish(snprintf(buf, cap, "motion f=%lu ax=%d ay=%d az=%d gx=%d gy=%d gz=%d\n", (unsigned long)frame, ax, ay,
                           az, gx, gy, gz), cap);
}

int record_fmt_mic(char *buf, size_t cap, uint32_t frame, uint32_t off, int first, int last, uint32_t n)
{
    if (buf == NULL || cap == 0) {
        return 0;
    }
    assert(cap > 0);
    return finish(snprintf(buf, cap, "mic f=%lu off=%lu first=%d last=%d n=%lu\n", (unsigned long)frame,
                           (unsigned long)off, first, last, (unsigned long)n), cap);
}

int record_fmt_home_rejected(char *buf, size_t cap, uint32_t frame)
{
    if (buf == NULL || cap == 0) {
        return 0;
    }
    assert(cap > 0);
    return finish(snprintf(buf, cap, "home_rejected=1 frame=%lu\n", (unsigned long)frame), cap);
}

int record_fmt_apt(char *buf, size_t cap, const char *kind, uint32_t frame)
{
    if (buf == NULL || cap == 0 || kind == NULL) {
        return 0;
    }
    assert(cap > 0);
    return finish(snprintf(buf, cap, "%s frame=%lu\n", kind, (unsigned long)frame), cap);
}

int record_fmt_bp(char *buf, size_t cap, uint32_t frame, uint32_t target, uint32_t thumb, uint32_t loop)
{
    if (buf == NULL || cap == 0) {
        return 0;
    }
    assert(cap > 0);
    return finish(snprintf(buf, cap, "bp f=%lu target=%lu thumb=%lu loop=%lu\n", (unsigned long)frame,
                           (unsigned long)target, (unsigned long)thumb, (unsigned long)loop), cap);
}

int record_fmt_core1(char *buf, size_t cap, uint32_t frame, uint32_t calls, uint32_t value)
{
    if (buf == NULL || cap == 0) {
        return 0;
    }
    assert(cap > 0);
    return finish(snprintf(buf, cap, "bp_core1 f=%lu calls=%lu value=%lu\n", (unsigned long)frame,
                           (unsigned long)calls, (unsigned long)value), cap);
}

int record_fmt_watch(char *buf, size_t cap, uint32_t frame, uint32_t word)
{
    if (buf == NULL || cap == 0) {
        return 0;
    }
    assert(cap > 0);
    return finish(snprintf(buf, cap, "watch f=%lu word=%08lx\n", (unsigned long)frame, (unsigned long)word), cap);
}

int record_fmt_w2(char *buf, size_t cap, const char *site, uint32_t a, uint32_t b, uint32_t c)
{
    if (buf == NULL || cap == 0 || site == NULL) {
        return 0;
    }
    assert(cap > 0);
    return finish(snprintf(buf, cap, "w2 %s a=%08lx b=%08lx c=%08lx\n", site, (unsigned long)a, (unsigned long)b,
                           (unsigned long)c), cap);
}

int record_fmt_sys_start(char *buf, size_t cap, uintptr_t addr_answer)
{
    if (buf == NULL || cap == 0) {
        return 0;
    }
    assert(cap > 0);
    return finish(snprintf(buf, cap, "sys_start addr_answer=0x%08lx\n", (unsigned long)addr_answer), cap);
}

int record_fmt_sys(char *buf, size_t cap, uint32_t frame, const laz_sys *s)
{
    if (buf == NULL || cap == 0 || s == NULL) {
        return 0;
    }
    assert(cap > 0);
    return finish(snprintf(buf, cap,
                           "sys f=%lu shell=%lu batt=%lu chg=%lu adp=%lu steps=%lu count=%lu slider=%lu page=%02lx "
                           "answer=%02lx\n",
                           (unsigned long)frame, (unsigned long)s->shell, (unsigned long)s->level,
                           (unsigned long)s->charging, (unsigned long)s->adapter, (unsigned long)s->steps,
                           (unsigned long)s->counting, (unsigned long)s->slider, (unsigned long)s->page,
                           (unsigned long)s->answer), cap);
}
