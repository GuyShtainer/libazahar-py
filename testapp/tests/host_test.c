// SPDX-License-Identifier: GPL-3.0-or-later
// Host test of control parsing and the record/log-line formats. Build: see tests/gate-b.sh.
#include <stdio.h>
#include <string.h>

#include "../source/control.h"
#include "../source/record.h"
#include "../source/scroll.c"  // included: the check is built from the files gate-b.sh names
#include "../source/texfill.h"

static int g_fail;

static void check(int ok, const char *what)
{
    if (!ok) {
        printf("host_test FAIL: %s\n", what);
        g_fail = 1;
    }
}

static uint32_t parse(const char *text, laz_control *ctl)
{
    return control_parse(text, (uint32_t)strlen(text), ctl);
}

static void test_control(void)
{
    laz_control c;
    check(parse("", &c) == 0 && c.mode3d == 0 && c.break_at == 0 && c.boot_frames == 0, "empty is defaults");
    check(control_parse(NULL, 0, &c) == 0 && c.exit_at == 0, "no file is defaults");
    check(parse("draw=3d\nbreak_at=120\nexit_at=5\nready_at=60\nboot_frames=90\n", &c) == 0, "good keys parse");
    check(c.mode3d == 1 && c.break_at == 120 && c.exit_at == 5 && c.ready_at == 60 && c.boot_frames == 90,
          "good key values");
    check(parse("# comment\n\ndraw=2d\r\nbreak_at=7", &c) == 0 && c.break_at == 7 && c.mode3d == 0,
          "comment, blank, CRLF, no final newline");
    check(parse("bogus=1\nbreak_at=3\n", &c) == 1 && c.error_line[0] == 1 && c.break_at == 3, "unknown key");
    check(parse("break_at=0\nexit_at=1000001\nboot_frames=10001\nready_at=abc\ndraw=4d\n", &c) == 5 &&
              c.break_at == 0 && c.exit_at == 0 && c.boot_frames == 0 && c.ready_at == 0 && c.error_line[4] == 5,
          "out-of-range and bad values keep defaults");
    check(parse("break_at=\nnoequals\n", &c) == 2, "empty value and no equals");
    check(parse("break_at=1000000\nboot_frames=10000\n", &c) == 0 && c.break_at == 1000000u && c.boot_frames == 10000u,
          "upper bounds accepted");
    char longline[96];
    memset(longline, 'a', sizeof(longline) - 1);
    longline[sizeof(longline) - 1] = '\0';
    check(parse(longline, &c) == 1, "line over 64 bytes");
    char many[256];
    many[0] = '\0';
    for (int i = 0; i < 17; i++) {
        strcat(many, "# x\n");
    }
    strcat(many, "break_at=9\n");
    check(parse(many, &c) == 1 && c.break_at == 0 && c.error_line[0] == 18, "line 18 is past the 16-line limit");
}

