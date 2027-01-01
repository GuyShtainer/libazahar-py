/* watch.c: the pure checks of guest memory calls and of the per-frame watch list (docs/plans/phase-g.md 3.2).
 * Includes only azh_pure.h, so it links into build/test-host; the core calls and the map writes are in mem.c. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "azh_pure.h"

#define FOUR_GIB ((uint64_t)1 << 32)

static void put_err(char *err, size_t cap, const char *text)
{
    if (err != NULL && cap > 0u) {
        (void)snprintf(err, cap, "%s", text);
    }
}

int azh__probe_check(uint32_t addr, uint32_t pages, char *err, size_t cap)
{
    if ((addr & (AZH_PAGE - 1u)) != 0u) {
        put_err(err, cap, "azh_mem_probe: the address is not page aligned");
        return AZH_E_ARG;
    }
    if (pages < 1u || pages > AZH_PROBE_MAX_PAGES) {
        put_err(err, cap, "azh_mem_probe: pages must be 1 to 1048576");
        return AZH_E_ARG;
    }
    if ((uint64_t)(addr / AZH_PAGE) + (uint64_t)pages > (uint64_t)AZH_PROBE_MAX_PAGES) {
        put_err(err, cap, "azh_mem_probe: the range passes the end of the 4 GiB address space");
        return AZH_E_ARG;
    }
    return 0;
}

int azh__mem_check(uint32_t addr, uint32_t len, char *err, size_t cap)
{
    if (len < 1u || len > AZH_MEM_MAX_LEN) {
        if (err != NULL && cap > 0u) {
            (void)snprintf(err, cap, "guest memory length %u is outside 1..%u", len, AZH_MEM_MAX_LEN);
        }
        return AZH_E_ARG;
    }
    if ((uint64_t)addr + (uint64_t)len > FOUR_GIB) {
        if (err != NULL && cap > 0u) {
            (void)snprintf(err, cap, "guest memory 0x%08x+%u passes the end of the 4 GiB address space", addr, len);
        }
        return AZH_E_ARG;
    }
    return 0;
}

int azh__mem_code(int core_rc)
{
    switch (core_rc) {
    case 0:
        return 0;
    case -1:
        return AZH_E_ORDER;
    case -2:
        return AZH_E_UNMAPPED;
    case -3:
        return AZH_E_ARG;
    default:
        return AZH_E_CORE;
    }
}

/* every and the entries; sets *total to the words of one row */
static int plan_entries(const azh_watch_t *w, int32_t n, int32_t every, uint32_t *total, char *err, size_t cap)
{
    int32_t i;
    char text[160];

    if (n < 0 || n > AZH_MAX_WATCH) {
        (void)snprintf(text, sizeof text, "watch: %d entries, at most %d", n, AZH_MAX_WATCH);
        put_err(err, cap, text);
        return AZH_E_ARG;
    }
    if (every < 1 || every > AZH_WATCH_EVERY_MAX) {
        (void)snprintf(text, sizeof text, "watch_every %d is outside 0..%d", every, AZH_WATCH_EVERY_MAX);
        put_err(err, cap, text);
        return AZH_E_ARG;
    }
    *total = 0u;
    for (i = 0; i < n; i++) {
        if (w[i].words < 1u || w[i].words > (uint32_t)AZH_WATCH_MAX_WORDS) {
            (void)snprintf(text, sizeof text, "watch entry %d: %u words, must be 1..%d", i, w[i].words,
                           AZH_WATCH_MAX_WORDS);
            put_err(err, cap, text);
            return AZH_E_ARG;
        }
        if ((uint64_t)w[i].addr + 4u * (uint64_t)w[i].words > FOUR_GIB) {
            (void)snprintf(text, sizeof text, "watch entry %d: 0x%08x + %u words passes the end of the 4 GiB space",
                           i, w[i].addr, w[i].words);
            put_err(err, cap, text);
            return AZH_E_ARG;
        }
        *total += w[i].words;
    }
    return 0;
}

