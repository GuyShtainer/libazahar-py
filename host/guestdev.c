/* guestdev.c (ABI 11): the guest-device calls of core lazpy.5 (patches 0021 and 0022): a camera picture and an NFC
 * tag. Five exports of the core (lazpy_camera_frame, lazpy_nfc_place, lazpy_nfc_remove, lazpy_nfc_state,
 * lazpy_nfc_read), the six host calls, and the event list azh_run applies inside its frame loop. Everything runs on
 * the thread that calls retro_run, between frames. The pure parts (argument checks, the list check, the code map) are
 * in guestev.c. Order of checks in every call: booted, the exports, no open frame, the arguments, then the core. */
#include <assert.h>
#ifdef _WIN32
#include "plat/win_compat.h"
#else
#include <dlfcn.h>
#endif
#include <stdint.h>
#include <string.h>

#include "azh_internal.h"
#include "azh_pure.h"

/* function-pointer exception (4): the core's exports have the patches' C signatures */
typedef int (*cam_frame_fn)(uint32_t cam, const uint8_t *rgb, uint32_t w, uint32_t h);
typedef int (*nfc_place_fn)(const uint8_t *tag, uint32_t len);
typedef int (*nfc_remove_fn)(void);
typedef int (*nfc_state_fn)(uint32_t out[2]);
typedef int (*nfc_read_fn)(uint8_t *out, uint32_t len);

static cam_frame_fn core_camera;
static nfc_place_fn core_place;
static nfc_remove_fn core_remove;
static nfc_state_fn core_state;
static nfc_read_fn core_read;
static int bound;                               /* all five exports are there */

static azh_event list[AZH_EVENTS_MAX];          /* the copy azh_events keeps for the next azh_run */
static int32_t list_n;
static int32_t cursor;                          /* the next event azh__events_at looks at */
static int active;                              /* azh__events_begin passed the list: azh__events_at may apply it */

static void *sym(void *handle, const char *name)
{
    assert(handle != NULL && name != NULL);
    return dlsym(handle, name);
}

int azh__guest_bind(void *core_handle)
{
    void *a;
    void *b;
    void *c;
    void *d;
    void *e;
    int have;

    assert(core_handle != NULL);
    a = sym(core_handle, "lazpy_camera_frame");
    b = sym(core_handle, "lazpy_nfc_place");
    c = sym(core_handle, "lazpy_nfc_remove");
    d = sym(core_handle, "lazpy_nfc_state");
    e = sym(core_handle, "lazpy_nfc_read");
    core_camera = NULL;
    core_place = NULL;
    core_remove = NULL;
    core_state = NULL;
    core_read = NULL;
    bound = 0;
    azh__events_drop();
    have = (a != NULL) + (b != NULL) + (c != NULL) + (d != NULL) + (e != NULL);
    if (have == 0) {
        return 0;
    }
    if (have != 5) {
        return -1;
    }
    memcpy(&core_camera, &a, sizeof a);         /* dlsym gives void *; the cast of a data pointer to a function pointer */
    memcpy(&core_place, &b, sizeof b);
    memcpy(&core_remove, &c, sizeof c);
    memcpy(&core_state, &d, sizeof d);
    memcpy(&core_read, &e, sizeof e);
    bound = 1;
    return 1;
}

/* booted, then the exports; the five device calls also refuse an open frame */
static int gate(const char *who, int refuse_open_frame)
{
    assert(who != NULL);
    if (azh_g.phase != AZH_PH_BOOTED) {
        return azh_fail(AZH_E_ORDER, "%s: needs a successful azh_boot", who);
    }
    if (bound == 0) {
        azh_log(AZH_LOG_WARN, "%s: core %s %s lacks the camera / NFC exports", who, azh_g.core_name, azh_g.core_version);
        return azh_fail(AZH_E_NEEDS_LAZPY_CORE, "%s", AZH_EVENTS_MSG);
    }
    if (refuse_open_frame != 0 && azh__dbg_midframe() != 0) {
        return azh_fail(AZH_E_ORDER, "%s", AZH_FRAME_OPEN_MSG);
    }
    return AZH_OK;
}

/* the core's code to the host's, with the frozen text */
static int core_result(int core_rc)
{
    const char *text = NULL;
    int rc = azh__guest_code(core_rc, &text);

    if (rc == 0) {
        return AZH_OK;
    }
    return azh_fail(rc, "%s", text);
}

