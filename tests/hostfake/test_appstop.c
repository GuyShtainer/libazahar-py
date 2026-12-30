/* test_appstop.c: what azh_run says when the application ends or breaks down (ABI 15), and what a reset and a state load
 * leave of the app events. It links every host source but the CLI; core.run, the state calls and lazpy_app_events (found
 * with dlopen(NULL)) are fake. The rows and messages are made up. Built by `make test-host` as build/test-appstop. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#include "azh_internal.h"
#include "azh_pure.h"
#include "fake_compat.h"

static int failed, checks;

static void check(int ok, const char *what)
{
    checks++;
    if (ok == 0) {
        printf("FAIL %s (last error: %s)\n", what, azh_error());
        failed++;
    }
}

/* ---- the fake core ---- */

#define ROW 104

static unsigned char queued[8][ROW];
static int n_queued, runs, row_at, say_at;      /* the run that queues `row_kind`; the run that sends `say` */
static int32_t row_kind;
static const char *row_detail = "", *say = "";

static void queue(int32_t kind, const char *detail, uint32_t pc, uint32_t lr, int32_t tid)
{
    azh_app_event e;

    memset(&e, 0, sizeof e);
    e.title_id = 0x1234u;
    e.kind = kind;
    e.pc = pc;
    e.lr = lr;
    e.tid = tid;
    (void)snprintf(e.detail, sizeof e.detail, "%s", detail);
    memcpy(queued[n_queued++], &e.title_id, ROW);
}

int lazpy_app_events(void *out, uint32_t max);

int lazpy_app_events(void *out, uint32_t max)
{
    int n = n_queued < (int)max ? n_queued : (int)max;

    memcpy(out, queued, (size_t)n * ROW);
    n_queued = 0;
    return n;
}

static void fake_run(void)
{
    struct retro_message m = { say, 60 };

    runs++;
    azh_g.cb_calls = 1;
    azh_g.cb_null = 0;
    if (runs == row_at) {
        queue(row_kind, row_detail, 0x00102c94u, 0x00100010u, 3);
    }
    if (runs == say_at) {
        (void)azh_env(RETRO_ENVIRONMENT_SET_MESSAGE, &m);
    }
}

static void fake_reset(void) { n_queued = 0; queue(AZH_APP_START, "", 0, 0, 0); }
static size_t fake_size(void) { return 16u; }
static bool fake_serialize(void *b, size_t n) { memset(b, 1, n); return true; }
static bool fake_unserialize(const void *b, size_t n) { (void)b; (void)n; n_queued = 0; return true; }

/* ---- runs ---- */

static azh_result res;
static azh_app_event ev[AZH_APP_EVENTS_MAX];

/* a run of 5 frames whose third frame queues the row (kind 0: none) and sends the text ("": none) */
static int run(int32_t kind, const char *detail, const char *text)
{
    azh_batch b;

    memset(&b, 0, sizeof b);
    memset(&res, 0, sizeof res);
    b.frames = 5;
    row_kind = kind;
    row_detail = detail;
    row_at = kind != 0 ? runs + 3 : 0;
    say = text;
    say_at = text[0] != '\0' ? runs + 3 : 0;
    return azh_run(NULL, 0, &b, &res);
}

static int take(void)
{
    int32_t dropped = 0;

    return azh_app_events(ev, AZH_APP_EVENTS_MAX, &dropped);
}

static void stay(int on)
{
    check(azh_opts_set("citra_lazpy_stay", on != 0 ? "on" : "off") == AZH_OK, "the stay option");
}

static int stopped(int32_t reason, int32_t frames, const char *type, uint32_t pc, int32_t tid)
{
    int same = res.stop_reason == reason && res.frames_run == frames && strcmp(res.err_type, type) == 0
               && res.err_pc == pc && res.err_tid == tid;

    if (same == 0) {
        printf("got stop %d frames %d type \"%s\" pc %08x tid %d message \"%s\"\n", (int)res.stop_reason,
               (int)res.frames_run, res.err_type, (unsigned)res.err_pc, (int)res.err_tid, res.message);
    }
    return same;
}

static void test_stay(void)
{
    stay(1);
    check(run(AZH_APP_END, "closed", "") == AZH_OK && stopped(AZH_STOP_APP_ENDED, 3, "", 0, -1), "stay: an end stops");
    check(res.app_events == 1 && take() == 1 && ev[0].kind == AZH_APP_END && ev[0].frame == runs, "stay: the end row");
    check(run(0, "", "") == AZH_OK && stopped(AZH_STOP_FRAMES, 5, "", 0, -1), "stay: the next run goes on");
    check(run(AZH_APP_CRASH, "UndefinedInstruction", "") == AZH_OK
          && stopped(AZH_STOP_APP_CRASHED, 3, "Undefined Instruction", 0x00102c94u, 3) && res.err_lr == 0x00100010u
          && strcmp(res.message, "UndefinedInstruction") == 0, "stay: a crash stops, with the row's details");
    check(take() == 1, "stay: the crash row");
    check(run(AZH_APP_CRASH, "break: ASSERT", "Fatal Error encountered (14): Exception Type: Break") == AZH_OK
          && res.stop_reason == AZH_STOP_APP_CRASHED && strcmp(res.err_type, "Break") == 0
          && strncmp(res.message, "Fatal Error", 11) == 0, "stay wins over the report's message");
    (void)take();
    check(run(AZH_APP_JUMP, "", "") == AZH_OK && stopped(AZH_STOP_FRAMES, 5, "", 0, -1), "stay: a jump does not stop");
    (void)take();
    stay(0);
}