static void test_hooks(void)
{
    laz_control c;
    check(parse("", &c) == 0 && c.cheatword == 0 && c.kbd == 0 && c.motion == 0, "hooks are off without their keys");
    check(parse("draw=3d\nbreak_at=3\nstencil=2\n", &c) == 0 && c.cheatword == 0 && c.kbd == 0 && c.motion == 0,
          "other keys leave the hooks off");
    check(parse("cheatword=1\nkbd=1\nmotion=1\n", &c) == 0 && c.cheatword == 1 && c.kbd == 1 && c.motion == 1,
          "hook keys switch the hooks on");
    check(parse("cheatword=0\nkbd=2\nmotion=x\n", &c) == 3 && c.cheatword == 0 && c.kbd == 0 && c.motion == 0,
          "bad hook values keep the hooks off");
    char buf[LAZ_LOG_LINE_MAX];
    check(parse("stereo=1\nmic=1\n", &c) == 0 && c.stereo == 1 && c.mic == 1 && c.motion == 0, "stereo and mic keys");
    check(parse("stereo=2\nmic=x\n", &c) == 2 && c.stereo == 0 && c.mic == 0, "bad stereo and mic values");
    check(parse("", &c) == 0 && c.stereo == 0 && c.mic == 0, "stereo and mic off by default");
    check(parse("mic=1\nkbd=1\nstereo=1\ncheatword=1\nmotion=1\n", &c) == 0 &&
              control_hooks(&c, buf, sizeof(buf)) == 31 && strcmp(buf, "cheatword,kbd,motion,stereo,mic") == 0,
          "hooks list in fixed order");
    check(parse("mic=1\n", &c) == 0 && control_hooks(&c, buf, sizeof(buf)) == 3 && strcmp(buf, "mic") == 0,
          "hooks list, one key");
    check(parse("home=2\nbp=2\nwatch=1\n", &c) == 0 && c.home == 2 && c.bp == 2 && c.watch == 1 &&
              control_hooks(&c, buf, sizeof(buf)) == 13 && strcmp(buf, "home,bp,watch") == 0,
          "phase 13 hook keys and list");
    check(parse("home=3\nbp=0\nwatch=3\n", &c) == 3 && c.home == 0 && c.bp == 0 && c.watch == 0,
          "bad phase 13 hook values");
    check(parse("cheatword=1\nkbd=1\nmotion=1\nstereo=1\nmic=1\nhome=1\nbp=1\nwatch=1\n", &c) == 0 &&
              control_hooks(&c, buf, sizeof(buf)) == 45 && strlen(buf) == 45 &&
              strcmp(buf, "cheatword,kbd,motion,stereo,mic,home,bp,watch") == 0,
          "all eight hooks fit in 64 bytes");
    check(record_fmt_home_rejected(buf, sizeof(buf), 7) > 0 && strcmp(buf, "home_rejected=1 frame=7\n") == 0,
          "home line format");
    check(record_fmt_apt(buf, sizeof(buf), "suspend", 9) > 0 && strcmp(buf, "suspend frame=9\n") == 0,
          "apt line format");
    check(record_fmt_bp(buf, sizeof(buf), 120, 1, 2, 3) > 0 && strcmp(buf, "bp f=120 target=1 thumb=2 loop=3\n") == 0,
          "bp line format");
    check(record_fmt_core1(buf, sizeof(buf), 130, 2, 9) > 0 && strcmp(buf, "bp_core1 f=130 calls=2 value=9\n") == 0,
          "core1 line format");
    check(record_fmt_watch(buf, sizeof(buf), 150, 0xC0FFEE96u) > 0 && strcmp(buf, "watch f=150 word=c0ffee96\n") == 0,
          "watch line format");
    check(parse("watch=2\n", &c) == 0 && c.watch == 2, "watch=2 selects the w2 sites");
    check(record_fmt_w2(buf, sizeof(buf), "stm", 1, 2, 0xABCDEF01u) > 0 &&
              strcmp(buf, "w2 stm a=00000001 b=00000002 c=abcdef01\n") == 0,
          "w2 line format");
    check(parse("draw=3d\n", &c) == 0 && control_hooks(&c, buf, sizeof(buf)) == 0 && buf[0] == '\0',
          "hooks list empty when none");
    check(parse("stereo=1\nmic=1\n", &c) == 0 && control_hooks(&c, buf, 6) == 0 && buf[0] == '\0',
          "hooks list too small");
    check(record_fmt_mic(buf, sizeof(buf), 10, 4096, -3, 7, 120) > 0 &&
              strcmp(buf, "mic f=10 off=4096 first=-3 last=7 n=120\n") == 0, "mic line format");
    check(record_fmt_cheat(buf, sizeof(buf), 30, 0x1A2B3C4Du) > 0 && strcmp(buf, "cheat f=30 word=1a2b3c4d\n") == 0,
          "cheat line format");
    check(record_fmt_kbd(buf, sizeof(buf), 2, 1, "hi\x01zz") > 0 && strcmp(buf, "kbd f=2 button=1 text=hi\n") == 0,
          "kbd line format cuts at a control byte");
    check(record_fmt_motion(buf, sizeof(buf), 10, 1, -2, 3, -4, 5, -6) > 0 &&
              strcmp(buf, "motion f=10 ax=1 ay=-2 az=3 gx=-4 gy=5 gz=-6\n") == 0, "motion line format");
}

