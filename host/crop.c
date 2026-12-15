/* crop.c: where top, bottom and the right eye sit in a core frame (pure; no Vulkan). */
#include <assert.h>
#include <stdint.h>
#include <string.h>

#include "azh_pure.h"

#define AZH_CROP_MAX_FACTOR 10u
#define AZH_SBS_W 800u              /* side-by-side-full at factor 2: measured in spike S2 (docs/reviews/p12-s2-report.md) */
#define AZH_SBS_H 960u

int azh_crop_mode_parse(const char *render_3d, int *mode)
{
    assert(mode != NULL);
    if (render_3d == NULL || strcmp(render_3d, "off") == 0) {
        *mode = AZH_CROP_DEFAULT;
        return 0;
    }
    if (strcmp(render_3d, "side-by-side-full") == 0) {
        *mode = AZH_CROP_SBS_FULL;
        return 0;
    }
    return -1;                      /* an allow-list: every other citra_render_3d value is refused by the caller */
}

static void set_rect(azh_rect *r, uint32_t x, uint32_t y, uint32_t w, uint32_t h)
{
    assert(r != NULL);
    r->x = x;
    r->y = y;
    r->w = w;
    r->h = h;
}

int azh_crop_rects(uint32_t fw, uint32_t fh, int mode, azh_rect *top, azh_rect *bottom, azh_rect *right)
{
    uint32_t f;

    assert(top != NULL && bottom != NULL);
    if (right != NULL) {
        set_rect(right, 0u, 0u, 0u, 0u);
    }
    if (mode == AZH_CROP_SBS_FULL) {
        /* measured at factor 2: content fills rows 240..719; left eye, right eye, then the bottom screen (a second copy
         * of it sits at x 440 and is not used) */
        if (fw != AZH_SBS_W || fh != AZH_SBS_H) {
            return -1;
        }
        set_rect(top, 0u, 240u, 400u, 240u);
        set_rect(bottom, 40u, 480u, 320u, 240u);
        if (right != NULL) {
            set_rect(right, 400u, 240u, 400u, 240u);
        }
        return 0;
    }
    if (mode != AZH_CROP_DEFAULT || fw == 0u || fw % 400u != 0u) {
        return -1;
    }
    f = fw / 400u;
    if (f > AZH_CROP_MAX_FACTOR || fh != 480u * f) {
        return -1;
    }
    set_rect(top, 0u, 0u, 400u * f, 240u * f);
    set_rect(bottom, 40u * f, 240u * f, 320u * f, 240u * f);
    assert(bottom->y + bottom->h == fh);
    return 0;
}
