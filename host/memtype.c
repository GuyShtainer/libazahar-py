/* memtype.c: which Vulkan memory type holds the readback buffer (laz-1903; pure, no Vulkan header). */
#include <assert.h>
#include <stddef.h>
#include <stdint.h>

#include "azh_pure.h"

#define AZH_MEM_TYPES_MAX 32u      /* the bits of a memory requirement's type mask */

/* the first allowed type that has every wanted flag */
static int first_type(const uint32_t *flags, uint32_t count, uint32_t bits, uint32_t want, uint32_t *out)
{
    uint32_t i;

    assert(flags != NULL && out != NULL);
    assert(count <= AZH_MEM_TYPES_MAX);
    for (i = 0; i < count; i++) {
        if (((bits >> i) & 1u) != 0u && (flags[i] & want) == want) {
            *out = i;
            return 0;
        }
    }
    return -1;
}

int azh_pick_memory_type(const uint32_t *flags, uint32_t count, uint32_t bits, uint32_t *out)
{
    const uint32_t need = AZH_MEM_HOST_VISIBLE | AZH_MEM_HOST_COHERENT;

    assert(flags != NULL && out != NULL);
    assert(count <= AZH_MEM_TYPES_MAX);
    if (first_type(flags, count, bits, need | AZH_MEM_HOST_CACHED, out) == 0) {
        return 0;
    }
    return first_type(flags, count, bits, need, out);
}