static void test_sys(void)
{
    laz_control c;
    char buf[LAZ_LOG_LINE_MAX];
    check(parse("", &c) == 0 && c.sys == 0 && c.sys_refuse == 0 && c.sys_allow_at == 0 && c.cube == 0,
          "sys keys off by default");
    check(parse("sys=2\nsys_refuse=1\nsys_allow_at=90\ncube=1\n", &c) == 0 && c.sys == 2 && c.sys_refuse == 1 &&
              c.sys_allow_at == 90 && c.cube == 1, "sys keys parse");
    check(parse("sys=0\nsys_refuse=2\nsys_allow_at=x\ncube=2\n", &c) == 4 && c.sys == 0 && c.sys_refuse == 0 &&
              c.sys_allow_at == 0 && c.cube == 0, "bad sys values keep the keys off");
    check(parse("cheatword=1\nkbd=1\nmotion=1\nstereo=1\nmic=1\nhome=1\nbp=1\nwatch=1\nsys=1\nsys_refuse=1\n"
                "sys_allow_at=5\ncube=1\n", &c) == 0 && control_hooks(&c, buf, sizeof(buf)) == 78 &&
              strcmp(buf, "cheatword,kbd,motion,stereo,mic,home,bp,watch,sys,sys_refuse,sys_allow_at,cube") == 0,
          "all twelve hooks listed");
    const laz_sys s = {1, 3, 0, 4, 1234, 5, 600, 0x0e, 0x51};  // every field differs, so a swap shows
    check(record_fmt_sys(buf, sizeof(buf), 8, &s) > 0 &&
              strcmp(buf, "sys f=8 shell=1 batt=3 chg=0 adp=4 steps=1234 count=5 slider=600 page=0e answer=51\n") == 0,
          "sys line format");
    check(record_fmt_sys_start(buf, sizeof(buf), 0x100abc) > 0 && strcmp(buf, "sys_start addr_answer=0x00100abc\n") == 0,
          "sys_start line format");
    check(record_fmt_sys(buf, sizeof(buf), 8, NULL) == 0 && record_fmt_sys(buf, 8, 8, &s) == 0,
          "sys line refuses no data and a small buffer");
}

static void test_view(void)
{
    laz_control c;
    char buf[LAZ_LOG_LINE_MAX];
    check(parse("", &c) == 0 && c.view == 0, "view off by default");
    check(parse("view=1\n", &c) == 0 && c.view == 1 && control_hooks(&c, buf, sizeof(buf)) == 4 &&
              strcmp(buf, "view") == 0, "view key parses and is listed");
    check(parse("view=2\n", &c) == 1 && c.view == 0, "bad view value keeps the key off");
    check(parse("cheatword=1\nkbd=1\nmotion=1\nstereo=1\nmic=1\nhome=1\nbp=1\nwatch=1\nsys=1\nsys_refuse=1\n"
                "sys_allow_at=5\ncube=1\nview=1\n", &c) == 0 && control_hooks(&c, buf, sizeof(buf)) == 83 &&
              strcmp(buf, "cheatword,kbd,motion,stereo,mic,home,bp,watch,sys,sys_refuse,sys_allow_at,cube,view") == 0,
          "all thirteen hooks listed");
}

