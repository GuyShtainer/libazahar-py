/* test_abi11.c: ABI 11 (laz-1600, lane H): the ABI number and the 40 exports, the struct sizes and offsets, the event
 * list's checks (each rule at its nearest good and bad value), the camera argument check and the core code map. Pure
 * code only; the calls against a fake core are tests/hostfake/test_guestbind.c. */
#include <stddef.h>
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

static int export_count(void)
{
    char line[96];
    FILE *f = fopen("host/libazhost.exports", "r");
    int n = 0;

    if (f == NULL) {
        return -1;
    }
    while (fgets(line, sizeof line, f) != NULL) {
        n += (line[0] == '_');
    }
    (void)fclose(f);
    return n;
}

static void test_surface(void)
{
    static const char *const names[] = { "azh_camera", "azh_nfc_place", "azh_nfc_remove", "azh_nfc_state", "azh_nfc_read",
                                         "azh_events", "azh_net_enable", "azh_net_put", "azh_net_take", "azh_net_state",
                                         "azh_abi_layout", "azh_abi_layout_sized" };
    size_t i;

    check(AZH_ABI_VERSION >= 11, "abi 11");
    check(AZH_MAX_FIELDS == 256, "256 fields");
    check(export_count() == 40, "40 exports, not %d", export_count());
    for (i = 0; i < sizeof names / sizeof names[0]; i++) {
        check(exported(names[i]), "%s is exported", names[i]);
    }
    check(exported("azh_regs") && exported("azh_watch") && exported("azh_open"), "the older exports stay");
    check(offsetof(azh_result, frame_open) == 364, "frame_open at 364, not %d", (int)offsetof(azh_result, frame_open));
    check(sizeof(azh_result) == 368, "size_result 368, not %d", (int)sizeof(azh_result));
    check(sizeof(azh_batch) == 3620, "size_batch 3620, not %d", (int)sizeof(azh_batch));
    check(sizeof(azh_event) == 32, "event is 32 bytes, not %d", (int)sizeof(azh_event));
    check(offsetof(azh_event, data) == 24, "event data at 24");
}

static azh_event cam_ev(int32_t frame, int32_t cam, int32_t w, int32_t h, const uint8_t *data)
{
    azh_event e;

    memset(&e, 0, sizeof e);
    e.frame = frame;
    e.kind = AZH_EV_CAMERA;
    e.cam = cam;
    e.w = w;
    e.h = h;
    e.len = data != NULL ? w * h * 3 : 0;
    e.data = data;
    return e;
}

static azh_event place_ev(int32_t frame, const uint8_t *data, int32_t len)
{
    azh_event e;

    memset(&e, 0, sizeof e);
    e.frame = frame;
    e.kind = AZH_EV_NFC_PLACE;
    e.len = len;
    e.data = data;
    return e;
}

static azh_event remove_ev(int32_t frame)
{
    azh_event e;

    memset(&e, 0, sizeof e);
    e.frame = frame;
    e.kind = AZH_EV_NFC_REMOVE;
    return e;
}

static int chk(const azh_event *ev, int32_t n, int32_t frames, char *err, size_t cap)
{
    err[0] = '\0';
    return azh__events_check(ev, n, frames, err, cap);
}

