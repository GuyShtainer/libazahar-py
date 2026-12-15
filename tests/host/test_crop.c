/* test_crop.c: the crop modes (laz-1113): the default layout at each factor, the side-by-side-full rects measured in
 * spike S2, every refusal, and the citra_render_3d allow-list. */
#include <stdint.h>
#include <stddef.h>

#include "azh_pure.h"
#include "test_main.h"

static int same(const azh_rect *r, uint32_t x, uint32_t y, uint32_t w, uint32_t h)
{
    return r->x == x && r->y == y && r->w == w && r->h == h;
}

static void test_default(void)
{
    azh_rect t, b, r;

    check(azh_crop_rects(400u, 480u, AZH_CROP_DEFAULT, &t, &b, &r) == 0, "default 400x480");
    check(same(&t, 0, 0, 400, 240) && same(&b, 40, 240, 320, 240) && same(&r, 0, 0, 0, 0), "default rects, right zeroed");
    check(azh_crop_rects(800u, 960u, AZH_CROP_DEFAULT, &t, &b, NULL) == 0, "default 800x960 (factor 2, right NULL)");
    check(same(&t, 0, 0, 800, 480) && same(&b, 80, 480, 640, 480), "default factor 2 rects");
    check(azh_crop_rects(400u, 960u, AZH_CROP_DEFAULT, &t, &b, NULL) != 0, "default: wrong height refused");
    check(azh_crop_rects(0u, 0u, AZH_CROP_DEFAULT, &t, &b, NULL) != 0, "default: 0x0 refused");
    check(azh_crop_rects(400u, 480u, 7, &t, &b, NULL) != 0, "an unknown mode is refused");
}

static void test_sbs(void)
{
    azh_rect t, b, r;

    check(azh_crop_rects(800u, 960u, AZH_CROP_SBS_FULL, &t, &b, &r) == 0, "sbs_full 800x960");
    check(same(&t, 0, 240, 400, 240), "sbs_full left eye (0,240,400,240)");
    check(same(&b, 40, 480, 320, 240), "sbs_full bottom (40,480,320,240)");
    check(same(&r, 400, 240, 400, 240), "sbs_full right eye (400,240,400,240)");
    check(t.x + t.w == r.x && t.y == r.y && r.x + r.w == 800u && b.y + b.h == 720u, "sbs_full: eyes abut, inside rows 240..719");
    check(azh_crop_rects(800u, 960u, AZH_CROP_SBS_FULL, &t, &b, NULL) == 0, "sbs_full with right NULL");
    check(azh_crop_rects(400u, 480u, AZH_CROP_SBS_FULL, &t, &b, &r) != 0, "sbs_full: factor 1 frame refused");
    check(azh_crop_rects(1200u, 1440u, AZH_CROP_SBS_FULL, &t, &b, &r) != 0, "sbs_full: factor 3 frame refused (unmeasured)");
    check(azh_crop_rects(800u, 480u, AZH_CROP_SBS_FULL, &t, &b, &r) != 0, "sbs_full: 800x480 refused");
}

static void test_parse(void)
{
    int m = -1;

    check(azh_crop_mode_parse(NULL, &m) == 0 && m == AZH_CROP_DEFAULT, "render_3d absent is default");
    check(azh_crop_mode_parse("off", &m) == 0 && m == AZH_CROP_DEFAULT, "render_3d off is default");
    check(azh_crop_mode_parse("side-by-side-full", &m) == 0 && m == AZH_CROP_SBS_FULL, "side-by-side-full is sbs_full");
    check(azh_crop_mode_parse("side-by-side", &m) != 0, "side-by-side refused");
    check(azh_crop_mode_parse("anaglyph", &m) != 0, "anaglyph refused");
    check(azh_crop_mode_parse("interlaced", &m) != 0, "interlaced refused");
    check(azh_crop_mode_parse("reverse-interlaced", &m) != 0, "reverse-interlaced refused");
    check(azh_crop_mode_parse("cardboard", &m) != 0, "cardboard refused");
    check(azh_crop_mode_parse("", &m) != 0, "an empty value refused");
}

void test_crop(void)
{
    test_default();
    test_sbs();
    test_parse();
}