int azh__watch_plan(const azh_watch_t *w, int32_t n, int32_t frames, int32_t every,
                    uint32_t *row_bytes, uint32_t *total_words, uint32_t *rows_max, char *err, size_t cap)
{
    uint32_t total = 0u;
    uint64_t rb;
    uint64_t room;
    uint64_t rows_needed;
    char text[256];
    int rc;

    if (row_bytes == NULL || total_words == NULL || rows_max == NULL || (w == NULL && n > 0) || frames < 1) {
        put_err(err, cap, "watch: bad arguments to the plan");
        return AZH_E_ARG;
    }
    if (every == 0) {
        every = 1;
    }
    rc = plan_entries(w, n, every, &total, err, cap);
    if (rc != 0) {
        return rc;
    }
    rb = (uint64_t)AZH_WATCH_ROW_HDR + 4u * (uint64_t)total;
    room = (uint64_t)AZH_WATCH_AREA_BYTES - (uint64_t)AZH_WATCH_HDR_BYTES;
    *row_bytes = (uint32_t)rb;
    *total_words = total;
    *rows_max = (uint32_t)(room / rb);
    rows_needed = (uint64_t)frames / (uint64_t)every + (((uint64_t)frames % (uint64_t)every) != 0u ? 1u : 0u);
    if (rows_needed > (uint64_t)*rows_max) {
        (void)snprintf(text, sizeof text,
                       "watch rows for %d frames at watch_every %d need %llu rows of %u bytes, the area holds %u rows: "
                       "the largest batch at this watch_every is %llu frames",
                       frames, every, (unsigned long long)rows_needed, (unsigned)rb, (unsigned)*rows_max,
                       (unsigned long long)*rows_max * (unsigned long long)every);
        put_err(err, cap, text);
        return AZH_E_ARG;
    }
    return 0;
}

int azh__core_flags_check(const azh_batch *b, int is_lazpy, int has_exact, int has_fault, char *err, size_t cap)
{
    if ((b->exact_inputs != 0 && b->exact_inputs != 1) || (b->stop_on_fault != 0 && b->stop_on_fault != 1)) {
        put_err(err, cap, "exact_inputs and stop_on_fault must be 0 or 1");
        return AZH_E_ARG;
    }
    if (b->exact_inputs == 1 && (is_lazpy == 0 || has_exact == 0)) {
        put_err(err, cap, is_lazpy == 0 ? "exact_inputs needs the libazahar core (this core is stock)" :
                          "exact_inputs needs our core lazpy.3 or later (this core lacks lazpy_exact_inputs)");
        return AZH_E_NEEDS_LAZPY_CORE;
    }
    if (b->stop_on_fault == 1 && (is_lazpy == 0 || has_fault == 0)) {
        put_err(err, cap, is_lazpy == 0 ? "stop_on_fault needs the libazahar core (this core is stock)" :
                          "stop_on_fault needs our core lazpy.3 or later (this core lacks lazpy_fault)");
        return AZH_E_NEEDS_LAZPY_CORE;
    }
    return 0;
}

int azh__fault_note(azh_fault_acc *a, int64_t frame, int n, uint32_t addr, uint32_t pc, uint32_t kind, uint32_t size)
{
    uint32_t count = (n > 0) ? (uint32_t)n : 0u;

    azh__fault_add(a, frame, addr, pc, kind, size, count);
    return (count > 0u) ? 1 : 0;
}

void azh__fault_add(azh_fault_acc *a, int64_t frame, uint32_t addr, uint32_t pc, uint32_t kind, uint32_t size,
                    uint32_t count)
{
    if (count == 0u) {
        return;
    }
    if (a->count == 0) {
        a->frame = frame;
        a->addr = addr;
        a->pc = pc;
        a->kind = (int32_t)kind;
        a->size = (int32_t)size;
    }
    a->count = (count > (uint32_t)INT32_MAX - (uint32_t)a->count) ? INT32_MAX : a->count + (int32_t)count;
}

/* ---- ABI 10: the debug calls (core lazpy.4) ---- */

int azh__dbg_stop_reason(uint32_t core_reason)
{
    switch (core_reason) {
    case 8u:
        return AZH_STOP_BREAKPOINT;
    case 9u:
        return AZH_STOP_WATCHPOINT;
    case 10u:
        return AZH_STOP_THREAD_SWITCH;
    case 14u:
        return AZH_STOP_CALL;
    default:
        return -1;
    }
}

