/* fakecore_controls.c: a stand-in for a core's ABI 12 exports, built three ways by the Makefile for
 * tests/hostfake/test_controls.c: -DFAKE_ALL (all), -DFAKE_SOME (all but lazpy_cheat_set) and -DFAKE_NONE. Each call is
 * written down, so the test can read back exactly which calls reached the core. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#if defined(FAKE_ALL) || defined(FAKE_SOME)
static char calls[1024];

static void note(const char *name, long a, long b, long c)
{
    size_t n = strlen(calls);

    (void)snprintf(calls + n, sizeof calls - n, "%s(%ld,%ld,%ld);", name, a, b, c);
}

const char *fake_calls(void) { return calls; }
void fake_forget_calls(void) { calls[0] = '\0'; }

int lazpy_lid_set(int open) { note("lid_set", open, 0, 0); return 0; }
int lazpy_lid_get(void) { return 1; }
int lazpy_battery_set(int level, int charging, int adapter) { note("battery_set", level, charging, adapter); return 0; }
int lazpy_battery_get(int out[3]) { out[0] = 5; out[1] = 0; out[2] = 0; return 0; }
int lazpy_power_press(void) { note("power_press", 0, 0, 0); return 0; }
int lazpy_voice_mask(uint32_t muted) { note("voice_mask", (long)muted, 0, 0); return 0; }
int lazpy_voice_table(uint32_t *out, uint32_t w, uint32_t r) { note("voice_table", w, r, 0); out[0] = 1u; return 1; }
int lazpy_tex_watch(int on) { note("tex_watch", on, 0, 0); return 0; }
int lazpy_tex_frame(void) { note("tex_frame", 0, 0, 0); return 0; }
int lazpy_tex_list(uint32_t *out, uint32_t w, uint32_t r, uint32_t *dropped)
{
    note("tex_list", w, r, 0);
    out[0] = 0u;
    *dropped = 0u;
    return 0;
}
int lazpy_read_phys(uint32_t addr, void *out, uint32_t len) { note("read_phys", (long)addr, len, 0); memset(out, 0, len); return 0; }
int lazpy_drain(void) { note("drain", 0, 0, 0); return 0; }
int lazpy_slider(int percent) { note("slider", percent, 0, 0); return 0; }
int lazpy_steps(int32_t total, int32_t per_hour) { note("steps", total, per_hour, 0); return 0; }
int lazpy_cycles(uint64_t *out) { *out = 1u; return 0; }
int lazpy_cheat_count(void) { return 1; }
int lazpy_cheat_get(int i, char *name, uint32_t max, int *on) { (void)i; (void)snprintf(name, max, "c"); *on = 1; return 0; }
#ifdef FAKE_ALL
int lazpy_cheat_set(int i, int on) { note("cheat_set", i, on, 0); return 0; }
#endif
#endif

#ifdef FAKE_NONE
int fake_nothing_here(void)
{
    return 0;
}
#endif
