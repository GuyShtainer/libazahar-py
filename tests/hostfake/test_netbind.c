/* test_netbind.c: host/net.c (and host/state.c's save refusal) against fake cores (laz-1620, lane W3): the binding of the four
 * exports (none 0, three of four -1, all four 1), the order of checks of the four calls, the frozen texts, enable refused by the
 * core, off with a frame open, a bad third packet handing over none, the batch buffer (a frame's packets, take, too small, the
 * overflow texts, 8 MiB full), and both saves refused while wireless is on and not after it is off. The fake cores are
 * build/netcore-{all,three,none}.{dylib,dll,so} (tests/hostfake/fakecore_net.c). The rest of the host is stubbed. Packets are made-up
 * bytes. Built by `make test-host` as build/test-netbind. */
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "azh_internal.h"
#include "azh_pure.h"
#include "controls.h"
#include "fake_compat.h"

azh_state azh_g;

static int failed, checks;
static char last_err[256];
static int midframe;
static int size_calls;
static int64_t frames, vblanks;

static void check(int ok, const char *what)
{
    checks++;
    if (ok == 0) {
        printf("FAIL %s (last error: %s)\n", what, last_err);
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

int azh__dbg_midframe(void) { return midframe; }
int azh__dbg_stopped(void) { return 0; }
int azh__controls_drain(int *core_rc) { (void)core_rc; return 0; }    /* ABI 12: a core with no lazpy_drain */
void azh__events_drop(void) {}
void azh__pic_cut(void) {}                         /* ABI 20: a load cuts the picture count */
int64_t azh__vblanks_total(void) { return vblanks; }
void azh__counters_get(int64_t *f, int64_t *v) { *f = frames; *v = vblanks; }
void azh__counters_set(int64_t f, int64_t v) { frames = f; vblanks = v; }
int azh__clear_tree(const char *dir) { (void)dir; return AZH_E_IO; }
int azh__copy_tree(const char *src, const char *dst) { (void)src; (void)dst; return AZH_E_IO; }
int azh__run_one_frame(int64_t *run_ns) { (void)run_ns; return AZH_E_IO; }
int azh__sd_root(char *buf, size_t cap) { (void)buf; (void)cap; return AZH_E_IO; }

static size_t fake_size(void)
{
    size_calls++;
    vblanks += 2;
    return 16u;
}

static bool fake_serialize(void *buf, size_t len)
{
    memset(buf, 0x5a, len);
    return true;
}

static bool fake_unserialize(const void *buf, size_t len)
{
    (void)buf;
    (void)len;
    return true;
}

static int is_text(const char *want)
{
    return strcmp(last_err, want) == 0;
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

/* the fake core's levers, found by name in the all-four core */
static void (*fk_push)(const uint8_t *, uint32_t);
static void (*fk_set)(int, int, int);
static int (*fk_on)(void);
static int (*fk_puts)(void);
static int (*fk_mac0)(void);
static void (*fk_not_running)(int);
static void (*fk_say_count)(uint32_t);

static void *fn(void *core, const char *name)
{
    void *p = dlsym(core, name);

    if (p == NULL) {
        printf("FAIL the fake core lacks %s\n", name);
        failed++;
    }
    return p;
}

static void find_levers(void *core)
{
    void *a = fn(core, "fake_net_push");
    void *b = fn(core, "fake_net_set");
    void *c = fn(core, "fake_net_on");
    void *d = fn(core, "fake_net_puts");
    void *e = fn(core, "fake_net_mac0");
    void *f = fn(core, "fake_net_not_running");
    void *g = fn(core, "fake_net_say_count");

    memcpy(&fk_push, &a, sizeof a);
    memcpy(&fk_set, &b, sizeof b);
    memcpy(&fk_on, &c, sizeof c);
    memcpy(&fk_puts, &d, sizeof d);
    memcpy(&fk_mac0, &e, sizeof e);
    memcpy(&fk_not_running, &f, sizeof f);
    memcpy(&fk_say_count, &g, sizeof g);
}

/* one made-up packet: size data bytes, channel ch; returns its length */
static int32_t mk(uint8_t *out, uint32_t size, uint8_t ch, uint8_t fill)
{
    memset(out, 0, (size_t)AZH_NET_HDR + size);
    out[0] = (uint8_t)(size & 0xffu);
    out[1] = (uint8_t)((size >> 8) & 0xffu);
    out[4] = 1u;
    out[5] = ch;
    out[6] = 0xa1u;
    out[12] = 0xb2u;
    memset(out + AZH_NET_HDR, fill, size);
    return (int32_t)(AZH_NET_HDR + size);
}

static const uint8_t mac[6] = { 0x11, 0x22, 0x33, 0x44, 0x55, 0x66 };

static void test_bind(void *all, void *three, void *none)
{
    check(azh__net_bind(none) == 0, "no exports bind to 0");
    check(azh__net_bind(three) == -1, "3 of 4 exports bind to -1");
    check(azh__net_bind(all) == 1, "all 4 exports bind to 1");
}

static void test_order(void *all, void *none)
{
    static uint8_t pk[4096];
    uint8_t take[64];
    int32_t len = 77;
    int32_t st[4];
    int32_t n = mk(pk, 4u, 1u, 1u);

    azh_g.phase = AZH_PH_NONE;
    check(azh__net_bind(none) == 0, "bind none");
    midframe = 1;
    check(azh_net_enable(mac) == AZH_E_ORDER && strstr(last_err, "azh_boot") != NULL, "before the boot: order, even with no exports");
    check(azh_net_take(take, 64, &len) == AZH_E_ORDER && azh_net_state(st) == AZH_E_ORDER && azh_net_put(pk, n) == AZH_E_ORDER,
          "take, state and put before the boot: order");
    azh_g.phase = AZH_PH_BOOTED;
    check(azh_net_enable(mac) == AZH_E_NEEDS_LAZPY_CORE && is_text("local wireless needs core lazpy.5"),
          "no exports and a frame open: the exports come first");
    check(azh_net_put(pk, n) == AZH_E_NEEDS_LAZPY_CORE && azh_net_take(take, 64, &len) == AZH_E_NEEDS_LAZPY_CORE &&
              azh_net_state(st) == AZH_E_NEEDS_LAZPY_CORE && azh_net_enable(NULL) == AZH_E_NEEDS_LAZPY_CORE,
          "put, take, state and enable(NULL) need the core");

    check(azh__net_bind(all) == 1, "bind all");
    check(azh_net_enable(mac) == AZH_E_ORDER && is_text("a frame is open: run on first"), "enable with a frame open");
    check(azh__net_on() == 0 && fk_on() == 0, "and it is not on");
    check(azh_net_put(pk, n) == AZH_E_ORDER && is_text("a frame is open: run on first"), "put with a frame open (off): the open frame comes first");
    check(azh_net_take(take, 64, &len) == AZH_OK && len == 0, "take with a frame open: allowed, 0 bytes when off");
    check(azh_net_state(st) == AZH_OK && st[2] == 3 && st[3] == 7, "state with a frame open: allowed");
    check(azh_net_enable(NULL) == AZH_OK, "enable(NULL) with a frame open: allowed");
    midframe = 0;

    check(azh_net_put(pk, n) == AZH_E_ORDER && is_text("wireless is off"), "put while off: wireless is off");
    check(azh_net_enable(mac) == AZH_OK && azh__net_on() == 1 && fk_on() == 1 && fk_mac0() == 0x11, "enable: on, and the core has the address");
    check(azh_net_put(NULL, 5) == AZH_E_ARG && azh_net_put(pk, -1) == AZH_E_ARG, "put: NULL with bytes and a negative length");
    check(azh_net_take(NULL, 0, NULL) == AZH_E_ARG && azh_net_take(NULL, 5, &len) == AZH_E_ARG && azh_net_take(take, -1, &len) == AZH_E_ARG,
          "take: NULL len, NULL buf with cap, negative cap");
    check(azh_net_state(NULL) == AZH_E_ARG, "state NULL");
    midframe = 1;
    check(azh_net_take(take, 64, &len) == AZH_OK && azh_net_state(st) == AZH_OK && azh_net_enable(NULL) == AZH_OK,
          "take, state and off with a frame open while on");
    midframe = 0;
    check(azh__net_on() == 0 && fk_on() == 0, "off is off");
}

static void test_core_refusals(void)
{
    check(azh_net_enable(NULL) == AZH_OK, "start off");
    fk_set(1, 0, 1);
    check(azh_net_enable(mac) == AZH_E_ORDER &&
              is_text("the app already has local wireless open: join before the app opens it"),
          "enable refused with -2");
    check(azh__net_on() == 0, "and it stays off");
    fk_set(0, 0, 1);
    fk_not_running(1);
    check(azh_net_enable(mac) == AZH_E_ORDER && azh__net_on() == 0 && fk_on() == 0, "enable refused with -1: order, and off");
    fk_not_running(0);
}

static void test_put(void)
{
    static uint8_t buf[3 * 64];
    int32_t at = 0;
    int base;

    check(azh_net_enable(mac) == AZH_OK, "enable");
    base = fk_puts();
    at += mk(buf + at, 8u, 1u, 1u);
    at += mk(buf + at, 0u, 2u, 2u);
    mk(buf + at, 8u, 3u, 3u);
    buf[at + 4] = 9u;                           /* the third packet has type 9 */
    check(azh_net_put(buf, at + AZH_NET_HDR + 8) == AZH_E_ARG && strstr(last_err, "azh_net_put: packet 2: type is over 5") != NULL,
          "a bad third packet is refused naming index 2");
    check(fk_puts() == base, "and none of the three reached the core");
    check(azh_net_put(buf, at) == AZH_OK && fk_puts() == base + 2, "the two good ones: two core calls");
    check(azh_net_put(buf, 0) == AZH_OK && fk_puts() == base + 2, "an empty buffer is fine");
    fk_set(0, 0, 0);
    check(azh_net_put(buf, at) == AZH_OK, "core 1 (nobody listening): still OK");
    fk_set(0, 0, 1);
    mk(buf, 8u, 0xeeu, 1u);                     /* channel 0xee: the fake core answers -3 */
    check(azh_net_put(buf, AZH_NET_HDR + 8) == AZH_E_CORE && strstr(last_err, "the core refused packet 0 (code -3)") != NULL,
          "core -3 is AZH_E_CORE");
}

static void push_n(int count, uint32_t size)
{
    static uint8_t p[AZH_NET_HDR + AZH_NET_MAX_DATA];
    int i;
    int32_t n = mk(p, size, 4u, 0x77u);

    for (i = 0; i < count; i++) {
        fk_push(p, (uint32_t)n);
    }
}

/* the core's byte count: the buffer's size is the last good one, one more is refused with nothing parsed */
static void test_count(void)
{
    const uint32_t cap = (uint32_t)AZH_NET_FRAME_BYTES + (uint32_t)AZH_NET_HDR + (uint32_t)AZH_NET_MAX_DATA;
    uint8_t got[64];
    char want[128];
    int32_t len = -1;

    azh__net_batch_begin();
    push_n(1, 10u);
    fk_say_count(cap + 1u);
    (void)snprintf(want, sizeof want, "wireless: the core reported %u bytes in frame 4, the buffer holds %u",
                   (unsigned)(cap + 1u), (unsigned)cap);
    check(azh__net_after_frame(4) == AZH_E_CORE && is_text(want), "a count one above the buffer is AZH_E_CORE");
    check(azh_net_take(got, (int32_t)sizeof got, &len) == AZH_OK && len == 0, "and nothing of it was parsed");
}

static void test_batch(void)
{
    static uint8_t got[16 * 1024];
    int32_t len = -1;
    int32_t one = 4 + AZH_NET_HDR + 10;
    int32_t frame_bytes;
    int32_t i;
    int32_t held = 0;
    int32_t per;

    check(azh_net_enable(NULL) == AZH_OK && azh_net_enable(mac) == AZH_OK, "off and on again");
    azh__net_batch_begin();
    push_n(2, 10u);
    check(azh__net_after_frame(3) == AZH_OK, "a frame with two packets");
    push_n(1, 10u);
    check(azh__net_after_frame(4) == AZH_OK && azh__net_after_frame(5) == AZH_OK, "a frame with one, a frame with none");
    check(azh_net_take(got, 3 * one - 1, &len) == AZH_E_ARG && len == 3 * one, "cap one byte too small: AZH_E_ARG and len is what is needed");
    check(azh_net_take(got, 3 * one, &len) == AZH_OK && len == 3 * one, "then exactly enough: nothing was lost");
    check(got[0] == 3 && got[1] == 0 && got[one] == 3 && got[2 * one] == 4 && got[3] == 0, "frames 3, 3 and 4, little-endian");
    check(got[4] == 10 && got[8] == 1 && got[9] == 4, "the packet follows its frame unchanged");
    check(azh_net_take(got, 100, &len) == AZH_OK && len == 0, "a second take: 0");
    push_n(1, 10u);
    check(azh__net_after_frame(1) == AZH_OK, "one more");
    azh__net_batch_begin();
    check(azh_net_take(got, 100, &len) == AZH_OK && len == 0, "a batch start empties the buffer");

    fk_set(0, 1, 1);
    check(azh__net_after_frame(7) == AZH_E_IO && is_text("wireless: sent more than 512 packets or 1 MiB in frame 7"),
          "core -4: the text names frame 7");

    test_count();

    /* 8 MiB: 250 packets of 4096 bytes a frame, each 4 + 20 + 4096 in the buffer */
    frame_bytes = 250 * (4 + AZH_NET_HDR + AZH_NET_MAX_DATA);
    per = AZH_NET_BATCH_BYTES / frame_bytes;
    azh__net_batch_begin();
    for (i = 1; i <= per; i++) {
        push_n(250, (uint32_t)AZH_NET_MAX_DATA);
        if (azh__net_after_frame(i) != AZH_OK) {
            check(0, "the first frames fit");
            return;
        }
        held += frame_bytes;
    }
    push_n(250, (uint32_t)AZH_NET_MAX_DATA);
    check(azh__net_after_frame(per + 1) == AZH_E_IO, "the frame that does not fit is refused");
    {
        char want[96];

        (void)snprintf(want, sizeof want, "wireless: more than 8 MiB in one batch by frame %d", (int)(per + 1));
        check(is_text(want), "the text names the frame");
    }
    {
        static uint8_t *big;

        big = (uint8_t *)malloc((size_t)AZH_NET_BATCH_BYTES);
        check(big != NULL && azh_net_take(big, AZH_NET_BATCH_BYTES, &len) == AZH_OK && len == held,
              "what fitted before is still there, nothing of the refused frame");
        free(big);
    }
    check(azh_net_enable(NULL) == AZH_OK && azh__net_after_frame(1) == AZH_OK, "off: a frame after it does nothing");
    check(azh_net_take(got, 100, &len) == AZH_OK && len == 0, "and take gives 0");
}

static void test_saves(void)
{
    char app[FAKE_TMP_CAP];
    char path[FAKE_TMP_CAP];
    int fd;
    int32_t k = -1;
    int32_t len = -1;
    void *buf = NULL;
    size_t blen = 0;
    uint8_t take[8];

    fake_tmp(app, sizeof app, "laz-netbind-XXXXXX");
    fake_tmp(path, sizeof path, "laz-netbind-state-XXXXXX");
    fd = mkstemp(app);
    if (fd < 0 || write(fd, "app", 3) != 3) {
        printf("FAIL cannot make a temp app file\n");
        failed++;
        return;
    }
    close(fd);
    fd = mkstemp(path);
    close(fd);
    (void)unlink(path);                         /* a name nobody has */
    azh_g.phase = AZH_PH_BOOTED;
    azh_g.core.serialize_size = fake_size;
    azh_g.core.serialize = fake_serialize;
    azh_g.core.unserialize = fake_unserialize;
    azh__state_note_app(app);

    check(azh_net_enable(mac) == AZH_OK, "on");
    check(azh__state_save(path, &k) == AZH_E_ORDER && is_text(AZH_NET_SAVE_MSG), "the file save is refused while on");
    check(access(path, F_OK) != 0, "no file was left");
    check(azh__state_mem_save(&buf, &blen, &k) == AZH_E_ORDER && is_text(AZH_NET_SAVE_MSG) && buf == NULL, "the memory save is refused while on");
    check(size_calls == 0, "nothing was drained or written before the refusal");
    check(azh_net_enable(NULL) == AZH_OK, "off");
    last_err[0] = '\0';
    check(azh__state_save(path, &k) != AZH_OK && strstr(last_err, "wireless") == NULL, "after off the file save gets past the wireless check");
    check(azh__state_mem_save(&buf, &blen, &k) == AZH_OK && buf != NULL, "after off the memory save works");

    /* a load switches wireless off, in the core too, and empties the batch buffer */
    check(azh_net_enable(mac) == AZH_OK, "on again");
    push_n(1, 10u);
    check(azh__net_after_frame(2) == AZH_OK, "a packet is waiting");
    check(azh__state_mem_load(buf, blen) == AZH_OK && azh__net_on() == 0 && fk_on() == 0,
          "a load switches wireless off, in the core too");
    check(azh_net_take(take, 8, &len) == AZH_OK && len == 0, "and empties the buffer");
    check(azh_net_enable(mac) == AZH_OK && azh__net_on() == 1, "on again after the load");
    azh__state_mem_free(buf);
    check(azh_net_enable(NULL) == AZH_OK, "off at the end");
    (void)unlink(app);
}

int main(void)
{
    void *all = open_core("build/netcore-all" FAKE_EXT);
    void *three = open_core("build/netcore-three" FAKE_EXT);
    void *none = open_core("build/netcore-none" FAKE_EXT);

    if (all == NULL || three == NULL || none == NULL) {
        return 1;
    }
    find_levers(all);
    if (fk_push == NULL || fk_set == NULL || fk_on == NULL || fk_puts == NULL || fk_mac0 == NULL || fk_not_running == NULL ||
        fk_say_count == NULL) {
        return 1;
    }
    test_bind(all, three, none);
    test_order(all, none);
    test_core_refusals();
    test_put();
    test_batch();
    test_saves();
    printf("test-netbind: %d checks, %d failed\n", checks, failed);
    return failed == 0 ? 0 : 1;
}
