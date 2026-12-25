/* test_netrun.c: azh_run itself with wireless packets and events, and what each reset, load and refused call leaves behind
 * (laz-1600). It links every host source but the CLI, with no stubs; only core.run, the state calls and the core's exports are
 * fake. The wireless exports come from build/netcore-all.{dylib,dll,so} (tests/hostfake/fakecore_net.c); the debug, camera and NFC
 * exports are the lazpy_* functions below, found with dlopen(NULL). Packets, pictures and tags are made-up bytes. A trace string
 * records the order of the fake core's calls. Built by `make test-host` as build/test-netrun. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#include "azh_internal.h"
#include "azh_pure.h"
#include "fake_compat.h"

#define PK 21                                   /* a test packet: the 20-byte head and one data byte */
#define REC (4 + PK)                            /* the same packet in azh_net_take's buffer, after its frame */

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

static void (*fk_push)(const uint8_t *, uint32_t);
static void (*fk_set)(int, int, int);

static char trace[256];
static int runs, per_run;                       /* frames run so far; packets the app sends in each */
static int overflow_at, leave_open_at;          /* the run that overflows the outbox; the run that stops inside its frame */
static int open_now;
static int tag_in, place_rc;
static size_t state_bytes = 16u;                /* 0: the drain of a save or load times out */

static void tr(const char *s)
{
    size_t n = strlen(trace);

    (void)snprintf(trace + n, sizeof trace - n, "%s", s);
}

static int traced(const char *want)
{
    int same = (strcmp(trace, want) == 0);

    if (same == 0) {
        printf("trace \"%s\", expected \"%s\"\n", trace, want);
    }
    trace[0] = '\0';
    return same;
}

static void push(uint8_t tag)
{
    uint8_t p[PK] = { 1, 0, 0, 0, 1, 11 };

    p[PK - 1] = tag;
    fk_push(p, (uint32_t)sizeof p);
}

static void fake_run(void)
{
    int k;

    runs++;
    tr("run ");
    open_now = (runs == leave_open_at) ? 1 : 0;
    azh_g.cb_calls = 1;
    azh_g.cb_null = 0;
    for (k = 0; k < per_run; k++) {
        push((uint8_t)(runs * 16 + k));
    }
    if (runs == overflow_at) {
        fk_set(0, 1, 1);
    }
}

static void fake_reset(void) { tr("reset "); }
static size_t fake_size(void) { return state_bytes; }

static bool fake_serialize(void *b, size_t n)
{
    memset(b, 1, n);
    return true;
}

static bool fake_unserialize(const void *b, size_t n)
{
    (void)b;
    (void)n;
    return true;
}

int lazpy_stop(uint32_t *w);
int lazpy_break(int op, uint32_t addr);
int lazpy_step(uint32_t n, uint32_t *w);
int lazpy_regs(uint32_t tid, uint32_t *w);
int lazpy_set_reg(uint32_t tid, uint32_t idx, uint32_t v);
int lazpy_camera_frame(uint32_t cam, const uint8_t *px, uint32_t w, uint32_t h);
int lazpy_nfc_place(const uint8_t *tag, uint32_t n);
int lazpy_nfc_remove(void);
int lazpy_nfc_state(uint32_t out[2]);
int lazpy_nfc_read(uint8_t *out, uint32_t n);

/* a breakpoint record of a frame that is not done, once, after the run named by leave_open_at */
int lazpy_stop(uint32_t *w)
{
    memset(w, 0, 9u * sizeof *w);
    if (open_now == 0) {
        return 0;
    }
    open_now = 0;
    w[0] = 8u;
    w[4] = 0x100000u;
    w[5] = 1u;
    return 1;
}

int lazpy_break(int op, uint32_t addr) { (void)op; (void)addr; return 0; }
int lazpy_step(uint32_t n, uint32_t *w) { (void)n; (void)w; return -2; }
int lazpy_regs(uint32_t tid, uint32_t *w) { (void)tid; (void)w; return 0; }
int lazpy_set_reg(uint32_t tid, uint32_t idx, uint32_t v) { (void)tid; (void)idx; (void)v; return 0; }

int lazpy_camera_frame(uint32_t cam, const uint8_t *px, uint32_t w, uint32_t h)
{
    char t[48];

    (void)snprintf(t, sizeof t, "C%u:%ux%u:%d ", (unsigned)cam, (unsigned)w, (unsigned)h, px != NULL ? px[0] : -1);
    tr(t);
    return 0;
}

int lazpy_nfc_place(const uint8_t *tag, uint32_t n)
{
    (void)tag;
    (void)n;
    tr("P ");
    tag_in = (place_rc == 0) ? 1 : tag_in;
    return place_rc;
}

int lazpy_nfc_remove(void)
{
    tr("X ");
    tag_in = 0;
    return 0;
}

