/* test_guestbind.c: host/guestdev.c against fake cores (laz-1600, lane H): the binding of the five exports (none 0, three
 * of five -1, all five 1), the order of checks of the five device calls and azh_events, the frozen texts, and the event
 * list's life (used once, dropped after an error, "frame N:" text, an event at frame 1 with a frame open refused and one at
 * frame 2 accepted). The fake cores are build/fakecore-{all,three,none}.{dylib,dll,so} (tests/hostfake/fakecore_guest.c). The rest of
 * the host is stubbed. Built by `make test-host` as build/test-guestbind. */
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "azh_internal.h"
#include "azh_pure.h"
#include "fake_compat.h"

azh_state azh_g;

static int failed, checks;
static char last_err[256];
static int midframe;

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

int azh__dbg_midframe(void)
{
    return midframe;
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

static int is_text(const char *want)
{
    return strcmp(last_err, want) == 0;
}

static azh_event ev(int32_t frame, int32_t kind, const uint8_t *data, int32_t len)
{
    azh_event e;

    memset(&e, 0, sizeof e);
    e.frame = frame;
    e.kind = kind;
    e.data = data;
    e.len = len;
    return e;
}

static void test_bind(void *all, void *three, void *none)
{
    check(azh__guest_bind(none) == 0, "no exports bind to 0");
    check(azh__guest_bind(three) == -1, "3 of 5 exports bind to -1");
    check(azh__guest_bind(all) == 1, "all 5 exports bind to 1");
}

static void test_order(void *all, void *none)
{
    static uint8_t rgb[4 * 4 * 3];
    static uint8_t tag[540];
    uint8_t back[540];
    int32_t st[2] = { 0, 0 };
    azh_event e = ev(1, AZH_EV_NFC_REMOVE, NULL, 0);

    tag[0] = 1u;
    tag[539] = 0x5au;
    azh_g.phase = AZH_PH_NONE;
    check(azh__guest_bind(none) == 0, "bind none");
    midframe = 1;
    check(azh_camera(0, rgb, 4, 4) == AZH_E_ORDER && strstr(last_err, "azh_boot") != NULL, "before boot: order, even with no exports");
    check(azh_events(&e, 1) == AZH_E_ORDER, "azh_events before boot: order");
    azh_g.phase = AZH_PH_BOOTED;
    check(azh_camera(0, rgb, 4, 4) == AZH_E_NEEDS_LAZPY_CORE && is_text("camera / nfc needs core lazpy.5"),
          "no exports and a frame open: the exports come first");
    check(azh_nfc_place(tag, 540) == AZH_E_NEEDS_LAZPY_CORE, "place: needs the core");
    check(azh_nfc_remove() == AZH_E_NEEDS_LAZPY_CORE, "remove: needs the core");
    check(azh_nfc_state(st) == AZH_E_NEEDS_LAZPY_CORE, "state: needs the core");
    check(azh_nfc_read(back, 540) == AZH_E_NEEDS_LAZPY_CORE, "read: needs the core");
    check(azh_events(&e, 1) == AZH_E_NEEDS_LAZPY_CORE, "azh_events: needs the core");

    check(azh__guest_bind(all) == 1, "bind all");
    check(azh_camera(9, rgb, 4, 4) == AZH_E_ORDER && is_text("a frame is open: run on first"),
          "a frame open and a bad camera: the open frame comes first");
    check(azh_nfc_place(tag, 540) == AZH_E_ORDER && is_text("a frame is open: run on first"), "place with a frame open");
    check(azh_nfc_remove() == AZH_E_ORDER && azh_nfc_state(st) == AZH_E_ORDER && azh_nfc_read(back, 540) == AZH_E_ORDER,
          "remove, state and read with a frame open");
    check(azh_events(&e, 1) == AZH_OK, "azh_events is allowed with a frame open");
    azh__events_drop();
    midframe = 0;

    check(azh_camera(9, rgb, 4, 4) == AZH_E_ARG, "camera 9: argument");
    check(azh_camera(0, rgb, 4, 0) == AZH_E_ARG, "camera h 0: argument");
    check(azh_camera(0, rgb, 4, 4) == AZH_OK, "camera 0 4 x 4");
    check(azh_camera(1, NULL, 77, 77) == AZH_OK, "camera 1 black (w and h ignored)");
    check(azh_nfc_place(NULL, 540) == AZH_E_ARG && azh_nfc_place(tag, 539) == AZH_E_ARG, "place: NULL and 539 refused");
    check(azh_nfc_state(NULL) == AZH_E_ARG && azh_nfc_read(NULL, 540) == AZH_E_ARG && azh_nfc_read(back, 100) == AZH_E_ARG,
          "state NULL, read NULL, read 100 refused");

    /* the core's own codes */
    tag[0] = 0u;
    check(azh_nfc_place(tag, 540) == AZH_E_ARG &&
              is_text("not a plain (unencrypted) tag file; this project has no keys and cannot decrypt one"),
          "core -2: not a plain tag");
    tag[0] = 1u;
    check(azh_nfc_read(back, 540) == AZH_E_ORDER && is_text("no tag on the reader"), "core -5 on read");
    check(azh_nfc_remove() == AZH_E_ORDER && is_text("no tag on the reader"), "core -5 on remove");
    check(azh_nfc_place(tag, 540) == AZH_OK, "place a tag");
    check(azh_nfc_place(tag, 540) == AZH_E_ORDER && is_text("a tag is on the reader: nfc_remove() first"), "core -4 on a second place");
    check(azh_nfc_state(st) == AZH_OK && st[0] == 2 && st[1] == 1, "state: searching, tag on");
    memset(back, 0, sizeof back);
    check(azh_nfc_read(back, 540) == AZH_OK && back[0] == 1u && back[539] == 0x5au, "read gives the tag back");
    check(azh_nfc_remove() == AZH_OK, "remove");
    check(azh_nfc_state(st) == AZH_OK && st[1] == 0, "state: no tag");
}

static void test_events(void *all)
{
    static uint8_t rgb[4 * 4 * 3];
    static uint8_t tag[540];
    azh_event a[3];
    azh_event b[1];
    int32_t st[2];
    int (*pic_set)(int) = NULL;
    int (*pic_w)(int) = NULL;
    void *s1;
    void *s2;

    tag[0] = 1u;
    s1 = dlsym(all, "fake_pic_set");
    s2 = dlsym(all, "fake_pic_w");
    memcpy(&pic_set, &s1, sizeof s1);
    memcpy(&pic_w, &s2, sizeof s2);
    check(pic_set != NULL && pic_w != NULL, "the fake core's readbacks are there");
    check(azh__guest_bind(all) == 1, "bind all");
    azh_g.phase = AZH_PH_BOOTED;
    midframe = 0;

    check(azh_events(NULL, -1) == AZH_E_ARG && azh_events(NULL, AZH_EVENTS_MAX + 1) == AZH_E_ARG &&
              azh_events(NULL, 1) == AZH_E_ARG,
          "azh_events: n -1, 10001 and a NULL list refused");
    check(azh_events(NULL, 0) == AZH_OK, "azh_events: n 0 clears");

    /* applied once, in order, at their frames */
    a[0] = ev(2, AZH_EV_NFC_PLACE, tag, 540);
    a[1] = ev(2, AZH_EV_CAMERA, rgb, 48);
    a[1].cam = 1;
    a[1].w = 4;
    a[1].h = 4;
    a[2] = ev(4, AZH_EV_NFC_REMOVE, NULL, 0);
    check(azh_events(a, 3) == AZH_OK, "a list of three");
    check(azh__events_begin(5) == AZH_OK, "the list fits a batch of 5");
    check(azh__events_at(1) == AZH_OK && azh_nfc_state(st) == AZH_OK && st[1] == 0 && pic_set(1) == 0, "frame 1: nothing yet");
    check(azh__events_at(2) == AZH_OK, "frame 2: place and camera");
    check(azh_nfc_state(st) == AZH_OK && st[1] == 1 && pic_set(1) == 1 && pic_w(1) == 4, "the tag is on and the picture set");
    check(azh__events_at(3) == AZH_OK && azh_nfc_state(st) == AZH_OK && st[1] == 1, "frame 3: nothing");
    check(azh__events_at(4) == AZH_OK && azh_nfc_state(st) == AZH_OK && st[1] == 0, "frame 4: the tag comes off");
    azh__events_drop();

    /* used once: a second batch without a new call does nothing */
    check(azh_events(a, 3) == AZH_OK, "list again");
    check(azh__events_begin(5) == AZH_OK, "begin");
    azh__events_drop();
    check(azh__events_begin(5) == AZH_OK, "begin after a drop: empty");
    check(azh__events_at(2) == AZH_OK && azh_nfc_state(st) == AZH_OK && st[1] == 0, "a dropped list applies nothing");

    /* a second azh_events replaces the first */
    b[0] = ev(1, AZH_EV_CAMERA, NULL, 0);
    b[0].cam = 2;
    check(azh_events(a, 3) == AZH_OK && azh_events(b, 1) == AZH_OK, "two calls");
    check(azh__events_begin(5) == AZH_OK && azh__events_at(5) == AZH_OK, "the second list runs");
    check(azh_nfc_state(st) == AZH_OK && st[1] == 0, "the first list's place never happened");
    azh__events_drop();

    /* the whole list is checked at begin, before anything is applied */
    a[0] = ev(1, AZH_EV_NFC_PLACE, tag, 540);
    a[1] = ev(9, AZH_EV_NFC_REMOVE, NULL, 0);
    check(azh_events(a, 2) == AZH_OK, "list with a frame past the batch");
    check(azh__events_begin(5) == AZH_E_ARG && strstr(last_err, "event 1:") != NULL, "begin refuses it, naming event 1");
    check(azh__events_at(1) == AZH_OK && azh_nfc_state(st) == AZH_OK && st[1] == 0, "and nothing was applied");
    azh__events_drop();

    /* a core error ends the batch with "frame N:" and the list is gone */
    a[0] = ev(2, AZH_EV_NFC_PLACE, tag, 540);
    a[1] = ev(3, AZH_EV_NFC_PLACE, tag, 540);
    check(azh_events(a, 2) == AZH_OK && azh__events_begin(5) == AZH_OK, "two places");
    check(azh__events_at(2) == AZH_OK, "the first place works");
    check(azh__events_at(3) == AZH_E_ORDER && is_text("frame 3: a tag is on the reader: nfc_remove() first"),
          "the second fails with the frame number and the text");
    azh__events_drop();
    check(azh__events_at(3) == AZH_OK, "after the drop nothing runs again");
    check(azh_nfc_remove() == AZH_OK, "clean up the tag");

    /* an open frame: an event at frame 1 is refused, one at frame 2 is accepted */
    midframe = 1;
    a[0] = ev(1, AZH_EV_NFC_PLACE, tag, 540);
    check(azh_events(a, 1) == AZH_OK, "the list is accepted with a frame open");
    check(azh__events_begin(5) == AZH_E_ORDER && is_text("a frame is open: run on first"), "an event at frame 1 is refused");
    a[0] = ev(2, AZH_EV_NFC_PLACE, tag, 540);
    check(azh_events(a, 1) == AZH_OK && azh__events_begin(5) == AZH_OK, "an event at frame 2 is accepted");
    midframe = 0;
    check(azh__events_at(2) == AZH_OK && azh_nfc_state(st) == AZH_OK && st[1] == 1, "and applied");
    azh__events_drop();
    check(azh_nfc_remove() == AZH_OK, "clean up");
}

int main(void)
{
    void *all = open_core("build/fakecore-all" FAKE_EXT);
    void *three = open_core("build/fakecore-three" FAKE_EXT);
    void *none = open_core("build/fakecore-none" FAKE_EXT);

    if (all == NULL || three == NULL || none == NULL) {
        return 1;
    }
    test_bind(all, three, none);
    test_order(all, none);
    test_events(all);
    printf("test-guestbind: %d checks, %d failed\n", checks, failed);
    return failed == 0 ? 0 : 1;
}