int azh_camera(int32_t cam, const uint8_t *rgb, int32_t w, int32_t h)
{
    char err[160];
    int rc = gate("azh_camera", 1);

    if (rc != AZH_OK) {
        return rc;
    }
    if (azh__camera_args(cam, rgb != NULL, w, h, err, sizeof err) != 0) {
        return azh_fail(AZH_E_ARG, "azh_camera: %s", err);
    }
    if (rgb == NULL) {
        w = 0;
        h = 0;
    }
    return core_result(core_camera((uint32_t)cam, rgb, (uint32_t)w, (uint32_t)h));
}

int azh_nfc_place(const uint8_t *tag, int32_t len)
{
    int rc = gate("azh_nfc_place", 1);

    if (rc != AZH_OK) {
        return rc;
    }
    if (tag == NULL || len != AZH_NFC_TAG_BYTES) {
        return azh_fail(AZH_E_ARG, "azh_nfc_place: a tag is %d bytes and needs its data (len is %d)", AZH_NFC_TAG_BYTES,
                        (int)len);
    }
    return core_result(core_place(tag, (uint32_t)len));
}

int azh_nfc_remove(void)
{
    int rc = gate("azh_nfc_remove", 1);

    if (rc != AZH_OK) {
        return rc;
    }
    return core_result(core_remove());
}

int azh_nfc_state(int32_t out[2])
{
    uint32_t words[2] = { 0u, 0u };
    int rc = gate("azh_nfc_state", 1);

    if (rc != AZH_OK) {
        return rc;
    }
    if (out == NULL) {
        return azh_fail(AZH_E_ARG, "azh_nfc_state: NULL out");
    }
    rc = core_result(core_state(words));
    if (rc == AZH_OK) {
        out[0] = (int32_t)words[0];
        out[1] = (int32_t)words[1];
    }
    return rc;
}

int azh_nfc_read(uint8_t *out, int32_t len)
{
    int rc = gate("azh_nfc_read", 1);

    if (rc != AZH_OK) {
        return rc;
    }
    if (out == NULL || len != AZH_NFC_TAG_BYTES) {
        return azh_fail(AZH_E_ARG, "azh_nfc_read: the buffer is %d bytes (len is %d)", AZH_NFC_TAG_BYTES, (int)len);
    }
    return core_result(core_read(out, (uint32_t)len));
}

/* ---- the event list ---- */

void azh__events_drop(void)
{
    list_n = 0;
    cursor = 0;
    active = 0;
}

int azh_events(const azh_event *ev, int32_t n)
{
    int rc = gate("azh_events", 0);

    if (rc != AZH_OK) {
        return rc;
    }
    if (n < 0 || n > AZH_EVENTS_MAX) {
        return azh_fail(AZH_E_ARG, "azh_events: n is %d, the limit is %d", (int)n, AZH_EVENTS_MAX);
    }
    if (n > 0 && ev == NULL) {
        return azh_fail(AZH_E_ARG, "azh_events: NULL list with n %d", (int)n);
    }
    azh__events_drop();
    if (n > 0) {
        memcpy(list, ev, (size_t)n * sizeof list[0]);
    }
    list_n = n;
    return AZH_OK;
}

int azh__events_begin(int32_t frames)
{
    char err[200];
    int rc;

    cursor = 0;
    active = 0;
    if (list_n == 0) {
        return AZH_OK;
    }
    rc = azh__events_check(list, list_n, frames, err, sizeof err);
    if (rc != 0) {
        return azh_fail(rc, "azh_run: %s", err);
    }
    if (list[0].frame == 1 && azh__dbg_midframe() != 0) {
        return azh_fail(AZH_E_ORDER, "%s", AZH_FRAME_OPEN_MSG);
    }
    active = 1;
    return AZH_OK;
}

static int apply_one(const azh_event *e)
{
    if (e->kind == AZH_EV_CAMERA) {
        return e->data != NULL ? core_camera((uint32_t)e->cam, e->data, (uint32_t)e->w, (uint32_t)e->h)
                               : core_camera((uint32_t)e->cam, NULL, 0u, 0u);
    }
    if (e->kind == AZH_EV_NFC_PLACE) {
        return core_place(e->data, (uint32_t)e->len);
    }
    return core_remove();
}

int azh__events_at(int32_t i)
{
    const char *text = NULL;
    int rc;
    int crc;

    while (active != 0 && cursor < list_n && list[cursor].frame <= i) {
        crc = apply_one(&list[cursor]);
        cursor++;
        rc = azh__guest_code(crc, &text);
        if (rc != 0) {
            return azh_fail(rc, "frame %d: %s", (int)i, text);
        }
    }
    return AZH_OK;
}
