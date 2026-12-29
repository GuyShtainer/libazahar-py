/* appev.c (ABI 15, core lazpy.10): what the application does, and the calls that answer it: the core's event rows, kept
 * here with their frame until the caller reads them, what runs now, HOME with the program held, and the guest's network
 * mode. Each export may be missing; its call then says so. Everything runs on the thread that calls retro_run. */
#include <assert.h>
#ifdef _WIN32
#include "plat/win_compat.h"
#else
#include <dlfcn.h>
#endif
#include <stdint.h>
#include <string.h>

#include "azh_internal.h"

#define CORE_ROW_BYTES 104              /* azh_app_event without its frame */
#define DRAIN_ROUNDS 16                 /* at most 1024 rows from the core in one drain */
_Static_assert(sizeof(azh_app_event) - offsetof(azh_app_event, title_id) == CORE_ROW_BYTES, "the core's event row");

/* function-pointer exception (4): the core's exports have the patches' C signatures */
static struct {
    int (*app_events)(void *out, uint32_t max);
    int (*running)(void *out);
    int (*home_resume)(void);
    int (*home_close)(void);
    int (*net_mode)(int mode);
} fn;

static azh_app_event kept[AZH_APP_EVENTS_MAX];
static int32_t n_kept, n_dropped;

/* what the rows of the running batch ended: they count even when the list is full or already read */
static struct {
    int ended, crashed;
    azh_app_event crash;                /* the last crash row */
} batch_end;

void azh__app_forget(void)
{
    n_kept = 0;
    n_dropped = 0;
    azh__app_begin_batch();
}

void azh__app_begin_batch(void)
{
    memset(&batch_end, 0, sizeof batch_end);
}

int azh__app_stop(void)
{
    const char *stay = azh_opts_peek("citra_lazpy_stay");

    if (stay == NULL || strcmp(stay, "on") != 0) {
        return -1;                      /* without stay the machine ends or reports the error itself */
    }
    return batch_end.crashed != 0 ? AZH_STOP_APP_CRASHED : (batch_end.ended != 0 ? AZH_STOP_APP_ENDED : -1);
}

const azh_app_event *azh__app_crash(void)
{
    return batch_end.crashed != 0 ? &batch_end.crash : NULL;
}

void azh__app_bind(void *core_handle)
{
    static const char *const names[] = { "lazpy_app_events", "lazpy_running", "lazpy_home_resume", "lazpy_home_close",
                                         "lazpy_net_mode" };
    void *found[sizeof names / sizeof names[0]];
    size_t i;

    assert(core_handle != NULL);
    for (i = 0; i < sizeof names / sizeof names[0]; i++) {
        found[i] = dlsym(core_handle, names[i]);
    }
    /* dlsym gives void *; the cast of a data pointer to a function pointer */
    memcpy(&fn.app_events, &found[0], sizeof found[0]);
    memcpy(&fn.running, &found[1], sizeof found[1]);
    memcpy(&fn.home_resume, &found[2], sizeof found[2]);
    memcpy(&fn.home_close, &found[3], sizeof found[3]);
    memcpy(&fn.net_mode, &found[4], sizeof found[4]);
    azh__app_forget();
}

static void keep(const unsigned char *row, int64_t frame)
{
    azh_app_event e;

    assert(row != NULL && n_kept >= 0 && n_kept <= AZH_APP_EVENTS_MAX);
    e.frame = frame;
    memcpy(&e.title_id, row, CORE_ROW_BYTES);
    e.name[sizeof e.name - 1] = '\0';
    e.detail[sizeof e.detail - 1] = '\0';
    if (e.kind == AZH_APP_END) {
        batch_end.ended = 1;
    } else if (e.kind == AZH_APP_CRASH) {
        batch_end.crashed = 1;
        batch_end.crash = e;
    }
    if (n_kept == AZH_APP_EVENTS_MAX) {
        n_dropped += n_dropped < INT32_MAX ? 1 : 0;
        return;
    }
    kept[n_kept++] = e;
}