int lazpy_nfc_state(uint32_t out[2])
{
    out[0] = (uint32_t)tag_in;
    out[1] = 0u;
    return 0;
}

int lazpy_nfc_read(uint8_t *out, uint32_t n)
{
    memset(out, 0, n);
    return 0;
}

/* ---- helpers ---- */

static const uint8_t mac[6] = { 0x02, 0, 0, 0, 0, 0x01 };
static uint8_t pic[3 * 6 * 2] = { 42 };
static uint8_t tag_bytes[AZH_NFC_TAG_BYTES];
static azh_result res;
static uint8_t got[4096];

static int run(int32_t frames)
{
    azh_batch b;

    memset(&b, 0, sizeof b);
    b.frames = frames;
    return azh_run(NULL, 0, &b, &res);
}

/* takes the buffer; the byte count, or -1 on an error */
static int32_t take(void)
{
    int32_t len = -1;

    memset(got, 0, sizeof got);
    return azh_net_take(got, (int32_t)sizeof got, &len) == AZH_OK ? len : -1;
}

static int is_rec(int idx, int32_t frame, int tag)
{
    int32_t f;

    memcpy(&f, got + idx * REC, sizeof f);
    return f == frame && got[idx * REC + REC - 1] == tag;
}

static azh_event ev_camera(int32_t frame)
{
    azh_event e;

    memset(&e, 0, sizeof e);
    e.frame = frame;
    e.kind = AZH_EV_CAMERA;
    e.w = 6;
    e.h = 2;
    e.data = pic;
    e.len = (int32_t)sizeof pic;
    return e;
}

static azh_event ev_nfc(int32_t frame, int32_t kind)
{
    azh_event e;

    memset(&e, 0, sizeof e);
    e.frame = frame;
    e.kind = kind;
    if (kind == AZH_EV_NFC_PLACE) {
        e.data = tag_bytes;
        e.len = (int32_t)sizeof tag_bytes;
    }
    return e;
}

/* wireless on, one packet from a finished batch waiting, one camera event in the list, the trace empty */
static void leftovers(void)
{
    azh_event e = ev_camera(1);

    per_run = 1;
    check(azh_net_enable(NULL) == AZH_OK && azh_net_enable(mac) == AZH_OK && run(1) == AZH_OK, "leftovers: a batch with a packet");
    per_run = 0;
    check(azh_events(&e, 1) == AZH_OK, "leftovers: a list");
    trace[0] = '\0';
}

static void check_kept(const char *who)
{
    char t[128];

    (void)snprintf(t, sizeof t, "%s keeps wireless on, the packets and the list", who);
    trace[0] = '\0';
    check(azh__net_on() == 1 && take() == REC, t);
    check(run(1) == AZH_OK && traced("C0:6x2:42 run "), t);
}

/* on: whether wireless is still on, in the host and in the core */
static void check_dropped(const char *who, int on)
{
    char t[128];
    int32_t st[4] = { -1, -1, -1, -1 };

    (void)snprintf(t, sizeof t, "%s drops the packets and the list, wireless %s", who, on != 0 ? "on" : "off");
    trace[0] = '\0';
    check(azh__net_on() == on && azh_net_state(st) == AZH_OK && st[0] == on, t);
    check(take() == 0, t);
    check(run(1) == AZH_OK && traced("run "), t);
}

/* ---- the tests ---- */

static void test_packets(void)
{
    int i;

    per_run = 2;
    check(azh_net_enable(mac) == AZH_OK, "enable");
    check(run(3) == AZH_OK && res.frames_run == 3 && take() == 6 * REC, "three frames, two packets each");
    for (i = 0; i < 6; i++) {
        check(is_rec(i, i / 2 + 1, (i / 2 + 1) * 16 + i % 2), "each packet with its frame, in order");
    }
    check(run(1) == AZH_OK && run(1) == AZH_OK && take() == 2 * REC, "a new batch empties the buffer of the one before");

    runs = 0;
    overflow_at = 2;
    check(run(3) == AZH_E_IO && res.frames_run == 2 && strstr(azh_error(), "in frame 2") != NULL, "an overflow in frame 2 of 3");
    check(take() == 0, "a failed batch leaves no packets");
    overflow_at = 0;

    check(run(2) == AZH_OK && run(0) == AZH_E_ARG, "a batch with packets, then a refused azh_run");
    check(take() == 0, "a refused azh_run leaves no packets of the batch before");
}

static void test_enable_again(void)
{
    per_run = 2;
    check(run(2) == AZH_OK && azh_net_enable(mac) == AZH_OK && azh__net_on() == 1, "enable again while on");
    check(take() == 0, "run, enable again: take gives 0 bytes");
}

