/* test_memtype.c: the readback buffer's memory type (laz-1903), one list per way the choice can end. */
#include <stdint.h>

#include "azh_pure.h"
#include "test_main.h"

void test_memtype(void)
{
    /* an RTX 3060's six types: 3 is visible and coherent, 4 the same and cached */
    const uint32_t card[] = { 0x0u, 0x1u, 0x1u, 0x6u, 0xeu, 0x7u };
    const uint32_t uncached[] = { 0x1u, 0x6u, 0x7u };
    const uint32_t unusable[] = { 0x1u, 0x2u, 0xau };      /* nothing both visible and coherent */
    uint32_t t = 99u;

    check(azh_pick_memory_type(card, 6u, 0x3fu, &t) == 0 && t == 4u, "the cached type wins (got %u)", t);
    check(azh_pick_memory_type(uncached, 3u, 0x7u, &t) == 0 && t == 1u, "no cached type: visible coherent (got %u)", t);
    check(azh_pick_memory_type(unusable, 3u, 0x7u, &t) != 0, "no visible coherent type is refused");
}