// The 14 fillings differ from each other (Azahar's dump writes equal bytes once), and no ETC1 colour word in the
// differential mode leaves 0..31. The word is read here as the hardware's 64-bit number, not with texfill's helper.
static void test_texfill(void)
{
    static uint8_t data[LAZ_TEX_COUNT][LAZ_TEX_MAX_BYTES];
    uint8_t *out[LAZ_TEX_COUNT];
    for (int f = 0; f < LAZ_TEX_COUNT; f++) {
        out[f] = data[f];
    }
    texfill_all(out);
    for (unsigned a = 0; a < LAZ_TEX_COUNT; a++) {
        for (unsigned b = a + 1u; b < LAZ_TEX_COUNT; b++) {
            const uint32_t n = texfill_size(a) < texfill_size(b) ? texfill_size(a) : texfill_size(b);
            check(memcmp(data[a], data[b], n) != 0, "two textures hold the same bytes");
        }
    }
    uint32_t differential = 0;
    for (unsigned f = LAZ_TEX_ETC1; f <= LAZ_TEX_ETC1A4; f++) {
        const uint32_t block = f == LAZ_TEX_ETC1A4 ? 16u : 8u;
        for (uint32_t at = block - 8u; at < texfill_size(f); at += block) {
            uint64_t word = 0;
            for (int i = 7; i >= 0; i--) {
                word = word << 8 | data[f][at + (uint32_t)i];
            }
            if ((word >> 33 & 1u) == 0) {
                continue;
            }
            differential++;
            for (int low = 40; low <= 56; low += 8) {  // delta at 40, 48, 56; its base in the 5 bits above
                const int delta = (int)((word >> low & 7u) ^ 4u) - 4;
                const int second = (int)(word >> (low + 3) & 31u) + delta;
                check(second >= 0 && second <= 31, "ETC1 differential colour leaves 0..31");
            }
        }
    }
    check(differential > 0, "no differential ETC1 word, so the rule was not exercised");
}

static void test_record(void)
{
    laz_record r;
    char buf[LAZ_LOG_LINE_MAX];
    record_fill(&r, 7, 8, 0x100000u | 0x1u, 12, 34, -5, 6, 99);
    check(sizeof(r) == 32 && r.magic == 0x4C415A52u, "record size and magic");
    check(record_fmt_frame(buf, sizeof(buf), &r, 1234) > 0, "frame line fits");
    check(strcmp(buf, "f=7 v=8 s=99 t=1234 k=00100001 tx=12 ty=34 td=1 cx=-5 cy=6\n") == 0, "frame line format");
    check(record_fmt_start(buf, sizeof(buf), 0x1000, 0x2000, 32, 1, 1, 2, 3, 4, "") > 0, "start fits");
    check(strcmp(buf, "start addr_global=0x00001000 addr_heap=0x00002000 size=32 mode=3d break_at=1 exit_at=2 "
                      "ready_at=3 boot_frames=4 hooks=\n") == 0, "start line format, no hooks");
    check(record_fmt_start(buf, sizeof(buf), 0x1000, 0x2000, 32, 0, 0, 0, 0, 0, "stereo,mic") > 0 &&
              strstr(buf, "boot_frames=0 hooks=stereo,mic\n") != NULL, "start line with hooks");
    check(record_fmt_start(buf, sizeof(buf), 0, 0, 0, 0, 0, 0, 0, 0, NULL) == 0, "start line needs a hooks string");
    check(record_fmt_event(buf, sizeof(buf), "break", 120, 121) > 0 && strcmp(buf, "break f=120 v=121\n") == 0,
          "event line format");
    check(record_fmt_booted(buf, sizeof(buf), 90, 91, 0xBEEF) > 0 && strcmp(buf, "booted f=90 v=91 sum=0000beef\n") == 0,
          "booted line format");
    check(record_fmt_control_error(buf, sizeof(buf), 3) > 0 && strcmp(buf, "control error line=3\n") == 0,
          "control error format");
    check(record_fmt_spin_cap(buf, sizeof(buf), 4) > 0 && strcmp(buf, "boot spin cap f=4\n") == 0, "spin cap format");
    check(record_fmt_event(buf, 4, "break", 1, 1) == 0, "too-small buffer returns 0");
}

static void test_explore(void)
{
    laz_control c;
    char buf[LAZ_LOG_LINE_MAX];
    check(parse("", &c) == 0 && c.rooms == 0 && c.load == 0 && c.fast == 0, "rooms, load and fast off by default");
    check(parse("rooms=3\nload=200\nfast=1\n", &c) == 0 && c.rooms == 3 && c.load == 200 && c.fast == 1 &&
              control_hooks(&c, buf, sizeof(buf)) == 15 && strcmp(buf, "rooms,load,fast") == 0,
          "rooms, load and fast parse and are listed");
    check(parse("rooms=8\nload=100000\n", &c) == 0 && c.rooms == 8 && c.load == 100000u, "rooms and load upper bounds");
    check(parse("rooms=9\nload=100001\nfast=2\n", &c) == 3 && c.rooms == 0 && c.load == 0 && c.fast == 0,
          "bad rooms, load and fast values keep the keys off");
}

