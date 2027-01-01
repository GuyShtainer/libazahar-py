/* controls.c (ABI 12 and 13): the system controls of core lazpy.6 (lid, battery, POWER, voices, textures and GPU
 * memory, the 3D slider, steps, the cycle counter and cheats) and the core's side of lazpy.7's call log and draw list. One table row per part of the core binds its exports (all, none,
 * or a half-exported core); what the caller set is kept and sent again after a load or a reset. Everything runs on the
 * thread that calls retro_run, between frames. The pure parts (ranges, codes, texts) are in controlsev.c. */
#include <assert.h>
#ifdef _WIN32
#include "plat/win_compat.h"
#else
#include <dlfcn.h>
#endif
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "azh_internal.h"
#include "azh_pure.h"
#include "controls.h"

/* function-pointer exception (4): the core's exports have the patches' C signatures */
static struct {
    int (*lid_set)(int open);
    int (*lid_get)(void);
    int (*battery_set)(int level, int charging, int adapter);
    int (*battery_get)(int out[3]);
    int (*power_press)(void);
    int (*voice_mask)(uint32_t muted);
    int (*voice_table)(uint32_t *out, uint32_t row_words, uint32_t rows);
    int (*tex_watch)(int on);
    int (*tex_frame)(void);
    int (*tex_list)(uint32_t *out, uint32_t row_words, uint32_t rows, uint32_t *dropped);
    int (*read_phys)(uint32_t addr, void *out, uint32_t len);
    int (*drain)(void);
    int (*slider)(int percent);
    int (*steps)(int32_t total, int32_t per_hour);
    int (*cycles)(uint64_t *out);
    int (*cheat_count)(void);
    int (*cheat_get)(int i, char *name, uint32_t max, int *on);
    int (*cheat_set)(int i, int on);
    void (*frame)(uint64_t frame);
    int (*calls_watch)(void *memory, size_t bytes, int mode);
    int (*calls_waiting)(void);
    int (*draw_watch)(int on);
    int (*draw_list)(uint32_t *out, uint32_t row_words, uint32_t rows, uint32_t *dropped);
    int (*gpu_load)(uint32_t *out, uint32_t words);
    int (*cover_watch)(void *bits, uint32_t start, uint32_t bytes);
    int (*busy)(uint64_t *out);
    int (*cover_ran)(void *bits, uint32_t start, uint32_t bytes);
} fn;

#define PART_MAX 4
typedef struct {
    int count;
    const char *names[PART_MAX];
    size_t at[PART_MAX];                /* where each export's pointer goes in fn */
    const char *all;                    /* for the half-exported core's message */
} part_t;

#define AT(m) offsetof(__typeof__(fn), m)
static const part_t parts[] = {
    { 4, { "lazpy_lid_set", "lazpy_lid_get", "lazpy_battery_set", "lazpy_battery_get" },
      { AT(lid_set), AT(lid_get), AT(battery_set), AT(battery_get) },
      "lazpy_lid_set, lazpy_lid_get, lazpy_battery_set, lazpy_battery_get" },
    { 1, { "lazpy_power_press" }, { AT(power_press) }, "lazpy_power_press" },
    { 2, { "lazpy_voice_mask", "lazpy_voice_table" }, { AT(voice_mask), AT(voice_table) },
      "lazpy_voice_mask, lazpy_voice_table" },
    { 4, { "lazpy_tex_watch", "lazpy_tex_frame", "lazpy_tex_list", "lazpy_read_phys" },
      { AT(tex_watch), AT(tex_frame), AT(tex_list), AT(read_phys) },
      "lazpy_tex_watch, lazpy_tex_frame, lazpy_tex_list, lazpy_read_phys" },
    { 1, { "lazpy_drain" }, { AT(drain) }, "lazpy_drain" },
    { 1, { "lazpy_slider" }, { AT(slider) }, "lazpy_slider" },
    { 1, { "lazpy_steps" }, { AT(steps) }, "lazpy_steps" },
    { 1, { "lazpy_cycles" }, { AT(cycles) }, "lazpy_cycles" },
    { 3, { "lazpy_cheat_count", "lazpy_cheat_get", "lazpy_cheat_set" },
      { AT(cheat_count), AT(cheat_get), AT(cheat_set) }, "lazpy_cheat_count, lazpy_cheat_get, lazpy_cheat_set" },
    { 1, { "lazpy_frame" }, { AT(frame) }, "lazpy_frame" },
    { 2, { "lazpy_calls_watch", "lazpy_calls_waiting" }, { AT(calls_watch), AT(calls_waiting) },
      "lazpy_calls_watch, lazpy_calls_waiting" },
    { 2, { "lazpy_draw_watch", "lazpy_draw_list" }, { AT(draw_watch), AT(draw_list) },
      "lazpy_draw_watch, lazpy_draw_list" },
    { 1, { "lazpy_gpu_load" }, { AT(gpu_load) }, "lazpy_gpu_load" },
    { 1, { "lazpy_cover_watch" }, { AT(cover_watch) }, "lazpy_cover_watch" },
    { 1, { "lazpy_busy" }, { AT(busy) }, "lazpy_busy" },
    { 1, { "lazpy_cover_ran" }, { AT(cover_ran) }, "lazpy_cover_ran" },
};
#define PARTS ((int)(sizeof parts / sizeof parts[0]))

