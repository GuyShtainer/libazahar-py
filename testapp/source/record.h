// SPDX-License-Identifier: GPL-3.0-or-later
// The per-frame record and the log-line formatters (pure C; <stdio.h> only for snprintf).
#ifndef LAZ_RECORD_H
#define LAZ_RECORD_H

#include <stddef.h>
#include <stdint.h>

#define LAZ_RECORD_MAGIC 0x4C415A52u  // "LAZR"
#define LAZ_LOG_LINE_MAX 320  // the start line with every hook key fits
#define LAZ_KBD_TEXT_MAX 60

// Offsets (step G reads them): magic 0, frame 4, vblank 8, keys 12, tx 16, ty 18, cx 20, cy 22, tick 24.
typedef struct {
    uint32_t magic, frame, vblank, keys;
    uint16_t tx, ty;
    int16_t cx, cy;
    uint64_t tick;
} laz_record;

_Static_assert(sizeof(laz_record) == 32, "laz_record must be 32 bytes");
_Static_assert(offsetof(laz_record, tick) == 24, "laz_record.tick must sit at offset 24");

// One "sys" line (key sys=N). The PTM values are 255 when the call failed.
typedef struct {
    uint32_t shell, level, charging, adapter;  // PTM: lid (1 open), battery 0..5, charging, adapter
    uint32_t steps, counting;                  // PTM pedometer: total steps, counting
    uint32_t slider;                           // the 3D slider in thousandths, 0..1000
    uint32_t page;                             // the shared page's battery byte (0x1FF81085)
    uint32_t answer;                           // what sys_answer() returned
} laz_sys;

void record_fill(laz_record *rec, uint32_t frame, uint32_t vblank, uint32_t keys,
                 uint16_t tx, uint16_t ty, int16_t cx, int16_t cy, uint64_t tick);

// Each formatter writes one line ending in "\n" into buf and returns its length, or 0 on error.
// hooks is the comma list of the enabled hook keys ("" when none); the line ends "hooks=<list>".
int record_fmt_start(char *buf, size_t cap, uintptr_t addr_global, uintptr_t addr_heap, unsigned size,
                     int mode3d, uint32_t break_at, uint32_t exit_at, uint32_t ready_at, uint32_t boot_frames,
                     const char *hooks);
int record_fmt_frame(char *buf, size_t cap, const laz_record *rec, uint64_t time_ms);
// kind is "ready", "break" or "exit".
int record_fmt_event(char *buf, size_t cap, const char *kind, uint32_t frame, uint32_t vblank);
int record_fmt_booted(char *buf, size_t cap, uint32_t frame, uint32_t vblank, uint32_t sum);
int record_fmt_control_error(char *buf, size_t cap, uint32_t line_no);
int record_fmt_spin_cap(char *buf, size_t cap, uint32_t frame);

// Opt-in hook lines (laz-1109). Written only when the control key is set; a default run never has them.
int record_fmt_cheat(char *buf, size_t cap, uint32_t frame, uint32_t word);
// text is cut at the first byte outside 0x20..0x7E and capped at 60 bytes.
int record_fmt_kbd(char *buf, size_t cap, uint32_t frame, int button, const char *text);
// first, last: PCM16 samples; n: how many samples of the data area are non-zero; off: micGetLastSampleOffset().
int record_fmt_mic(char *buf, size_t cap, uint32_t frame, uint32_t off, int first, int last, uint32_t n);
int record_fmt_motion(char *buf, size_t cap, uint32_t frame, int ax, int ay, int az, int gx, int gy, int gz);

// Key "irrst": the result of irrstInit(), then per frame what ir:rst reads (only when that result is success).
int record_fmt_irrst_start(char *buf, size_t cap, uint32_t rc);                                       // "irrst rc=8hex"
int record_fmt_irrst(char *buf, size_t cap, uint32_t frame, int zl, int zr, int cx, int cy);

// Key "scroll": one line per new picture: the frame, the app's own blank counter, how far the background has moved
// and where the box is.
int record_fmt_scroll(char *buf, size_t cap, uint32_t frame, uint32_t vblank, int32_t x, int32_t y, int32_t bx,
                      int32_t by);

// Phase 13 hook lines (laz-1300). Written only when their control key is set.
int record_fmt_home_rejected(char *buf, size_t cap, uint32_t frame);          // "home_rejected=1 frame=N"
int record_fmt_apt(char *buf, size_t cap, const char *kind, uint32_t frame);  // "<kind> frame=N" (suspend, restore)
int record_fmt_bp(char *buf, size_t cap, uint32_t frame, uint32_t target, uint32_t thumb, uint32_t loop);
int record_fmt_core1(char *buf, size_t cap, uint32_t frame, uint32_t calls, uint32_t value);
int record_fmt_w2(char *buf, size_t cap, const char *site, uint32_t a, uint32_t b, uint32_t c);   // "w2 <site> a=X b=X c=X"
int record_fmt_watch(char *buf, size_t cap, uint32_t frame, uint32_t word);   // "watch f=N word=XXXXXXXX"

// System lines (key sys=N).
int record_fmt_sys_start(char *buf, size_t cap, uintptr_t addr_answer);  // "sys_start addr_answer=0x%08lx"
int record_fmt_sys(char *buf, size_t cap, uint32_t frame, const laz_sys *s);

#endif
