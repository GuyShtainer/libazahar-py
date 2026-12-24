// SPDX-License-Identifier: GPL-3.0-or-later
#include "sys.h"

#include <3ds.h>
#include <assert.h>
#include <stddef.h>

#include "record.h"
#include "sdlog.h"

_Static_assert(offsetof(osSharedConfig_s, led_battery) == 0x85, "the shared page's battery byte");

enum { LAZ_SYS_NO_VALUE = 255 };

static int g_ptmu_up;

__attribute__((noinline, noipa, target("arm"))) uint32_t sys_answer(void)
{
    return 0x51u;
}

static void put(const char *line, int len)
{
    if (len > 0) {
        (void)sdlog_line(line, len);  // a failed log write must not stop the app
    }
}

void sys_start(uint32_t every, uint32_t refuse)
{
    char buf[LAZ_LOG_LINE_MAX];
    assert(refuse <= 1u);
    if (refuse != 0u) {
        aptSetSleepAllowed(false);
    }
    if (every == 0u) {
        return;
    }
    g_ptmu_up = R_SUCCEEDED(ptmuInit());  // without it every PTM value logs as 255
    put(buf, record_fmt_sys_start(buf, sizeof(buf), (uintptr_t)&sys_answer));
}

static uint32_t ptm_u8(Result (*get)(u8 *))
{
    u8 value = 0;
    assert(get != NULL);
    return g_ptmu_up && R_SUCCEEDED(get(&value)) ? value : LAZ_SYS_NO_VALUE;
}

static void read_values(laz_sys *s)
{
    u32 steps = 0;
    bool adapter = false;
    assert(s != NULL);
    s->shell = ptm_u8(PTMU_GetShellState);
    s->level = ptm_u8(PTMU_GetBatteryLevel);
    s->charging = ptm_u8(PTMU_GetBatteryChargeState);
    s->adapter = g_ptmu_up && R_SUCCEEDED(PTMU_GetAdapterState(&adapter)) ? (uint32_t)adapter : LAZ_SYS_NO_VALUE;
    s->steps = g_ptmu_up && R_SUCCEEDED(PTMU_GetTotalStepCount(&steps)) ? steps : LAZ_SYS_NO_VALUE;
    s->counting = ptm_u8(PTMU_GetPedometerState);
    s->slider = (uint32_t)(osGet3DSliderState() * 1000.0f + 0.5f);
    s->page = OS_SharedConfig->led_battery;
    s->answer = sys_answer();
}

void sys_frame(uint32_t f, uint32_t every, uint32_t allow_at)
{
    char buf[LAZ_LOG_LINE_MAX];
    assert(f >= 1u);
    if (allow_at != 0u && f == allow_at) {
        aptSetSleepAllowed(true);
    }
    if (every == 0u || f % every != 0u) {
        return;
    }
    laz_sys s;
    read_values(&s);
    put(buf, record_fmt_sys(buf, sizeof(buf), f, &s));
}

void sys_stop(void)
{
    if (g_ptmu_up) {
        ptmuExit();
        g_ptmu_up = 0;
    }
}
