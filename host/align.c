/* align.c (ABI 19, core lazpy.16): 64-bit atomics at an address that does not divide by 8. The counts are the core's,
 * since the boot and outside every state. */
#include <assert.h>
#ifdef _WIN32
#include "plat/win_compat.h"
#else
#include <dlfcn.h>
#endif
#include <stdint.h>
#include <string.h>

#include "azh_internal.h"

/* function-pointer exception (4): the core's export has the patch's C signature */
static int (*core_align)(uint32_t *out);

void azh__align_bind(void *core_handle)
{
    void *found;

    assert(core_handle != NULL);
    found = dlsym(core_handle, "lazpy_align");
    core_align = NULL;
    memcpy(&core_align, &found, sizeof found);  /* dlsym gives void *; the cast of a data pointer to a function pointer */
}

int azh_align(azh_align_info *out)
{
    uint32_t words[5];
    int rc;

    if (azh_g.phase != AZH_PH_BOOTED) {
        return azh_fail(AZH_E_ORDER, "azh_align: needs a successful azh_boot");
    }
    if (core_align == NULL) {
        return azh_fail(AZH_E_NEEDS_LAZPY_CORE, "azh_align needs core lazpy.16");
    }
    if (out == NULL) {
        return azh_fail(AZH_E_ARG, "azh_align: out is NULL");
    }
    memset(words, 0, sizeof words);
    rc = core_align(words);
    if (rc == -4) {
        return azh_fail(AZH_E_UNSUPPORTED, "azh_align: the alignment stop needs the CPU JIT, not the interpreter");
    }
    if (rc != 0) {
        return azh_fail(AZH_E_CORE, "azh_align: the core refused (%d)", rc);
    }
    out->loads = words[0];
    out->stores = words[1];
    out->addr = words[2];
    out->kind = words[3];
    out->tid = words[4];
    return AZH_OK;
}