/* what the caller set; -1 (mask_set 0, watch 0, cheat 0) = never set, so nothing is sent for it. A kept cheat switch is
 * its value + 1, so that the array is right before any bind. */
static struct {
    int32_t battery[3];
    int32_t slider;
    int32_t steps[2];
    uint32_t mask;
    int mask_set, watch;
    int8_t cheat[AZH_CHEATS_KEPT];
    void *calls_memory;
    size_t calls_bytes;
    int calls_mode, draws;
    uint32_t cover_start, cover_bytes;  /* cover_bytes 0 = the code watch is off */
    uint32_t ran_start, ran_bytes;      /* ABI 19: the same for the instructions that ran */
} kept = { { -1, -1, -1 }, -1, { -1, -1 }, 0u, 0, 0, { 0 }, NULL, 0u, AZH_CALLS_OFF, 0, 0u, 0u, 0u, 0u };

/* ABI 14: the marks of the largest code region, one bit for 4 bytes; the pages cost nothing until something is watched */
static uint8_t cover_bits[(AZH_CODE_END - AZH_CODE_BASE) / 32u];
static uint8_t ran_bits[(AZH_CODE_END - AZH_CODE_BASE) / 32u];

static void (*real_run)(void);          /* retro_run while textures, calls or draws are watched, else NULL */

static int (*core_break)(int op, uint32_t addr);        /* lazpy_break (lazpy.4), for code writes; NULL before */
static uint32_t code_start = AZH_CODE_BASE, code_end = AZH_CODE_END;

/* the core's retro_run while watching: a new list for every new frame (not for the rest of a stopped one), and after
 * it the threads' status for the call log */
static void run_watched(void)
{
    assert(real_run != NULL);
    if (azh__dbg_midframe() == 0) {
        if (kept.watch != 0) {
            (void)fn.tex_frame();
        }
        if (kept.calls_mode != AZH_CALLS_OFF || kept.draws != 0) {
            fn.frame((uint64_t)azh_g.abs_frames + 1u);
        }
    }
    real_run();
    if (kept.calls_mode != AZH_CALLS_OFF) {
        (void)fn.calls_waiting();
    }
}

/* put the hook in or take it out, as what is watched says */
static void hook_update(void)
{
    const int on = kept.watch != 0 || kept.calls_mode != AZH_CALLS_OFF || kept.draws != 0;

    if (on != 0 && real_run == NULL) {
        real_run = azh_g.core.run;
        azh_g.core.run = run_watched;
    } else if (on == 0 && real_run != NULL) {
        azh_g.core.run = real_run;
        real_run = NULL;
    }
    assert((real_run != NULL) == (on != 0));
}