void azh__app_drain(int64_t frame)
{
    unsigned char rows[AZH_APP_EVENTS_MAX * CORE_ROW_BYTES];
    int round;
    int got = AZH_APP_EVENTS_MAX;
    int i;

    assert(frame >= 0);
    if (fn.app_events == NULL) {
        return;
    }
    for (round = 0; round < DRAIN_ROUNDS && got == AZH_APP_EVENTS_MAX; round++) {
        got = fn.app_events(rows, AZH_APP_EVENTS_MAX);
        assert(got <= AZH_APP_EVENTS_MAX);
        for (i = 0; i < got; i++) {
            keep(rows + (size_t)i * CORE_ROW_BYTES, frame);
        }
    }
}

int32_t azh__app_waiting(void)
{
    assert(n_kept >= 0 && n_kept <= AZH_APP_EVENTS_MAX);
    return n_kept;
}

/* booted, then the export; a call that changes something also refuses an open frame */
static int gate(const char *who, int have, int changes)
{
    assert(who != NULL);
    assert(have == 0 || have == 1);
    if (azh_g.phase != AZH_PH_BOOTED) {
        return azh_fail(AZH_E_ORDER, "%s: needs a successful azh_boot", who);
    }
    if (have == 0) {
        return azh_fail(AZH_E_NEEDS_LAZPY_CORE, "%s needs core lazpy.10 or newer", who);
    }
    if (changes != 0 && azh__dbg_midframe() != 0) {
        return azh_fail(AZH_E_ORDER, "%s", AZH_FRAME_OPEN_MSG);
    }
    return AZH_OK;
}

int azh_app_events(azh_app_event *out, int32_t max, int32_t *dropped)
{
    int rc = gate("azh_app_events", fn.app_events != NULL, 0);
    int32_t n;

    if (rc != AZH_OK) {
        return rc;
    }
    if (out == NULL || max < 0) {
        return azh_fail(AZH_E_ARG, "azh_app_events: NULL out or a negative max");
    }
    azh__app_drain(azh_g.abs_frames);   /* what happened between frames */
    n = n_kept < max ? n_kept : max;
    memcpy(out, kept, (size_t)n * sizeof kept[0]);
    memmove(kept, kept + n, (size_t)(n_kept - n) * sizeof kept[0]);
    n_kept -= n;
    if (dropped != NULL) {
        *dropped = n_dropped;
        n_dropped = 0;
    }
    return (int)n;
}

int azh_running(azh_running_t *out)
{
    int rc = gate("azh_running", fn.running != NULL, 0);

    if (rc != AZH_OK) {
        return rc;
    }
    if (out == NULL) {
        return azh_fail(AZH_E_ARG, "azh_running: out is NULL");
    }
    memset(out, 0, sizeof *out);
    rc = fn.running(out);
    out->name[sizeof out->name - 1] = '\0';
    return rc < 0 ? azh_fail(AZH_E_CORE, "azh_running: the core said %d", rc) : AZH_OK;
}

/* the core's codes of the two HOME calls: -1 nothing is held, -2 a real HOME Menu runs */
static int home_result(const char *who, int core_rc)
{
    assert(who != NULL);
    if (core_rc == -1) {
        return azh_fail(AZH_E_ORDER, "no program is held: press HOME first");
    }
    if (core_rc == -2) {
        return azh_fail(AZH_E_ORDER, "a HOME Menu is running: use its own buttons");
    }
    return core_rc < 0 ? azh_fail(AZH_E_CORE, "%s: the core said %d", who, core_rc) : AZH_OK;
}

int azh_home_resume(void)
{
    int rc = gate("azh_home_resume", fn.home_resume != NULL, 1);

    return rc != AZH_OK ? rc : home_result("azh_home_resume", fn.home_resume());
}

int azh_home_close(void)
{
    int rc = gate("azh_home_close", fn.home_close != NULL, 1);

    return rc != AZH_OK ? rc : home_result("azh_home_close", fn.home_close());
}

int azh_net_mode(int32_t mode)
{
    int rc = gate("azh_net_mode", fn.net_mode != NULL, 1);
    int core_rc;

    if (rc != AZH_OK) {
        return rc;
    }
    if (mode < 0 || mode > 2) {
        return azh_fail(AZH_E_ARG, "azh_net_mode: mode must be 0 (on), 1 (off) or 2 (loopback)");
    }
    core_rc = fn.net_mode(mode);
    return core_rc < 0 ? azh_fail(AZH_E_CORE, "azh_net_mode: the core said %d", core_rc) : AZH_OK;
}
