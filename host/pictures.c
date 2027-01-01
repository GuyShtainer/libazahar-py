/* pictures.c (ABI 20): azh_pictures, azh_pictures_read. After each completed frame the picture is handed to the GPU to
 * copy (vk.c) and looked at one frame later, so nothing waits for an idle GPU as a shot does. Landing (wait, compare,
 * count) happens before the next copy, when the core is about to draw again or replace its image, and before read,
 * stop, a cut and close. All calls come from the thread that runs the frames. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "azh_internal.h"

static struct {
    int on;                     /* counting */
    int err;                    /* AZH_E_* that stopped it, or 0 */
    int err_for_run;            /* a Vulkan error the next run still has to give */
    char err_text[200];
    unsigned fw, fh;            /* the frame size counted; 0 until the first picture */
    int have_base;              /* slot cur ^ 1 (or sw_kept) holds the picture before */
    int cur;                    /* the slot the next copy goes into */
    int pending;                /* a copy into slot cur is under way */
    int64_t pending_frame;
    uint8_t *sw_kept;           /* the picture before, of the software renderer (owned) */
    size_t sw_cap;
    azh_picstate c;
} pic;

/* stops the count with an error that read keeps giving; for_run: the next run gives it too */
static int stop_with(int code, const char *text, int for_run)
{
    assert(code < 0 && text != NULL);
    assert(for_run == 0 || for_run == 1);
    pic.on = 0;
    pic.pending = 0;
    pic.err = code;
    pic.err_for_run = for_run;
    (void)snprintf(pic.err_text, sizeof pic.err_text, "%s", text);
    return code;
}

/* the screens of the size now; AZH_E_UNSUPPORTED (text not set) when it is not a picture this counts */
static int screens_of(azh_rect *top, azh_rect *bottom)
{
    assert(top != NULL && bottom != NULL);
    if (azh_crop_rects(azh_g.fw, azh_g.fh, azh_g.crop_mode, top, bottom, NULL) != 0 || top->w != 400u) {
        return AZH_E_UNSUPPORTED;
    }
    return AZH_OK;
}

/* one picture against the one before it (NULL: there is none, it is the base) */
static void count_picture(const uint8_t *now, const uint8_t *before, int64_t frame)
{
    azh_rect top;
    azh_rect bottom;
    size_t stride = (size_t)pic.fw * 4u;

    assert(now != NULL);
    if (before == NULL) {
        azh_pic_base(&pic.c, frame);
        return;
    }
    if (azh_crop_rects(pic.fw, pic.fh, azh_g.crop_mode, &top, &bottom, NULL) != 0) {
        assert(0);              /* the size was checked when the copy was made */
        return;
    }
    azh_pic_next(&pic.c, frame, azh_pic_rect_new(now, before, stride, &top),
                 azh_pic_rect_new(now, before, stride, &bottom));
}

/* nothing under way: nothing to do. Else wait for the copy, count it and swap the buffers. */
static int land(void)
{
    assert(pic.cur == 0 || pic.cur == 1);
    if (pic.pending == 0) {
        return AZH_OK;
    }
    assert(pic.on != 0);
    if (azh_vk_pic_wait() != AZH_OK) {
        return stop_with(AZH_E_VULKAN, azh_error(), 1);
    }
    pic.pending = 0;
    count_picture(azh_vk_pic_data(pic.cur), pic.have_base != 0 ? azh_vk_pic_data(pic.cur ^ 1) : NULL,
                  pic.pending_frame);
    pic.have_base = 1;
    pic.cur ^= 1;
    return AZH_OK;
}

void azh__pic_land_quiet(void)
{
    (void)land();               /* kept in pic.err for the run and the read */
}

static int copy_hw(int64_t frame)
{
    assert(pic.pending == 0);
    assert(pic.on != 0);
    if (azh_vk_pic_copy(pic.cur, pic.fw, pic.fh) != AZH_OK) {
        return stop_with(AZH_E_VULKAN, azh_error(), 1);
    }
    pic.pending = 1;
    pic.pending_frame = frame;
    return AZH_OK;
}

static int take_sw(int64_t frame)
{
    size_t bytes = (size_t)pic.fw * pic.fh * 4u;

    assert(azh_g.sw != NULL);
    assert(bytes > 0u);
    if (pic.sw_cap < bytes) {
        uint8_t *p = realloc(pic.sw_kept, bytes);

        if (p == NULL) {
            return stop_with(AZH_E_NOMEM, "out of memory for the picture before", 1);
        }
        pic.sw_kept = p;
        pic.sw_cap = bytes;
    }
    count_picture(azh_g.sw, pic.have_base != 0 ? pic.sw_kept : NULL, frame);
    memcpy(pic.sw_kept, azh_g.sw, bytes);
    pic.have_base = 1;
    return AZH_OK;
}

