/* test_controls.c: host/controls.c against fake cores (phase 25, ABI 12): all exports, none, and one missing; a value one
 * past the end of each kind of check never reaches the core; the kept values are sent again and unused ones are not.
 * The fake cores are build/ctlcore-{all,some,none}.{dylib,so,dll} (tests/hostfake/fakecore_controls.c). The rest of the
 * host is stubbed. Built by `make test-host` as build/test-controls. */
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "azh_internal.h"
#include "azh_pure.h"
#include "controls.h"
#include "fake_compat.h"

azh_state azh_g;

static int failed, checks;
static int midframe;
static char last_err[256];
static const char *(*calls)(void);
static void (*forget_calls)(void);

static void check(int ok, const char *what)
{
    checks++;
    if (ok == 0) {
        printf("FAIL %s (calls: %s, last error: %s)\n", what, calls != NULL ? calls() : "?", last_err);
        failed++;
    }
}

int azh_fail(int code, const char *fmt, ...)
{
    va_list ap;

    va_start(ap, fmt);
    (void)vsnprintf(last_err, sizeof last_err, fmt, ap);
    va_end(ap);
    return code;
}

void azh_log(int level, const char *fmt, ...)
{
    (void)level;
    (void)fmt;
}

int azh__dbg_midframe(void)
{
    return midframe;
}

static void no_run(void)        /* the core's retro_run, which the texture watch hooks */
{
}

static void *open_core(const char *path)
{
    void *h = dlopen(path, RTLD_NOW | RTLD_LOCAL);

    if (h == NULL) {
        printf("FAIL cannot open %s: %s\n", path, dlerror());
        failed++;
    }
    return h;
}

static void test_bind(void *some, void *none)
{
    const char *bad = NULL;

    check(azh__controls_bind(some, &bad) == -1 && bad != NULL && strstr(bad, "lazpy_cheat_set") != NULL,
          "one export missing: the core is refused and its part named");
    check(azh__controls_bind(none, &bad) == 0, "no export: fine");
    check(azh_lid_set(0) == AZH_E_NEEDS_LAZPY_CORE && strcmp(last_err, "azh_lid_set needs core lazpy.6") == 0,
          "no export: the call needs lazpy.6");
}

/* one value past the end of each kind of check: an error, and no core call */
static void test_bounds(void)
{
    uint32_t row[AZH_VOICE_ROW_WORDS];

    forget_calls();
    check(azh_slider(101) == AZH_E_ARG, "number range: slider 101");
    check(azh_battery_set(6, -1, -1) == AZH_E_ARG, "number range: battery level 6");
    check(azh_voice_mask(1u << 24) == AZH_E_ARG, "id mask: voice 24");
    check(azh_steps(-2, 0) == AZH_E_ARG, "negative: steps -2");
    check(azh_voice_table(row, AZH_VOICE_ROW_WORDS, 0u) == AZH_E_ARG, "row size: 0 rows");
    check(calls()[0] == '\0', "bad values never reach the core");
}

static void test_reapply(void)
{
    forget_calls();
    azh__controls_reapply();
    check(calls()[0] == '\0', "nothing set: nothing is sent");
    check(azh_battery_set(2, -1, -1) == 0 && azh_slider(50) == 0 && azh_steps(900, 7) == 0, "battery, slider, steps");
    check(azh_voice_mask(5u) == 0 && azh_cheat_set(0, 0) == 0 && azh_tex_watch(1) == 0, "mask, cheat, watch");
    forget_calls();
    azh__controls_reapply();
    check(strcmp(calls(), "battery_set(2,-1,-1);slider(50,0,0);steps(900,7,0);voice_mask(5,0,0);cheat_set(0,0,0);"
                          "tex_watch(1,0,0);") == 0, "all six are sent again, with the values set");
}

/* a debug stop left a frame open: every call that changes something is refused, before its arguments are looked at, and
 * the calls that only read still work */
static void test_open_frame(void)
{
    uint8_t byte = 0u;
    int i;

    midframe = 1;
    forget_calls();
    for (i = 0; i < 9; i++) {
        const int rc = i == 0 ? azh_lid_set(0) : i == 1 ? azh_battery_set(2, -1, -1) : i == 2 ? azh_power_press()
                     : i == 3 ? azh_voice_mask(1u) : i == 4 ? azh_tex_watch(1) : i == 5 ? azh_slider(101)
                     : i == 6 ? azh_steps(1, 1) : i == 7 ? azh_cheat_set(0, 1) : azh_read_phys(0x18000000u, &byte, 1u);

        check(rc == AZH_E_ORDER && strcmp(last_err, AZH_FRAME_OPEN_MSG) == 0, "open frame: refused");
        last_err[0] = '\0';
    }
    check(calls()[0] == '\0', "open frame: no change reaches the core");
    azh__controls_reapply();
    check(calls()[0] == '\0', "open frame: a refused value is not kept");
    check(azh_lid_get() >= 0, "open frame: reading still works");
    midframe = 0;
    check(azh_lid_set(1) == AZH_OK, "the frame is done: allowed again");
}

int main(int argc, char **argv)
{
    const char *bad = NULL;
    void *all;
    void *some;
    void *none;

    if (argc != 4) {
        printf("usage: test-controls <all> <some> <none>\n");
        return 2;
    }
    azh_g.phase = AZH_PH_BOOTED;
    azh_g.core.run = no_run;
    all = open_core(argv[1]);
    some = open_core(argv[2]);
    none = open_core(argv[3]);
    if (all == NULL || some == NULL || none == NULL) {
        return 1;
    }
    test_bind(some, none);
    check(azh__controls_bind(all, &bad) == 0, "all exports: bound");
    *(void **)&calls = dlsym(all, "fake_calls");
    *(void **)&forget_calls = dlsym(all, "fake_forget_calls");
    if (calls == NULL || forget_calls == NULL) {
        printf("FAIL the fake core lacks its recorder\n");
        return 1;
    }
    test_bounds();
    test_open_frame();
    test_reapply();
    printf("test-controls: %d checks, %d failed\n", checks, failed);
    return failed == 0 ? 0 : 1;
}