void azh__controls_forget(void)
{
    kept.battery[0] = kept.battery[1] = kept.battery[2] = -1;
    kept.slider = -1;
    kept.steps[0] = kept.steps[1] = -1;
    kept.mask = 0u;
    kept.mask_set = 0;
    kept.watch = 0;
    kept.calls_memory = NULL;
    kept.calls_bytes = 0u;
    kept.calls_mode = AZH_CALLS_OFF;
    kept.draws = 0;
    kept.cover_start = 0u;
    kept.cover_bytes = 0u;
    kept.ran_start = 0u;
    kept.ran_bytes = 0u;
    hook_update();
    memset(kept.cheat, 0, sizeof kept.cheat);
    code_start = AZH_CODE_BASE;
    code_end = AZH_CODE_END;
}

/* one part: 1 bound, 0 absent, -1 only some of its exports */
static int bind_part(void *handle, const part_t *p)
{
    void *found[PART_MAX];
    int have = 0;
    int i;

    assert(handle != NULL && p != NULL);
    assert(p->count > 0 && p->count <= PART_MAX);
    for (i = 0; i < p->count; i++) {
        found[i] = dlsym(handle, p->names[i]);
        have += (found[i] != NULL);
    }
    if (have != p->count) {
        return have == 0 ? 0 : -1;
    }
    for (i = 0; i < p->count; i++) {    /* dlsym gives void *; the cast of a data pointer to a function pointer */
        memcpy((char *)&fn + p->at[i], &found[i], sizeof found[i]);
    }
    return 1;
}

int azh__controls_bind(void *core_handle, const char **bad)
{
    void *br;
    int i;

    assert(core_handle != NULL && bad != NULL);
    memset(&fn, 0, sizeof fn);
    real_run = NULL;                    /* a new core: nothing of the old one is put back */
    azh__controls_forget();
    br = dlsym(core_handle, "lazpy_break");     /* dbg.c checks that its whole group is there */
    core_break = NULL;
    memcpy(&core_break, &br, sizeof br);
    for (i = 0; i < PARTS; i++) {
        if (bind_part(core_handle, &parts[i]) < 0) {
            *bad = parts[i].all;
            return -1;
        }
    }
    return 0;
}

/* booted, then the export; the calls that change something, and azh_read_phys (it flushes the GPU), also refuse an open
 * frame: a value changed in the middle of a frame is not replayed at the same place */
static int gate_core(const char *who, int have, int refuse_open_frame, const char *core)
{
    assert(who != NULL);
    assert(have == 0 || have == 1);
    if (azh_g.phase != AZH_PH_BOOTED) {
        return azh_fail(AZH_E_ORDER, "%s: needs a successful azh_boot", who);
    }
    if (have == 0) {
        return azh_fail(AZH_E_NEEDS_LAZPY_CORE, "%s needs core %s", who, core);
    }
    if (refuse_open_frame != 0 && azh__dbg_midframe() != 0) {
        return azh_fail(AZH_E_ORDER, "%s", AZH_FRAME_OPEN_MSG);
    }
    return AZH_OK;
}

static int gate(const char *who, int have, int refuse_open_frame)
{
    return gate_core(who, have, refuse_open_frame, "lazpy.6");
}

/* a core code as this call's result */
static int core_result(const char *who, int core_rc, int power)
{
    const char *text = NULL;
    int rc = azh__controls_code(core_rc, power, &text);

    assert(who != NULL);
    if (rc != AZH_OK) {
        return azh_fail(rc, "%s: %s", who, text);
    }
    return AZH_OK;
}

/* the calls that return a count */
static int count_result(const char *who, int core_rc)
{
    assert(who != NULL);
    return core_rc >= 0 ? core_rc : core_result(who, core_rc, 0);
}

static int bad_arg(const char *who)
{
    assert(who != NULL);
    return azh_fail(AZH_E_ARG, "%s: a value or a size is out of range", who);
}

int azh_lid_set(int32_t open)
{
    int rc = gate("azh_lid_set", fn.lid_set != NULL, 1);

    if (rc != AZH_OK) {
        return rc;
    }
    if (!azh__switch_ok(open)) {
        return bad_arg("azh_lid_set");
    }
    return core_result("azh_lid_set", fn.lid_set(open), 0);
}

int azh_lid_get(void)
{
    int rc = gate("azh_lid_get", fn.lid_get != NULL, 0);

    return rc != AZH_OK ? rc : count_result("azh_lid_get", fn.lid_get());
}

