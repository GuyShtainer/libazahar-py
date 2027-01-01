/* picdiff.c: is a screen's picture new, and the counts of azh_pictures (ABI 20). Pure: no Vulkan, no host state. */
#include <assert.h>
#include <stdint.h>
#include <string.h>

#include "azh_pure.h"

int azh_pic_rect_new(const uint8_t *a, const uint8_t *b, size_t stride, const azh_rect *r)
{
    size_t width;
    uint32_t y;
    uint32_t x;

    assert(a != NULL && b != NULL && r != NULL);
    assert((size_t)(r->x + r->w) * 4u <= stride);
    width = (size_t)r->w * 4u;
    for (y = 0u; y < r->h; y++) {
        const size_t at = (size_t)(r->y + y) * stride + (size_t)r->x * 4u;
        const uint8_t *pa = a + at;
        const uint8_t *pb = b + at;

        if (memcmp(pa, pb, width) == 0) {
            continue;
        }
        for (x = 0u; x < r->w; x++) {           /* only a row that differs is looked at again, without alpha */
            if (pa[4u * x] != pb[4u * x] || pa[4u * x + 1u] != pb[4u * x + 1u] || pa[4u * x + 2u] != pb[4u * x + 2u]) {
                return 1;
            }
        }
    }
    return 0;
}

void azh_pic_clear(azh_picstate *s)
{
    assert(s != NULL);
    memset(s, 0, sizeof *s);
    assert(s->compared == 0);
}

/* the standing pictures against the longest so far: strictly longer, so the first of two equal ones stays */
static void keep_longest(azh_picstate *s)
{
    assert(s != NULL);
    assert(s->run_top >= 1 && s->run_bottom >= 1);
    if (s->run_top > s->still_top) {
        s->still_top = s->run_top;
        s->still_top_at = s->run_top_at;
    }
    if (s->run_bottom > s->still_bottom) {
        s->still_bottom = s->run_bottom;
        s->still_bottom_at = s->run_bottom_at;
    }
}

void azh_pic_base(azh_picstate *s, int64_t frame)
{
    assert(s != NULL);
    assert(frame >= 0);
    s->run_top = 1;
    s->run_top_at = frame;
    s->run_bottom = 1;
    s->run_bottom_at = frame;
    keep_longest(s);
}

void azh_pic_next(azh_picstate *s, int64_t frame, int new_top, int new_bottom)
{
    assert(s != NULL);
    assert(s->run_top >= 1 && s->run_bottom >= 1);     /* a base came first */
    s->compared++;
    if (new_top != 0) {
        s->new_top++;
        s->run_top = 1;
        s->run_top_at = frame;
    } else {
        s->run_top++;
    }
    if (new_bottom != 0) {
        s->new_bottom++;
        s->run_bottom = 1;
        s->run_bottom_at = frame;
    } else {
        s->run_bottom++;
    }
    keep_longest(s);
}

void azh_pic_cut(azh_picstate *s)
{
    assert(s != NULL);
    assert(s->cuts >= 0);
    s->cuts++;
    s->run_top = 0;
    s->run_bottom = 0;
}