int azh__dbg_rec_decode(const uint32_t words[AZH_DBG_REC_WORDS], azh_dbg_rec *r, char *err, size_t cap)
{
    char text[96];

    if (words == NULL || r == NULL) {
        put_err(err, cap, "stop record: NULL argument");
        return AZH_E_ARG;
    }
    r->reason = words[0];
    r->addr = words[1];
    r->value = words[2];
    r->size = words[3];
    r->pc = words[4];
    r->pc_exact = words[5];
    r->core = words[6];
    r->tid = words[7];
    r->frame_done = words[8];
    if (azh__dbg_stop_reason(r->reason) < 0) {
        (void)snprintf(text, sizeof text, "the core's stop record has reason %u (not 8, 9, 10 or 14)", (unsigned)r->reason);
        put_err(err, cap, text);
        return AZH_E_CORE;
    }
    if (r->frame_done > 1u) {
        (void)snprintf(text, sizeof text, "the core's stop record has frame_done %u (not 0 or 1)", (unsigned)r->frame_done);
        put_err(err, cap, text);
        return AZH_E_CORE;
    }
    return 0;
}

int azh__dbg_frame_done(const azh_dbg_rec *r)
{
    return (r == NULL || r->reason == 0u || r->frame_done != 0u) ? 1 : 0;
}

int azh__dbg_check(const char *who, int is_lazpy, int has_export, char *err, size_t cap)
{
    char text[160];

    if (is_lazpy == 0) {
        (void)snprintf(text, sizeof text, "%s needs the libazahar core (this core is stock)", who);
        put_err(err, cap, text);
        return AZH_E_NEEDS_LAZPY_CORE;
    }
    if (has_export == 0) {
        (void)snprintf(text, sizeof text, "%s needs a newer libazahar core (this core lacks the export)", who);
        put_err(err, cap, text);
        return AZH_E_NEEDS_LAZPY_CORE;
    }
    return 0;
}

int azh__dbg_step_args(uint32_t n, char *err, size_t cap)
{
    if (n < 1u || n > AZH_STEP_MAX) {
        put_err(err, cap, "azh_step: n must be 1 to 10000");
        return AZH_E_ARG;
    }
    return 0;
}

int azh__dbg_watch_args(int32_t op, uint32_t addr, uint32_t len, int32_t kind, char *err, size_t cap)
{
    if (op < AZH_DBG_ADD || op > AZH_DBG_CLEAR) {
        put_err(err, cap, "azh_watch: op must be AZH_DBG_ADD, _DEL or _CLEAR");
        return AZH_E_ARG;
    }
    if (op == AZH_DBG_CLEAR) {
        return 0;
    }
    if (len < 1u || len > 4096u || (uint64_t)addr + (uint64_t)len > FOUR_GIB) {
        put_err(err, cap, "azh_watch: len must be 1 to 4096 and the range must stay inside the 4 GiB space");
        return AZH_E_ARG;
    }
    if (kind < AZH_WATCH_READ || kind > AZH_WATCH_RW) {
        put_err(err, cap, "azh_watch: kind must be AZH_WATCH_READ, _WRITE or _RW");
        return AZH_E_ARG;
    }
    return 0;
}

int azh__dbg_break_code(int core_rc)
{
    if (core_rc >= 0) {
        return 0;
    }
    switch (core_rc) {
    case -1:
    case -3:
        return AZH_E_ARG;
    case -4:
        return AZH_E_UNSUPPORTED;
    default:
        return AZH_E_CORE;
    }
}

int azh__dbg_step_code(int core_rc)
{
    if (core_rc >= 1) {
        return 0;
    }
    switch (core_rc) {
    case -2:
    case -5:
        return AZH_E_ORDER;
    case -3:
        return AZH_E_ARG;
    default:
        return AZH_E_CORE;
    }
}

int azh__dbg_regs_code(int core_rc)
{
    switch (core_rc) {
    case 0:
        return 0;
    case -2:
    case -3:
        return AZH_E_ARG;
    default:
        return AZH_E_CORE;
    }
}

void azh__dbg_result_fill(const azh_dbg_rec *r, azh_result *out)
{
    if (out == NULL) {
        return;
    }
    out->stop_addr = 0u;
    out->stop_value = 0u;
    out->stop_size = 0u;
    out->stop_pc = 0u;
    out->stop_pc_exact = 0u;
    out->stop_tid = 0u;
    if (r == NULL) {
        return;
    }
    out->stop_addr = r->addr;
    out->stop_value = r->value;
    out->stop_size = r->size;
    out->stop_pc = r->pc;
    out->stop_pc_exact = r->pc_exact;
    out->stop_tid = r->tid;
}
