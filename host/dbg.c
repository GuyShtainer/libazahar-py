/* dbg.c (ABI 10): the debug calls of core lazpy.4 (patch 0020: lazpy_regs, lazpy_set_reg, lazpy_step, lazpy_break,
 * lazpy_stop) and the optional lazpy_watch (patch 0020 part 2). The host reads the core's stop record after every
 * retro_run (lazpy_stop reads and clears it), keeps it for the batch's result, and counts a frame as completed only
 * when the record says it was submitted (frame_done). Everything runs on the thread that calls retro_run, between
 * frames. The pure parts (record decode, argument checks, return-code maps) are in watch.c. */
#include <assert.h>
#ifdef _WIN32
#include "plat/win_compat.h"
#else
#include <dlfcn.h>
#endif
#include <stdint.h>
#include <string.h>

#include "azh_internal.h"

/* function-pointer exception (4): the core's exports have the patch's C signatures */
typedef int (*dbg_break_fn)(int op, uint32_t addr);
typedef int (*dbg_stop_fn)(uint32_t *out);
typedef int (*dbg_step_fn)(uint32_t n, uint32_t *out);
typedef int (*dbg_regs_fn)(uint32_t tid, uint32_t *out);
typedef int (*dbg_set_reg_fn)(uint32_t tid, uint32_t idx, uint32_t val);
typedef int (*dbg_watch_fn)(int op, uint32_t addr, uint32_t len, int kind);
typedef int (*dbg_past_set_fn)(uint32_t op, uint64_t hit, uint64_t slice, uint32_t ticks, uint32_t flags);
typedef int (*dbg_past_read_fn)(uint32_t what, uint64_t first, uint64_t *out, uint32_t max_rows);

static dbg_break_fn core_break;
static dbg_stop_fn core_stop;
static dbg_step_fn core_step;
static dbg_regs_fn core_regs;
static dbg_set_reg_fn core_set_reg;
static dbg_watch_fn core_watch;                 /* NULL until core patch 0020 part 2 */
static dbg_past_set_fn core_past_set;           /* NULL before core lazpy.13 (patch 0074) */
static dbg_past_read_fn core_past_read;

static azh_dbg_rec last;                        /* the record the batch's last stop left */
static int last_valid;
static int stopped;                             /* a stop or a step since the last azh_run / load / reset */
static int midframe;                            /* the last stop came before the frame was submitted */

static void *sym(void *handle, const char *name)
{
    assert(handle != NULL && name != NULL);
    return dlsym(handle, name);
}

static void bind_past(void *core_handle)
{
    void *ps = sym(core_handle, "lazpy_past_set");
    void *pr = sym(core_handle, "lazpy_past_read");

    core_past_set = NULL;
    core_past_read = NULL;
    if (ps != NULL && pr != NULL) {
        memcpy(&core_past_set, &ps, sizeof ps);
        memcpy(&core_past_read, &pr, sizeof pr);
    }
}

int azh__dbg_bind(void *core_handle)
{
    void *br;
    void *st;
    void *sp;
    void *rg;
    void *sr;
    void *wt;
    int have;

    assert(core_handle != NULL);
    br = sym(core_handle, "lazpy_break");
    st = sym(core_handle, "lazpy_stop");
    sp = sym(core_handle, "lazpy_step");
    rg = sym(core_handle, "lazpy_regs");
    sr = sym(core_handle, "lazpy_set_reg");
    wt = sym(core_handle, "lazpy_watch");
    core_break = NULL;
    core_stop = NULL;
    core_step = NULL;
    core_regs = NULL;
    core_set_reg = NULL;
    core_watch = NULL;
    bind_past(core_handle);
    azh__dbg_clear();
    have = (br != NULL) + (st != NULL) + (sp != NULL) + (rg != NULL) + (sr != NULL);
    if (have == 0) {
        return 0;
    }
    if (have != 5) {
        return -1;
    }
    memcpy(&core_break, &br, sizeof br);        /* dlsym gives void *; the cast of a data pointer to a function pointer */
    memcpy(&core_stop, &st, sizeof st);
    memcpy(&core_step, &sp, sizeof sp);
    memcpy(&core_regs, &rg, sizeof rg);
    memcpy(&core_set_reg, &sr, sizeof sr);
    if (wt != NULL) {
        memcpy(&core_watch, &wt, sizeof wt);
    }
    return 1;
}

void azh__dbg_clear(void)
{
    memset(&last, 0, sizeof last);
    last_valid = 0;
    stopped = 0;
    midframe = 0;
}

void azh__dbg_continue(void)
{
    stopped = 0;
    last_valid = 0;
}

int azh__dbg_stopped(void)
{
    return stopped;
}

int azh__dbg_midframe(void)
{
    return midframe;
}