int azh_battery_set(int32_t level, int32_t charging, int32_t adapter)
{
    const int32_t v[3] = { level, charging, adapter };
    int rc = gate("azh_battery_set", fn.battery_set != NULL, 1);
    int i;

    if (rc != AZH_OK) {
        return rc;
    }
    if (!azh__battery_ok(level, charging, adapter)) {
        return bad_arg("azh_battery_set");
    }
    rc = core_result("azh_battery_set", fn.battery_set(level, charging, adapter), 0);
    for (i = 0; rc == AZH_OK && i < 3; i++) {
        kept.battery[i] = v[i] >= 0 ? v[i] : kept.battery[i];
    }
    return rc;
}

int azh_battery_get(int32_t out[3])
{
    int v[3] = { 0, 0, 0 };
    int rc = gate("azh_battery_get", fn.battery_get != NULL, 0);
    int i;

    if (rc != AZH_OK) {
        return rc;
    }
    if (out == NULL) {
        return bad_arg("azh_battery_get");
    }
    rc = core_result("azh_battery_get", fn.battery_get(v), 0);
    for (i = 0; rc == AZH_OK && i < 3; i++) {
        out[i] = v[i];
    }
    return rc;
}

int azh_power_press(void)
{
    int rc = gate("azh_power_press", fn.power_press != NULL, 1);

    return rc != AZH_OK ? rc : core_result("azh_power_press", fn.power_press(), 1);
}

int azh_voice_mask(uint32_t muted)
{
    int rc = gate("azh_voice_mask", fn.voice_mask != NULL, 1);

    if (rc != AZH_OK) {
        return rc;
    }
    if (!azh__mask_ok(muted)) {
        return bad_arg("azh_voice_mask");
    }
    rc = core_result("azh_voice_mask", fn.voice_mask(muted), 0);
    if (rc == AZH_OK) {
        kept.mask = muted;
        kept.mask_set = 1;
    }
    return rc;
}

int azh_voice_table(uint32_t *out, uint32_t row_words, uint32_t rows)
{
    int rc = gate("azh_voice_table", fn.voice_table != NULL, 0);

    if (rc != AZH_OK) {
        return rc;
    }
    if (!azh__rows_ok(out, row_words, rows)) {
        return bad_arg("azh_voice_table");
    }
    return count_result("azh_voice_table", fn.voice_table(out, row_words, rows));
}

int azh_tex_watch(int32_t on)
{
    int rc = gate("azh_tex_watch", fn.tex_watch != NULL, 1);

    if (rc != AZH_OK) {
        return rc;
    }
    if (!azh__switch_ok(on)) {
        return bad_arg("azh_tex_watch");
    }
    rc = core_result("azh_tex_watch", fn.tex_watch(on), 0);
    if (rc == AZH_OK) {
        kept.watch = on;
        hook_update();
    }
    return rc;
}

int azh_tex_list(uint32_t *out, uint32_t row_words, uint32_t rows, uint32_t *dropped)
{
    int rc = gate("azh_tex_list", fn.tex_list != NULL, 0);

    if (rc != AZH_OK) {
        return rc;
    }
    if (!azh__rows_ok(out, row_words, rows) || dropped == NULL) {
        return bad_arg("azh_tex_list");
    }
    if (kept.watch == 0) {
        return azh_fail(AZH_E_ORDER, "azh_tex_list: textures are not watched (azh_tex_watch(1) first)");
    }
    return count_result("azh_tex_list", fn.tex_list(out, row_words, rows, dropped));
}

int azh_read_phys(uint32_t addr, void *out, uint32_t len)
{
    int rc = gate("azh_read_phys", fn.read_phys != NULL, 1);

    if (rc != AZH_OK) {
        return rc;
    }
    if (out == NULL || len == 0u) {
        return bad_arg("azh_read_phys");
    }
    rc = fn.read_phys(addr, out, len);
    if (rc == -3) {
        return azh_fail(AZH_E_ARG, "azh_read_phys: 0x%08x, %u bytes is not inside one memory region", addr, len);
    }
    return core_result("azh_read_phys", rc, 0);
}

