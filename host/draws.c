/* draws.c (ABI 13): the draw list of core lazpy.7; the row and the rules are in azhost.h. */
#include <stdint.h>

#include "azh_internal.h"
#include "controls.h"

int azh_draw_watch(int32_t on)
{
    return azh__draws_core_watch("azh_draw_watch", on);
}

int azh_draw_list(uint32_t *out, uint32_t row_words, uint32_t rows, uint32_t *dropped)
{
    return azh__draws_core_list("azh_draw_list", out, row_words, rows, dropped);
}

int azh_gpu_load(uint32_t *out, uint32_t words)
{
    return azh__draws_core_load("azh_gpu_load", out, words);
}