static void test_no_stay(const char *crash)
{
    check(run(AZH_APP_END, "closed", "") == AZH_OK && stopped(AZH_STOP_FRAMES, 5, "", 0, -1), "no stay: an end row only");
    (void)take();
    check(run(AZH_APP_END, "closed", "Fatal Error encountered (16): ") == AZH_OK && res.stop_reason == AZH_STOP_GUEST_EXITED,
          "no stay: an end of the machine is guest_exited");
    check(res.app_events == 1 && take() == 1 && ev[0].kind == AZH_APP_END, "no stay: its end row is still read");
    check(run(AZH_APP_CRASH, "UndefinedInstruction", crash) == AZH_OK
          && stopped(AZH_STOP_GUEST_ERROR, 3, "Undefined Instruction", 0x00102c94u, 3),
          "no stay: a report without details gets the row's");
    (void)take();
}

static void test_forget(const char *dir)
{
    void *st = NULL;
    size_t n = 0;
    int32_t k = -1;
    char path[AZH_PATH_MAX];

    (void)snprintf(path, sizeof path, "%s/state", dir);
    check(azh_state_mem_save(&st, &n, &k) == AZH_OK && azh_save_state(path, &k) == AZH_OK, "two saves");
    check(run(AZH_APP_RESUME, "", "") == AZH_OK && res.app_events == 1, "a row waits");
    check(azh_state_mem_load(st, 3u) != AZH_OK && take() == 1, "a refused load keeps the rows");
    check(run(AZH_APP_RESUME, "", "") == AZH_OK && azh_state_mem_load(st, n) == AZH_OK && take() == 0,
          "a raw load drops the rows");
    check(run(AZH_APP_RESUME, "", "") == AZH_OK && azh_load_state(path) == AZH_OK && take() == 0,
          "a slot load drops the rows");
    check(run(AZH_APP_RESUME, "", "") == AZH_OK && azh_reset() == AZH_OK && take() == 1 && ev[0].kind == AZH_APP_START,
          "a reset leaves only the new start");
    azh_state_mem_free(st);
}

int main(int argc, char **argv)
{
    static const char *const files[] = { "state", "state.meta", "state.sd", "Azahar/sdmc", "Azahar" };
    char dir[FAKE_TMP_CAP];
    char p[AZH_PATH_MAX];
    void *me = dlopen(NULL, RTLD_NOW);
    size_t i;

    fake_tmp(dir, sizeof dir, "laz-appstop-XXXXXX");
    if (argc < 1 || me == NULL || mkdtemp(dir) == NULL) {
        printf("test-appstop: the setup failed\n");
        return 1;
    }
    (void)snprintf(azh_g.sysdir, sizeof azh_g.sysdir, "%s", dir);
    (void)snprintf(p, sizeof p, "%s/Azahar", dir);
    (void)mkdir(p, 0755);
    (void)snprintf(p, sizeof p, "%s/Azahar/sdmc", dir);
    (void)mkdir(p, 0755);
    azh__app_bind(me);
    {
        static const struct retro_variable vars[] = { { "citra_lazpy_stay", "Stay; off|on" }, { NULL, NULL } };

        check(azh_env(RETRO_ENVIRONMENT_SET_VARIABLES, (void *)vars), "the option is registered");
    }
    azh_g.phase = AZH_PH_BOOTED;
    azh_g.game_loaded = 1;
    azh_g.first_run_done = 1;
    azh_g.is_lazpy = 1;
    (void)snprintf(azh_g.core_version, sizeof azh_g.core_version, "fake");
    azh_g.core.run = fake_run;
    azh_g.core.reset = fake_reset;
    azh_g.core.serialize_size = fake_size;
    azh_g.core.serialize = fake_serialize;
    azh_g.core.unserialize = fake_unserialize;
    azh__state_note_app(argv[0]);
    test_stay();
    test_no_stay("Fatal Error encountered (14): the program broke");
    test_forget(dir);
    for (i = 0; i < sizeof files / sizeof files[0]; i++) {      /* only the names this test made */
        (void)snprintf(p, sizeof p, "%s/%s", dir, files[i]);
        if (unlink(p) != 0) {
            (void)rmdir(p);
        }
    }
    check(rmdir(dir) == 0, "the temp folder is empty at the end");
    printf("test-appstop: %d checks, %d failed\n", checks, failed);
    return failed == 0 ? 0 : 1;
}