int azh_slider(int32_t percent)
{
    int rc = gate("azh_slider", fn.slider != NULL, 1);

    if (rc != AZH_OK) {
        return rc;
    }
    if (!azh__slider_ok(percent)) {
        return bad_arg("azh_slider");
    }
    rc = core_result("azh_slider", fn.slider(percent), 0);
    if (rc == AZH_OK) {
        kept.slider = percent;
    }
    return rc;
}

int azh_steps(int32_t total, int32_t per_hour)
{
    int rc = gate("azh_steps", fn.steps != NULL, 1);

    if (rc != AZH_OK) {
        return rc;
    }
    if (!azh__steps_ok(total, per_hour)) {
        return bad_arg("azh_steps");
    }
    rc = core_result("azh_steps", fn.steps(total, per_hour), 0);
    if (rc == AZH_OK) {
        kept.steps[0] = total;
        kept.steps[1] = per_hour;
    }
    return rc;
}

int azh_cycles(uint64_t *out)
{
    int rc = gate("azh_cycles", fn.cycles != NULL, 0);

    if (rc != AZH_OK) {
        return rc;
    }
    return out == NULL ? bad_arg("azh_cycles") : core_result("azh_cycles", fn.cycles(out), 0);
}

/* ABI 14: one bit for every 4 bytes of the watched code, filled by the core. It is the host's memory, so that it is
 * there for as long as the core may write to it. */
static size_t cover_length(uint32_t bytes)
{
    return ((size_t)(bytes / 4u) + 7u) / 8u;
}

int azh_cover_watch(uint32_t start, uint32_t bytes)
{
    int rc = gate_core("azh_cover_watch", fn.cover_watch != NULL, 1, "lazpy.9");
    int core_rc;

    if (rc != AZH_OK) {
        return rc;
    }
    if (bytes > AZH_CODE_END - AZH_CODE_BASE) {
        return bad_arg("azh_cover_watch");
    }
    core_rc = fn.cover_watch(bytes == 0u ? NULL : cover_bits, start, bytes);
    if (core_rc == 0) {                 /* between frames: the core marks nothing before the next one */
        memset(cover_bits, 0, cover_length(bytes));
        kept.cover_start = start;
        kept.cover_bytes = bytes;
    } else if (core_rc == -1) {
        kept.cover_bytes = 0u;          /* the core says it is off then */
    }
    return core_result("azh_cover_watch", core_rc, 0);
}

int azh_cover_read(uint8_t *out, uint32_t cap)
{
    int rc = gate_core("azh_cover_read", fn.cover_watch != NULL, 0, "lazpy.9");
    size_t n;

    if (rc != AZH_OK) {
        return rc;
    }
    if (kept.cover_bytes == 0u) {
        return azh_fail(AZH_E_ORDER, "azh_cover_read: the code watch is off (azh_cover_watch)");
    }
    n = cover_length(kept.cover_bytes);
    if (out == NULL || (size_t)cap < n) {
        return bad_arg("azh_cover_read");
    }
    memcpy(out, cover_bits, n);
    return (int)n;
}

int azh_cover_ran_watch(uint32_t start, uint32_t bytes)
{
    int rc = gate_core("azh_cover_ran_watch", fn.cover_ran != NULL, 1, "lazpy.16");
    int core_rc;

    if (rc != AZH_OK) {
        return rc;
    }
    if (bytes > AZH_CODE_END - AZH_CODE_BASE) {
        return bad_arg("azh_cover_ran_watch");
    }
    core_rc = fn.cover_ran(bytes == 0u ? NULL : ran_bits, start, bytes);
    if (core_rc == 0) {                 /* between frames: the core marks nothing before the next one */
        memset(ran_bits, 0, cover_length(bytes));
        kept.ran_start = start;
        kept.ran_bytes = bytes;
    } else if (core_rc == -1) {
        kept.ran_bytes = 0u;          /* the core says it is off then */
    }
    return core_result("azh_cover_ran_watch", core_rc, 0);
}

int azh_cover_ran_read(uint8_t *out, uint32_t cap)
{
    int rc = gate_core("azh_cover_ran_read", fn.cover_ran != NULL, 0, "lazpy.16");
    size_t n;

    if (rc != AZH_OK) {
        return rc;
    }
    if (kept.ran_bytes == 0u) {
        return azh_fail(AZH_E_ORDER, "azh_cover_ran_read: the instruction watch is off (azh_cover_ran_watch)");
    }
    n = cover_length(kept.ran_bytes);
    if (out == NULL || (size_t)cap < n) {
        return bad_arg("azh_cover_ran_read");
    }
    memcpy(out, ran_bits, n);
    return (int)n;
}

