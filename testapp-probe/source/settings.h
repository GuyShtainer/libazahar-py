// SPDX-License-Identifier: GPL-3.0-or-later
// The per-run settings of the probe app, from sdmc:/probe/control.txt (pure C: <stdint.h> only).
// One "key=value" per line, decimal values; '#' starts a comment line; unknown keys and bad values count as errors.
//   ir_period_ms=N   ask IR_RST for an N ms update period (1..1000); absent = the library's usual period
//   fault_frame=N    store to an unmapped address inside probe_fault_here at frame N (1..1000000); absent = never
//   fault_keys=A,B   store to the same address while all these keys are held (A B X Y L R ZL ZR START SELECT UP DOWN
//                    LEFT RIGHT; UP to RIGHT are the d-pad); absent = never
//   thread_core=N    start one thread on core N (0..3) and log the result code; absent = none. Do not run it with 2
//                    on an Old 3DS: the core of today ends the whole process
//   exit_at=N        leave the main loop at frame N (1..1000000); absent = run until the host stops it
#ifndef LAZ_PROBE_SETTINGS_H
#define LAZ_PROBE_SETTINGS_H

#include <stdint.h>

typedef struct {
    uint32_t ir_period_ms;   // 0 = default
    uint32_t fault_frame;    // 0 = never
    uint32_t exit_at;        // 0 = never
    uint32_t fault_keys;     // libctru key mask; 0 = never
    uint32_t thread_core;    // the core plus 1; 0 = no thread
    uint32_t error_count;    // lines that were not accepted
} probe_settings;

// Parse `len` bytes of `text` (not NUL-terminated) into `out` (defaults set first). Returns the number of bad lines.
uint32_t settings_parse(const char *text, uint32_t len, probe_settings *out);

#endif