static void test_list(void)
{
    static uint8_t px[2048 * 2048 * 3];
    static uint8_t tag[540];
    static azh_event big[AZH_EVENTS_MAX + 1];
    azh_event ev[8];
    char err[200];
    int32_t i;

    /* n and NULL */
    check(chk(NULL, 0, 10, err, sizeof err) == 0, "n 0 with a NULL list is fine");
    check(chk(NULL, -1, 10, err, sizeof err) == AZH_E_ARG, "n -1 refused");
    check(chk(NULL, 1, 10, err, sizeof err) == AZH_E_ARG, "n 1 with NULL refused");
    for (i = 0; i <= AZH_EVENTS_MAX; i++) {
        big[i] = remove_ev(1);
    }
    check(chk(big, AZH_EVENTS_MAX, 1, err, sizeof err) == 0, "10000 events are fine");
    check(chk(big, AZH_EVENTS_MAX + 1, 1, err, sizeof err) == AZH_E_ARG, "10001 events refused");

    /* frame range and order */
    ev[0] = remove_ev(1);
    check(chk(ev, 1, 5, err, sizeof err) == 0, "frame 1 of 5 is fine");
    ev[0] = remove_ev(5);
    check(chk(ev, 1, 5, err, sizeof err) == 0, "frame 5 of 5 is fine");
    ev[0] = remove_ev(6);
    check(chk(ev, 1, 5, err, sizeof err) == AZH_E_ARG, "frame 6 of 5 refused");
    check(strncmp(err, "event 0:", 8) == 0, "the text names the index: %s", err);
    ev[0] = remove_ev(0);
    check(chk(ev, 1, 5, err, sizeof err) == AZH_E_ARG, "frame 0 refused");
    ev[0] = remove_ev(3);
    ev[1] = remove_ev(3);
    check(chk(ev, 2, 5, err, sizeof err) == 0, "two events on one frame are fine");
    ev[1] = remove_ev(2);
    check(chk(ev, 2, 5, err, sizeof err) == AZH_E_ARG, "frames falling refused");
    check(strncmp(err, "event 1:", 8) == 0, "the first bad event is index 1: %s", err);

    /* kinds and fields */
    ev[0] = remove_ev(1);
    ev[0].kind = 0;
    check(chk(ev, 1, 5, err, sizeof err) == AZH_E_ARG, "kind 0 refused");
    ev[0].kind = 4;
    check(chk(ev, 1, 5, err, sizeof err) == AZH_E_ARG, "kind 4 refused");
    ev[0] = remove_ev(1);
    ev[0].data = tag;
    check(chk(ev, 1, 5, err, sizeof err) == AZH_E_ARG, "remove with data refused");
    ev[0] = place_ev(1, tag, 540);
    check(chk(ev, 1, 5, err, sizeof err) == 0, "place with 540 bytes is fine");
    ev[0] = place_ev(1, tag, 539);
    check(chk(ev, 1, 5, err, sizeof err) == AZH_E_ARG, "place with 539 refused");
    ev[0] = place_ev(1, tag, 541);
    check(chk(ev, 1, 5, err, sizeof err) == AZH_E_ARG, "place with 541 refused");
    ev[0] = place_ev(1, NULL, 540);
    check(chk(ev, 1, 5, err, sizeof err) == AZH_E_ARG, "place with no data refused");

    ev[0] = cam_ev(1, 2, 2048, 2048, px);
    check(chk(ev, 1, 5, err, sizeof err) == 0, "camera 2, 2048 x 2048 is fine");
    ev[0] = cam_ev(1, 3, 4, 4, px);
    check(chk(ev, 1, 5, err, sizeof err) == AZH_E_ARG, "camera 3 refused");
    ev[0] = cam_ev(1, -1, 4, 4, px);
    check(chk(ev, 1, 5, err, sizeof err) == AZH_E_ARG, "camera -1 refused");
    ev[0] = cam_ev(1, 0, 2049, 4, px);
    check(chk(ev, 1, 5, err, sizeof err) == AZH_E_ARG, "width 2049 refused");
    ev[0] = cam_ev(1, 0, 4, 2049, px);
    check(chk(ev, 1, 5, err, sizeof err) == AZH_E_ARG, "height 2049 refused");
    ev[0] = cam_ev(1, 0, 0, 4, px);
    check(chk(ev, 1, 5, err, sizeof err) == AZH_E_ARG, "width 0 refused");
    ev[0] = cam_ev(1, 0, 4, 4, px);
    check(chk(ev, 1, 5, err, sizeof err) == 0, "camera 4 x 4 with len 48 is fine");
    ev[0].len = 47;
    check(chk(ev, 1, 5, err, sizeof err) == AZH_E_ARG, "len one short refused");
    ev[0].len = 49;
    check(chk(ev, 1, 5, err, sizeof err) == AZH_E_ARG, "len one long refused");
    ev[0] = cam_ev(1, 1, 0, 0, NULL);
    check(chk(ev, 1, 5, err, sizeof err) == 0, "camera with NULL data (black) is fine");
    ev[0] = cam_ev(1, 3, 0, 0, NULL);
    check(chk(ev, 1, 5, err, sizeof err) == AZH_E_ARG, "black on camera 3 refused");

    /* the 64 MiB limit: 5 pictures of 2048 x 2048 are 62914560 bytes, a sixth passes 64 MiB */
    for (i = 0; i < 5; i++) {
        ev[i] = cam_ev(1, 0, 2048, 2048, px);
    }
    check(chk(ev, 5, 5, err, sizeof err) == 0, "five full pictures (60 MiB) are fine");
    ev[5] = cam_ev(1, 0, 2048, 2048, px);
    check(chk(ev, 6, 5, err, sizeof err) == AZH_E_ARG, "a sixth full picture (72 MiB) is refused");
    check(strncmp(err, "event 5:", 8) == 0, "the event that crosses the limit is named: %s", err);
    ev[5] = cam_ev(1, 0, 1024, 1024, px);
    ev[6] = place_ev(1, tag, 540);
    check(chk(ev, 7, 5, err, sizeof err) == 0, "five full, one 1024 x 1024 picture and a tag (63 MiB) is fine");
    check(azh__events_bytes_ok((uint64_t)AZH_EVENTS_MAX_BYTES) == 1, "64 MiB exactly is fine");
    check(azh__events_bytes_ok((uint64_t)AZH_EVENTS_MAX_BYTES + 1u) == 0, "64 MiB and one byte is refused");
    check(azh__events_bytes_ok(0u) == 1, "0 bytes is fine");
}