int azh_busy(uint64_t out[4])
{
    int rc = gate_core("azh_busy", fn.busy != NULL, 1, "lazpy.9");

    if (rc != AZH_OK) {
        return rc;
    }
    return out == NULL ? bad_arg("azh_busy") : core_result("azh_busy", fn.busy(out), 0);
}

int azh_cheat_count(void)
{
    int rc = gate("azh_cheat_count", fn.cheat_count != NULL, 0);

    return rc != AZH_OK ? rc : count_result("azh_cheat_count", fn.cheat_count());
}

int azh_cheat_get(int32_t index, char *name, uint32_t max, int32_t *on)
{
    int got = 0;
    int rc = gate("azh_cheat_get", fn.cheat_get != NULL, 0);

    if (rc != AZH_OK) {
        return rc;
    }
    if (index < 0 || name == NULL || max == 0u || on == NULL) {
        return bad_arg("azh_cheat_get");
    }
    rc = core_result("azh_cheat_get", fn.cheat_get(index, name, max, &got), 0);
    if (rc == AZH_OK) {
        name[max - 1u] = '\0';
        *on = got;
    }
    return rc;
}

int azh_cheat_set(int32_t index, int32_t on)
{
    int rc = gate("azh_cheat_set", fn.cheat_set != NULL, 1);

    if (rc != AZH_OK) {
        return rc;
    }
    if (index < 0 || index >= AZH_CHEATS_KEPT || !azh__switch_ok(on)) {
        return bad_arg("azh_cheat_set");
    }
    rc = core_result("azh_cheat_set", fn.cheat_set(index, on), 0);
    if (rc == AZH_OK) {
        kept.cheat[index] = (int8_t)(on + 1);
    }
    return rc;
}

int azh__calls_core_watch(const char *who, void *memory, size_t bytes, int mode)
{
    int rc = gate_core(who, fn.calls_watch != NULL && fn.frame != NULL, 1, "lazpy.7");

    if (rc != AZH_OK) {
        return rc;
    }
    if (mode < AZH_CALLS_OFF || mode > AZH_CALLS_ALL) {
        return bad_arg(who);
    }
    if (mode != AZH_CALLS_OFF) {
        fn.frame((uint64_t)azh_g.abs_frames);      /* the frame now, for the ring's head */
    }
    rc = core_result(who, fn.calls_watch(memory, bytes, mode), 0);
    if (rc == AZH_OK) {
        kept.calls_memory = memory;
        kept.calls_bytes = bytes;
        kept.calls_mode = mode;
        hook_update();
    }
    return rc;
}

int azh__draws_core_watch(const char *who, int on)
{
    int rc = gate_core(who, fn.draw_watch != NULL && fn.frame != NULL, 1, "lazpy.7");

    if (rc != AZH_OK) {
        return rc;
    }
    if (on != 0 && on != 1 && on != 3) {        /* 3: the pixels too (lazpy.14) */
        return bad_arg(who);
    }
    if (on == 3 && fn.gpu_load == NULL) {       /* an older core would take 3 as 1 and count no pixel */
        return gate_core(who, 0, 1, "lazpy.14");
    }
    rc = core_result(who, fn.draw_watch(on), 0);
    if (rc == AZH_OK) {
        kept.draws = on;
        hook_update();
    }
    return rc;
}

int azh__draws_core_list(const char *who, uint32_t *out, uint32_t row_words, uint32_t rows, uint32_t *dropped)
{
    int rc = gate_core(who, fn.draw_list != NULL, 1, "lazpy.7");

    if (rc != AZH_OK) {
        return rc;
    }
    if (!azh__rows_ok(out, row_words, rows) || dropped == NULL) {
        return bad_arg(who);
    }
    if (kept.draws == 0) {
        return azh_fail(AZH_E_ORDER, "%s: draws are not watched (azh_draw_watch(1) first)", who);
    }
    return count_result(who, fn.draw_list(out, row_words, rows, dropped));
}