/* read (and so clear) the core's record: stopped and midframe follow it; a run with no record leaves the frame closed */
static int take_record(uint32_t words[AZH_DBG_REC_WORDS])
{
    char err[160];

    if (core_stop(words) != 1) {
        return 0;
    }
    if (azh__dbg_rec_decode(words, &last, err, sizeof err) != 0) {
        azh_log(AZH_LOG_ERROR, "%s", err);
        memset(&last, 0, sizeof last);
        return 0;
    }
    last_valid = 1;
    stopped = 1;
    midframe = (azh__dbg_frame_done(&last) == 0) ? 1 : 0;
    return 1;
}

int azh__dbg_after_run(void)
{
    uint32_t words[AZH_DBG_REC_WORDS];

    midframe = 0;                               /* a continuation call just ended: the frame is closed unless it stopped again */
    if (core_stop == NULL) {
        return 1;
    }
    memset(words, 0, sizeof words);
    last_valid = 0;
    (void)take_record(words);
    return midframe == 0 ? 1 : 0;
}

int azh__dbg_stop_now(void)
{
    return last_valid != 0 ? azh__dbg_stop_reason(last.reason) : -1;
}

void azh__dbg_fill_result(azh_result *out)
{
    azh__dbg_result_fill(last_valid != 0 ? &last : NULL, out);
}

/* ---- the calls ---- */

static int gate(const char *who, int has_export)
{
    char err[200];
    int rc;

    assert(who != NULL);
    if (azh_g.phase != AZH_PH_BOOTED) {
        return azh_fail(AZH_E_ORDER, "%s: needs a successful azh_boot", who);
    }
    rc = azh__dbg_check(who, azh_g.is_lazpy, has_export, err, sizeof err);
    return rc == 0 ? AZH_OK : azh_fail(rc, "%s (core: %s %s)", err, azh_g.core_name, azh_g.core_version);
}

int azh_regs(uint32_t tid, uint32_t out[AZH_REGS_N])
{
    int rc = gate("azh_regs", core_regs != NULL);

    if (rc != AZH_OK) {
        return rc;
    }
    if (out == NULL) {
        return azh_fail(AZH_E_ARG, "azh_regs: NULL out");
    }
    out[AZH_REGS_N - 1] = 0xFFFFFFFFu;   /* an older core writes 83 words and leaves this one */
    rc = core_regs(tid, out);
    if (rc != 0) {
        return azh_fail(azh__dbg_regs_code(rc), "azh_regs: the core returned %d (no thread with tid 0x%x)", rc,
                        (unsigned)tid);
    }
    return AZH_OK;
}

int azh_set_reg(uint32_t tid, uint32_t idx, uint32_t value)
{
    int rc = gate("azh_set_reg", core_set_reg != NULL);

    if (rc != AZH_OK) {
        return rc;
    }
    if (idx >= AZH_REGS_N - 1) {   /* word 83 (the tid) is read-only */
        return azh_fail(AZH_E_ARG, "azh_set_reg: idx %u is outside 0..%d", (unsigned)idx, AZH_REGS_N - 2);
    }
    rc = core_set_reg(tid, idx, value);
    if (rc != 0) {
        return azh_fail(azh__dbg_regs_code(rc), "azh_set_reg: the core returned %d (no thread with tid 0x%x)", rc,
                        (unsigned)tid);
    }
    return AZH_OK;
}

/* the step's own record (reason 0 or 10) into the result; a breakpoint another core hit meanwhile wins */
static void step_result(const uint32_t words[AZH_DBG_REC_WORDS], azh_result *out)
{
    uint32_t more[AZH_DBG_REC_WORDS];
    azh_dbg_rec r;

    memset(more, 0, sizeof more);
    r.reason = words[0];
    r.addr = words[1];
    r.value = words[2];
    r.size = words[3];
    r.pc = words[4];
    r.pc_exact = words[5];
    r.core = words[6];
    r.tid = words[7];
    r.frame_done = words[8];
    last_valid = 0;
    if (take_record(more) != 0) {
        if (out != NULL) {
            azh__dbg_result_fill(&last, out);
            out->stop_reason = azh__dbg_stop_reason(last.reason);
        }
        return;
    }
    if (out != NULL) {
        azh__dbg_result_fill(&r, out);
        out->stop_reason = (r.reason == 10u) ? AZH_STOP_THREAD_SWITCH : AZH_STOP_FRAMES;
    }
}