static void test_faults(void)
{
    laz_control c;
    char buf[LAZ_LOG_LINE_MAX];
    check(parse("irrst=1\n", &c) == 0 && c.irrst == 1 && c.mode3d == 0 && control_hooks(&c, buf, sizeof(buf)) == 5 &&
              strcmp(buf, "irrst") == 0 && parse("irrst=2\n", &c) == 1 && c.irrst == 0, "irrst parses and is listed");
    check(record_fmt_irrst_start(buf, sizeof(buf), 0xd8e007f7u) > 0 && strcmp(buf, "irrst rc=d8e007f7\n") == 0 &&
              record_fmt_irrst(buf, sizeof(buf), 10, 1, 0, -146, 146) > 0 &&
              strcmp(buf, "irrst f=10 zl=1 zr=0 cx=-146 cy=146\n") == 0, "irrst line formats");
    check(parse("", &c) == 0 && c.abort_at == 0 && c.undef_at == 0 && c.spin_at == 0 && c.uploads == 0 &&
              c.jump_at == 0 && c.jump_title == 0, "fault keys off by default");
    check(parse("abort=60\nundef=61\nspin=1000000\n", &c) == 0 && c.abort_at == 60 && c.undef_at == 61 &&
              c.spin_at == 1000000u && c.mode3d == 0 && control_hooks(&c, buf, sizeof(buf)) == 16 &&
              strcmp(buf, "abort,undef,spin") == 0, "abort, undef and spin parse and are listed");
    check(parse("abort=0\nundef=x\nspin=1000001\n", &c) == 3 && c.abort_at == 0 && c.undef_at == 0 && c.spin_at == 0,
          "bad abort, undef and spin values keep the keys off");
    check(parse("uploads=8\ndraw=2d\n", &c) == 0 && c.uploads == 8 && c.mode3d == 1, "uploads turns the 3D scene on");
    check(parse("uploads=16\n", &c) == 0 && c.uploads == 16u && parse("uploads=17\n", &c) == 1 && c.uploads == 0 &&
              c.mode3d == 0, "uploads bounds");
    check(parse("limits=1\ncore1=1\nsvcinfo=1\nsdtime=1\ngputime=1\n", &c) == 0 && c.limits == 1 && c.core1 == 1 &&
              c.svcinfo == 1 && c.sdtime == 1 && c.gputime == 1 && c.mode3d == 0, "the phase 54 keys");
    check(parse("mix=30\n", &c) == 0 && c.mix == 30u && c.mode3d == 1, "mix turns the 3D scene on");
    check(parse("limits=2\ngputime=0\n", &c) == 2 && c.limits == 0 && c.gputime == 0, "phase 54 bounds");
    check(parse("jump=60:000400000FF3fe00\n", &c) == 0 && c.jump_at == 60 && c.jump_title == 0x000400000ff3fe00ull &&
              control_hooks(&c, buf, sizeof(buf)) == 4 && strcmp(buf, "jump") == 0, "jump parses");
    const char *bad[] = {"jump=60\n", "jump=:000400000ff3fe00\n", "jump=0:000400000ff3fe00\n", "jump=60:\n",
                         "jump=60:400000ff3fe00\n", "jump=60:000400000ff3fe0g\n", "jump=60:0000000000000000\n",
                         "jump=60:000400000ff3fe000\n"};
    for (unsigned i = 0; i < sizeof(bad) / sizeof(bad[0]); i++) {
        check(parse(bad[i], &c) == 1 && c.jump_at == 0 && c.jump_title == 0, bad[i]);
    }
    const char *all = "cheatword=1\nkbd=1\nmotion=1\nstereo=1\nmic=1\nhome=1\nbp=1\nwatch=1\nsys=1\nsys_refuse=1\n"
                      "sys_allow_at=5\ncube=1\nview=1\nbusy=1\nbadcall=1\nhang=1\n";
    check(parse(all, &c) == 0, "sixteen lines");
    c.rooms = c.load = c.fast = c.abort_at = c.undef_at = c.spin_at = c.uploads = c.jump_at = c.irrst = 1;
    char hooks[160];  // LAZ_HOOKS_MAX of main.c
    check(control_hooks(&c, hooks, sizeof(hooks)) == 153 &&
              record_fmt_start(buf, sizeof(buf), 0x1000, 0x2000, 32, 1, 1000000, 1000000, 1000000, 10000, hooks) > 0,
          "every hook key fits the list and the start line");
}