static void test_args_and_codes(void)
{
    char err[128];
    const char *text;

    check(azh__camera_args(0, 1, 1, 1, err, sizeof err) == 0, "camera 0, 1 x 1");
    check(azh__camera_args(2, 1, 2048, 2048, err, sizeof err) == 0, "camera 2, 2048 x 2048");
    check(azh__camera_args(3, 1, 1, 1, err, sizeof err) == AZH_E_ARG, "camera 3");
    check(azh__camera_args(0, 1, 2049, 1, err, sizeof err) == AZH_E_ARG, "w 2049");
    check(azh__camera_args(0, 1, 1, 0, err, sizeof err) == AZH_E_ARG, "h 0");
    check(azh__camera_args(1, 0, 0, 0, err, sizeof err) == 0, "black ignores w and h");
    check(azh__camera_args(-1, 0, 0, 0, err, sizeof err) == AZH_E_ARG, "black on camera -1");

    check(azh__guest_code(0, &text) == 0 && text == NULL, "code 0 is ok");
    check(azh__guest_code(-1, &text) == AZH_E_ORDER && text != NULL, "-1 is AZH_E_ORDER");
    check(azh__guest_code(-2, &text) == AZH_E_ARG &&
              strcmp(text, "not a plain (unencrypted) tag file; this project has no keys and cannot decrypt one") == 0,
          "-2 is AZH_E_ARG with the tag text");
    check(azh__guest_code(-3, &text) == AZH_E_ARG && text != NULL, "-3 is AZH_E_ARG");
    check(azh__guest_code(-4, &text) == AZH_E_ORDER && strcmp(text, "a tag is on the reader: nfc_remove() first") == 0,
          "-4 is AZH_E_ORDER with the reader text");
    check(azh__guest_code(-5, &text) == AZH_E_ORDER && strcmp(text, "no tag on the reader") == 0,
          "-5 is AZH_E_ORDER with the no-tag text");
    check(azh__guest_code(-6, &text) == AZH_E_CORE && text != NULL, "-6 is AZH_E_CORE");
    check(azh__guest_code(7, &text) == AZH_E_CORE, "a positive code is AZH_E_CORE");
    check(strcmp(AZH_EVENTS_MSG, "camera / nfc needs core lazpy.5") == 0, "the needs-core text");
    check(strcmp(AZH_FRAME_OPEN_MSG, "a frame is open: run on first") == 0, "the open-frame text");
}

void test_abi11(void)
{
    test_surface();
    test_list();
    test_args_and_codes();
}