/* a stop leaves frame 2 open: its packets come with the batch that finishes it */
static void test_open_frame(void)
{
    runs = 0;
    per_run = 1;
    leave_open_at = 2;
    check(run(5) == AZH_OK && res.frames_run == 1 && res.frame_open == 1, "stopped inside frame 2");
    check(take() == REC && is_rec(0, 1, 16), "only the finished frame's packet");
    check(azh_net_put(got + 4, PK) == AZH_E_ORDER, "a put is refused while the frame is open");
    check(run(1) == AZH_OK && res.frame_open == 0 && take() == 2 * REC && is_rec(0, 1, 32) && is_rec(1, 1, 48),
          "both parts of the frame come as frame 1 of the next batch");
    leave_open_at = 0;
}

static void test_events(void)
{
    azh_event ev[2] = { ev_camera(1), ev_nfc(3, AZH_EV_NFC_PLACE) };

    per_run = 0;
    trace[0] = '\0';
    check(azh_events(ev, 2) == AZH_OK && run(3) == AZH_OK && traced("C0:6x2:42 run run P run "), "events come before their frames");
    check(run(1) == AZH_OK && traced("run "), "a list serves one batch");
    check(azh_events(ev, 2) == AZH_OK && run(2) == AZH_E_ARG && traced(""), "an event past the batch's end");
    check(run(3) == AZH_OK && traced("run run run "), "a refused batch drops the list");
    check(azh_camera(0, pic, 6, 2) == AZH_OK && traced("C0:6x2:42 "), "the direct camera call");
}

/* the second event of frame 2 is refused: what was done before it stays done, as HOST-API.md says */
static void test_event_refused(void)
{
    azh_event ev[2] = { ev_nfc(2, AZH_EV_NFC_REMOVE), ev_nfc(2, AZH_EV_NFC_PLACE) };
    int32_t in[AZH_INPUT_INTS];
    azh_batch b;
    azh_held held, neutral;

    memset(in, 0, sizeof in);
    in[AZH_IN_FRAME] = 2;
    in[1] = 1;
    memset(&b, 0, sizeof b);
    b.frames = 3;
    per_run = 1;
    tag_in = 1;
    place_rc = -3;
    azh__held_neutral(&neutral);
    trace[0] = '\0';
    check(azh_events(ev, 2) == AZH_OK && azh_run(in, 1, &b, &res) == AZH_E_ARG && strncmp(azh_error(), "frame 2: ", 9) == 0,
          "a tag refused at frame 2: the text names the frame");
    check(res.frames_run == 1 && traced("run X P "), "the batch ended before frame 2 ran");
    check(tag_in == 0, "the event before it was applied: the old tag is gone");
    azh__input_get(&held);
    check(memcmp(&held, &neutral, sizeof held) != 0, "frame 2's button is held");
    check(take() == 0, "the packets of frame 1 are lost");
    place_rc = 0;
}

static void test_reset(void)
{
    leftovers();
    azh_g.core.reset = NULL;
    check(azh_reset() == AZH_E_ORDER, "a refused reset");
    check_kept("a refused reset");
    azh_g.core.reset = fake_reset;
    leftovers();
    check(azh_reset() == AZH_OK && traced("reset "), "a reset");
    check_dropped("a reset", 0);
    check(azh_net_enable(mac) == AZH_OK, "on again after a reset");
}

/* the raw route: refused, drain timed out, loaded; the core's own outbox does not cross the load either */
static void test_raw_load(void)
{
    void *st = NULL;
    size_t n = 0u;
    int32_t k = -1;

    check(azh_net_enable(NULL) == AZH_OK && azh_state_mem_save(&st, &n, &k) == AZH_OK && st != NULL, "a raw save");
    if (st == NULL) {
        return;
    }
    leftovers();
    check(azh_state_mem_load(st, 3u) != AZH_OK, "a raw load of a cut buffer");
    check_kept("a refused raw load");
    leftovers();
    state_bytes = 0u;
    check(azh_state_mem_load(st, n) == AZH_E_SAVESTATE, "a raw load whose drain times out");
    state_bytes = 16u;
    check_dropped("a raw load that failed in the drain", 1);
    leftovers();
    push(0x78);                                 /* sent before the load, still in the core */
    check(azh_state_mem_load(st, n) == AZH_OK, "a raw load");
    check_dropped("a raw load", 0);
    check(azh_net_enable(mac) == AZH_OK && run(1) == AZH_OK && take() == 0, "nothing sent before the load comes after it");
    azh_state_mem_free(st);
}

