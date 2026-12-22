/* test_abi10.c: ABI 10 (laz-1300): the ABI number and exports, the stop record and call-code helpers, the stop_* result
 * fields, and the side-by-side-full touch mapping (x=200 reads back 200). Pure code only; the live checks are
 * tests/gate_p13_h.py. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "azh_pure.h"
#include "test_main.h"

static int exported(const char *name)
{
    char want[96];
    char line[96];
    FILE *f = fopen("host/libazhost.exports", "r");
    int found = 0;

    (void)snprintf(want, sizeof want, "_%s", name);
    if (f == NULL) {
        return 0;
    }
    while (fgets(line, sizeof line, f) != NULL) {
        line[strcspn(line, "\r\n")] = '\0';
        found |= (strcmp(line, want) == 0);
    }
    (void)fclose(f);
    return found;
}

static void test_surface(void)
{
    check(AZH_ABI_VERSION >= 10, "abi 10 or later");
    check(exported("azh_regs") && exported("azh_set_reg") && exported("azh_step"), "regs, set_reg, step are exported");
    check(exported("azh_break") && exported("azh_watch"), "break and watch are exported");
    check(AZH_STOP_BREAKPOINT == 8 && AZH_STOP_WATCHPOINT == 9 && AZH_STOP_THREAD_SWITCH == 10, "stop codes 8, 9, 10");
    check(AZH_REGS_N == 84 && AZH_STEP_MAX == 10000u && AZH_BREAK_MAX == 64, "limits");
}

static void test_record(void)
{
    uint32_t w[AZH_DBG_REC_WORDS] = { 8u, 0x100000u, 5u, 4u, 0x100004u, 1u, 0u, 7u, 0u };
    azh_dbg_rec r;
    azh_result out;
    char err[128];

    check(azh__dbg_rec_decode(w, &r, err, sizeof err) == 0, "a breakpoint record decodes");
    check(r.addr == 0x100000u && r.tid == 7u && r.pc == 0x100004u && r.pc_exact == 1u, "fields land in order");
    check(azh__dbg_frame_done(&r) == 0, "frame_done 0: the frame is open");
    w[8] = 1u;
    check(azh__dbg_rec_decode(w, &r, err, sizeof err) == 0 && azh__dbg_frame_done(&r) == 1, "frame_done 1: closed");
    w[8] = 2u;
    check(azh__dbg_rec_decode(w, &r, err, sizeof err) == AZH_E_CORE, "frame_done 2 is refused");
    w[8] = 0u;
    w[0] = 3u;
    check(azh__dbg_rec_decode(w, &r, err, sizeof err) == AZH_E_CORE, "reason 3 is no debug stop");
    check(azh__dbg_stop_reason(8u) == 8 && azh__dbg_stop_reason(9u) == 9 && azh__dbg_stop_reason(10u) == 10, "reasons map");
    check(azh__dbg_stop_reason(0u) == -1 && azh__dbg_stop_reason(11u) == -1, "other reasons are no stop");
    check(azh__dbg_frame_done(NULL) == 1, "no record: no open frame");
    memset(&out, 0xAB, sizeof out);
    w[0] = 10u;
    w[8] = 1u;
    check(azh__dbg_rec_decode(w, &r, err, sizeof err) == 0, "a thread switch decodes");
    azh__dbg_result_fill(&r, &out);
    check(out.stop_addr == 0x100000u && out.stop_tid == 7u && out.stop_size == 4u, "result carries the record");
    azh__dbg_result_fill(NULL, &out);
    check(out.stop_addr == 0u && out.stop_pc == 0u && out.stop_tid == 0u && out.stop_pc_exact == 0u, "no record zeroes them");
}

static void test_codes(void)
{
    char err[128];

    check(azh__dbg_check("azh_step", 0, 0, err, sizeof err) == AZH_E_NEEDS_LAZPY_CORE, "stock core refused");
    check(azh__dbg_check("azh_watch", 1, 0, err, sizeof err) == AZH_E_NEEDS_LAZPY_CORE, "export missing refused");
    check(azh__dbg_check("azh_break", 1, 1, err, sizeof err) == 0, "lazpy.4 passes");
    check(azh__dbg_step_args(0u, err, sizeof err) == AZH_E_ARG && azh__dbg_step_args(10001u, err, sizeof err) == AZH_E_ARG,
          "step n 0 and 10001 refused");
    check(azh__dbg_step_args(1u, err, sizeof err) == 0 && azh__dbg_step_args(10000u, err, sizeof err) == 0, "step 1, 10000 ok");
    check(azh__dbg_watch_args(1, 0x100000u, 4u, 2, err, sizeof err) == 0, "watch args ok");
    check(azh__dbg_watch_args(1, 0x100000u, 0u, 2, err, sizeof err) == AZH_E_ARG, "watch len 0 refused");
    check(azh__dbg_watch_args(1, 0x100000u, 4u, 0, err, sizeof err) == AZH_E_ARG, "watch kind 0 refused");
    check(azh__dbg_break_code(3) == AZH_OK && azh__dbg_break_code(-1) == AZH_E_ARG && azh__dbg_break_code(-3) == AZH_E_ARG &&
          azh__dbg_break_code(-4) == AZH_E_UNSUPPORTED, "break codes");
    check(azh__dbg_step_code(1) == AZH_OK && azh__dbg_step_code(-2) == AZH_E_ORDER && azh__dbg_step_code(-5) == AZH_E_ORDER &&
          azh__dbg_step_code(-3) == AZH_E_ARG, "step codes");
    check(azh__dbg_regs_code(0) == AZH_OK && azh__dbg_regs_code(-2) == AZH_E_ARG && azh__dbg_regs_code(-3) == AZH_E_ARG,
          "regs codes");
}

/* side-by-side-full: the bottom screen's pixel (x,y) sits at frame (x+40, y+480) of 800x960 and reads back as (x,y) */
static void test_stereo_touch(void)
{
    int x;
    int y;
    int bad = 0;

    azh__input_set_stereo(1);
    for (y = 0; y < 240; y++) {
        for (x = 0; x < 320; x++) {
            int16_t px;
            int16_t py;
            int32_t fx;
            int32_t fy;
            uint16_t gx;
            uint16_t gy;

            azh__touch_pointer(x, y, &px, &py);
            azh__model_frame_pixel(px, py, &fx, &fy);
            azh__model_guest_touch(fx, fy, &gx, &gy);
            bad += (fx != x + 40 || fy != y + 480 || gx != x || gy < y - 1 || gy > y);
        }
    }
    check(bad == 0, "stereo touch: %d pixels do not read back", bad);
    {
        int16_t px;
        int16_t py;
        int32_t fx;
        int32_t fy;
        uint16_t gx;
        uint16_t gy;

        azh__touch_pointer(200, 100, &px, &py);
        azh__model_frame_pixel(px, py, &fx, &fy);
        azh__model_guest_touch(fx, fy, &gx, &gy);
        check(gx == 200, "stereo x=200 reads back %d, want 200", (int)gx);
        check(gy >= 99 && gy <= 100, "stereo y=100 reads back %d", (int)gy);
    }
    azh__input_set_stereo(0);
}

void test_abi10(void)
{
    test_surface();
    test_record();
    test_codes();
    test_stereo_touch();
}