int azh__draws_core_load(const char *who, uint32_t *out, uint32_t words)
{
    int rc = gate_core(who, fn.gpu_load != NULL, 1, "lazpy.14");

    if (rc != AZH_OK) {
        return rc;
    }
    if (out == NULL || words == 0u) {
        return bad_arg(who);
    }
    if (kept.draws == 0) {
        return azh_fail(AZH_E_ORDER, "%s: draws are not watched (azh_draw_watch(1) first)", who);
    }
    return count_result(who, fn.gpu_load(out, words));
}

static void sent(const char *what, int core_rc)
{
    assert(what != NULL);
    if (core_rc != 0) {
        azh_log(AZH_LOG_WARN, "sending %s again: the core returned %d", what, core_rc);
    }
}

void azh__controls_reapply(void)
{
    int i;

    /* a value is kept only after the core took it, so its export is bound */
    assert(kept.slider < 0 || fn.slider != NULL);
    assert(kept.watch == 0 || fn.tex_watch != NULL);
    if (kept.battery[0] >= 0 || kept.battery[1] >= 0 || kept.battery[2] >= 0) {
        sent("the battery", fn.battery_set(kept.battery[0], kept.battery[1], kept.battery[2]));
    }
    if (kept.slider >= 0) {
        sent("the slider", fn.slider(kept.slider));
    }
    if (kept.steps[0] >= 0 || kept.steps[1] >= 0) {
        sent("the steps", fn.steps(kept.steps[0], kept.steps[1]));
    }
    if (kept.mask_set != 0) {
        sent("the voice mask", fn.voice_mask(kept.mask));
    }
    for (i = 0; i < AZH_CHEATS_KEPT; i++) {
        if (kept.cheat[i] != 0) {
            sent("a cheat switch", fn.cheat_set(i, kept.cheat[i] - 1));
        }
    }
    if (kept.watch != 0) {
        sent("the texture watch", fn.tex_watch(1));
    }
    if (kept.calls_mode != AZH_CALLS_OFF) {        /* the core writes the mark row, with the frame told here */
        fn.frame((uint64_t)azh_g.abs_frames);
        sent("the call log", fn.calls_watch(kept.calls_memory, kept.calls_bytes, kept.calls_mode));
        sent("the threads of the call log", fn.calls_waiting());
    }
    if (kept.draws != 0) {
        sent("the draw watch", fn.draw_watch(kept.draws));
    }
    if (kept.cover_bytes != 0u) {                  /* the marks stay; the core translates anew, as after a load */
        sent("the code watch", fn.cover_watch(cover_bits, kept.cover_start, kept.cover_bytes));
    }
    if (kept.ran_bytes != 0u) {
        sent("the instruction watch", fn.cover_ran(ran_bits, kept.ran_start, kept.ran_bytes));
    }
}

int azh__controls_drain(int *core_rc)
{
    assert(core_rc != NULL);
    if (fn.drain == NULL) {
        return 0;
    }
    *core_rc = fn.drain();
    return 1;
}

void azh__controls_app(const char *app)
{
    uint8_t head[AZH_APP_HEADER_BYTES];
    size_t n = 0u;
    FILE *f;

    assert(app != NULL);
    f = fopen(app, "rb");
    if (f != NULL) {
        n = fread(head, 1, sizeof head, f);
        (void)fclose(f);
    }
    azh__code_range(head, n, &code_start, &code_end);
    assert(code_start < code_end);
    azh_log(AZH_LOG_INFO, "app code 0x%08x..0x%08x", code_start, code_end);
}

/* lazpy_break clears the translated code of all cores for every operation, also for an address that is not in its list,
 * and leaves the list alone. So a delete of 0xFFFFFFFC, which no breakpoint can have as a use, only makes the guest run
 * the new bytes. The result says nothing (the address is not listed) and is ignored. */
void azh__controls_code_written(uint32_t addr, uint32_t len)
{
    if (core_break != NULL && azh__range_hit(addr, len, code_start, code_end)) {
        (void)core_break(AZH_DBG_DEL, 0xFFFFFFFCu);
    }
}
