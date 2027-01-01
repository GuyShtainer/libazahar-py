/* test_pictures.c: picdiff.c (ABI 20), with made-up pictures and frames. */
#include <string.h>

#include "azh_pure.h"
#include "test_main.h"

#define W 400u
#define H 480u

static uint8_t one[W * H * 4u];
static uint8_t two[W * H * 4u];

static void compare(void)
{
    const size_t stride = (size_t)W * 4u;
    azh_rect top;
    azh_rect bottom;
    size_t i;

    check(azh_crop_rects(W, H, AZH_CROP_DEFAULT, &top, &bottom, NULL) == 0, "rectangles");
    for (i = 0; i < sizeof one; i++) {
        one[i] = (uint8_t)(i * 7u);
    }
    memcpy(two, one, sizeof two);
    check(azh_pic_rect_new(one, two, stride, &top) == 0 && azh_pic_rect_new(one, two, stride, &bottom) == 0,
          "equal pictures are not new");

    two[(size_t)239u * stride + 399u * 4u + 2u] ^= 1u;          /* the top screen's last pixel, one colour */
    check(azh_pic_rect_new(one, two, stride, &top) == 1, "one pixel of the top screen is new");
    check(azh_pic_rect_new(one, two, stride, &bottom) == 0, "and the bottom screen is not");

    memcpy(two, one, sizeof two);
    two[(size_t)240u * stride + 40u * 4u] ^= 1u;                /* the bottom screen's first pixel */
    check(azh_pic_rect_new(one, two, stride, &bottom) == 1, "one pixel of the bottom screen is new");
    check(azh_pic_rect_new(one, two, stride, &top) == 0, "and the top screen is not");

    memcpy(two, one, sizeof two);
    two[(size_t)240u * stride + 39u * 4u] ^= 1u;                /* left and right of the bottom screen */
    two[(size_t)479u * stride + 360u * 4u] ^= 1u;
    check(azh_pic_rect_new(one, two, stride, &top) == 0 && azh_pic_rect_new(one, two, stride, &bottom) == 0,
          "a pixel outside both screens counts for neither");

    memcpy(two, one, sizeof two);
    two[(size_t)10u * stride + 10u * 4u + 3u] ^= 0xFFu;         /* alpha only */
    two[(size_t)300u * stride + 100u * 4u + 3u] ^= 0xFFu;
    check(azh_pic_rect_new(one, two, stride, &top) == 0 && azh_pic_rect_new(one, two, stride, &bottom) == 0,
          "alpha alone is not a new picture");
}

static void counter(void)
{
    azh_picstate s;

    azh_pic_clear(&s);
    azh_pic_base(&s, 100);
    check(s.compared == 0 && s.still_top == 1 && s.still_top_at == 100 && s.still_bottom == 1,
          "a base alone is a still picture of 1 and no comparison");
    azh_pic_next(&s, 101, 0, 1);            /* top: 100, 101 */
    azh_pic_next(&s, 102, 0, 0);            /* top: 100, 101, 102 = 3; bottom: 101, 102 = 2 */
    azh_pic_next(&s, 103, 1, 0);            /* top stands from 103; bottom 101..103 = 3 */
    azh_pic_next(&s, 104, 0, 1);
    azh_pic_next(&s, 105, 0, 0);            /* top 103..105 = 3, as long as the first: the first is kept */
    check(s.compared == 5 && s.new_top == 1 && s.new_bottom == 2, "comparisons and new pictures: %d %d %d",
          (int)s.compared, (int)s.new_top, (int)s.new_bottom);
    check(s.still_top == 3 && s.still_top_at == 100, "of two equal longest the first is kept: %d at %d",
          (int)s.still_top, (int)s.still_top_at);
    check(s.still_bottom == 3 && s.still_bottom_at == 101, "the bottom's longest: %d at %d", (int)s.still_bottom,
          (int)s.still_bottom_at);

    azh_pic_cut(&s);
    check(s.cuts == 1 && s.compared == 5 && s.still_top == 3, "a cut keeps the numbers");
    azh_pic_base(&s, 200);
    azh_pic_next(&s, 201, 0, 0);
    azh_pic_next(&s, 202, 0, 0);
    azh_pic_next(&s, 203, 0, 0);            /* 200..203 = 4: longer than before, and from after the cut */
    check(s.compared == 8 && s.still_top == 4 && s.still_top_at == 200, "the still picture ends at a cut: %d at %d",
          (int)s.still_top, (int)s.still_top_at);
    check(s.still_bottom == 4 && s.still_bottom_at == 200, "the bottom's too");
}

void test_pictures(void)
{
    compare();
    counter();
}