/* the slot route, with a real state on disk under dir */
static void test_slot_load(const char *dir)
{
    char path[AZH_PATH_MAX];
    int32_t k = -1;

    (void)snprintf(path, sizeof path, "%s/state", dir);
    leftovers();
    check(azh_load_state(path) == AZH_E_SAVESTATE, "a slot load of a state that is not there");
    check_kept("a refused slot load");
    check(azh_net_enable(NULL) == AZH_OK && azh_save_state(path, &k) == AZH_OK, "a slot save");
    leftovers();
    state_bytes = 0u;
    check(azh_load_state(path) == AZH_E_SAVESTATE, "a slot load whose drain times out");
    state_bytes = 16u;
    check_dropped("a slot load that failed in the drain", 1);
    leftovers();
    push(0x79);
    check(azh_load_state(path) == AZH_OK, "a slot load");
    check_dropped("a slot load", 0);
    check(azh_net_enable(mac) == AZH_OK && run(1) == AZH_OK && take() == 0, "nothing sent before the slot load comes after it");
}

/* ---- setup ---- */

static int bind_all(void)
{
    void *core = dlopen("build/netcore-all" FAKE_EXT, RTLD_NOW | RTLD_LOCAL);
    void *me = dlopen(NULL, RTLD_NOW);
    void *a;
    void *b;

    if (core == NULL || me == NULL) {
        printf("FAIL cannot open build/netcore-all" FAKE_EXT ": %s\n", dlerror());
        return 0;
    }
    a = dlsym(core, "fake_net_push");
    b = dlsym(core, "fake_net_set");
    if (a == NULL || b == NULL) {
        printf("FAIL the fake core lacks its levers\n");
        return 0;
    }
    memcpy(&fk_push, &a, sizeof a);
    memcpy(&fk_set, &b, sizeof b);
    return azh__net_bind(core) == 1 && azh__dbg_bind(me) == 1 && azh__guest_bind(me) == 1;
}

/* dir becomes the copy's folder, with an empty SD card in it; 0 when that fails */
static int make_dirs(char *dir)
{
    char p[AZH_PATH_MAX];

    if (mkdtemp(dir) == NULL) {
        return 0;
    }
    (void)snprintf(azh_g.sysdir, sizeof azh_g.sysdir, "%s", dir);
    (void)snprintf(p, sizeof p, "%s/Azahar", dir);
    if (mkdir(p, 0755) != 0) {
        return 0;
    }
    (void)snprintf(p, sizeof p, "%s/Azahar/sdmc", dir);
    return mkdir(p, 0755) == 0;
}

/* only the names this test made: rmdir leaves a folder that holds anything else */
static void remove_dirs(const char *dir)
{
    static const char *const files[] = { "state", "state.meta" };
    static const char *const dirs[] = { "state.sd", "Azahar/sdmc", "Azahar" };
    char p[AZH_PATH_MAX];
    size_t i;

    for (i = 0; i < sizeof files / sizeof files[0]; i++) {
        (void)snprintf(p, sizeof p, "%s/%s", dir, files[i]);
        (void)unlink(p);
    }
    for (i = 0; i < sizeof dirs / sizeof dirs[0]; i++) {
        (void)snprintf(p, sizeof p, "%s/%s", dir, dirs[i]);
        (void)rmdir(p);
    }
    check(rmdir(dir) == 0, "the temp folder is empty at the end");
}

/* the core's sentence for an encrypted file is replaced where it arrives: at a boot, a reset and the first frame */
static void test_boot_message(void)
{
    static const char raw[] = "This ROM is encrypted and must be decrypted before use with Azahar.";
    static const char ours[] = "game.3ds is encrypted. libazahar runs unencrypted homebrew only.";
    struct retro_message m = { raw, 60 };
    int i;

    azh__state_note_app("/no/such/game.3ds");
    for (i = 0; i < 4; i++) {                   /* a boot, a reset, the first frame, a running app */
        azh_g.phase = i == 0 ? AZH_PH_OPEN : AZH_PH_BOOTED;
        azh_g.in_reset = i == 1;
        azh_g.first_run_done = i != 2;
        azh_g.last_msg[0] = '\0';
        check(azh_env(RETRO_ENVIRONMENT_SET_MESSAGE, &m) && strcmp(azh_g.last_msg, i < 3 ? ours : raw) == 0,
              i < 3 ? "a load's message is ours" : "a running app's message is kept");
    }
    azh_g.in_reset = 0;
    azh_g.boot_failed = 0;
    azh_g.last_msg[0] = '\0';
}

int main(int argc, char **argv)
{
    char dir[FAKE_TMP_CAP];

    fake_tmp(dir, sizeof dir, "laz-netrun-XXXXXX");
    if (argc < 1 || bind_all() == 0 || make_dirs(dir) == 0) {
        printf("test-netrun: the setup failed\n");
        return 1;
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
    test_packets();
    test_enable_again();
    test_open_frame();
    test_events();
    test_event_refused();
    test_reset();
    test_raw_load();
    test_slot_load(dir);
    test_boot_message();
    remove_dirs(dir);
    printf("test-netrun: %d checks, %d failed\n", checks, failed);
    return failed == 0 ? 0 : 1;
}