static void test_scroll(void)
{
    laz_control c;
    char buf[LAZ_LOG_LINE_MAX];
    check(parse("scroll=2\ndraw=3d\n", &c) == 0 && c.scroll == 2 && c.mode3d == 0 &&
              control_hooks(&c, buf, sizeof(buf)) == 6 && strcmp(buf, "scroll") == 0, "scroll parses and is listed");
    check(parse("", &c) == 0 && c.scroll == 0 && parse("scroll=0\n", &c) == 1 && c.scroll == 0,
          "scroll is off by default and 0 is refused");
    laz_scroll s;
    scroll_reset(&s);
    check(scroll_step(&s, 3, 0, 160, 0, 0, 0) == 1 && s.x == 0 && s.bx == 184 && s.by == 100, "the first picture");
    check(scroll_step(&s, 3, 0, 160, 0, 0, 0) == 0 && scroll_step(&s, 3, 0, 160, 0, 0, 0) == 0 &&
              scroll_step(&s, 3, 0, 40, 33, 32, 32) == 1 && s.x == 2 && s.y == -2 && s.bx == 186 && s.by == 98,
          "a new picture every third frame: pad and C-stick divided by 16, up is up");
    check(scroll_step(&s, 3, 1, -40, -33, -32000, -32000) == 1 && s.x == 0 && s.y == 0 && s.bx == 0 && s.by == 200,
          "R makes every frame a picture, and the box stays on the screen");
    laz_scroll before = s;
    (void)scroll_step(&s, 1, 0, 80, -48, 0, 0);
    int moved = 1, repeats = 1;
    for (int y = 40; y < 100; y++) {
        for (int x = 40; x < 140; x++) {
            moved &= scroll_rgb(&s, x, y) == scroll_rgb(&before, x - 5, y - 3);
            repeats &= scroll_rgb(&s, x, y) == scroll_rgb(&s, x + 8, y);
        }
    }
    check(moved && !repeats, "the picture moves by the offset and its blocks differ");
    static uint8_t fb[LAZ_SCROLL_WIDE * LAZ_SCROLL_HIGH * 3];
    scroll_draw(&s, fb);
    int same = 1;
    for (int y = 0; y < LAZ_SCROLL_HIGH; y++) {
        for (int x = 0; x < LAZ_SCROLL_WIDE; x++) {
            const uint8_t *p = fb + (x * LAZ_SCROLL_HIGH + (LAZ_SCROLL_HIGH - 1 - y)) * 3;
            same &= (((uint32_t)p[2] << 16) | ((uint32_t)p[1] << 8) | p[0]) == scroll_rgb(&s, x, y);
        }
    }
    check(same, "the framebuffer holds the picture");
    check(record_fmt_scroll(buf, sizeof(buf), 7, 9, -3, 4, 184, 100) > 0 &&
              strcmp(buf, "scroll f=7 v=9 x=-3 y=4 bx=184 by=100\n") == 0, "scroll line format");
}

int main(void)
{
    test_control();
    test_record();
    test_hooks();
    test_sys();
    test_view();
    test_texfill();
    test_explore();
    test_faults();
    test_scroll();
    if (g_fail) {
        return 1;
    }
    printf("host_test ok\n");
    return 0;
}