int azh_step(uint32_t n, azh_result *out, int32_t *done)
{
    uint32_t words[AZH_DBG_REC_WORDS];
    char err[160];
    int rc = gate("azh_step", core_step != NULL);

    if (rc != AZH_OK) {
        return rc;
    }
    if (done == NULL) {
        return azh_fail(AZH_E_ARG, "azh_step: NULL done");
    }
    *done = 0;
    if (azh__dbg_step_args(n, err, sizeof err) != 0) {
        return azh_fail(AZH_E_ARG, "%s", err);
    }
    if (out != NULL) {
        memset(out, 0, sizeof *out);
    }
    memset(words, 0, sizeof words);
    rc = core_step(n, words);
    if (rc < 1) {
        return azh_fail(azh__dbg_step_code(rc), "azh_step: the core returned %d (-2 no thread to step, -5 an unread stop)",
                        rc);
    }
    *done = rc;
    stopped = 1;
    step_result(words, out);
    if (out != NULL) {
        out->frame_open = midframe;             /* ABI 11 */
        out->frames_run = 0;
        out->last_frame = azh_g.abs_frames;
    }
    return AZH_OK;
}

int azh_break(int32_t op, uint32_t addr, int32_t *count)
{
    int rc = gate("azh_break", core_break != NULL);
    int n;

    if (rc != AZH_OK) {
        return rc;
    }
    if (op < AZH_DBG_ADD || op > AZH_DBG_CLEAR) {
        return azh_fail(AZH_E_ARG, "azh_break: op must be AZH_DBG_ADD, _DEL or _CLEAR");
    }
    n = core_break(op, addr);
    rc = azh__dbg_break_code(n);
    if (n == -4) {
        return azh_fail(rc, "azh_break: breakpoints need the JIT (this core runs the interpreter)");
    }
    if (rc != 0) {
        return azh_fail(rc, "azh_break: the core returned %d (-1: the list holds %d, -3: bad op)", n, AZH_BREAK_MAX);
    }
    if (count != NULL) {
        *count = n;
    }
    return AZH_OK;
}

/* the core's codes of lazpy_past_set: -3 bad argument, -4 no JIT or no exact watch, -5 an unread stop */
int azh_past_set(int32_t op, uint64_t stop_hit, uint64_t stop_slice, uint32_t stop_ticks, uint32_t flags)
{
    int rc = gate("azh_past_set", core_past_set != NULL);
    int n;

    if (rc != AZH_OK) {
        return rc;
    }
    if (op < AZH_PAST_OFF || op > AZH_PAST_TARGET || (flags & ~AZH_PAST_FAULTS) != 0) {
        return azh_fail(AZH_E_ARG, "azh_past_set: op must be AZH_PAST_OFF, _START or _TARGET, flags AZH_PAST_FAULTS or 0");
    }
    n = core_past_set((uint32_t)op, stop_hit, stop_slice, stop_ticks, flags);
    if (n == 0) {
        return AZH_OK;
    }
    if (n == -4) {
        return azh_fail(AZH_E_UNSUPPORTED, "azh_past_set: counting needs the JIT and exact_watch");
    }
    if (n == -5) {
        return azh_fail(AZH_E_ORDER, "azh_past_set: a stop is still unread");
    }
    if (n == -3) {
        return azh_fail(AZH_E_ARG, "azh_past_set: new targets need counting to be on");
    }
    return azh_fail(AZH_E_CORE, "azh_past_set: the core returned %d", n);
}

int azh_past_read(uint32_t what, uint64_t first, uint64_t *out, uint32_t max_rows, int32_t *rows)
{
    int rc = gate("azh_past_read", core_past_read != NULL);
    int n;

    if (rc != AZH_OK) {
        return rc;
    }
    if (out == NULL || rows == NULL || max_rows == 0 || what > AZH_PAST_SLICES ||
        (what == AZH_PAST_HITS && first == 0)) {
        return azh_fail(AZH_E_ARG, "azh_past_read: what, first (hits count from 1), out, max_rows or rows is wrong");
    }
    n = core_past_read(what, first, out, max_rows);
    if (n == -6) {
        *rows = AZH_PAST_GONE;
        return AZH_OK;
    }
    if (n < 0 || (uint32_t)n > max_rows) {
        return azh_fail(AZH_E_CORE, "azh_past_read: the core returned %d", n);
    }
    *rows = n;
    return AZH_OK;
}

int azh_watch(int32_t op, uint32_t addr, uint32_t len, int32_t kind, int32_t *count)
{
    char err[200];
    int rc = gate("azh_watch", core_watch != NULL);
    int n;

    if (rc != AZH_OK) {
        return rc;
    }
    if (azh__dbg_watch_args(op, addr, len, kind, err, sizeof err) != 0) {
        return azh_fail(AZH_E_ARG, "%s", err);
    }
    n = core_watch(op, addr, len, kind);
    rc = azh__dbg_break_code(n);
    if (rc != 0) {
        return azh_fail(rc, "azh_watch: the core returned %d", n);
    }
    if (count != NULL) {
        *count = n;
    }
    return AZH_OK;
}
