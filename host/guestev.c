/* guestev.c (ABI 11, core lazpy.5): the pure parts of the camera and NFC calls: the argument check of a camera picture,
 * the check of an event list against its batch, and the map from the core's return codes to the host's codes and texts.
 * No core, no azh_g; the calls and the list itself are in guestdev.c. Plan: docs/plans/phase-16-a.md 4.3. */
#include <assert.h>
#include <stdint.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

#include "azh_pure.h"

static void put(char *err, size_t cap, const char *fmt, ...) __attribute__((format(printf, 3, 4)));

static void put(char *err, size_t cap, const char *fmt, ...)
{
    va_list ap;

    assert(fmt != NULL);
    if (err != NULL && cap > 0u) {
        va_start(ap, fmt);
        (void)vsnprintf(err, cap, fmt, ap);
        va_end(ap);
    }
}

int azh__camera_args(int32_t cam, int has_rgb, int32_t w, int32_t h, char *err, size_t cap)
{
    if (cam < 0 || cam >= AZH_CAMERA_COUNT) {
        put(err, cap, "camera %d: the cameras are 0, 1 and 2", (int)cam);
        return AZH_E_ARG;
    }
    if (has_rgb != 0 && (w < 1 || w > AZH_CAMERA_MAX_SIDE || h < 1 || h > AZH_CAMERA_MAX_SIDE)) {
        put(err, cap, "a camera picture is 1 to %d pixels each way, this is %d x %d", AZH_CAMERA_MAX_SIDE, (int)w, (int)h);
        return AZH_E_ARG;
    }
    return 0;
}

int azh__events_bytes_ok(uint64_t total)
{
    return total <= (uint64_t)AZH_EVENTS_MAX_BYTES ? 1 : 0;
}

/* one event on its own: 0 or AZH_E_ARG with the reason (without the index) */
static int one_event(const azh_event *e, char *why, size_t cap)
{
    if (e->kind == AZH_EV_CAMERA) {
        if (azh__camera_args(e->cam, e->data != NULL, e->w, e->h, why, cap) != 0) {
            return AZH_E_ARG;
        }
        if (e->data != NULL && (int64_t)e->len != (int64_t)e->w * (int64_t)e->h * 3) {
            put(why, cap, "a camera picture of %d x %d is w*h*3 = %d bytes, len is %d", (int)e->w, (int)e->h,
                (int)(e->w * e->h * 3), (int)e->len);
            return AZH_E_ARG;
        }
        return 0;
    }
    if (e->kind == AZH_EV_NFC_PLACE) {
        if (e->data == NULL || e->len != AZH_NFC_TAG_BYTES) {
            put(why, cap, "a tag is %d bytes and needs its data, this has len %d", AZH_NFC_TAG_BYTES, (int)e->len);
            return AZH_E_ARG;
        }
        return 0;
    }
    if (e->kind == AZH_EV_NFC_REMOVE) {
        if (e->data != NULL) {
            put(why, cap, "a remove event has no data");
            return AZH_E_ARG;
        }
        return 0;
    }
    put(why, cap, "kind %d is not 1 (camera), 2 (place) or 3 (remove)", (int)e->kind);
    return AZH_E_ARG;
}

int azh__events_check(const azh_event *ev, int32_t n, int32_t frames, char *err, size_t cap)
{
    char why[160];
    uint64_t total = 0u;
    int32_t prev = 1;
    int32_t i;

    assert(frames >= 0);
    if (n < 0 || n > AZH_EVENTS_MAX) {
        put(err, cap, "an event list holds 0 to %d events, this has %d", AZH_EVENTS_MAX, (int)n);
        return AZH_E_ARG;
    }
    if (n == 0) {
        return 0;
    }
    if (ev == NULL) {
        put(err, cap, "an event list of %d events is NULL", (int)n);
        return AZH_E_ARG;
    }
    for (i = 0; i < n; i++) {
        why[0] = '\0';
        if (ev[i].frame < 1 || ev[i].frame > frames) {
            (void)snprintf(why, sizeof why, "frame %d is outside the batch (1 to %d)", (int)ev[i].frame, (int)frames);
        } else if (ev[i].frame < prev) {
            (void)snprintf(why, sizeof why, "frame %d comes after frame %d: frames must not fall", (int)ev[i].frame, (int)prev);
        } else if (one_event(&ev[i], why, sizeof why) == 0) {
            if (ev[i].data != NULL) {
                total += (uint64_t)(uint32_t)ev[i].len;
            }
            if (azh__events_bytes_ok(total) == 0) {
                (void)snprintf(why, sizeof why, "the lists hold more than %u bytes of pictures and tags",
                               (unsigned)AZH_EVENTS_MAX_BYTES);
            }
        }
        if (why[0] != '\0') {
            if (err != NULL && cap > 0u) {
                (void)snprintf(err, cap, "event %d: %s", (int)i, why);
            }
            return AZH_E_ARG;
        }
        prev = ev[i].frame;
    }
    return 0;
}

int azh__guest_code(int core_rc, const char **text)
{
    assert(text != NULL);
    *text = NULL;
    switch (core_rc) {
    case 0:
        return 0;
    case -1:
        *text = "the core is not running a game";
        return AZH_E_ORDER;
    case -2:
        *text = "not a plain (unencrypted) tag file; this project has no keys and cannot decrypt one";
        return AZH_E_ARG;
    case -3:
        *text = "the core refused the argument or its size";
        return AZH_E_ARG;
    case -4:
        *text = "a tag is on the reader: nfc_remove() first";
        return AZH_E_ORDER;
    case -5:
        *text = "no tag on the reader";
        return AZH_E_ORDER;
    default:
        *text = "the core returned a code the host does not know";
        return AZH_E_CORE;
    }
}