/* the picture on the screen now, as frame `frame`; the caller has checked that there is one */
static int take(int64_t frame)
{
    azh_rect top;
    azh_rect bottom;

    assert(azh_g.frame_kind == 1 || azh_g.frame_kind == 2);
    assert(pic.on != 0 && pic.pending == 0);
    if (pic.fw == 0u) {
        if (screens_of(&top, &bottom) != AZH_OK) {
            return stop_with(AZH_E_UNSUPPORTED,
                             "pictures are counted at resolution factor 1 or in side-by-side stereo only", 0);
        }
        pic.fw = azh_g.fw;
        pic.fh = azh_g.fh;
    } else if (pic.fw != azh_g.fw || pic.fh != azh_g.fh) {
        return stop_with(AZH_E_UNSUPPORTED, "the picture size changed while pictures were counted", 0);
    }
    return azh_g.frame_kind == 1 ? copy_hw(frame) : take_sw(frame);
}

int azh__pic_after_frame(int64_t frame)
{
    assert(frame >= 0);
    assert(pic.cur == 0 || pic.cur == 1);
    if (pic.on != 0) {
        (void)land();
    }
    if (pic.on != 0 && azh_g.frame_kind != 0) {
        /* the core said it has no new picture: equal to the one before, which has landed */
        if (azh_g.cb_calls > 0 && azh_g.cb_null != 0 && pic.have_base != 0) {
            azh_pic_next(&pic.c, frame, 0, 0);
        } else {
            (void)take(frame);
        }
    }
    if (pic.err_for_run != 0) {
        pic.err_for_run = 0;
        return azh_fail(pic.err, "%s", pic.err_text);
    }
    return AZH_OK;              /* a size that is not counted does not fail the run: read says it */
}

void azh__pic_cut(void)
{
    assert(pic.cur == 0 || pic.cur == 1);
    assert(pic.on != 0 || pic.pending == 0);
    (void)land();
    if (pic.on == 0) {
        return;
    }
    azh_pic_cut(&pic.c);
    pic.have_base = 0;
}

void azh__pic_drop(void)
{
    (void)land();
    free(pic.sw_kept);
    memset(&pic, 0, sizeof pic);
    assert(pic.on == 0 && pic.sw_kept == NULL);
}

/* clears and counts from now; the picture on the screen now is the base when there is one */
static int start(void)
{
    uint8_t *kept = pic.sw_kept;
    size_t cap = pic.sw_cap;
    size_t most = azh_g.crop_mode == AZH_CROP_SBS_FULL ? (size_t)800u * 960u * 4u : (size_t)400u * 480u * 4u;
    azh_rect top;
    azh_rect bottom;

    assert(azh_g.phase == AZH_PH_BOOTED);
    if (azh_g.fw != 0u && screens_of(&top, &bottom) != AZH_OK) {
        return azh_fail(AZH_E_UNSUPPORTED,
                        "pictures are counted at resolution factor 1 or in side-by-side stereo only (frame %ux%u)",
                        azh_g.fw, azh_g.fh);
    }
    if (azh_g.vk_ready != 0 && azh_vk_pic_open(most) != AZH_OK) {
        return AZH_E_VULKAN;
    }
    (void)land();               /* a count that is running is thrown away, its copy waited for */
    memset(&pic, 0, sizeof pic);
    pic.sw_kept = kept;
    pic.sw_cap = cap;
    azh_pic_clear(&pic.c);
    pic.on = 1;
    if (azh_g.frame_kind != 0) {
        (void)take(azh_g.abs_frames);
    }
    if (pic.err != 0) {
        pic.err_for_run = 0;    /* given here, not a second time by a run */
        return azh_fail(pic.err, "%s", pic.err_text);
    }
    assert(pic.on != 0);
    return AZH_OK;
}

int azh_pictures(int32_t op)
{
    assert(azh_g.phase >= AZH_PH_NONE && azh_g.phase <= AZH_PH_DEAD);
    if (azh_g.phase != AZH_PH_BOOTED) {
        return azh_fail(AZH_E_ORDER, "azh_pictures: needs a successful azh_boot");
    }
    if (op == AZH_PICTURES_STOP) {
        (void)land();
        pic.on = 0;
        return AZH_OK;
    }
    if (op != AZH_PICTURES_START) {
        return azh_fail(AZH_E_ARG, "azh_pictures: op must be 0 (stop) or 1 (start)");
    }
    if (azh__dbg_midframe() != 0) {
        return azh_fail(AZH_E_ORDER, "azh_pictures: a frame is open: run on first");
    }
    return start();
}

int azh_pictures_read(azh_pictures_info *out)
{
    assert(azh_g.phase >= AZH_PH_NONE && azh_g.phase <= AZH_PH_DEAD);
    if (out == NULL) {
        return azh_fail(AZH_E_ARG, "azh_pictures_read: out is NULL");
    }
    if (azh_g.phase != AZH_PH_BOOTED) {
        return azh_fail(AZH_E_ORDER, "azh_pictures_read: needs a successful azh_boot");
    }
    (void)land();
    if (pic.err != 0) {
        return azh_fail(pic.err, "%s", pic.err_text);
    }
    *out = (azh_pictures_info) {
        .compared = pic.c.compared, .new_top = pic.c.new_top, .new_bottom = pic.c.new_bottom,
        .still_top = pic.c.still_top, .still_top_at = pic.c.still_top_at, .still_bottom = pic.c.still_bottom,
        .still_bottom_at = pic.c.still_bottom_at, .on = pic.on, .cuts = pic.c.cuts };
    assert(out->new_top <= out->compared && out->new_bottom <= out->compared);
    return AZH_OK;
}
